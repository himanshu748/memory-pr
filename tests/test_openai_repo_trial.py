import json
from pathlib import Path

import pytest


@pytest.fixture
def trial(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "demo/ab"))
    import openai_repo_trial

    monkeypatch.setattr(openai_repo_trial, "source_index", lambda *_: ["workflow.yml", "build.js"])
    return openai_repo_trial


def test_dry_run_lists_both_locked_arms_without_key_or_network(trial, tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    def never_send(*_):
        pytest.fail("Dry-run must not call OpenAI")

    output = tmp_path / "dry.json"
    result = trial.main(
        ["--repos", str(tmp_path), "--output", str(output), "--dry-run"], send=never_send
    )
    assert json.loads(output.read_text()) == result
    assert result["mode"] == "dry-run"
    assert result["calls_attempted"] == 0
    assert result["returned_models"] == []
    assert result["reported_usage"]["total_tokens"] == 0
    assert [(row["repo"], row["arm"], row["status"]) for row in result["observations"]] == [
        ("parts-counter", "without", "planned"),
        ("parts-counter", "with", "planned"),
        ("wraith-kit", "with", "planned"),
        ("wraith-kit", "without", "planned"),
    ]
    assert all("exact" not in row for row in result["observations"])


def test_live_records_model_usage_and_scores_exact_citation(trial, tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-placeholder")
    requests = []
    manifest = json.loads(trial.MANIFEST.read_text())

    def send(body, _key):
        assert output.is_file()
        payload = json.loads(body)
        requests.append(payload)
        case = manifest["cases"][(len(requests) - 1) // 2]
        answer = dict(case["expected"], commit=case["commit"])
        del answer["lines"]
        if len(requests) == 1:
            answer["commit"] = "wrong"
        return {
            "model": trial.MODEL,
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}],
        }

    output = tmp_path / "live.json"
    result = trial.main(["--repos", str(tmp_path), "--output", str(output)], send=send)
    assert result["calls_attempted"] == 4
    assert result["returned_models"] == [trial.MODEL]
    assert result["reported_usage"] == {
        "prompt_tokens": 40,
        "completion_tokens": 20,
        "total_tokens": 60,
    }
    assert [r["exact"] for r in result["observations"]] == [False, True, True, True]
    for payload, has_memory in zip(requests, (False, True, True, False), strict=True):
        assert ("Reviewed memory:" in payload["messages"][1]["content"]) == has_memory
        assert payload["store"] is False
        assert payload["max_completion_tokens"] == trial.MAX_OUTPUT_TOKENS
    assert "test-only-placeholder" not in output.read_text()


def test_live_rejects_unwritable_receipt_before_request(trial, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-placeholder")

    def never_send(*_):
        pytest.fail("An invalid output destination must prevent API calls")

    output = tmp_path / "missing" / "result.json"
    with pytest.raises(SystemExit) as error:
        trial.main(["--repos", str(tmp_path), "--output", str(output)], send=never_send)
    assert error.value.code == 2
    assert "Cannot open --output" in capsys.readouterr().err


def test_tool_loop_stops_at_call_and_input_limits(trial, monkeypatch, tmp_path):
    case = json.loads(trial.MANIFEST.read_text())["cases"][0]
    monkeypatch.setattr(trial, "read_file", lambda *_: "pinned source")
    count = 0

    def send(body, _key):
        nonlocal count
        count += 1
        payload = json.loads(body)
        if "tools" not in payload:
            return {
                "model": trial.MODEL,
                "choices": [{"finish_reason": "length", "message": {"content": ""}}],
            }
        return {
            "model": trial.MODEL,
            "choices": [
                {
                    "finish_reason": "tool_calls",
                    "message": {
                        "tool_calls": [
                            {
                                "id": str(count),
                                "type": "function",
                                "function": {
                                    "name": "read_file",
                                    "arguments": '{"path":"workflow.yml"}',
                                },
                            }
                        ]
                    },
                }
            ],
        }

    result = trial.run_arm(tmp_path, case, "without", "test", send)
    assert count == result["calls"] == trial.MAX_CALLS_PER_ARM
    assert result["status"] == "no-complete-answer"
    assert "exact" not in result
    assert [m["content"] for m in result["transcript"] if m["role"] == "tool"] == [
        "pinned source"
    ] * 3
    monkeypatch.setattr(trial, "read_file", lambda *_: "x" * trial.MAX_REQUEST_BYTES)
    count = 0
    result = trial.run_arm(tmp_path, case, "without", "test", send)
    assert count == result["calls"] == 1
    assert result["status"] == "budget-exhausted"

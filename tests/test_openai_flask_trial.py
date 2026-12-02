import json
from pathlib import Path

import pytest


@pytest.fixture
def trial(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "demo/ab"))
    import openai_flask_trial

    return openai_flask_trial


def response(trial, message, finish="stop"):
    return {
        "model": trial.MODEL,
        "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
        "choices": [{"finish_reason": finish, "message": message}],
    }


def test_locked_cells_and_access(trial):
    cells = trial.inputs()
    assert len(cells) == 24
    assert len({cell["question"] for cell in cells}) == 12
    assert sum(cell["direct_available"] for cell in cells) == 12
    assert [cell["arm"] for cell in cells[:4]] == [
        "historical",
        "reviewed",
        "reviewed",
        "historical",
    ]
    for historical in (cell for cell in cells if cell["arm"] == "historical"):
        assert all(item["source"] != historical["target_url"] for item in historical["recall"])
    assert (
        sum(
            any(item["source"] == cell["target_url"] for item in cell["recall"])
            for cell in cells
            if cell["arm"] == "reviewed"
        )
        == 6
    )


def test_strict_schema_read_and_exact_scoring(trial):
    case = trial.inputs()[0]
    requests = []

    def send(body, _key):
        request = json.loads(body)
        requests.append(request)
        assert request["response_format"]["json_schema"]["strict"] is True
        assert request["response_format"]["json_schema"]["schema"] == trial.SCHEMA
        assert request["store"] is False
        if len(requests) == 1:
            assert request["tools"] == [trial.TOOL]
            assert case["target_url"] not in [
                item["source"]
                for item in json.loads(request["messages"][1]["content"])["recalled_records"]
            ]
            return response(
                trial,
                {
                    "tool_calls": [
                        {
                            "id": "call",
                            "type": "function",
                            "function": {"name": "read_target", "arguments": "{}"},
                        }
                    ]
                },
                "tool_calls",
            )
        assert "tools" not in request
        tool = json.loads(request["messages"][-1]["content"])
        assert tool["source"] == case["target_url"]
        return response(
            trial,
            {
                "content": json.dumps(
                    {
                        "values": [tool["value"]],
                        "path": case["expected"]["path"],
                        "commit": case["commit"],
                    },
                    indent=2,
                )
            },
        )

    result = trial.run([case], "test", send)
    assert result["reported_usage"]["total_tokens"] == 240
    assert result["observations"][0]["exact"] is True
    assert result["observations"][0]["reads"] == 1
    assert result["observations"][0]["calls"] == 2


def test_no_read_when_unavailable_and_budget_stops_next_cell(trial, monkeypatch):
    cells = [cell for cell in trial.inputs() if not cell["direct_available"]][:3]
    monkeypatch.setattr(trial, "MAX_CALLS", 1)

    def send(body, _key):
        assert "tools" not in json.loads(body)
        return response(trial, {"content": json.dumps(trial.DEFER)})

    result = trial.run(cells, "test", send)
    assert result["calls_attempted"] == 1
    assert [r["status"] for r in result["observations"]] == [
        "completed",
        "budget-exhausted",
        "not-started",
    ]
    assert result["observations"][0]["deferred"] is True
    assert result["observations"][0]["exact"] is False
    monkeypatch.setattr(trial, "MAX_TOKENS", 100)
    assert trial.run(cells, "test", send)["calls_attempted"] == 0

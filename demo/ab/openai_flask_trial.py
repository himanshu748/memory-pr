"""Run the preregistered structured-output Flask comparison."""

import argparse
import hashlib
import json
import os
import urllib.error
from pathlib import Path

from independent_repo_trial import grade
from openai_repo_trial import LABEL, MODEL, call_openai

INPUTS = {
    "preregistration": "3a97d98d721e10db681c8ac8eea72de9ad744fcbe8fbdc13a643918305341cdd",
    "source-archive": "f12704aeac31bdac99e6bb78da5cf6aad6ecdddd5928b3d6b457b06c7205be32",
    "results": "4cbc794fc35775a48390e8d544b525b383591aab1ad206a2d6eb510263777a90",
}
MAX_CALLS = 60
MAX_TOKENS = 40_000
MAX_COMPLETION = 160
FRAMING_RESERVE = 512
SCHEMA = {
    "type": "object",
    "properties": {
        "values": {"type": "array", "items": {"type": "string"}},
        "path": {"type": "string"},
        "commit": {"type": "string"},
    },
    "required": ["values", "path", "commit"],
    "additionalProperties": False,
}
DEFER = {"values": [], "path": "", "commit": ""}
TOOL = {
    "type": "function",
    "function": {
        "name": "read_target",
        "description": "Read the requested field from the archived target file.",
        "strict": True,
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
}


def inputs():
    files = {}
    for name, checksum in INPUTS.items():
        path = Path(__file__).with_name(f"held-out-round-3-{name}.json")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError(f"Locked input changed: {path.name}")
        files[name] = json.loads(data)
    plan = files["preregistration"]
    archive = files["source-archive"]
    rows = {(r["question"], r["arm"]): r["recall"] for r in files["results"]["outcomes"]}
    cells = []
    for index, case in enumerate(plan["cases"]):
        question = "-".join((case["field"], case["historical"], case["target"])).replace(".", "-")
        target = archive[case["target"]]
        expected = {"values": [target["values"][case["field"]]], "path": plan["path"]}
        arms = ("historical", "reviewed") if index % 2 == 0 else ("reviewed", "historical")
        for arm in arms:
            recall = [
                {"value": fact["value"], "source": url}
                for fact in rows[question, arm]
                for url in fact["source_urls"]
            ]
            cells.append(
                {
                    **case,
                    "question": question,
                    "arm": arm,
                    "commit": target["commit"],
                    "expected": expected,
                    "target_url": target["url"],
                    "recall": recall,
                }
            )
    return cells


def payload(messages, tool):
    data = {
        "model": MODEL,
        "messages": messages,
        "store": False,
        "max_completion_tokens": MAX_COMPLETION,
        "reasoning_effort": "none",
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "exact_citation", "strict": True, "schema": SCHEMA},
        },
    }
    if tool:
        data.update(tools=[TOOL], parallel_tool_calls=False)
    return json.dumps(data, ensure_ascii=True, separators=(",", ":")).encode()


def observe(case, request):
    messages = [
        {
            "role": "system",
            "content": (
                "Answer using only the supplied records or the read_target tool, when available. "
                "Only the exact target commit is valid evidence, even when a historical value "
                "is unchanged. If there is no valid evidence, return " + json.dumps(DEFER) + ". "
                "Otherwise give the verbatim requirement as the only values entry, "
                "and cite the file path and full commit SHA."
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {
                    "question": f"What is the exact {case['field']} requirement in Flask "
                    f"{case['target']} at {case['expected']['path']}?",
                    "target": case["target_url"],
                    "recalled_records": case["recall"],
                }
            ),
        },
    ]
    result = {"transcript": messages, "responses": [], "reads": 0}
    allow_read = case["direct_available"]
    for _ in range(2):
        status, response = request(payload(messages, allow_read))
        if status:
            return {**result, "status": status, **response}
        result["responses"].append(response)
        choice = response["choices"][0]
        message = choice["message"]
        calls = message.get("tool_calls") or []
        messages.append(
            {
                "role": "assistant",
                "content": message.get("content"),
                **({"tool_calls": calls} if calls else {}),
            }
        )
        if calls:
            if not allow_read or len(calls) != 1 or calls[0]["function"]["name"] != "read_target":
                return {**result, "status": "invalid-tool-call"}
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": calls[0]["id"],
                    "content": json.dumps(
                        {"source": case["target_url"], "value": case["expected"]["values"][0]}
                    ),
                }
            )
            allow_read = False
            result["reads"] += 1
            continue
        if choice["finish_reason"] != "stop" or not message.get("content"):
            return {**result, "status": "no-complete-answer"}
        try:
            answer = json.loads(message["content"])
        except ValueError:
            return {**result, "status": "invalid-format"}
        if (
            not isinstance(answer, dict)
            or set(answer) != set(SCHEMA["required"])
            or not isinstance(answer["path"], str)
            or not isinstance(answer["commit"], str)
            or not isinstance(answer["values"], list)
            or not all(isinstance(value, str) for value in answer["values"])
        ):
            return {**result, "status": "invalid-format"}
        return {
            **result,
            "status": "completed",
            "deferred": answer == DEFER,
            "exact": grade(message["content"], case),
        }
    return {**result, "status": "no-complete-answer"}


def run(cells, key, send=call_openai):
    attempted = 0
    usage = dict.fromkeys(("prompt_tokens", "completion_tokens", "total_tokens"), 0)
    observations = []
    models = set()
    blocked = False
    for case in cells:

        def request(body):
            nonlocal attempted
            reserve = len(body) + FRAMING_RESERVE + MAX_COMPLETION
            if attempted >= MAX_CALLS or usage["total_tokens"] + reserve > MAX_TOKENS:
                return "budget-exhausted", {}
            attempted += 1
            try:
                response = send(body, key)
            except urllib.error.HTTPError as error:
                return "api-error", {"http_status": error.code}
            except (OSError, ValueError):
                return "api-error", {}
            if not response.get("usage"):
                return "missing-usage", {"unscored_response": response}
            for field in usage:
                usage[field] += response["usage"][field]
            models.add(response["model"])
            if response["usage"]["total_tokens"] > reserve or usage["total_tokens"] > MAX_TOKENS:
                return "budget-accounting-error", {"unscored_response": response}
            return None, response

        before_calls, before_usage = attempted, usage.copy()
        row = {"status": "not-started"} if blocked else observe(case, request)
        blocked = row["status"] in {
            "not-started",
            "budget-exhausted",
            "api-error",
            "missing-usage",
            "budget-accounting-error",
        }
        observations.append(
            {
                "question": case["question"],
                "arm": case["arm"],
                "direct_available": case["direct_available"],
                "reviewed_update": case["reviewed_update"],
                "calls": attempted - before_calls,
                "usage": {field: usage[field] - before_usage[field] for field in usage},
                **row,
            }
        )
    return {
        "label": LABEL,
        "run": 2,
        "requested_model": MODEL,
        "returned_models": sorted(models),
        "locked_inputs": INPUTS,
        "limits": {"calls": MAX_CALLS, "total_tokens": MAX_TOKENS},
        "calls_attempted": attempted,
        "reported_usage": usage,
        "observations": observations,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    cells = inputs()
    if args.dry_run:
        print(
            f"{len(cells)} cells, {sum(c['direct_available'] for c in cells)} optional reads, "
            "0 API calls"
        )
        return
    key = os.environ.get("OPENAI_API_KEY")
    if not key or not args.output or args.output.exists():
        parser.error("Live run requires OPENAI_API_KEY and a new --output path")
    with args.output.open("x") as result:
        json.dump(run(cells, key), result, indent=2)
        result.write("\n")


if __name__ == "__main__":
    main()

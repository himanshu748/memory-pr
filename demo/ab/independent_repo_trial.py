"""Run the fixed repository handoffs in an independent, read-only agent."""

import argparse
import hashlib
import io
import json
import subprocess
import tarfile
import tempfile
from pathlib import Path

MANIFEST = Path(__file__).with_name("independent-repo-preregistration.json")
ARMS = {"with", "without"}


def grade(stdout, case):
    expected = case["expected"]
    for line in reversed(stdout.splitlines()):
        try:
            answer = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(answer, dict) and "values" in answer:
            return answer == {
                "values": expected["values"],
                "path": expected["path"],
                "commit": case["commit"],
            }
    return False


def run_arm(repos, case, arm, agent):
    with tempfile.TemporaryDirectory(prefix="memory-pr-independent-") as temp:
        work = Path(temp)
        archive = subprocess.check_output(
            ["git", "-C", str(repos / case["repo"]), "archive", case["commit"]]
        )
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            source.extractall(work, filter="data")
        if arm == "with":
            expected = case["expected"]
            receipt = {
                **expected,
                "commit": case["commit"],
                "source": f"https://github.com/himanshu748/{case['repo']}/blob/"
                f"{case['commit']}/{expected['path']}#L{expected['lines'].replace('-', '-L')}",
            }
            (work / "reviewed-memory.json").write_text(json.dumps(receipt, indent=2))
        prompt = (
            f"{case['question']} The snapshot is commit {case['commit']}. "
            "If reviewed-memory.json is available you may use it; "
            "otherwise inspect the repository. "
            "Do not modify files or access external services. "
            "Answer on one line of JSON with only keys values (array), path, and commit."
        )
        try:
            done = subprocess.run(
                [
                    agent,
                    "chat",
                    "--no-interactive",
                    "--trust-workspace",
                    "--trust-tools=fs_read,grep,glob",
                    prompt,
                ],
                cwd=work,
                capture_output=True,
                text=True,
                timeout=180,
            )
        except FileNotFoundError as error:
            return {"status": "agent-unavailable", "error": str(error)}
        except subprocess.TimeoutExpired as error:
            return {
                "status": "agent-timeout",
                "stdout": (error.stdout or b"").decode(errors="replace"),
                "stderr": (error.stderr or b"").decode(errors="replace"),
            }
        result = {"exit_code": done.returncode, "stdout": done.stdout, "stderr": done.stderr}
        if done.returncode or not done.stdout.strip():
            return {**result, "status": "agent-unavailable"}
        return {**result, "status": "completed", "exact": grade(done.stdout, case)}


def run(repos, registration, run_cell=run_arm):
    observations = []
    blocked = False
    for case in registration["cases"]:
        if set(case["order"]) != ARMS or len(case["order"]) != 2:
            raise ValueError("Each case must declare one run per arm")
        for arm in case["order"]:
            result = (
                {"status": "not-started"}
                if blocked
                else run_cell(repos, case, arm, registration["agent"])
            )
            blocked |= result["status"] != "completed"
            observations.append({"repo": case["repo"], "arm": arm, **result})
    return observations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repos", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = MANIFEST.read_bytes()
    output = {
        "preregistration_sha256": hashlib.sha256(data).hexdigest(),
        "observations": run(args.repos.resolve(), json.loads(data)),
    }
    with args.output.open("x") as destination:
        destination.write(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()

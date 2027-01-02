"""The bundled GitHub Action runs `mempr check` through a shell step; run that step as written."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from mempr.report import MARKER

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "action.yml"
WORKFLOW = ROOT / ".github/workflows/memory-review.yml"


def review_step(workflow: Path = ACTION) -> dict:
    source = yaml.safe_load(workflow.read_text("utf-8"))
    if workflow == ACTION:
        steps = source["runs"]["steps"]
    else:
        steps = source["jobs"]["memory-review"]["steps"]
    return next(s for s in steps if s.get("id") == "review")


def run_step(repo, tmp_path, head, workflow=ACTION):
    out = tmp_path / "runner"
    out.mkdir(exist_ok=True)
    env = {
        **os.environ,
        "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
        "RUNNER_TEMP": str(out),
        "GITHUB_OUTPUT": str(out / "output"),
        "GITHUB_STEP_SUMMARY": str(out / "summary"),
        "MEMPR_BASE": "main",
        "MEMPR_HEAD": head,
        "MEMPR_VAULT": "memory",
        "MEMPR_RULES": "memory-rules.yaml",
        "BASE": "main",
        "HEAD": head,
    }
    script = review_step(workflow)["run"]
    subprocess.run(["bash", "-c", script], cwd=repo.path, env=env, check=True)
    comment = out / ("mempr-comment.md" if workflow == ACTION else "comment.md")
    return (out / "output").read_text().strip(), comment.read_text() if comment.exists() else ""


@pytest.mark.parametrize(
    ("value", "code", "verdict"),
    [("mysql-8", "code=1", "blocked"), (None, "code=0", "passed")],
)
def test_the_action_step_reviews_and_writes_the_comment(repo, tmp_path, value, code, verdict):
    repo.branch("agent/change")
    if value:
        repo.add("payments-api", "database", value)
    else:
        repo.add("ledger-worker", "queue", "kafka")
    repo.commit("change memory")
    output, comment = run_step(repo, tmp_path, "agent/change")
    assert output == code
    assert comment.startswith(MARKER)
    assert f"Memory review: {verdict}" in comment
    assert (tmp_path / "runner" / "summary").read_text() == comment


def test_the_action_step_fails_without_a_comment_on_a_bad_ref(repo, tmp_path):
    output, comment = run_step(repo, tmp_path, "no-such-ref")
    assert output == "code=2"
    assert comment == ""
    assert "Memory review could not run" in (tmp_path / "runner" / "summary").read_text()


@pytest.mark.parametrize(("head", "expected"), [("main", 0), ("blocked", 1), ("no-such-ref", 2)])
def test_action_exposes_review_code_and_preserves_failure(repo, tmp_path, head, expected):
    if head == "blocked":
        repo.branch(head)
        repo.add("payments-api", "database", "mysql-8")
        repo.commit("propose a conflicting database")

    # Local consumer with commenting disabled. Only run the review and final exit step.
    output, _ = run_step(repo, tmp_path, head)
    action = yaml.safe_load(ACTION.read_text("utf-8"))
    written = {review_step()["id"]: dict(line.split("=", 1) for line in output.splitlines())}

    def resolve(expression):
        match = re.fullmatch(r"\$\{\{\s*steps\.([\w-]+)\.outputs\.([\w-]+)\s*}}", expression)
        assert match, expression
        return written[match[1]][match[2]]

    assert resolve(action["outputs"]["review-code"]["value"]) == str(expected)
    gate = action["runs"]["steps"][-1]
    assert not gate.get("continue-on-error", False)
    env = {**os.environ, "CODE": resolve(gate["env"]["CODE"])}
    result = subprocess.run(["bash", "-c", gate["run"]], cwd=repo.path, env=env)
    assert result.returncode == expected


def test_repeated_action_does_not_reuse_a_previous_review_on_failure(repo, tmp_path):
    output, comment = run_step(repo, tmp_path, "main")
    assert output == "code=0"
    assert "Memory review: passed" in comment

    # GitHub creates new output and summary files for each step but reuses RUNNER_TEMP.
    runner = tmp_path / "runner"
    for name in ("output", "summary"):
        (runner / name).unlink()
    output, comment = run_step(repo, tmp_path, "no-such-ref")
    assert output == "code=2"
    assert comment == ""
    assert (runner / "summary").read_text() == (
        "Memory review could not run. See the review step log for details.\n"
    )


def test_native_workflow_summarizes_a_bad_ref_without_a_comment(repo, tmp_path):
    repo.git("update-ref", "refs/remotes/origin/main", repo.git("rev-parse", "main"))
    output, comment = run_step(repo, tmp_path, "no-such-ref", WORKFLOW)
    assert output == "code=2"
    assert comment == ""
    assert "Memory review could not run" in (tmp_path / "runner" / "summary").read_text()

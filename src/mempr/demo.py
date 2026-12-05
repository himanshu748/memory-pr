"""Terminal demo: run one scripted memory change in a disposable clone."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from .check import review
from .memory import fact_name
from .report import render
from .rules import load_rules
from .scenarios import SCENARIOS, run_scenario

DEMO_AGENT = "demo"
BASE_BRANCH = "mempr-demo-base"
DEMO_IDENTITY = ("memory-pr-demo", "memory-pr-demo@localhost")


class DemoError(RuntimeError):
    pass


@dataclass(frozen=True)
class DemoRun:
    output: str
    scenario: str
    blocked: bool
    merge_clean: bool
    clone: Path
    kept: bool


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise DemoError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc


def _identity_args() -> list[str]:
    name, email = DEMO_IDENTITY
    return ["-c", f"user.name={name}", "-c", f"user.email={email}"]


def _commit(repo: Path, message: str) -> None:
    _git(repo, "add", "-A")
    _git(
        repo,
        *_identity_args(),
        "commit",
        "-q",
        "--allow-empty",
        "--no-gpg-sign",
        "-m",
        message,
    )


def _prepare_stale_base(repo: Path) -> str:
    note = repo / "memory" / "Fact" / f"{fact_name('payments-api', 'database', 'postgres-15')}.md"
    if not note.exists():
        raise DemoError("the stale-clone scenario needs the payments-api Postgres memory note")
    current = note.read_text()
    stripped = re.sub(r"^verified: .*\n", "", current, flags=re.M)
    canonical = stripped.replace(
        "value: postgres-15\n", "value: postgres-15\nverified: by-auditor\n", 1
    )
    if canonical == stripped:
        raise DemoError("the payments-api Postgres memory note has no value line")
    note.write_text(stripped)
    _commit(repo, "memory: demo base before database verification")
    stale = _git(repo, "rev-parse", "HEAD").stdout.strip()
    note.write_text(canonical)
    _commit(repo, "memory: verify the payments-api database fact")
    return stale


def _has_demo_vault(source: Path) -> bool:
    note = source / "memory" / "Fact" / f"{fact_name('payments-api', 'database', 'postgres-15')}.md"
    return (source / ".git").exists() and note.exists()


def _write_packaged_source(repo: Path) -> None:
    repo.mkdir()
    packaged = resources.files("mempr").joinpath("demo_memory")
    with resources.as_file(packaged) as path:
        shutil.copytree(path, repo / "memory")
    proc = subprocess.run(["git", "init", "-q", str(repo)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise DemoError(f"git init failed: {proc.stderr.strip()}")
    _commit(repo, "memory: packaged demo baseline")


def _clone_repo(source: Path, clone: Path) -> str:
    proc = subprocess.run(
        ["git", "clone", "--local", "--no-hardlinks", str(source), str(clone)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise DemoError(f"git clone failed: {proc.stderr.strip()}")
    head = _git(source, "rev-parse", "HEAD").stdout.strip()
    _git(clone, "checkout", "-q", "-B", BASE_BRANCH, head)
    return head


def run_demo(source: Path, scenario: str = "stale-clone", keep: bool = False) -> DemoRun:
    if scenario not in SCENARIOS:
        choices = ", ".join(sorted(SCENARIOS))
        raise DemoError(f"unknown scenario {scenario!r}; choose one of: {choices}")
    source = source.resolve()
    root = Path(tempfile.mkdtemp(prefix="mempr-demo-"))
    clone = root / "repo"
    kept = keep
    try:
        if not _has_demo_vault(source):
            packaged_source = root / "packaged-source"
            _write_packaged_source(packaged_source)
            source = packaged_source
        _clone_repo(source, clone)
        start = BASE_BRANCH
        if scenario == "stale-clone":
            start = _prepare_stale_base(clone)

        branch = f"demo/{scenario}"
        _git(clone, "checkout", "-q", "-B", branch, start)
        summary = run_scenario(scenario, clone / "memory", DEMO_AGENT)
        _commit(clone, f"memory: {summary}")

        _git(clone, "checkout", "-q", BASE_BRANCH)
        merge = _git(
            clone, *_identity_args(), "merge", "--no-commit", "--no-ff", branch, check=False
        )
        merge_clean = merge.returncode == 0
        merge_detail = (merge.stdout + merge.stderr).strip()

        result = review(clone, BASE_BRANCH, branch, "memory", load_rules(None))
        review_text = render(result)

        lines = [
            f"Scenario {scenario}: {SCENARIOS[scenario]}. Agent: {summary}",
            "git: merge is clean" if merge_clean else "git: merge conflict",
        ]
        if not merge_clean and merge_detail:
            lines.extend(f"git: {line}" for line in merge_detail.splitlines())
        lines.append(review_text.rstrip("\n"))
        lines.append(
            f"Temp clone: kept at {clone}" if kept else "Temp clone: deleted after the run"
        )
        if merge_clean:
            verdict = (
                "Result: git would merge this. The graph review blocks it."
                if result.blocked
                else "Result: git would merge this. The graph review passes it."
            )
        else:
            verdict = (
                "Result: git would not merge this cleanly. The graph review blocks it."
                if result.blocked
                else "Result: git would not merge this cleanly. The graph review passes it."
            )
        lines.append(verdict)
        return DemoRun(
            output="\n".join(lines) + "\n",
            scenario=scenario,
            blocked=result.blocked,
            merge_clean=merge_clean,
            clone=clone,
            kept=kept,
        )
    except Exception:
        kept = False
        raise
    finally:
        if not kept:
            shutil.rmtree(root, ignore_errors=True)

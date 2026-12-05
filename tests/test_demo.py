from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from mempr.demo import run_demo


def test_judge_explain_fact_uses_the_bundled_vault() -> None:
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "demo/explain_fact.py"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    response = json.loads(result.stdout)
    assert response["known"] is True
    assert (
        response["snapshot"]["commit"]
        == subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    )
    detail = response["detail"]
    assert detail["source_urls"] == ["demo/project/services/payments-api/service.yaml"]
    assert detail["derived_from"] == [
        {"fact": "payments-api--database--postgres-15", "status": "active"}
    ]
    assert detail["used_by"] == [
        {"fact": "payments-api--restore-drill--quarterly-pg-restore", "status": "active"}
    ]
    assert detail["returned_by_recall"] is True


def snapshot(repo) -> tuple[str, str, str]:
    return (
        repo.git("rev-parse", "HEAD"),
        repo.git("for-each-ref", "--format=%(refname)", "refs/heads"),
        repo.git("status", "--porcelain"),
    )


@pytest.mark.parametrize(
    ("scenario", "blocked"),
    [
        ("clean", False),
        ("contradiction", True),
        ("supersede", True),
        ("stale-clone", True),
        ("unsourced", True),
        ("hop", True),
    ],
)
def test_demo_scenario(repo, scenario: str, blocked: bool) -> None:
    before = snapshot(repo)
    result = run_demo(repo.path, scenario)

    assert "git: merge is clean" in result.output
    verdict = "passes" if not blocked else "blocks"
    assert f"Result: git would merge this. The graph review {verdict} it." in result.output
    assert "<!-- mempr-review -->" in result.output
    assert result.merge_clean
    assert result.blocked is blocked
    assert not result.clone.exists()
    assert "Temp clone: deleted after the run" in result.output
    assert snapshot(repo) == before


@pytest.mark.parametrize("scenario", ["stale-clone", "clean"])
def test_demo_from_shallow_detached_clone_without_identity(
    repo, tmp_path, monkeypatch, scenario: str
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.useConfigOnly")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")
    monkeypatch.delenv("EMAIL", raising=False)
    for name in (
        "GIT_AUTHOR_NAME",
        "GIT_AUTHOR_EMAIL",
        "GIT_COMMITTER_NAME",
        "GIT_COMMITTER_EMAIL",
    ):
        monkeypatch.delenv(name, raising=False)

    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "--depth", "1", f"file://{repo.path}", str(shallow)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "-C", str(shallow), "checkout", "-q", "--detach", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "-C", str(shallow), "branch", "-D", "main"],
        check=True,
        capture_output=True,
        text=True,
    )

    result = run_demo(shallow, scenario)
    assert "git: merge is clean" in result.output
    assert result.merge_clean


def test_demo_keep_leaves_clone(repo) -> None:
    result = run_demo(repo.path, "clean", keep=True)
    try:
        assert result.clone.exists()
        assert f"Temp clone: kept at {result.clone}" in result.output
    finally:
        shutil.rmtree(result.clone.parent, ignore_errors=True)


def test_demo_stale_clone_needs_no_existing_tag(repo) -> None:
    assert repo.git("tag", "--list") == ""
    result = run_demo(repo.path, "stale-clone")
    assert "git: merge is clean" in result.output
    assert "The graph review blocks it." in result.output


def test_demo_packaged_vault_outside_a_repository(tmp_path) -> None:
    result = run_demo(tmp_path, "stale-clone")
    assert "git: merge is clean" in result.output
    assert "The graph review blocks it." in result.output
    assert result.blocked
    assert result.merge_clean
    assert not result.clone.exists()


def test_packaged_demo_vault_matches_repository_memory() -> None:
    root = Path(__file__).resolve().parents[1]

    def files(relative: str) -> dict[str, bytes]:
        base = root / relative
        return {
            str(path.relative_to(base)): path.read_bytes()
            for path in base.rglob("*.md")
            if path.is_file()
        }

    assert files("src/mempr/demo_memory") == files("memory")

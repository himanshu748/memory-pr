from __future__ import annotations

import shutil

import pytest

from mempr.demo import run_demo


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

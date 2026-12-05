from __future__ import annotations

import json

from mempr import cli, realrepo


def scan_result() -> dict:
    return {
        "repo": "acme/shop",
        "url": "https://github.com/acme/shop",
        "months": 12,
        "old": {"sha": "a" * 40, "date": "2025-01-01T00:00:00Z", "url": "old-url"},
        "head": {"sha": "b" * 40, "date": "2026-01-01T00:00:00Z", "url": "head-url"},
        "files": {"old": 3, "head": 4},
        "files_skipped": {"old": 0, "head": 2},
        "learned": 5,
        "proposed": 2,
        "changed": [
            {
                "entity": "web",
                "predicate": "node",
                "old": ">=18",
                "new": ">=20",
                "old_url": "old-source",
                "new_url": "new-source",
            }
        ],
        "unconfirmed": [
            {
                "fact": "api--go--1-22",
                "entity": "api",
                "predicate": "go",
                "old": "1.22",
                "old_url": "old-source",
                "path": "api/go.mod",
                "reason": "fact-not-found",
            }
        ],
        "blocked": True,
        "fixed": {"blocked": False},
        "elapsed_ms": 12.3,
    }


def test_scan_prints_a_concise_review(monkeypatch, capsys):
    calls = []

    def fake_learn(repo, months, rules, *, token=None, fetch=None, qualify=False):
        calls.append((repo, months, token, qualify))
        return scan_result()

    monkeypatch.setattr(realrepo, "learn", fake_learn)
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")

    assert cli.main(["scan", "acme/shop"]) == 0

    out = capsys.readouterr().out
    assert "acme/shop: compared aaaaaaa with bbbbbbb" in out
    assert (
        "learned 5 fact(s); 2 newer value(s) (1 changed, 1 newly observed); "
        "review blocked before supersession and passed after" in out
    )
    assert "scan limit: skipped 0 eligible file(s) at the old commit and 2 at head" in out
    assert "changed web node: >=18 -> >=20" in out
    assert "unconfirmed api go: 1.22 (fact-not-found)" in out
    assert calls == [("acme/shop", 12, "test-token", False)]


def test_scan_json_is_the_complete_result(monkeypatch, capsys):
    monkeypatch.setattr(realrepo, "learn", lambda *args, **kwargs: scan_result())

    assert cli.main(["scan", "acme/shop", "--previous", "--qualify", "--json"]) == 0

    assert json.loads(capsys.readouterr().out) == scan_result()


def test_scan_reports_a_repository_error_without_a_traceback(monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise realrepo.RepoError(404, "GitHub has no public repository acme/missing")

    monkeypatch.setattr(realrepo, "learn", fail)

    assert cli.main(["scan", "acme/missing"]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "mempr scan: GitHub has no public repository acme/missing" in captured.err
    assert "Traceback" not in captured.err

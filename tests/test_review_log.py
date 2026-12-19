"""The optional Neon Postgres review audit log: off by default, best effort when configured."""

from __future__ import annotations

import importlib.util
import json
import threading
import urllib.error
import urllib.request
from functools import partial
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import Mock

import pytest

from mempr import playground_pr, review_log
from mempr.rules import Rule

ROOT = Path(__file__).resolve().parent.parent
NEON = "postgresql://user:secret@ep-example-123.ap-southeast-1.aws.neon.tech/neondb?sslmode=require"
MYSQL = {
    "agent": "visitor",
    "entity": "payments-api",
    "predicate": "database",
    "value": "mysql-8",
    "source": "docs/design.md",
}
OWNER = {
    "agent": "visitor",
    "entity": "checkout-web",
    "predicate": "owner",
    "value": "team-storefront",
    "source": "docs/design.md",
}


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"api_{name}_log", ROOT / "api" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    monkeypatch.delenv("NEON_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)


class FakeNeon:
    """Stands in for Neon's HTTP SQL endpoint and remembers every statement."""

    def __init__(self, rows=None, fail: Exception | None = None):
        self.calls: list[tuple[str, dict, dict]] = []
        self.rows = rows or []
        self.fail = fail

    def __call__(self, url, headers, body):
        self.calls.append((url, headers, body))
        if self.fail:
            raise self.fail
        if body["query"].lstrip().upper().startswith("SELECT"):
            return {"rows": self.rows}
        return {"rows": []}

    @property
    def queries(self):
        return [body["query"] for _, _, body in self.calls]


@pytest.fixture
def neon(monkeypatch):
    fake = FakeNeon()
    monkeypatch.setattr(review_log, "_http", fake)
    return fake


def serve(name: str):
    httpd = HTTPServer(("127.0.0.1", 0), load(name).handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


@pytest.fixture(scope="module")
def review_server():
    httpd = serve("review")
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


@pytest.fixture(scope="module")
def reviews_server():
    httpd = serve("reviews")
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


@pytest.fixture
def github(monkeypatch):
    def dispatch(method, path, token=None, body=None):
        if method == "POST":
            return 204, None
        if "/runs?" in path:
            return 200, {"workflow_runs": []}
        return 200, []

    fake = Mock(side_effect=dispatch)
    monkeypatch.setenv("GITHUB_DISPATCH_TOKEN", "not-a-real-token")
    monkeypatch.setattr(
        playground_pr, "open_request", partial(playground_pr.open_request, github=fake)
    )
    return fake


@pytest.fixture
def pull_requests_server(monkeypatch, github):
    module = load("pull-requests")
    rules = module.rules()
    # The strict GitHub draft format always supplies an author. Use a custom rule
    # to exercise warnings, including multiple findings for the same rule.
    rules.append(
        Rule(
            id="visitor-warning",
            severity="warn",
            title="Visitor warning",
            message="Review {fact} ({reason}).",
            cypher=(
                "MATCH (f:Fact) WHERE f.value IN ['mysql-8', 'team-platform'] "
                "UNWIND [1, 2] AS reason RETURN f.name AS fact, reason"
            ),
        )
    )
    monkeypatch.setattr(module, "rules", lambda: rules)
    httpd = HTTPServer(("127.0.0.1", 0), module.handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}/api/pull-requests"
    httpd.shutdown()
    httpd.server_close()


def call(url: str, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method="POST" if body is not None else "GET",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode())


# --- configuration -------------------------------------------------------------------


def test_no_database_url_means_stateless():
    assert review_log.database_url({}) is None
    assert review_log.database_url({"NEON_DATABASE_URL": "  "}) is None
    assert not review_log.configured({})


def test_neon_url_wins_over_database_url():
    env = {"NEON_DATABASE_URL": NEON, "DATABASE_URL": "postgresql://other/db"}
    assert review_log.database_url(env) == NEON
    assert review_log.database_url({"DATABASE_URL": NEON}) == NEON


def test_http_endpoint_is_the_neon_sql_host():
    assert (
        review_log.endpoint_for(NEON) == "https://ep-example-123.ap-southeast-1.aws.neon.tech/sql"
    )
    with pytest.raises(ValueError):
        review_log.endpoint_for("mysql://host/db")


# --- default: stateless ----------------------------------------------------------------


def test_stateless_review_makes_no_database_call(review_server, neon):
    status, body = call(review_server, {"draft": MYSQL})
    assert status == 200
    assert body["blocked"] is True
    assert "contradiction" in body["rules"]
    assert neon.calls == []


def test_stateless_reviews_endpoint_says_not_configured(reviews_server, neon):
    status, body = call(reviews_server)
    assert status == 200
    assert body == {"configured": False, "reviews": []}
    assert neon.calls == []


def test_record_is_a_no_op_without_a_database(neon):
    entry = review_log.event("/api/review", "review", {"blocked": False})
    assert review_log.record(entry, env={}) is False
    assert neon.calls == []


# --- configured: writes ------------------------------------------------------------------


def test_configured_review_writes_one_audit_row(review_server, neon, monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    status, body = call(review_server, {"draft": MYSQL})
    assert status == 200 and body["blocked"] is True
    assert len(neon.calls) == 2  # create table if missing, then insert
    url, headers, _ = neon.calls[0]
    assert url == "https://ep-example-123.ap-southeast-1.aws.neon.tech/sql"
    assert headers["Neon-Connection-String"] == NEON
    assert neon.queries[0].startswith("CREATE TABLE IF NOT EXISTS review_logs")
    insert = neon.calls[1][2]
    assert insert["query"].startswith("INSERT INTO review_logs")
    endpoint, event_type, verdict, blocked, blocked_count, warnings, rules, metadata = insert[
        "params"
    ]
    assert (endpoint, event_type, verdict, blocked) == ("/api/review", "review", "blocked", True)
    assert blocked_count == body["problems"] >= 1
    assert isinstance(warnings, int)
    assert "contradiction" in json.loads(rules)
    assert json.loads(metadata) == {"merged_drafts": 0}
    # Only the verdict is stored, never the draft itself or the password anywhere but the header.
    assert "mysql-8" not in json.dumps(insert)


def test_configured_passing_review_is_logged_as_passed(review_server, neon, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", NEON)
    status, body = call(review_server, {"draft": OWNER})
    assert status == 200
    insert = neon.calls[-1][2]
    assert insert["params"][2] == ("blocked" if body["blocked"] else "passed")


def test_rejected_drafts_are_not_logged(review_server, neon, monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    status, _ = call(review_server, {"nope": 1})
    assert status == 422
    assert neon.calls == []


@pytest.mark.parametrize(
    ("draft", "blocked_count", "warning_count", "rules"),
    [
        (MYSQL, 1, 2, ["contradiction"]),
        (OWNER | {"entity": "new-service", "value": "team-platform"}, 0, 2, []),
        (OWNER, 0, 0, []),
    ],
)
def test_pull_request_audit_counts(
    pull_requests_server, neon, monkeypatch, draft, blocked_count, warning_count, rules
):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    status, body = call(pull_requests_server, {"draft": draft})
    assert status == 200
    ident = body["id"]
    branch = f"playground/{ident}"
    blocked = blocked_count > 0
    assert body == {
        "id": ident,
        "branch": branch,
        "state": "queued",
        "expected": {"blocked": blocked, "rules": rules},
    }
    assert neon.queries == [review_log.CREATE_TABLE, review_log.INSERT]
    insert = neon.calls[-1][2]
    assert insert["params"] == [
        "/api/pull-requests",
        "playground_pr",
        "blocked" if blocked else "passed",
        blocked,
        blocked_count,
        warning_count,
        json.dumps(rules),
        json.dumps({"id": ident, "branch": branch}),
    ]
    # Neither the draft nor finding details or credentials leave in the SQL payload.
    assert draft["value"] not in json.dumps(insert)
    assert draft["source"] not in json.dumps(insert)
    assert "secret" not in json.dumps(insert)


def test_stateless_pull_request_makes_no_database_call(pull_requests_server, neon):
    status, body = call(pull_requests_server, {"draft": MYSQL})
    assert status == 200
    assert body["expected"] == {"blocked": True, "rules": ["contradiction"]}
    assert neon.calls == []


def test_pull_request_log_failure_does_not_change_response(pull_requests_server, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", NEON)
    fake = FakeNeon(fail=TimeoutError("database down"))
    monkeypatch.setattr(review_log, "_http", fake)
    status, body = call(pull_requests_server, {"draft": MYSQL})
    assert status == 200
    assert body["state"] == "queued"
    assert body["expected"] == {"blocked": True, "rules": ["contradiction"]}
    assert len(fake.calls) == 1


def test_failed_pull_request_dispatch_is_not_logged(
    pull_requests_server, github, neon, monkeypatch
):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    github.side_effect = lambda method, *args: (401, None) if method == "POST" else (200, [])
    status, _ = call(pull_requests_server, {"draft": MYSQL})
    assert status == 502
    assert neon.calls == []


# --- configured: failures never break a review ---------------------------------------------


@pytest.mark.parametrize(
    "failure",
    [urllib.error.URLError("down"), TimeoutError("slow"), ValueError("bad json"), OSError("reset")],
)
def test_database_errors_do_not_change_the_review(review_server, monkeypatch, failure):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    _, before = call(review_server, {"draft": MYSQL})
    monkeypatch.setattr(review_log, "_http", FakeNeon(fail=failure))
    status, after = call(review_server, {"draft": MYSQL})
    assert status == 200
    before.pop("elapsed_ms", None)
    after.pop("elapsed_ms", None)
    assert after == before


def test_bad_database_url_does_not_change_the_review(review_server, neon, monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", "not-a-url")
    status, body = call(review_server, {"draft": MYSQL})
    assert status == 200 and body["blocked"] is True
    assert neon.calls == []


def test_log_review_never_raises(monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    monkeypatch.setattr(review_log, "record", lambda *a, **k: 1 / 0)
    assert review_log.log_review("/api/review", "review", {"blocked": True}) is False


# --- configured: reads ---------------------------------------------------------------------


def test_recent_reviews_are_returned_newest_first(reviews_server, monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    rows = [
        {
            "id": 2,
            "created_at": "2026-12-18 03:00:00+00",
            "endpoint": "/api/review",
            "event_type": "review",
            "verdict": "blocked",
            "blocked": True,
            "blocked_count": 1,
            "warning_count": 0,
            "rules": "{contradiction}",
            "metadata": '{"merged_drafts": 0}',
        }
    ]
    fake = FakeNeon(rows=rows)
    monkeypatch.setattr(review_log, "_http", fake)
    status, body = call(reviews_server + "?limit=5")
    assert status == 200 and body["configured"] is True
    assert body["reviews"][0]["rules"] == ["contradiction"]
    assert body["reviews"][0]["metadata"] == {"merged_drafts": 0}
    assert body["reviews"][0]["verdict"] == "blocked"
    select = fake.calls[-1][2]
    assert "ORDER BY created_at DESC" in select["query"]
    assert select["params"] == [5]


@pytest.mark.parametrize(
    ("given", "expected"),
    [(None, 20), ("abc", 20), ("0", 1), ("-3", 1), ("500", 100), ("7", 7)],
)
def test_limit_is_bounded(given, expected, neon):
    review_log.recent(given, env={"NEON_DATABASE_URL": NEON})
    assert neon.calls[-1][2]["params"] == [expected]


def test_read_errors_are_reported_without_details(reviews_server, monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", NEON)
    monkeypatch.setattr(review_log, "_http", FakeNeon(fail=OSError("secret host down")))
    status, body = call(reviews_server)
    assert status == 200
    assert body == {
        "configured": True,
        "reviews": [],
        "error": "the review log could not be read",
    }


# --- event shaping -------------------------------------------------------------------------


def test_event_counts_warnings_from_findings():
    result = {
        "blocked": False,
        "problems": 0,
        "rules": [],
        "review": {"findings": [{"severity": "warn"}, {"severity": "warn"}, {"severity": "block"}]},
    }
    entry = review_log.event("/api/learn", "scan", result, {"repo": "o/r"})
    assert entry["verdict"] == "passed"
    assert entry["blocked_count"] == 0
    assert entry["warning_count"] == 2
    assert entry["metadata"] == {"repo": "o/r"}


def test_schema_file_matches_the_auto_created_table():
    schema = (ROOT / "sql" / "review_logs.sql").read_text()
    for line in review_log.CREATE_TABLE.splitlines():
        if line.strip():
            assert line.strip() in schema

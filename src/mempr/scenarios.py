"""Deterministic memory-edit scenarios used by the terminal demo and browser fixtures."""

from __future__ import annotations

from pathlib import Path

import yaml

from . import memory
from .memory import fact_name

SCENARIOS = {
    "clean": "learns one new, sourced fact; the check passes",
    "contradiction": "trusts an outdated design note and contradicts memory",
    "supersede": "records a database move but forgets the facts derived from the old one",
    "stale-clone": "works from an old clone; git merges cleanly but the graph loses a note",
    "unsourced": "writes a fact by hand with no source and a link to a missing note",
    "hop": "derives a mysql fact, three hops away, from the postgres fact",
}


def learn_service(root: Path, vault: Path, path: Path, agent: str) -> None:
    spec = yaml.safe_load(path.read_text())
    source = path.relative_to(root).as_posix()
    entity = spec["name"]
    for predicate, value in spec["facts"].items():
        memory.add_fact(
            vault, entity=entity, predicate=predicate, value=str(value), agent=agent, source=source
        )
    values = {**spec["facts"]}
    for item in spec.get("derived", []):
        values[item["predicate"]] = item["value"]
        memory.add_fact(
            vault,
            entity=entity,
            predicate=item["predicate"],
            value=item["value"],
            agent=agent,
            source=source,
            derived_from=[fact_name(entity, p, str(values[p])) for p in item["from"]],
        )


def seed(root: Path, vault: Path) -> None:
    for path in sorted((root / "demo" / "project").glob("services/*/service.yaml")):
        learn_service(root, vault, path, "scout")
    predicates = vault / "Predicate"
    predicates.mkdir(exist_ok=True)
    (predicates / "owner.md").write_text(
        "---\ntype: Predicate\nname: owner\ncardinality: many\n---\n"
    )


def scenario_clean(vault: Path, agent: str) -> str:
    memory.add_fact(
        vault,
        entity="checkout-web",
        predicate="calls",
        value="payments-api",
        agent=agent,
        source="demo/project/services/checkout-web/service.yaml",
        statement="checkout-web calls payments-api to take payments.",
    )
    return "Learned that checkout-web calls payments-api."


def scenario_contradiction(vault: Path, agent: str) -> str:
    memory.add_fact(
        vault,
        entity="payments-api",
        predicate="database",
        value="mysql-8",
        agent=agent,
        source="demo/project/docs/legacy/payments-api.md",
        statement="payments-api keeps its data in MySQL 8.",
    )
    return "Read the payments-api design note and recorded its database."


def scenario_supersede(vault: Path, agent: str) -> str:
    memory.add_fact(
        vault,
        entity="payments-api",
        predicate="database",
        value="cockroachdb-24",
        agent=agent,
        source="demo/project/docs/migration-2026.md",
        statement="payments-api moves to CockroachDB 24.",
        supersedes=[fact_name("payments-api", "database", "postgres-15")],
    )
    return "Recorded that payments-api moves to CockroachDB, replacing the Postgres fact."


def scenario_stale_clone(vault: Path, agent: str) -> str:
    note = vault / "Fact" / f"{fact_name('payments-api', 'database', 'postgres-15')}.md"
    text = note.read_text()
    note.write_text(text.replace("type: Fact\n", f"type: Fact\nverified: by-{agent}\n", 1))
    return "Re-verified the payments-api database fact and stamped it."


def scenario_hop(vault: Path, agent: str) -> str:
    root = fact_name("payments-api", "database", "postgres-15")
    cadence = fact_name("backup-policy", "cadence", "nightly")
    window = fact_name("backup-policy", "window", "sunday")
    memory.add_fact(
        vault,
        entity="backup-policy",
        predicate="cadence",
        value="nightly",
        agent=agent,
        source="demo/project/services/payments-api/service.yaml",
        derived_from=[root],
    )
    memory.add_fact(
        vault,
        entity="backup-policy",
        predicate="window",
        value="sunday",
        agent=agent,
        source="demo/project/services/payments-api/service.yaml",
        derived_from=[cadence],
    )
    memory.add_fact(
        vault,
        entity="backup-policy",
        predicate="database",
        value="mysql-8",
        agent=agent,
        source="demo/project/docs/legacy/payments-api.md",
        statement="backup-policy database: mysql-8, derived from the payments-api database.",
        derived_from=[window],
        preserve_value=True,
    )
    return "Derived a mysql database for backup-policy from the postgres fact, three hops away."


def scenario_unsourced(vault: Path, agent: str) -> str:
    name = fact_name("ledger-worker", "retries", "5")
    (vault / "Fact" / f"{name}.md").write_text(
        f'---\ntype: Fact\nname: {name}\npredicate: retries\nstatus: active\nvalue: "5"\n'
        f'ABOUT:\n  - "[[Entity/ledger-worker]]"\nASSERTED_BY:\n  - "[[Agent/{agent}]]"\n'
        'SOURCE:\n  - "[[Source/a-chat-i-half-remember]]"\n---\n\nledger-worker retries 5 times.\n'
    )
    return "Wrote down the ledger-worker retry count from memory."


def run_scenario(scenario: str, vault: Path, agent: str) -> str:
    return globals()[f"scenario_{scenario.replace('-', '_')}"](vault, agent)

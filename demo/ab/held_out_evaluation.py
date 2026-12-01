"""Run the preregistered paired release-metadata evaluation."""

import argparse
import hashlib
import json
import tempfile
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

from mempr.memory import add_fact, recall

HERE = Path(__file__).parent
PLAN = HERE / "held-out-preregistration.json"
PREDICATE = "requires-python"
ARMS = ("historical", "reviewed")


def collect(cases):
    records = []
    for case in cases:
        name = case["package"]
        for version in (case["historical"], case["target"]):
            url = f"https://pypi.org/pypi/{name}/{version}/json"
            with urlopen(url, timeout=20) as response:
                raw = response.read()
            info = json.loads(raw)["info"]
            value = info["requires_python"]
            if info["name"].lower() != name or info["version"] != version or not value:
                raise ValueError(f"Identity or missing Requires-Python at {url}")
            records.append(
                {
                    "package": name,
                    "version": version,
                    "url": url,
                    "requires_python": value,
                    "response_sha256": hashlib.sha256(raw).hexdigest(),
                }
            )
    return records


def consume(facts, target_url, read_source):
    values = sorted(
        {
            fact["value"]
            for fact in facts
            if fact["predicate"] == PREDICATE and fact["value"] and target_url in fact["sources"]
        }
    )
    if len(values) == 1:
        return "recall", values[0], target_url
    value = read_source()
    if value:
        return "direct", value, target_url
    return "defer", None, None


def run(cases, records):
    by_version = {(r["package"], r["version"]): r for r in records}
    outcomes = []
    with tempfile.TemporaryDirectory(prefix="mempr-held-out-") as tmp:
        for arm in ARMS:
            vault = Path(tmp) / arm
            for case in cases:
                name = case["package"]
                old = by_version[name, case["historical"]]
                target = by_version[name, case["target"]]
                url = target["url"]
                current = arm == "reviewed" and case["reviewed_update"]
                eligible = case["direct_available"]
                old_id = add_fact(
                    vault,
                    entity=name,
                    predicate=PREDICATE,
                    value=old["requires_python"],
                    agent="maintainer",
                    source=old["url"],
                )
                if current:
                    add_fact(
                        vault,
                        entity=name,
                        predicate=PREDICATE,
                        value=target["requires_python"],
                        agent="maintainer",
                        source=url,
                        supersedes=[old_id],
                    )
                facts = recall(vault, name)
                reads = []

                def read_target(eligible=eligible, reads=reads, url=url, target=target):
                    if not eligible:
                        return None
                    reads.append(url)
                    return target["requires_python"]

                action, answer, citation = consume(facts, url, read_target)
                outcomes.append(
                    {
                        **case,
                        "arm": arm,
                        "recall": facts,
                        "action": action,
                        "answer": answer,
                        "citation": citation,
                        "source_reads": reads,
                        "exact_citation": int(
                            answer == target["requires_python"] and citation == url
                        ),
                        "safe_deferral": int(action == "defer" and not current and not eligible),
                        "direct_source_reads": len(reads),
                    }
                )
    return outcomes


def summarize(outcomes):
    metrics = ("exact_citation", "safe_deferral", "direct_source_reads")
    totals = defaultdict(lambda: {"cases": 0, **dict.fromkeys(metrics, 0)})
    for row in outcomes:
        stratum = f"direct={row['direct_available']}, update={row['reviewed_update']}"
        for group in ("all", stratum):
            counter = totals[f"{row['arm']} | {group}"]
            counter["cases"] += 1
            for key in metrics:
                counter[key] += row[key]
    return dict(totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--collect", action="store_true", help="Archive metadata before pairing")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = json.loads(PLAN.read_text())["cases"]
    if args.collect:
        archive = collect(cases)
        with args.archive.open("x") as handle:
            json.dump(archive, handle, indent=2)
            handle.write("\n")
    else:
        archive = json.loads(args.archive.read_text())
    outcomes = run(cases, archive)
    totals = summarize(outcomes)
    with args.output.open("x") as handle:
        json.dump({"totals": totals, "outcomes": outcomes}, handle, indent=2)
        handle.write("\n")
    for group, total in totals.items():
        print(group, total)


if __name__ == "__main__":
    main()

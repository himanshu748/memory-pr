"""Replay preregistered commit-qualified Flask packaging questions."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.request import urlopen

from held_out_evaluation import HERE, run, summarize

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

PLAN = HERE / "held-out-round-3-preregistration.json"


def read_fields(raw, fields):
    project = tomllib.loads(raw.decode("utf-8"))["project"]
    values = {}
    for field in sorted(fields):
        if field == "requires-python":
            value = project[field]
        else:
            pattern = rf"^{re.escape(field)}(?=\s|[\[<>=!~;@]|$)"
            (value,) = [
                dep for dep in project["dependencies"] if re.match(pattern, dep, re.IGNORECASE)
            ]
        if not value:
            raise ValueError(f"No value for {field}")
        values[field] = value
    return values


def collect(plan):
    results = {}
    for release, sha in plan["commits"].items():
        source = f"{plan['repository']}/{sha}/{plan['path']}"
        raw_url = f"https://raw.githubusercontent.com/{source}"
        with urlopen(raw_url, timeout=20) as response:
            raw = response.read()
        citation = f"https://github.com/{plan['repository']}/blob/{sha}/{plan['path']}"
        results[release] = {
            "commit": sha,
            "url": citation,
            "raw_url": raw_url,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "values": read_fields(raw, {case["field"] for case in plan["cases"]}),
        }
    return results


def question_id(case):
    return "-".join((case["field"], case["historical"], case["target"])).replace(".", "-")


def replay(plan, archive, question=None):
    if {version: item["commit"] for version, item in archive.items()} != plan["commits"]:
        raise ValueError("Archive does not match the preregistered commits")
    cases, records = [], []
    for case in plan["cases"]:
        case_id = question_id(case)
        if question is not None and case_id != question:
            continue
        cases.append({**case, "question": case_id})
        for version in (case["historical"], case["target"]):
            record = archive[version]
            url = f"https://github.com/{plan['repository']}/blob/{plan['commits'][version]}/{plan['path']}"
            if record["url"] != url:
                raise ValueError("Archive citation must be commit-qualified")
            records.append(
                {
                    "question": case_id,
                    "version": version,
                    "url": url,
                    "value": record["values"][case["field"]],
                }
            )
    outcomes = run(
        cases,
        records,
        "source_urls",
        predicate="packaging-metadata",
        key="question",
        value_field="value",
    )
    return {"totals": summarize(outcomes), "outcomes": outcomes}


def write(path, data):
    with path.open("x") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    plan = json.loads(PLAN.read_text())
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--case", choices=[question_id(case) for case in plan["cases"]])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archive = collect(plan) if args.collect else json.loads(args.archive.read_text())
    if args.collect:
        write(args.archive, archive)
    report = replay(plan, archive, args.case)
    write(args.output, report)
    for group, total in report["totals"].items():
        print(group, total)


if __name__ == "__main__":
    main()

"""Scripted agents for the live pull-request demo (see docs/demo.md).

Each scenario makes one memory edit the way a careless coding agent would. The
interesting logic lives in mempr.scenarios so `mempr demo` can run it in a disposable
clone; this module keeps the repository-local branch and pull-request workflow.

  python demo/agent.py seed
  python demo/agent.py run --scenario contradiction --agent builder --push
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mempr.scenarios import SCENARIOS, run_scenario  # noqa: E402
from mempr.scenarios import seed as seed_vault  # noqa: E402

PROJECT = ROOT / "demo" / "project"
VAULT = ROOT / "memory"
STALE_BASE = "demo-stale-base"


def sh(*args: str) -> str:
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"{' '.join(args)} failed:\n{proc.stderr}")
    return proc.stdout.strip()


def seed() -> None:
    seed_vault(ROOT, VAULT)


def scenario_clean(agent: str) -> str:
    return run_scenario("clean", VAULT, agent)


def scenario_contradiction(agent: str) -> str:
    return run_scenario("contradiction", VAULT, agent)


def scenario_supersede(agent: str) -> str:
    return run_scenario("supersede", VAULT, agent)


def scenario_stale_clone(agent: str) -> str:
    return run_scenario("stale-clone", VAULT, agent)


def scenario_unsourced(agent: str) -> str:
    return run_scenario("unsourced", VAULT, agent)


def scenario_hop(agent: str) -> str:
    return run_scenario("hop", VAULT, agent)


def run(scenario: str, agent: str, push: bool, base: str) -> None:
    start = STALE_BASE if scenario == "stale-clone" else base
    branch = f"agent/{agent}-{scenario}-{int(time.time())}"
    sh("git", "checkout", "-q", "-b", branch, start)
    summary = globals()[f"scenario_{scenario.replace('-', '_')}"](agent)
    sh("git", "add", "memory")
    sh(
        "git", "-c", f"user.name={agent}-agent", "-c", f"user.email={agent}@agents.invalid",
        "commit", "-q", "-m", f"memory: {summary}",
    )  # fmt: skip
    print(f"branch {branch}: {summary}")
    if not push:
        return
    sh("git", "push", "-q", "origin", branch)
    body = (
        f"Opened by the scripted demo agent `{agent}` (scenario `{scenario}`: "
        f"{SCENARIOS[scenario]}).\n\n{summary}\n\nThe memory review comments below and sets "
        "the `memory-review` check."
    )
    created = subprocess.run(
        ["gh", "pr", "create", "--base", base.removeprefix("origin/"), "--head", branch,
         "--title", f"memory: {summary}", "--body", body],
        cwd=ROOT, capture_output=True, text=True,
    )  # fmt: skip
    if created.returncode != 0:
        repo = os.environ.get("GITHUB_REPOSITORY") or sh(
            "gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"
        )
        target = base.removeprefix("origin/")
        sys.exit(
            f"The branch is pushed but the pull request could not be opened:\n{created.stderr}\n"
            f"Open it by hand: https://github.com/{repo}/compare/{target}...{branch}?expand=1\n"
            "To let this workflow open pull requests, tick 'Allow GitHub Actions to create and "
            f"approve pull requests' at https://github.com/{repo}/settings/actions"
        )
    url = created.stdout.strip()
    print(url)
    if os.environ.get("GITHUB_ACTIONS"):
        # GitHub holds workflows for approval on pull requests the Actions token opens, so
        # start the review from the base branch; it reports `memory-review` as a status.
        number = url.rstrip("/").rsplit("/", 1)[-1]
        target = base.removeprefix("origin/")
        sh("gh", "workflow", "run", "memory-review.yml", "--ref", target, "-f", f"pr={number}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed")
    r = sub.add_parser("run")
    r.add_argument("--scenario", choices=sorted(SCENARIOS), required=True)
    r.add_argument("--agent", default="builder")
    r.add_argument("--base", default="origin/main")
    r.add_argument("--push", action="store_true", help="push the branch and open a pull request")
    args = parser.parse_args()
    if args.command == "seed":
        seed()
    else:
        run(args.scenario, args.agent, args.push, args.base)


if __name__ == "__main__":
    main()

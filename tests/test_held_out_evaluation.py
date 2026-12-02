import json
import subprocess
import sys
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parents[1] / "demo" / "ab"


@pytest.mark.parametrize("round_number", (1, 2, 3))
def test_the_archived_results_replay_without_network(tmp_path, round_number):
    stem = "held-out" if round_number == 1 else f"held-out-round-{round_number}"
    output = tmp_path / "results.json"
    script = "held_out_repo_history.py" if round_number == 3 else "held_out_evaluation.py"
    round_args = [] if round_number == 3 else ["--round", str(round_number)]
    subprocess.run(
        [
            sys.executable,
            str(DEMO / script),
            *round_args,
            "--archive",
            str(DEMO / f"{stem}-source-archive.json"),
            "--output",
            str(output),
        ],
        check=True,
    )
    assert json.loads(output.read_text()) == json.loads((DEMO / f"{stem}-results.json").read_text())


def test_unchanged_value_still_needs_a_target_commit_citation():
    rows = json.loads((DEMO / "held-out-round-3-results.json").read_text())["outcomes"]
    pair = [row for row in rows if row["field"] == "click" and row["historical"] == "3.0.0"]
    historical, reviewed = pair
    old_value = historical["recall"][0]["value"]
    assert historical["action"] == "direct"
    assert reviewed["action"] == "recall"
    assert historical["answer"] == reviewed["answer"] == old_value
    assert historical["citation"] == reviewed["citation"]
    assert reviewed["citation"] not in historical["recall"][0]["source_urls"]
    assert reviewed["citation"] in reviewed["recall"][0]["source_urls"]


def test_a_single_flask_case_replays_both_arms_without_the_other_questions(tmp_path):
    question = "click-3-0-0-3-1-0"
    output = tmp_path / "case.json"
    subprocess.run(
        [
            sys.executable,
            str(DEMO / "held_out_repo_history.py"),
            "--archive",
            str(DEMO / "held-out-round-3-source-archive.json"),
            "--case",
            question,
            "--output",
            str(output),
        ],
        check=True,
    )
    raw = json.loads((DEMO / "held-out-round-3-results.json").read_text())["outcomes"]
    assert json.loads(output.read_text())["outcomes"] == [
        row for row in raw if row["question"] == question
    ]

import importlib.util
import json
from pathlib import Path


def test_independent_trial_does_not_turn_runtime_failure_into_a_score():
    module = Path(__file__).resolve().parents[1] / "demo/ab/independent_repo_trial.py"
    spec = importlib.util.spec_from_file_location("independent_repo_trial", module)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    registration = json.loads(trial.MANIFEST.read_text())
    assert len({case["repo"] for case in registration["cases"]}) == 2
    assert [case["order"][0] for case in registration["cases"]] == ["without", "with"]

    def unavailable(*args):
        return {"status": "agent-unavailable", "exit_code": 1}

    cells = trial.run(Path("."), registration, unavailable)
    assert [cell["status"] for cell in cells] == ["agent-unavailable", *["not-started"] * 3]
    assert all("exact" not in cell for cell in cells)
    case = registration["cases"][0]
    answer = dict(case["expected"], commit=case["commit"])
    del answer["lines"]
    assert trial.grade(json.dumps(answer), case)
    assert not trial.grade(json.dumps(dict(answer, commit="stale")), case)

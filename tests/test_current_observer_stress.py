import ast
import json
from pathlib import Path

import numpy as np

from tools.study_current_observer_stress import DEFAULT_BUNDLE, nominal_motor, prepare, run_trial


def test_common_disturbances_are_reproducible_and_inductance_valid():
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    a, b = prepare(77200, "composite", 300, motor), prepare(77200, "composite", 300, motor)
    assert a[:3] == b[:3] and a[-1] == 3
    for x, y in zip(a[3:6], b[3:6]):
        np.testing.assert_array_equal(x, y)
    assert a[0].ls*a[0].lr > a[0].lm**2


def test_robust_delayed_loop_smoke():
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    row, _ = run_trial(motor, 77200, "composite", "robust_aligned_capped", duration=.02)
    assert row["failure"] is None and row["completed_steps"] == 200
    assert row["received_samples"] <= 197
    assert row["replay_steps"] == row["received_samples"]*3


def test_policy_has_no_plant_state_argument():
    source = Path(__file__).resolve().parents[1]/"tools/study_current_observer_stress.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "command"]
    assert len(calls) == 1
    assert ast.unparse(calls[0].args[0]) == "observer.x"
    assert all("plant" not in ast.unparse(keyword.value) for keyword in calls[0].keywords)

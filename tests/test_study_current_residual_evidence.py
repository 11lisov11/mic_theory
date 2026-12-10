import ast
from pathlib import Path

import numpy as np

from tools.study_current_residual_evidence import seed_data


def test_common_seed_data_reproducibility():
    a, b = seed_data(79200), seed_data(79200)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])


def test_classifier_receives_only_measured_window_not_ground_truth():
    path = Path(__file__).resolve().parents[1]/"tools/study_current_residual_evidence.py"
    calls = [node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "evaluate"]
    assert len(calls) == 4
    assert all([ast.unparse(arg) for arg in node.args] == ["measured"] for node in calls)
    assert all({key.arg for key in node.keywords} <= {"mode", "information_guard"} for node in calls)

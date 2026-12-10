import ast
from pathlib import Path

import numpy as np

from tools.study_finite_prior_residual_bank import common_data, choose_fixed, FIXED


def test_common_generator_reproducible():
    a, b = common_data(82200), common_data(82200)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])


def test_fixed_selection_uses_training_risk_and_deterministic_ties():
    rows = [dict(method=m, risk=.3 if i == 1 else .4) for i, m in enumerate(FIXED)]
    assert choose_fixed(rows)[0] == FIXED[1]
    assert choose_fixed([dict(method=m, risk=.4) for m in FIXED])[0] == FIXED[0]


def test_likelihood_receives_current_measurement_only():
    path = Path(__file__).resolve().parents[1]/"tools/study_finite_prior_residual_bank.py"
    calls = [node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "log_likelihoods"]
    assert len(calls) == 1 and ast.unparse(calls[0].args[0]) == "measured"
    assert not calls[0].keywords

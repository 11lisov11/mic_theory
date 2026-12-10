import pytest

from control.svm_sample_timing import FIXED
from tools.study_svm_mixture_timing import choose_fixed


def test_mixture_fixed_rules_selected_from_energized_training_only():
    rows = [dict(stratum=t, method=name, energized=True, normalized_loss=float(i))
            for t in ("nominal_scale", "drift") for i, name in enumerate(FIXED)]
    assert choose_fixed(rows)[0] == dict(nominal_scale=FIXED[0], drift=FIXED[0])
    with pytest.raises(ValueError):
        choose_fixed([])

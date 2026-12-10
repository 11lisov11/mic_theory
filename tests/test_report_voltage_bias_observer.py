from copy import deepcopy

import pytest

from tools.report_voltage_bias_observer import audit_grid, CASES, MODES


def data():
    def point(index):
        return dict(point=index, failure=None, completed_steps=1000, flux_reference_norm_budget_wb2s=.0000153125)
    return dict(rows=[dict(scenario=c, seed=s, start_step=t, mode=m,
        points=[point(j) for j in range(28)], center=point(-1))
        for c in CASES for s in (108200, 108201) for t in (3500, 8000) for m in MODES])


def test_distinct_complete_grid_and_equal_reference_budget_required():
    value = data()
    before = deepcopy(value)
    assert audit_grid(value)['reference_budget_equal']
    assert value == before
    value['rows'][0]['points'][0]['flux_reference_norm_budget_wb2s'] *= 2
    assert not audit_grid(value)['reference_budget_equal']


def test_duplicate_cell_and_point_rejected():
    value = data()
    value['rows'][-1] = deepcopy(value['rows'][0])
    with pytest.raises(ValueError, match='distinct registered'):
        audit_grid(value)
    value = data()
    value['rows'][0]['points'][-1]['point'] = 0
    with pytest.raises(ValueError, match='distinct latent'):
        audit_grid(value)

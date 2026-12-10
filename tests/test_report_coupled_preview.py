from copy import deepcopy

import pytest

from tools.report_coupled_preview import validate_finite, CASES


def data():
    return dict(source_sha256={}, rows=[dict(scenario=c, seed=s, start_step=t, frequency_hz=f,
        points=[dict(point=j) for j in range(28)]) for c in CASES for s in (108200, 108201)
        for t in (3500, 8000) for f in (10, 40, 80)])


def test_full_grid_is_required_and_not_mutated():
    value = data()
    before = deepcopy(value)
    validate_finite(value)
    assert value == before
    with pytest.raises(ValueError, match='missing, duplicated'):
        validate_finite(dict(value, rows=value['rows'][:-1]))
    value['rows'][-1] = deepcopy(value['rows'][0])
    with pytest.raises(ValueError, match='missing, duplicated'):
        validate_finite(value)


def test_duplicate_latent_point_is_not_an_independent_evaluation():
    value = data()
    value['rows'][0]['points'][-1]['point'] = 0
    with pytest.raises(ValueError, match='unique cubature'):
        validate_finite(value)


def test_frozen_hashes_are_verified(tmp_path):
    path = tmp_path/'source.txt'
    path.write_text('changed')
    value = data()
    value['source_sha256'] = {str(path): 'not-the-hash'}
    with pytest.raises(ValueError, match='checksum'):
        validate_finite(value)

from copy import deepcopy

import pytest

from control.cycle_window_innovation import cycle_windows
from tools.study_cycle_window_innovation import synthetic_observations
from tools.audit_cycle_window_observations import replay_record


def fixture():
    data = synthetic_observations('stable')
    result = cycle_windows(observations=data, end_index=8000, received_index=8003)
    result.update(start_s=.7, end_s=.8)
    trial = dict(row=dict(seed=108204, scenario='nominal', distortion='none', completed_steps=8003), windows=[result])
    record = dict(seed=108204, scenario='nominal', distortion='none', observations=data)
    return trial, record


def test_causal_replay_is_readonly_and_rejects_modified_outputs():
    trial, record = fixture()
    original = deepcopy(record)
    assert replay_record(trial, record) == 1 and record == original
    trial['windows'][0]['arms']['geometry']['score'] += .1
    with pytest.raises(ValueError):
        replay_record(trial, record)


@pytest.mark.parametrize('mutation', ('schema', 'identity', 'time', 'dimension'))
def test_export_cannot_introduce_truth_or_reinterpret_timestamps(mutation):
    trial, record = fixture()
    if mutation == 'schema':
        record['true_speed'] = 0.
    elif mutation == 'identity':
        record['seed'] += 1
    elif mutation == 'time':
        record['observations'][-1][1] = 9000
    else:
        record['observations'] = [list(range(10))]
    with pytest.raises(ValueError):
        replay_record(trial, record)

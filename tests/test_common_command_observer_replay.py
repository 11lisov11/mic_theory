from copy import deepcopy

import numpy as np
import pytest

from control.common_command_observer_replay import validate_tape, replay_tape, MODES
from control.current_only_induction_ekf import ObserverMotor
from tools.study_common_command_observers import capture_tape
from tools.study_voltage_bias_full_loop import run_trial


def nominal():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


@pytest.fixture
def captured():
    return capture_tape(nominal(), 108204, 'composite', 'constant', duration=.002)


def test_acquisition_changes_no_returned_loop_metrics(captured):
    row, tape, identity = captured
    plain, _ = run_trial(nominal(), 108204, 'composite', 'constant', 'joint10', duration=.002)
    for key in row:
        if 'runtime' not in key:
            assert row[key] == plain[key]
    result = replay_tape(tape, 'joint10')
    assert result['completed_steps'] == 20 and result['failure'] is None
    for key in identity:
        assert result[key] == identity[key]


@pytest.mark.parametrize('mode', MODES)
def test_causal_prefix_is_independent_of_later_observations(captured, mode):
    _, tape, _ = captured
    changed = deepcopy(tape)
    for step in changed['steps'][10:]:
        step['command'] = [100., -100.]
        if step['measurement']:
            step['measurement']['current'] = [5., -5.]
    assert replay_tape(tape, mode, stop_index=10) == replay_tape(changed, mode, stop_index=10)


@pytest.mark.parametrize('kind', ['truth', 'future', 'duplicate', 'receipt', 'gap', 'nonfinite', 'physical_voltage', 'bad_covariance', 'sample_truth'])
def test_working_contract_rejects_leakage_or_noncausal_inputs(captured, kind):
    _, original, _ = captured
    tape = deepcopy(original)
    if kind == 'truth':
        tape['true_speed'] = 0.
    elif kind == 'future':
        tape['steps'][3]['measurement']['sample_index'] = 4
    elif kind == 'duplicate':
        tape['steps'][4]['measurement']['sample_index'] = 0
    elif kind == 'receipt':
        tape['steps'][3]['measurement']['received_index'] = 2
    elif kind == 'gap':
        tape['steps'][5]['index'] = 6
    elif kind == 'nonfinite':
        tape['steps'][0]['command'][0] = float('nan')
    elif kind == 'physical_voltage':
        tape['steps'][0]['physical_voltage'] = [0., 0.]
    elif kind == 'bad_covariance':
        tape['initial']['r'][0][0] = -1.
    elif kind == 'sample_truth':
        tape['steps'][3]['measurement']['true_current'] = [0., 0.]
    with pytest.raises(ValueError):
        validate_tape(tape)


def test_replay_does_not_mutate_tape_and_keeps_dimensions_separate(captured):
    _, tape, _ = captured
    before = deepcopy(tape)
    for mode, dim in zip(MODES, (10, 12)):
        result = replay_tape(tape, mode)
        assert result['failure'] is None
        assert np.asarray(result['final_p']).shape == (dim, dim)
        assert len(result['final_x']) == dim
    assert tape == before


def test_unregistered_mode_and_invalid_prefix_rejected(captured):
    _, tape, _ = captured
    with pytest.raises(ValueError):
        replay_tape(tape, 'oracle')
    for index in (0, 21, 1.5, True):
        with pytest.raises(ValueError):
            replay_tape(tape, 'joint10', stop_index=index)

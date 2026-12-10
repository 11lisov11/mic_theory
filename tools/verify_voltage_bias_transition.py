"""Joint12 known-input tangents against the independent motor implementation."""

import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from control.voltage_bias_induction_ekf import bias_transition
from tools.verify_joint_task_derivatives import independent_states
from tools.audit_joint_task_information import STD


def check_anchor(anchor):
    snapshot = anchor['snapshot']
    nominal = ObserverMotor(**snapshot['nominal'])
    x = np.r_[snapshot['estimated'], [.7, -.4]]
    scales = STD[:12]
    commands = np.zeros((200, 2))
    central = independent_states(x[:10], commands, nominal, x[10:12])
    state, tangent, histories, derivatives = x.copy(), np.eye(12), [], []
    for command in commands:
        state, transition = bias_transition(state, command, .0001, nominal)
        tangent = transition@tangent
        histories.append(state.copy())
        derivatives.append(tangent.copy())
    histories, derivatives = np.asarray(histories), np.asarray(derivatives)
    analytic = derivatives[:, :5, :]*scales[None, None, :]/scales[:5][None, :, None]
    rows = []
    for j in range(12):
        pair = []
        for sign in (-1, 1):
            perturbed = x.copy()
            perturbed[j] += sign*1e-5*scales[j]
            pair.append(independent_states(perturbed[:10], commands, nominal, perturbed[10:12]))
        numerical = (pair[1]-pair[0])/(2e-5)/scales[:5]
        error = float(np.max(np.abs(numerical-analytic[:, :, j])))
        tolerance = 5e-5*(1+float(np.max(np.abs(analytic[:, :, j]))))
        rows.append(dict(coordinate=j, normalized_error=error, tolerance=tolerance,
            error_tolerance_ratio=error/tolerance, passed=error <= tolerance))
    return dict(seed=anchor['seed'], scenario=anchor['scenario'], start_step=anchor['start_step'],
        state_match=bool(np.allclose(histories[:, :5], central, atol=1e-8, rtol=1e-9)),
        max_state_difference=float(np.max(np.abs(histories[:, :5]-central))), directions=rows)

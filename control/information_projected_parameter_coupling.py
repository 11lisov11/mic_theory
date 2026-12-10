"""Causal, local-information filtering of EKF parameters passed to a FOC."""

from dataclasses import dataclass
import math

import numpy as np

from control.control_relevant_parameter_information import (
    conditional_parameter_information, predicted_parameter_history,
)
from control.parameter_adaptive_induction_ekf import (
    ParameterAdaptiveInductionEKF, motor_from_logs,
)
from control.timestamped_current_observer import TimestampedCurrentObserver


@dataclass(frozen=True)
class InformationCouplingConfig:
    window_steps: int = 400
    interval_s: float = .0001
    smoothing_s: float = .01
    parameter_scale: float = .2
    unknown_biases: bool = True

    def __post_init__(self):
        if not isinstance(self.window_steps, int) or isinstance(self.window_steps, bool) or self.window_steps < 12:
            raise ValueError("information window must contain at least twelve intervals")
        if any(not math.isfinite(v) or v <= 0 for v in
               (self.interval_s, self.smoothing_s, self.parameter_scale)):
            raise ValueError("positive finite intervals and scale required")
        if not isinstance(self.unknown_biases, bool):
            raise ValueError("unknown_biases must be boolean")


def information_contraction(information):
    """A symmetric contraction, not a proof of globally calibrated confidence."""
    fisher = np.asarray(information["conditional_fisher"], dtype=float)
    if fisher.shape != (3, 3) or not np.all(np.isfinite(fisher)) or not np.allclose(fisher, fisher.T):
        raise ValueError("finite symmetric three-parameter information required")
    eigenvalues, directions = np.linalg.eigh(fisher)
    if eigenvalues[0] < -1e-9*max(1., float(np.max(np.abs(eigenvalues)))):
        raise ValueError("information must be positive semidefinite")
    eigenvalues = np.maximum(eigenvalues, 0.)
    return (directions*(eigenvalues/(1.+eigenvalues)))@directions.T


class InformationProjectedInductionEKF(ParameterAdaptiveInductionEKF):
    def __init__(self, nominal, measurement_covariance, *, coupling_config=None, **kwargs):
        super().__init__(nominal, measurement_covariance, **kwargs)
        self.coupling_config = coupling_config or InformationCouplingConfig()
        # Direct adaptive coupling is the declared warm-up reference.
        self.coupling_matrix = np.eye(3)
        self.coupling_target = np.eye(3)
        self.information_updates = 0
        self.information_skipped = 0
        self.information_propagated_steps = 0
        self.information_samples = 0
        self.coupling_bound_hits = 0
        self.last_information = None

    def controller_motor(self, *, confidence=False):
        if confidence:
            raise ValueError("direction projection and diagonal confidence are distinct arms")
        logs = self.coupling_matrix@self.x[6:]
        bounded = np.clip(logs, -.7, .7)
        self.coupling_bound_hits += int(np.any(logs != bounded))
        return motor_from_logs(self.nominal, bounded)

    def information_diagnostics(self):
        return dict(information_updates=self.information_updates,
                    information_skipped=self.information_skipped,
                    information_propagated_steps=self.information_propagated_steps,
                    information_samples=self.information_samples,
                    coupling_bound_hits=self.coupling_bound_hits,
                    coupling_eigenvalues=np.linalg.eigvalsh(self.coupling_matrix).tolist(),
                    last_information_eigenvalues=None if self.last_information is None else
                    self.last_information["eigenvalues"].tolist())


class InformationHistoryReplay(TimestampedCurrentObserver):
    """Collect each LIVE interval once; delayed EKF replay does not add evidence."""

    def __init__(self, observer, **kwargs):
        if not isinstance(observer, InformationProjectedInductionEKF):
            raise ValueError("direction-projected observer required")
        super().__init__(observer, **kwargs)
        self.window_start = 0
        self.window_anchor = None
        self.voltages = []
        self.accepted_samples = set()

    def correct(self, current, sample_index):
        super().correct(current, sample_index)
        if (self.robust_nis_limit is None or self.raw_nis <= self.robust_nis_limit):
            # NIS-excluded observations are still corrected by the unchanged EKF,
            # but cannot create optimistic information in this local proxy.
            if sample_index > self.window_start:
                self.accepted_samples.add(sample_index)

    def predict(self, voltage, dt):
        obs, config = self.observer, self.observer.coupling_config
        if not math.isclose(dt, config.interval_s, rel_tol=1e-12, abs_tol=1e-15):
            raise ValueError("information history requires the declared fixed interval")
        if self.window_anchor is None:
            self.window_anchor = obs.x.copy()
        value = np.asarray(voltage, dtype=float)
        if value.shape != (2,) or not np.all(np.isfinite(value)):
            raise ValueError("finite two-axis voltage required")
        super().predict(tuple(value), dt)
        self.voltages.append(value.copy())
        if len(self.voltages) == config.window_steps:
            self._finish_window()
        alpha = -math.expm1(-dt/config.smoothing_s)
        obs.coupling_matrix += alpha*(obs.coupling_target-obs.coupling_matrix)

    def _finish_window(self):
        obs, config = self.observer, self.observer.coupling_config
        included = np.array([self.window_start+j+1 in self.accepted_samples
                             for j in range(len(self.voltages))])
        # At least twelve scalar-current pairs; otherwise hold the previous target.
        if np.count_nonzero(included) >= 12:
            _, sensitivity = predicted_parameter_history(
                self.window_anchor, self.voltages, config.interval_s, obs.nominal)
            info = conditional_parameter_information(sensitivity[included], obs.r,
                parameter_scales=(config.parameter_scale,)*3,
                sensor_offsets=config.unknown_biases, voltage_bias=config.unknown_biases)
            obs.coupling_target = information_contraction(info)
            obs.last_information = info
            obs.information_updates += 1
            obs.information_samples += int(np.count_nonzero(included))
            obs.information_propagated_steps += len(self.voltages)
        else:
            obs.information_skipped += 1
        self.window_start = self.index
        self.window_anchor = None
        self.voltages.clear()
        self.accepted_samples.clear()

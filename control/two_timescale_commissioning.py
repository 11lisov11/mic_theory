"""Small, finite flux-reference excitation combined with optional fast probing."""

from dataclasses import dataclass, replace
import math

from control.leakage_commissioning_burst import LeakageCommissioningFOC
from control.timestamped_current_observer import TimestampedCurrentObserver


@dataclass(frozen=True)
class FluxExcitation:
    frequency_hz: float = 0.
    relative_amplitude: float = .05
    start_s: float = .3
    end_s: float = 1.3

    def __post_init__(self):
        if any(not math.isfinite(v) for v in (self.frequency_hz, self.relative_amplitude, self.start_s, self.end_s)):
            raise ValueError("finite flux excitation settings required")
        if self.frequency_hz < 0 or not 0 < self.relative_amplitude < 1 or not 0 <= self.start_s < self.end_s:
            raise ValueError("nonnegative frequency, bounded amplitude and ordered times required")
        cycles = self.frequency_hz*(self.end_s-self.start_s)
        if not math.isclose(cycles, round(cycles), rel_tol=0., abs_tol=1e-10):
            raise ValueError("complete cycles required for the declared zero-mean reference budget")

    def deviation(self, time_s):
        if not math.isfinite(time_s):
            raise ValueError("finite time required")
        if not self.frequency_hz or time_s < self.start_s or time_s >= self.end_s:
            return 0.
        return self.relative_amplitude*math.sin(2.*math.pi*self.frequency_hz*(time_s-self.start_s))


class TwoTimescaleCommissioningFOC(LeakageCommissioningFOC):
    def __init__(self, motor, config, *, flux_excitation=None, **kwargs):
        super().__init__(motor, config, **kwargs)
        if not math.isclose(self.probe_config.dt_s, .0001, rel_tol=0., abs_tol=1e-15):
            raise ValueError("registered finite-burst profiles require100us sampling")
        self.flux_excitation = flux_excitation or FluxExcitation()
        self.base_flux_reference = config.flux_reference
        self.flux_reference_integral = 0.
        self.flux_reference_norm_budget = 0.
        self.max_reference_deviation = 0.

    def command(self, estimate, *, speed_reference, vdc, time_s, dt):
        if not math.isclose(dt, .0001, rel_tol=1e-12, abs_tol=1e-15):
            raise ValueError("registered two-timescale controller requires100us sampling")
        deviation = self.base_flux_reference*self.flux_excitation.deviation(time_s)
        self.config = replace(self.config, flux_reference=self.base_flux_reference+deviation)
        output = super().command(estimate, speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=dt)
        self.flux_reference_integral += deviation*dt
        self.flux_reference_norm_budget += deviation*deviation*dt
        self.max_reference_deviation = max(self.max_reference_deviation, abs(deviation))
        return output

    def two_timescale_diagnostics(self):
        result = self.commissioning_diagnostics()
        result.update(flux_reference_deviation_integral_wbs=self.flux_reference_integral,
            flux_reference_norm_budget_wb2s=self.flux_reference_norm_budget,
            max_flux_reference_deviation_wb=self.max_reference_deviation)
        return result


class EstimatedInformationRecorder(TimestampedCurrentObserver):
    """Store causal LIVE histories; internal correction replay adds no samples."""
    STARTS = (2500, 3500, 8000, 13000, 17000)
    WINDOW_STEPS = 400

    def __init__(self, observer, **kwargs):
        super().__init__(observer, **kwargs)
        self.histories = []
        self.active = None

    def correct(self, current, sample_index):
        super().correct(current, sample_index)
        if (self.active is not None and sample_index > self.active["start_step"] and
                (self.robust_nis_limit is None or self.raw_nis <= self.robust_nis_limit)):
            self.active["received_indices"].add(sample_index)

    def predict(self, voltage, dt):
        if not math.isclose(dt, .0001, rel_tol=1e-12, abs_tol=1e-15):
            raise ValueError("registered information snapshots require100us intervals")
        if self.index in self.STARTS:
            self.active = dict(start_step=self.index, start_s=self.index*dt, dt_s=dt,
                estimated_anchor=self.observer.x.tolist(), measurement_covariance=self.observer.r.tolist(),
                commands=[], received_indices=set())
        super().predict(voltage, dt)
        if self.active is not None:
            self.active["commands"].append(list(voltage))
            if len(self.active["commands"]) == self.WINDOW_STEPS:
                record = dict(self.active)
                received = record.pop("received_indices")
                record["accepted_post_step_mask"] = [record["start_step"]+j+1 in received for j in range(self.WINDOW_STEPS)]
                self.histories.append(record)
                self.active = None

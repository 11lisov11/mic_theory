"""Reproduce the earlier controller using its verified October source."""
import hashlib
import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch
from mic_observer_audit import sim, experiment


def historical_class(path):
    source = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(source).hexdigest() != "5d49f6966ed35f73f4a1ccb652c76020f45ef37ca43de68ec5552ced94f9b698":
        raise ValueError("expected the controller from cc8cb456")
    spec = importlib.util.spec_from_file_location("mic_old_foc", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    class Historical(module.CurrentOnlySpeedFOC):
        # Expose d for the violation count to the present metering code, leaving the controller intact.
        def command(self, estimate, *, speed_reference, vdc, time_s, dt):
            u = super().command(estimate, speed_reference=speed_reference, vdc=vdc,
                                time_s=time_s, dt=dt)
            d = self.config.flux_reference / self.motor.lm * min(1., time_s/.05)
            # If d fits the old law guarantees the q budget. Only count excesses.
            self.last_reference = (d, 0.)
            return u
    return Historical


if __name__ == "__main__":
    old = historical_class(Path(sys.argv[1]) / "control/current_only_speed_foc.py")
    with patch.object(sim, "CurrentOnlySpeedFOC", old):
        experiment(Path(sys.argv[2]), 140200, "adaptive_motor", "--reduced" in sys.argv,
                   25., "inverter_phase")

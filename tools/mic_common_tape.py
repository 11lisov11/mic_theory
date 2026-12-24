"""Run a shadow filter on identical commands and ADC samples for the first 180 ms."""
import json
import sys
from pathlib import Path
from unittest.mock import patch

from mic_observer_audit import AuditBank, sim, write_csv
from mic_historical_check import historical_class


class ParallelAudit(AuditBank):
    def __init__(self, nominal):
        super().__init__(nominal,False)
        self.shadow=AuditBank(nominal,True)

    def begin_aperture(self):
        super().begin_aperture()
        self.shadow.begin_aperture()

    def predict(self, voltage, dt, **kw):
        super().predict(voltage,dt,**kw)
        self.shadow.predict(voltage,dt,**kw)

    def correct_aperture(self, measured, covariance, *, score=False):
        super().correct_aperture(measured,covariance,score=score)
        self.shadow.correct_aperture(measured,covariance,score=score)


def run(old, out):
    m=sim.nominal_motor(json.loads(sim.DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    bank=ParallelAudit(m)
    with patch.object(sim,"CurrentOnlySpeedFOC",historical_class(old/"control/current_only_speed_foc.py")), \
         patch.object(sim,"CurrentFaultBank",return_value=bank):
        result,trace=sim.run_trial(m,140200,"inverter_phase","low_speed","adaptive_motor",
                                   duration=.18,trace=True)
    if result["failure"] or len(trace)!=18:
        raise RuntimeError(str(result))
    full,short=bank.log,bank.shadow.log
    rows=[]
    for a,b in zip(full,short,strict=True):
        if a["tick"]!=b["tick"]:
            raise ValueError("unaligned samples")
        rows.append({**a, "shadow_post_rad_s": b["post_rad_s"],
                    "shadow_effective_ohm": b["effective_ohm"]})
    write_csv(out/"all_updates.csv",rows)
    largest = max(range(len(rows)),key=lambda j:abs(rows[j]["delta_rad_s"]))
    write_csv(out/"common.csv",[r for i,r in enumerate(rows) if i%40==0 or
        (i and (r["effective_ohm"]<=0)!=(rows[i-1]["effective_ohm"]<=0)) or
        i in (len(rows)-1, largest)])
    print(result["tape_sha256"], len(rows), flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))

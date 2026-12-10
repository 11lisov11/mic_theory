"""Numerical equivalence and host timing, not motor-control or MCU proof."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from control import isotropic_current_disk_projection as disk
from control import predictive_current_voltage_projection as iterative


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("do not overwrite numerical benchmark")
    rng = np.random.default_rng(120602)
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    cases = []
    # Synthetic ESTIMATED states, not actual rotor positions or motor trials.
    for i in range(600):
        phase = rng.uniform(-np.pi, np.pi)
        x = np.r_[rng.normal(0., .7, 2), .35*np.array([np.cos(phase), np.sin(phase)]),
                  rng.uniform(-200., 200.), .3]
        request = rng.normal(0., 100., 2)
        outputs, timing = {}, {}
        for name, module in (("disk", disk), ("slsqp", iterative)) if i % 2 else (("slsqp", iterative), ("disk", disk)):
            started = time.perf_counter()
            outputs[name] = module.project_voltage(request, x, motor, dt=.0001, vdc=325.)
            timing[name] = time.perf_counter()-started
        a, b = outputs["disk"], outputs["slsqp"]
        cases.append(dict(index=i, estimated_state=x.tolist(), requested_voltage=request.tolist(),
            disk=asdict(a), slsqp=asdict(b), runtime_s=timing,
            voltage_difference_v=float(np.linalg.norm(np.array(a.command)-b.command)),
            objective_difference_v2=float(np.sum((np.array(a.command)-request)**2)-np.sum((np.array(b.command)-request)**2))))
    summary = dict(samples=len(cases), synthetic_seed=120602,
        feasibility_disagreements=sum(c["disk"]["feasible"] != c["slsqp"]["feasible"] for c in cases),
        max_voltage_difference_v=max(c["voltage_difference_v"] for c in cases if c["disk"]["feasible"] and c["slsqp"]["feasible"]),
        max_abs_objective_difference_v2=max(abs(c["objective_difference_v2"]) for c in cases if c["disk"]["feasible"] and c["slsqp"]["feasible"]),
        runtime_us={name: dict(mean=float(np.mean([c["runtime_s"][name] for c in cases]))*1e6,
            median=float(np.median([c["runtime_s"][name] for c in cases]))*1e6,
            p99=float(np.quantile([c["runtime_s"][name] for c in cases], .99))*1e6) for name in ("disk", "slsqp")})
    summary["median_speedup"] = summary["runtime_us"]["slsqp"]["median"]/summary["runtime_us"]["disk"]["median"]
    summary.update(source_sha256={str(Path(m.__file__).resolve()): hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
        for m in (disk, iterative)}, benchmark_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        contract="600 synthetic estimate/voltage pairs, alternating timing order; geometry NOT used in live pilots; no MCU/control/novelty claim")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dict(summary=summary, cases=cases), indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

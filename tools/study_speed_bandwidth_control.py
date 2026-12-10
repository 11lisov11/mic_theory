"""Training-only speed PI bandwidth search, then independent frozen comparison."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, nominal_motor, run_trial, source_hashes
from control.current_only_speed_foc import SpeedFocConfig


SCENARIOS = ("startup_load", "anisotropic_noise", "resistance_error", "low_speed", "very_low_speed", "reversal")
FIXED = ("full_covariance_load_ff", "fixed_load_q_0001", "fixed_load_q_001", "fixed_load_q_01")
GATES = ("coherence_load_gate", "energy_load_gate", "energy_bounded_gate")


def execute(job):
    motor, method, bandwidth, seed, scenario, save = job
    row, trace = run_trial(nominal=motor, seed=seed, method=method, scenario=scenario,
                          duration_s=2.5, parameter_span=.05,
                          config=SpeedFocConfig(speed_bandwidth=bandwidth, load_feedforward=True),
                          save_trace=save)
    row["variant"] = f"{method}_bw{bandwidth:g}"
    return row, trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("train", "test"), required=True)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    started = time.perf_counter()
    bundle_hash = hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    hashes = source_hashes()
    hashes[str(Path(__file__).resolve())] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if args.stage == "train":
        variants = [(method, bw) for method in (*FIXED, *GATES) for bw in (20., 40., 80.)]
        seeds = range(75200, 75204)
    else:
        if args.selection is None:
            parser.error("frozen training selection required")
        selection = json.loads(args.selection.read_text(encoding="utf-8"))
        selection_hash = hashlib.sha256(args.selection.read_bytes()).hexdigest()
        if selection["stage"] != "train":
            raise ValueError("selection must come from training")
        if selection["bundle_sha256"] != bundle_hash:
            raise ValueError("motor prior changed after training")
        if any(hashes[path] != value for path, value in selection["source_sha256"].items()
               if path != str(Path(__file__).resolve())):
            raise ValueError("control or plant changed after training")
        variants = [tuple(value) for value in selection["selected"].values()]
        seeds = range(76200, 76220)
    jobs = [(motor, method, bw, seed, scenario, seed == seeds[0])
            for scenario in SCENARIOS for seed in seeds for method, bw in variants]
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    import csv
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for index, (row, trace) in enumerate(pool.map(execute, jobs)):
            rows.append(row)
            if trace:
                with (args.out / f"{row['scenario']}_{row['variant']}.csv").open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(trace[0]))
                    writer.writeheader()
                    writer.writerows(trace)
            if (index+1) % 48 == 0:
                print(f"{index+1}/{len(jobs)} trials", flush=True)
    groups = {}
    for method, bw in variants:
        values = [row for row in rows if row["method"] == method and row["controller"]["speed_bandwidth"] == bw]
        feasible = all(row["failure"] is None and row["peak_current_a"] <= 2.8 for row in values)
        groups[(method, bw)] = {"feasible": feasible,
                               "tracking_mae_rad_s": sum(row["tracking_mae_rad_s"] or 1e6 for row in values)/len(values)}
    result = {"stage": args.stage, "hardware_claim": False,
              "selection_rule": "minimum mean tracking MAE over training scenarios with all trials finite and peak alpha-beta current <= 2.8 A; same bandwidth grid for fixed and gated arms",
              "rows": rows, "runtime_s": time.perf_counter()-started, "source_sha256": hashes,
              "bundle_sha256": bundle_hash}
    if args.stage == "train":
        selected = {}
        for label, methods in (("fixed", FIXED), *((method, (method,)) for method in GATES)):
            feasible = [variant for variant in variants if variant[0] in methods and groups[variant]["feasible"]]
            if not feasible:
                raise ValueError("no feasible training variant")
            selected[label] = min(feasible, key=lambda variant: groups[variant]["tracking_mae_rad_s"])
        result["selected"] = selected
    else:
        if hashlib.sha256(args.selection.read_bytes()).hexdigest() != selection_hash:
            raise AssertionError("selection changed during test")
        result["selection_sha256"] = selection_hash
    if any(hashlib.sha256(Path(path).read_bytes()).hexdigest() != value for path, value in hashes.items()):
        raise AssertionError("source changed during run")
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != bundle_hash:
        raise AssertionError("motor prior changed during run")
    (args.out / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({"stage": args.stage, "selected": result.get("selected"), "runtime_s": result["runtime_s"]}), flush=True)


if __name__ == "__main__":
    main()

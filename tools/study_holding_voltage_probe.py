"""Fresh-seed follow-up keeping useful average voltage instead of zero voltage."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from control.holding_voltage_probe import holding_plans
from control.energy_probe_design import design, select_design, estimate_latents
from tools.study_energy_probe import ROOT, DEFAULT_BUNDLE, cases, make_case, actual_initial, independent_history, choose_fixed, source_hashes
from tools.analyze_energy_probe import analyze, plot


def hashes():
    sources = source_hashes()
    for name in ("control/holding_voltage_probe.py", "tools/study_holding_voltage_probe.py",
                 "tools/analyze_energy_probe.py", "docs/holding_voltage_probe_protocol.md"):
        sources[str(ROOT/name)] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    return sources


def run(stage, out, selection=None):
    sources, bundle_hash = hashes(), hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest()
    training_hash, selected = None, None
    if stage == "test":
        if selection is None:
            raise ValueError("frozen holding training required")
        training = json.loads(selection.read_text(encoding="utf-8"))
        training_hash = hashlib.sha256(selection.read_bytes()).hexdigest()
        if (training["stage"] != "train" or training["failures"] or training["source_sha256"] != sources
                or training["bundle_sha256"] != bundle_hash or training["selected_fixed"] != choose_fixed(training["rows"])[0]):
            raise ValueError("training/source mismatch")
        selected = training["selected_fixed"]
    seeds, offset = (20, 90200) if stage == "train" else (100, 91200)
    rows, failures = [], []
    started = time.perf_counter()
    for case in cases():
        motor, anchor, covariance = make_case(case)
        plans, quiet = holding_plans(anchor, motor)
        lookup = {p["name"]: p for p in plans+[quiet]}
        designs = [design(anchor, motor, covariance, p) for p in plans]
        proposed = select_design(designs)
        observers = {d["name"]: d for d in designs}
        observers["passive"] = design(anchor, motor, covariance, quiet)
        n = len(quiet["dwells"])+1
        for stratum in ("nominal_scale", "drift"):
            methods = dict(observers) if stage == "train" else {
                "selected_fixed": observers[selected[stratum]], "passive": observers["passive"]}
            methods["adaptive"] = proposed
            for seed in range(offset, offset+seeds):
                rng = np.random.default_rng(seed+740000)
                latent = rng.normal(size=10)
                noise = rng.normal(size=(n, 2))@np.linalg.cholesky(covariance).T
                try:
                    actual, initial = actual_initial(motor, anchor, latent, stratum)
                    generated = {}
                    for method, observer in methods.items():
                        name = observer["name"]
                        if name not in generated:
                            generated[name] = independent_history(initial, lookup[name], actual)
                        current, costs = generated[name]
                        estimate = estimate_latents(observer, current+noise)
                        phase = .1*(estimate[0]-latent[0]) if case["flux"] > 0 else None
                        speed = 2.*(estimate[1]-latent[1])
                        total_events = costs["events"]
                        costs = dict(costs, events=lookup[name]["additional_events"])
                        rows.append(dict(seed=seed, case=case["name"], stratum=stratum, method=method, plan=name,
                            energized=case["flux"] > 0, normalized_loss=float((speed/2)**2+((phase/.1)**2 if phase is not None else 0)),
                            flux_phase_error_rad=float(phase) if phase is not None else None,
                            speed_error_rad_s=float(speed), phase_variance=float(observer["posterior"][0, 0]),
                            total_events=total_events, **costs))
                except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
                    failures.append(dict(seed=seed, case=case["name"], stratum=stratum, error=str(error)))
        print(f"{case['name']}: {len(rows)} decisions; failures={len(failures)}", flush=True)
    if sources != hashes() or bundle_hash != hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest():
        raise AssertionError("source/input changed during run")
    if selection is not None and training_hash != hashlib.sha256(selection.read_bytes()).hexdigest():
        raise AssertionError("frozen training changed")
    if stage == "train" and not failures:
        selected, scores = choose_fixed(rows)
    else:
        scores = None
    data = dict(rows=rows, failures=failures, stage=stage, source_sha256=sources, bundle_sha256=bundle_hash,
                selected_fixed=selected, training_scores=scores, training_sha256=training_hash,
                seeds=seeds, seed_offset=offset, runtime_s=time.perf_counter()-started,
                geometry="holding-SVM plus optional ring", events_scope="additional probe leg transitions",
                hardware_claim=False, closed_loop_claim=False)
    out.mkdir(parents=True, exist_ok=True)
    source = out/"results.json"
    source.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    if stage == "test":
        result = analyze(data)
        result["geometry"] = data["geometry"]
        result["events_scope"] = data["events_scope"]
        result["provenance"] = dict(source_input_match=True, training_match=True,
                                   raw_results_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        if not failures:
            for r in result["aggregate"]:
                r["mean_total_events"] = float(np.mean([x["total_events"] for x in rows if x["method"] == r["method"]]))
            plot(result, out, quiet_name="Holding SVM only")
        (out/"analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        print(json.dumps({key: result.get(key) for key in ("verdict", "primary", "aggregate", "exploratory_passive", "provenance")}, indent=2))
    else:
        print(json.dumps(dict(stage=stage, selected_fixed=selected, failures=len(failures), runtime_s=data["runtime_s"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("train", "test"), required=True)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.stage, args.out, args.selection)

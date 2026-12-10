"""Common-anchor KNOWN-INPUT ranking audit, not counterfactual control rollout."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from control.joint_current_task_information import joint_task_history, joint_posterior, speed_flux_task, task_variance
from control.four_parameter_current_information import conditional_parameter_information

STD = np.array([.05, .05, .02, .02, 5., .1, .2, .2, .2, .2, 1., 1., .01, .01])
MULTIPLIERS = (.5, 1., 2.)
FREQUENCIES = (10, 40, 80)
CASES = ("nominal", "parameter_drift", "composite", "slow_composite")
STARTS = (.25, .35, .8, 1.3, 1.7)
RAW_SHA = "9c19a7d6cd4a16977d23acf15fca139f997057cef3a24dc2c6e8d62d539ec385"


def index_histories(histories):
    expected_steps = [2500, 3500, 8000, 13000, 17000]
    if len(histories) != len(expected_steps):
        raise ValueError("all five registered histories required")
    indexed = {}
    for h in histories:
        step = h["start_step"]
        if (step not in expected_steps or step in indexed or h["dt_s"] != .0001
                or not np.isclose(h["start_s"], step*.0001, rtol=0., atol=1e-10)):
            raise ValueError("unique integer-grid history boundaries required")
        indexed[step] = h
    return indexed


def select_min(rows, key):
    valid = [r for r in rows if r["failure"] is None and r[key] is not None and np.isfinite(r[key])]
    if len(valid) != len(FREQUENCIES):
        return None
    minimum = min(r[key] for r in valid)
    tolerance = 1e-10*max(abs(minimum), 1e-30)
    return max(r["frequency_hz"] for r in valid if r[key] <= minimum+tolerance)


def audit_anchor(anchor, inputs, nominal):
    # This API intentionally contains no actual motor, true speed or angle.
    x, covariance = anchor["estimated_anchor"], anchor["measurement_covariance"]
    dt, mask = anchor["dt_s"], np.asarray(anchor["accepted_post_step_mask"])
    if (dt != .0001 or mask.shape != (400,) or mask.dtype != np.bool_
            or set(inputs) != set(FREQUENCIES)
            or any(np.asarray(u).shape != (400, 2) for u in inputs.values())):
        raise ValueError("registered common-anchor forty-ms input and received-mask contract required")
    records = []
    common_failure, mapping, common_peak = None, None, None
    try:
        reference = np.asarray(inputs[80], dtype=float)
        extended = np.concatenate((reference, np.tile(reference[-1], (200, 1))))
        common = joint_task_history(x, extended, dt, nominal)
        future = {k: v[400:] for k, v in common.items()}
        mapping = speed_flux_task(future)
        common_peak = float(np.max(np.linalg.norm(future["states"][:, :2], axis=1)))
    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
        common_failure = str(error)
    for f in FREQUENCIES:
        base_failure, replay, old = common_failure, None, None
        try:
            replay = joint_task_history(x, inputs[f], dt, nominal)
            if mask.any():
                old = conditional_parameter_information(replay["measurement_sensitivity"][mask], covariance)["posterior_trace"]
            else:
                old = 4.
        except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
            base_failure = str(error)
        for multiplier in MULTIPLIERS:
            row = dict(frequency_hz=f, prior_multiplier=multiplier, accepted_samples=int(mask.sum()),
                failure=base_failure, parameter_data_only_trace=old, finite_parameter_trace=None,
                task_total=None, task_speed_variance=None, task_flux_variance=None,
                replay_peak_current_a=None if replay is None else float(np.max(np.linalg.norm(replay["states"][:, :2], axis=1))),
                common_future_peak_current_a=common_peak, posterior_min_eigenvalue=None,
                posterior_prior_difference_max_eigenvalue=None, posterior_symmetry_error=None)
            if row["failure"] is None:
                try:
                    prior = np.diag((STD*multiplier)**2)
                    posterior = joint_posterior(replay["measurement_sensitivity"], covariance, prior, accepted=mask)["posterior"]
                    variance = task_variance(mapping, posterior)
                    row.update(task_total=variance["total"], task_speed_variance=variance["speed_normalized_variance"],
                        task_flux_variance=variance["flux_normalized_variance"],
                        finite_parameter_trace=float(np.trace(posterior[6:10, 6:10])/(.2*multiplier)**2),
                        posterior_min_eigenvalue=float(np.linalg.eigvalsh(posterior).min()),
                        posterior_prior_difference_max_eigenvalue=float(np.linalg.eigvalsh(posterior-prior).max()),
                        posterior_symmetry_error=float(np.max(np.abs(posterior-posterior.T))))
                except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
                    row["failure"] = str(error)
            records.append(row)
    ranks = []
    for multiplier in MULTIPLIERS:
        group = [r for r in records if r["prior_multiplier"] == multiplier]
        chosen = select_min(group, "task_total")
        reference = next(r for r in group if r["frequency_hz"] == 80)
        selected = next((r for r in group if r["frequency_hz"] == chosen), None)
        ratio = None if selected is None or not reference["task_total"] else selected["task_total"]/reference["task_total"]
        ranks.append(dict(prior_multiplier=multiplier, joint_task_choice=chosen,
            finite_parameter_choice=select_min(group, "finite_parameter_trace"),
            data_only_parameter_choice=select_min(group, "parameter_data_only_trace"),
            local_task_ratio_to_80=ratio, failure_count=sum(r["failure"] is not None for r in group)))
    return records, ranks


def execute(job):
    meta, anchor, inputs, nominal = job
    records, ranks = audit_anchor(anchor, inputs, nominal)
    return [dict(meta, **r) for r in records], [dict(meta, **r) for r in ranks]


def summarize(rows, ranks):
    if len(rows) != 360 or len(ranks) != 120:
        raise ValueError("complete registered audit grid required")
    expected = {(s, c, t, f, p) for s in (108200, 108201) for c in CASES for t in STARTS for f in FREQUENCIES for p in MULTIPLIERS}
    if {(r["seed"], r["scenario"], r["start_s"], r["frequency_hz"], r["prior_multiplier"]) for r in rows} != expected:
        raise ValueError("duplicate, missing or unregistered audit cell")
    if {(r["seed"], r["scenario"], r["start_s"], r["prior_multiplier"]) for r in ranks} != {k[:3]+(k[4],) for k in expected}:
        raise ValueError("registered complete ranking grid required")
    usable = [r for r in ranks if r["failure_count"] == 0]
    by_prior = []
    for multiplier in MULTIPLIERS:
        group = [r for r in usable if r["prior_multiplier"] == multiplier]
        by_prior.append(dict(prior_multiplier=multiplier, complete_rankings=len(group),
            joint_vs_data_only_changed=sum(r["joint_task_choice"] != r["data_only_parameter_choice"] for r in group),
            joint_vs_finite_parameter_changed=sum(r["joint_task_choice"] != r["finite_parameter_choice"] for r in group),
            choice_80=sum(r["joint_task_choice"] == 80 for r in group),
            local_task_ratio_mean=float(np.mean([r["local_task_ratio_to_80"] for r in group])) if group else None))
    flips = 0
    for seed in (108200, 108201):
        for case in CASES:
            for start in STARTS:
                choices = [r["joint_task_choice"] for r in ranks if (r["seed"], r["scenario"], r["start_s"]) == (seed, case, start)]
                flips += int(None not in choices and len(set(choices)) > 1)
    return dict(scores=len(rows), rankings=len(ranks), failed_cells=sum(r["failure"] is not None for r in rows),
        prior_sensitive_anchors=flips, by_prior=by_prior,
        replay_cells_above_research_current_criterion=sum(r["replay_peak_current_a"] is not None and r["replay_peak_current_a"] > 1.35 for r in rows),
        future_task_cells_above_research_current_criterion=sum(r["common_future_peak_current_a"] is not None and r["common_future_peak_current_a"] > 1.35 for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/"results.json").exists():
        parser.error("positive workers, never overwrite evidence")
    source = args.source/"results.json"
    if hashlib.sha256(source.read_bytes()).hexdigest() != RAW_SHA:
        raise RuntimeError("registered training source changed")
    raw = json.loads(source.read_text(encoding="utf-8"))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in raw["source_sha256"].items()):
        raise RuntimeError("frozen dependencies changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE, nominal_motor
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != raw["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    root = Path(__file__).resolve().parents[1]
    relatives = ("tools/audit_joint_task_information.py", "control/joint_current_task_information.py",
        "control/leakage_adaptive_induction_ekf.py", "control/current_only_induction_ekf.py",
        "control/four_parameter_current_information.py", "docs/joint_task_information_protocol.md")
    hashes = {str(root/p): hashlib.sha256((root/p).read_bytes()).hexdigest() for p in relatives}
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in raw["rows"]}
    jobs = []
    for s in (108200, 108201):
        for c in CASES:
            histories = {}
            for f in FREQUENCIES:
                row = lookup[(s, c, f"fixed{f}")]
                if row["failure"] is not None or row["completed_steps"] != 25000:
                    raise ValueError("all frozen reference cells must be complete")
                histories[f] = index_histories(row["estimated_information_histories"])
            for start in STARTS:
                step = round(start/.0001)
                ref = histories[80][step]
                anchor = {k: ref[k] for k in ("estimated_anchor", "measurement_covariance", "dt_s", "accepted_post_step_mask")}
                jobs.append((dict(seed=s, scenario=c, start_s=start), anchor,
                    {f: histories[f][step]["commands"] for f in FREQUENCIES}, nominal))
    rows, ranks = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for cells, ranking in pool.map(execute, jobs):
            rows.extend(cells)
            ranks.extend(ranking)
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items()):
        raise RuntimeError("audit sources changed during run")
    result = dict(rows=rows, rankings=ranks, summary=summarize(rows, ranks), runtime_s=time.perf_counter()-started,
        raw_sha256=RAW_SHA, source_sha256=hashes, bundle_sha256=raw["bundle_sha256"],
        fresh_motor_trials=0, new_seed_clusters=0, final_holdout_opened=False,
        control_gain_claim=False, statistically_confirmed=False, novelty_claim=False, hardware_claim=False,
        stage="joint task known-input prerequisite audit",
        settings=dict(dt_s=.0001, history_steps=400, future_steps=200, prior_standard_deviations=STD.tolist(),
            prior_multipliers=list(MULTIPLIERS), frequency_hz=list(FREQUENCIES), speed_scale=1., flux_scale=.02),
        contract="COMMON estimated anchor, mask, finite prior and held-input speed/flux task; no feedback/PI/observer-correction derivatives, no actual states")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    for name, values in (("scores", rows), ("rankings", ranks)):
        with (args.out/(name+".csv")).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)
    print(json.dumps(dict(summary=result["summary"], runtime_s=result["runtime_s"])))


if __name__ == "__main__":
    main()

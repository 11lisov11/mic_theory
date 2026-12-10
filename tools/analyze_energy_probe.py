"""Paired frozen probe-estimation evidence and model-only observability checks."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from control.current_residual_evidence import temporal_whiten
from control.energy_probe_design import candidates, design, select_design
from tools.study_energy_probe import cases, make_case, choose_fixed, DEFAULT_BUNDLE


METHODS = ("selected_fixed", "adaptive", "passive")


def summarize(rows):
    energized = [r for r in rows if r["energized"]]
    phase_mse = float(np.mean([r["flux_phase_error_rad"]**2 for r in energized])) if energized else None
    return dict(trials=len(rows), normalized_loss=float(np.mean([r["normalized_loss"] for r in energized])) if energized else None,
                speed_rmse_rad_s=float(np.sqrt(np.mean([r["speed_error_rad_s"]**2 for r in rows]))),
                flux_phase_rmse_rad=float(np.sqrt(phase_mse)) if phase_mse is not None else None,
                phase_coverage95=float(np.mean([abs(r["flux_phase_error_rad"]) <= 1.96*.1*np.sqrt(r["phase_variance"]) for r in energized])) if energized else None,
                **{key: float(np.mean([r[key] for r in rows])) for key in (
                    "current_rms_a", "sampled_peak_a", "sampled_torque_sd_nm", "copper_energy_j", "torque_impulse_nms", "events")})


def paired(rows, baseline="selected_fixed"):
    values = {}
    for r in rows:
        if r["energized"] and r["method"] in ("adaptive", baseline):
            values.setdefault(r["seed"], {}).setdefault(r["method"], []).append(r["normalized_loss"])
    a = np.array([np.mean(values[s]["adaptive"]) for s in sorted(values)])
    b = np.array([np.mean(values[s][baseline]) for s in sorted(values)])
    samples = np.random.default_rng(99314).integers(0, len(a), (10000, len(a)))
    ci = np.quantile((a-b)[samples].mean(axis=1), [.025, .975]).tolist()
    return dict(candidate="adaptive", baseline=baseline, seed_clusters=len(a),
                candidate_loss=float(a.mean()), baseline_loss=float(b.mean()),
                difference=float((a-b).mean()), difference_interval=ci,
                relative_reduction_percent=float(100*(1-a.mean()/b.mean())),
                improvement_screen_passed=ci[1] < 0.)


def analyze(data):
    if data["failures"]:
        return dict(verdict="FAILED_TRIALS_NO_SUPERIORITY_CLAIM", failures=data["failures"])
    expected = {(s, c["name"], stratum, method) for s in range(data["seed_offset"], data["seed_offset"]+data["seeds"])
                for c in cases() for stratum in ("nominal_scale", "drift") for method in METHODS}
    rows = data["rows"]
    keys = [(r["seed"], r["case"], r["stratum"], r["method"]) for r in rows]
    if data["stage"] != "test" or data["seeds"] < 2 or len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("missing/duplicate confirmation trials or wrong stage")
    case_info = {c["name"]: c for c in cases()}
    for r in rows:
        if r["energized"] != (case_info[r["case"]]["flux"] > 0):
            raise ValueError("invalid energized mask")
        if (not np.isfinite(r["normalized_loss"]) or r["normalized_loss"] < 0
                or not np.isfinite(r["speed_error_rad_s"]) or not 0 < r["phase_variance"] <= 1.+1e-10):
            raise ValueError("invalid error/variance")
        phase = r["flux_phase_error_rad"]
        if (r["energized"] and (phase is None or not np.isfinite(phase))) or (not r["energized"] and phase is not None):
            raise ValueError("undefined phase must not be scored")
        loss = (r["speed_error_rad_s"]/2.)**2+((phase/.1)**2 if phase is not None else 0.)
        if not np.isclose(loss, r["normalized_loss"]):
            raise ValueError("inconsistent normalized loss")
        if r["events"] != (0 if r["method"] == "passive" else 8):
            raise ValueError("switching budget mismatch")
        if r["method"] == "selected_fixed" and r["plan"] != data["selected_fixed"][r["stratum"]]:
            raise ValueError("unfrozen baseline")
    primary = paired(rows)
    aggregate = [dict(method=m, **summarize([r for r in rows if r["method"] == m])) for m in METHODS]
    by_stratum = [dict(stratum=s, method=m, **summarize([r for r in rows if r["stratum"] == s and r["method"] == m]))
                  for s in ("nominal_scale", "drift") for m in METHODS]
    by_case = [dict(case=c["name"], method=m, **summarize([r for r in rows if r["case"] == c["name"] and r["method"] == m]))
               for c in cases() for m in METHODS]
    passive = paired(rows, "passive")
    verdict = "NO_CONFIRMED_SINGLE_WINDOW_GAIN"
    if primary["improvement_screen_passed"]:
        verdict = "SINGLE_WINDOW_GAIN" if passive["improvement_screen_passed"] else "MIXED_NO_CONFIRMED_PASSIVE_ADVANTAGE"
    return dict(primary=primary, aggregate=aggregate, by_stratum=by_stratum, by_case=by_case,
                exploratory_passive=passive, failures=[], verdict=verdict,
                seed_clusters=data["seeds"], paired_trials=len(rows)//3, decisions=len(rows),
                closed_loop_claim=False, novelty_claim=False)


def mechanism_diagnostics():
    result = []
    for c in cases():
        motor, anchor, covariance = make_case(c)
        best = select_design([design(anchor, motor, covariance, p) for p in candidates()])
        s = temporal_whiten(best["sensitivity"], covariance, 0.).reshape(-1, 9)
        u, values, _ = np.linalg.svd(s[:, 2:], full_matrices=False)
        cutoff = max(s.shape)*np.finfo(float).eps*values[0] if values.size else 0.
        rank = np.count_nonzero(values > cutoff)
        projected = s[:, :2]-u[:, :rank]@(u[:, :rank].T@s[:, :2])
        singular = np.linalg.svd(projected, compute_uv=False)
        result.append(dict(case=c["name"], finite_prior_target_risk=best["target_risk"],
                           flat_nuisance_conditional_singular_values=singular.tolist(),
                           mechanical_angle_information=0., phase_defined=c["flux"] > 0))
    return result


def write_report(result, directory, data):
    primary = result["primary"]
    lines = ["# Energy-based single-window probe confirmation", "", result["verdict"], "",
             f"{result['paired_trials']} paired scenarios, {result['decisions']} decisions; {result['seed_clusters']} seed clusters; no failures.",
             f"Frozen references: {data['selected_fixed']}.",
             f"Primary energized-state normalized loss: {primary['baseline_loss']:.8f} -> {primary['candidate_loss']:.8f}; relative reduction {primary['relative_reduction_percent']:.3f}%.",
             f"Paired difference CI95: {primary['difference_interval']}.", "",
             "| Stratum / method | Normalized loss | Flux-phase RMSE rad | Speed RMSE rad/s | Phase coverage95 | Current RMS A | Torque SD Nm | Copper energy J |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in result["by_stratum"]:
        lines.append(f"| {r['stratum']} / {r['method']} | {r['normalized_loss']:.6f} | {r['flux_phase_rmse_rad']:.6f} | "
                     f"{r['speed_rmse_rad_s']:.6f} | {r['phase_coverage95']:.4f} | {r['current_rms_a']:.6f} | "
                     f"{r['sampled_torque_sd_nm']:.6f} | {r['copper_energy_j']:.7f} |")
    lines += ["", "Flux phase is not shaft angle. Zero-flux phase is undefined and omitted from the primary endpoint.",
              f"Exploratory adaptive-minus-passive normalized loss: {result['exploratory_passive']['difference']:.8f}; CI95 {result['exploratory_passive']['difference_interval']}. A gain against the passive ablation is not confirmed.",
              "Flat-nuisance conditional singular values are local numerical diagnostics; finite priors may supply apparent information that data alone lack.",
              "Equal mean voltage/RMS-voltage budget/eight transitions do not establish torque-equivalent useful action. Passive comparison has zero transitions and is not a matched-cost baseline.",
              "Costs are sampled over a 350 us probe, not steady-state drive efficiency/THD or sensorless FOC performance.",
              "Synthetic anchors, positive log-perturbed generator parameters, shared constitutive law and ideal switching remain limitations.",
              "Saturation coefficients are unvalidated research parameters. No real AIR56 saturation map, deadtime, ADC blanking or embedded deadlines were validated.",
              "No new-law/novelty claim or physical commissioning authorization follows.", "",
              "## Provenance", "", json.dumps(result["provenance"], indent=2)]
    (directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def plot(result, directory, *, quiet_name="Zero-vector control"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(13, 5))
    for ax, key, title in zip(axes, ("flux_phase_rmse_rad", "speed_rmse_rad_s", "copper_energy_j"),
                              ("Rotor-flux phase RMSE (rad)", "Speed RMSE (rad/s)", "Copper energy per probe (J)")):
        for j, method in enumerate(METHODS):
            values = [next(r[key] for r in result["by_stratum"] if r["stratum"] == s and r["method"] == method)
                      for s in ("nominal_scale", "drift")]
            ax.bar(np.arange(2)+(j-1)*.25, values, width=.23, color=(".7", ".2", "1.")[j],
                   edgecolor="black", hatch="//" if method == "passive" else None,
                   label={"selected_fixed": "Fixed probing", "adaptive": "Adaptive probing", "passive": quiet_name}[method])
        ax.set_xticks([0, 1], ["Nominal-scale", "Drift"], fontsize=11)
        ax.set_title(title, fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=10)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(.5, .89), ncol=3, frameon=False, fontsize=10)
    fig.suptitle("Energy-based probing: single-window estimates, not drive performance", fontsize=13)
    fig.text(.5, .025, "100 paired seed clusters; initial speed prior SD=2 rad/s; phase prior SD=0.1 rad; ideal switching.", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .06, 1, .82))
    fig.savefig(directory/"confirmation.png", dpi=170)
    fig.savefig(directory/"confirmation.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    args = parser.parse_args()
    source = args.directory/"results.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    training = json.loads(args.selection.read_text(encoding="utf-8"))
    changed = [p for p, sha in data["source_sha256"].items() if hashlib.sha256(Path(p).read_bytes()).hexdigest() != sha]
    if (changed or training["source_sha256"] != data["source_sha256"] or training["stage"] != "train"
            or training["failures"] or training["selected_fixed"] != choose_fixed(training["rows"])[0]
            or training["selected_fixed"] != data["selected_fixed"]
            or hashlib.sha256(args.selection.read_bytes()).hexdigest() != data["training_sha256"]
            or hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != data["bundle_sha256"]):
        raise ValueError("source/input/frozen training mismatch")
    result = analyze(data)
    result["provenance"] = dict(source_input_match=True, training_match=True,
                               raw_results_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    if result["failures"]:
        (args.directory/"analysis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result))
        return
    result["mechanism_diagnostics"] = mechanism_diagnostics()
    (args.directory/"analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    for key in ("aggregate", "by_stratum", "by_case", "mechanism_diagnostics"):
        fields = sorted(set().union(*(r.keys() for r in result[key])))
        with (args.directory/f"{key}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(result[key])
    write_report(result, args.directory, data)
    plot(result, args.directory)
    print(json.dumps({k: result[k] for k in ("verdict", "primary", "aggregate", "by_stratum", "provenance")}, indent=2))


if __name__ == "__main__":
    main()

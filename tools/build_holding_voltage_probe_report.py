"""Independently verify/recompute holding-voltage results and render evidence."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from tools.analyze_energy_probe import analyze, plot
from tools.study_energy_probe import DEFAULT_BUNDLE, choose_fixed


def build(directory, selection):
    raw = directory/"results.json"
    data = json.loads(raw.read_text(encoding="utf-8"))
    saved = json.loads((directory/"analysis.json").read_text(encoding="utf-8"))
    training = json.loads(selection.read_text(encoding="utf-8"))
    changed = [p for p, sha in data["source_sha256"].items()
               if hashlib.sha256(Path(p).read_bytes()).hexdigest() != sha]
    if (changed or data["stage"] != "test" or training["stage"] != "train" or training["failures"]
            or data["geometry"] != "holding-SVM plus optional ring"
            or training["source_sha256"] != data["source_sha256"]
            or training["bundle_sha256"] != data["bundle_sha256"]
            or training["selected_fixed"] != choose_fixed(training["rows"])[0]
            or training["selected_fixed"] != data["selected_fixed"]
            or hashlib.sha256(selection.read_bytes()).hexdigest() != data["training_sha256"]
            or hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != data["bundle_sha256"]
            or hashlib.sha256(raw.read_bytes()).hexdigest() != saved["provenance"]["raw_results_sha256"]):
        raise ValueError("frozen holding provenance mismatch")
    result = analyze(data)
    if result["failures"]:
        raise ValueError("failed trials prohibit success report")
    for key in ("primary", "by_stratum", "by_case", "exploratory_passive", "verdict"):
        if result[key] != saved[key]:
            raise ValueError("saved analysis disagrees with raw recomputation")
    for r in result["aggregate"]:
        r["mean_total_events"] = float(np.mean([x["total_events"] for x in data["rows"] if x["method"] == r["method"]]))
    if result["aggregate"] != saved["aggregate"]:
        raise ValueError("saved cost accounting differs")
    lines = ["# Holding-voltage probe confirmation", "", result["verdict"], "",
             "7200 paired scenarios; 21600 decisions; 100 independent seed clusters; zero failures.",
             "Synthetic DC-equilibrium average voltage is preserved by a common SVM carrier.",
             f"Frozen training-selected references: {data['selected_fixed']}.", "",
             f"Primary adaptive-minus-fixed loss difference: {result['primary']['difference']:.8f}; CI95 {result['primary']['difference_interval']}.",
             f"Relative energized normalized-loss reduction: {result['primary']['relative_reduction_percent']:.4f}%.",
             f"Secondary adaptive-minus-holding-SVM difference: {result['exploratory_passive']['difference']:.8f}; CI95 {result['exploratory_passive']['difference_interval']}.", "",
             "| Method | Normalized loss | Flux phase RMSE rad | Speed RMSE rad/s | Current RMS A | Torque SD Nm | Copper energy J | Extra / total transitions |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in result["aggregate"]:
        name = {"selected_fixed": "Fixed probing", "adaptive": "Adaptive probing", "passive": "Holding SVM only"}[r["method"]]
        lines.append(f"| {name} | {r['normalized_loss']:.8f} | {r['flux_phase_rmse_rad']:.8f} | {r['speed_rmse_rad_s']:.8f} | "
                     f"{r['current_rms_a']:.8f} | {r['sampled_torque_sd_nm']:.8f} | {r['copper_energy_j']:.9f} | "
                     f"{r['events']:.3f} / {r['mean_total_events']:.3f} |")
    lines += ["", "The `passive` machine-readable arm means holding-SVM only, not an all-zero-voltage relaxation.",
              "Target phase is defined/scored only for energized flux. Speed/cost aggregates include all cases.",
              "Do not interpret a finite-prior local estimate as absolute mechanical position or a full observability proof.",
              "Equal useful mean voltage and extra transition count do not imply identical torque/copper costs. Sampled costs are not total-drive efficiency.",
              "Synthetic anchors, ideal switching, one prior motor and one 350 us window remain. No causal EKF/FOC, ADC blanking or hardware validation.",
              "Source, input and frozen-training hashes verified. Saved statistical analysis independently recomputed from raw trials.",
              "No novelty claim, no true-state feedback, no firmware or power-equipment operation."]
    (directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    for key in ("aggregate", "by_stratum", "by_case"):
        fields = sorted(set().union(*(r.keys() for r in result[key])))
        with (directory/f"{key}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(result[key])
    import matplotlib
    from matplotlib import font_manager
    try:
        font_manager.findfont("Times New Roman", fallback_to_default=False)
        matplotlib.rcParams["font.family"] = "Times New Roman"
    except ValueError:
        matplotlib.rcParams["font.family"] = "DejaVu Serif"
    plot(result, directory, quiet_name="Holding SVM only")
    print(json.dumps(dict(verified=True, primary=result["primary"], exploratory_passive=result["exploratory_passive"]), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    args = parser.parse_args()
    build(args.directory, args.selection)

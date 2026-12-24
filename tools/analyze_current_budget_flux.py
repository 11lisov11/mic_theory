"""Same preceding thresholds plus measured absolute-current envelope checks."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from tools import analyze_two_timescale_commissioning as kernel
from tools.study_current_budget_flux import METHODS, FREQUENCIES, DENSITIES, REFERENCE_LIMIT, ACTUAL_ENVELOPE


def analyze(result, nominal):
    if (result["stage"] != "exploratory current-budget flux commissioning" or
            result["settings"]["current_reference_limit_a"] != REFERENCE_LIMIT or
            result["settings"]["actual_current_envelope_a"] != ACTUAL_ENVELOPE):
        raise ValueError("registered common-current budget changed")
    for row in result["rows"]:
        if (row["current_reference_limit_a"] != REFERENCE_LIMIT or row["actual_current_envelope_a"] != ACTUAL_ENVELOPE
                or row["actual_current_envelope_violated"] != (row["peak_current_a"] > ACTUAL_ENVELOPE)):
            raise ValueError("current-envelope configuration or measured violation flag changed")
    dispatched = dict(result, stage="exploratory two-timescale commissioning")
    with patch.object(kernel, "METHODS", METHODS), patch.object(kernel, "FREQUENCIES", FREQUENCIES), \
         patch.object(kernel, "DENSITIES", DENSITIES):
        analysis = kernel.analyze(dispatched, nominal)
    analysis["registered_stage"] = result["stage"]
    selected_envelope_pass = all(not row["actual_current_envelope_violated"] for row in result["rows"]
        if row["method"] == analysis["training_selection"][row["scenario"]]["slow"])
    analysis["actual_envelope_selected_pass"] = selected_envelope_pass
    analysis["actual_envelope_breaches_all_cells"] = sum(row["actual_current_envelope_violated"] for row in result["rows"])
    analysis["practical_screen_pass"] = bool(analysis["practical_screen_pass"] and selected_envelope_pass)
    analysis["verdict"] = "TRAINING REQUIRED" if analysis["practical_screen_pass"] else "MIXED / NO PRESPECIFIED CONTROL PASS"
    return analysis


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    if not all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in result["source_sha256"].items()):
        raise RuntimeError("frozen sources changed")
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE, nominal_motor
    if hashlib.sha256(DEFAULT_BUNDLE.read_bytes()).hexdigest() != result["bundle_sha256"]:
        raise RuntimeError("bundle changed")
    analysis = analyze(result, nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8"))))
    analysis["provenance"] = dict(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_match=True, bundle_match=True,
        analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        screening_kernel_sha256=hashlib.sha256(Path(kernel.__file__).read_bytes()).hexdigest())
    (args.directory/"analysis.json").write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding="utf-8")
    with (args.directory/"aggregate.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(analysis["aggregates"][0]))
        writer.writeheader()
        writer.writerows(analysis["aggregates"])
    lines = ["# Common current-reference budget and flux commissioning", "", analysis["verdict"], "",
        f"{len(result['rows'])} trajectories, {analysis['seed_clusters']} paired seeds: training only.",
        "Every baseline/candidate uses1.25A reference limit; 1.35 A only flags a historical simulation comparison.", "",
        "| Case | Selected slow / strong no-slow | Dense MAE change % | Peak change % | Copper change % | Torque SD change % | Flux peak change % |",
        "|---|---|---:|---:|---:|---:|---:|"]
    for r in analysis["selected_slow_vs_strong_no_slow"]:
        values = [r["metrics"][k] for k in ("tracking_mae_rad_s", "peak_current_a", "copper_energy_j", "steady_torque_std_nm", "actual_flux_peak_wb")]
        changes = ["invalid" if v is None else f"{100*(v['ratio']-1):.2f}" for v in values]
        lines.append(f"| {r['case']} | {r['candidate']} / {r['reference']} | "+" | ".join(changes)+" |")
    lines += ["", f"Historical peak-marker counts (1.35 A) across allcells:{analysis['actual_envelope_breaches_all_cells']}; selected-candidate pass:{analysis['actual_envelope_selected_pass']}.",
        "All fixed cells/budgets/censoring/parameter errors are retained. No thresholds weakened, no historical files changed.",
        "Per-case training selections are not a deployed adaptive law. No holdout, statistical, novelty, angle or hardware claim."]
    (args.directory/"results_report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    kernel.plot(analysis, args.directory)
    print(json.dumps(dict(selection=analysis["training_selection"], practical_screen_pass=analysis["practical_screen_pass"],
        measured_envelope_breaches=analysis["actual_envelope_breaches_all_cells"], provenance=analysis["provenance"])))


if __name__ == "__main__":
    main()

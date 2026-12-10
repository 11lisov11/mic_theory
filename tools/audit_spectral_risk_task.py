"""Counterfactual score audit ONLY: no counterfactual plant/control claim."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from control.fixed_task_spectral_commissioning import choose_fixed_task


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    path = args.directory/"results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for trial in result["rows"]:
        if trial["spectral_mode"] != "adaptive_command":
            continue
        for d in trial["spectral_decisions"]:
            selected, counterfactual = choose_fixed_task(d["candidates"])
            actual = next(r for r in counterfactual if r["frequency_hz"] == d["selected_frequency_hz"])
            reference = next(r for r in counterfactual if r["frequency_hz"] == 80)
            rows.append(dict(seed=trial["seed"], scenario=trial["scenario"], time_s=d["time_s"],
                selected_original=d["selected_frequency_hz"], selected_common_task=selected,
                original_risk_ratio=actual["command_risk_v2"]/max(reference["command_risk_v2"], 1e-30),
                common_task_risk_ratio=actual["fixed_task_risk_v2"]/max(reference["fixed_task_risk_v2"], 1e-30),
                selected_map_norm_v2=float(np.sum(np.array(actual["command_map"])**2)),
                reference_map_norm_v2=float(np.sum(np.array(reference["command_map"])**2))))
    summary = dict(decisions=len(rows), choices_changed=sum(r["selected_original"] != r["selected_common_task"] for r in rows),
        own_risk_better_but_same_task_worse=sum(r["original_risk_ratio"] < 1.-1e-10 and
            r["common_task_risk_ratio"] > 1.+1e-10 for r in rows),
        common_task_80_choices=sum(r["selected_common_task"] == 80 for r in rows),
        raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        audit_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        contract="same ESTIMATED recorded anchors/plans re-scored; no counterfactual drive trajectory or gain asserted")
    (args.directory/"task_risk_audit.json").write_text(json.dumps(dict(summary=summary, rows=rows), indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

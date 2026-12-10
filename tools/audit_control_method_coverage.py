"""Inventory control families and potential state-feedback interfaces, not proofs."""

import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {
    "scalar_vf": ("control/scalar_vf.py",),
    "foc_current_pi": ("control/vector_foc.py", "control/foc_svm_key_baseline.py", "control/current_only_speed_foc.py"),
    "deadbeat_current": ("control/deadbeat_current_baseline.py",),
    "dtc_hysteresis": ("control/dtc_baseline.py",),
    "dtc_voltage_reference": ("control/dtc_svm_baseline.py",),
    "fcs_mpc": ("control/fcs_mpc_baseline.py", "control/safe_neural_horizon_pwm.py"),
    "continuous_mpc": (),
    "sliding_mode_super_twisting": (),
    "adrc_disturbance_observer": (),
    "backstepping_passivity": (),
    "h_infinity_robust": (),
    "model_free_ultralocal": (),
    "neural_policy": ("control/safe_neural_horizon_pwm.py", "control/protected_ai_pwm_h1_baseline.py"),
    "adaptive_flux_loss_control": ("control/lmc_foc.py", "control/esc_foc.py", "control/aff_foc.py"),
    "information_seeking_probing": ("control/info_optimal_coded_pwm.py", "control/active_belief_rotor_observer.py"),
}


def inspect_file(path):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    interfaces = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in ("step", "command", "correct"):
            args = [arg.arg for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)]
            flags = sorted(set(args) & {"measured_state", "load_torque_nm", "omega_m", "torque_e", "theta_mech"})
            if flags:
                interfaces.append({"function": node.name, "line": node.lineno, "requires_contract_audit": flags})
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "interfaces": interfaces}


def build():
    result = {"scope": "finite repository-backed family inventory, not all possible controls worldwide",
              "warning": "interfaces can accept estimated quantities; flags are not proof of oracle leakage",
              "families": []}
    for family, names in FAMILIES.items():
        files = [inspect_file(ROOT/name) for name in names if (ROOT/name).exists()]
        status = ("partial_current_only_averaged_voltage_validation" if family == "foc_current_pi"
                  else "repository_implementation_requires_common_benchmark" if files
                  else "not_implemented_in_current_only_track")
        result["families"].append({"family": family, "status": status,
                                   "files": files})
    output = ROOT/"experiments/control_method_coverage"
    output.mkdir(parents=True, exist_ok=True)
    (output/"inventory.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    lines = ["# Control method coverage", "", result["scope"], "", result["warning"], "",
             "| Family | Repository implementation | Common current-only validation |",
             "|---|---|---|"]
    for row in result["families"]:
        names = ", ".join(Path(f["path"]).name for f in row["files"]) or "Not implemented"
        status = "Only current_only_speed_foc: averaged-voltage speed-loop/stress holdouts; not all FOC modules" if row["family"] == "foc_current_pi" else "Not certified by this inventory"
        lines.append(f"| {row['family']} | {names} | {status} |")
    lines += ["", "## Integration Rules", "",
              "A common observer supplies estimated speed/flux/load to each controller. Never pass actual plant state as measured feedback. A signature accepting measured_state is compatible with an estimated-state adapter, but historical results cannot automatically be relabelled sensorless.",
              "Nearest-vector DTC/FOC modules are not continuous SVM waveforms. Gate-level and averaged-voltage methods require separate, explicitly matched comparisons.",
              "Open-loop V/f is a startup/control baseline, not proof of accurate shaft-speed tracking under unknown load.",
              "Progress means executable trials with common seeds, limits, sampling and tuning budgets, not adding method names to this table.", "",
              "## Evaluation Axes", "",
              "Startup; standstill/very low speed; steady load; load steps; acceleration; reversal; field weakening; Rs/Rr/Lm mismatch; drift; saturation; bus variation; delays; ADC noise/quantization/outliers/dropouts; sensor degradation; computational deadline; switching/current/torque/loss tradeoffs.",
              "For each finite experiment freeze the methods/settings and train/test cohorts. Some cross-products are incompatible and must be rejected rather than counted as completed experiments."]
    (output/"coverage.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps({"families": len(FAMILIES), "with_repository_sources": sum(bool(r["files"]) for r in result["families"])}))


if __name__ == "__main__":
    build()

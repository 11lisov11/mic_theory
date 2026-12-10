# Registered follow-up: one common control-risk target

2026-10-06 AFTER pilot108200--108201, BEFORE new108202--108203. The previous
candidate-dependent endpoint G allowed selecting an easier local task instead
of improving uncertainty on the same task. This mechanism is a HYPOTHESIS;
offline re-scoring recorded estimated plans is not a counterfactual control test.

Four arms fixed80/adaptive_information/adaptive_command/adaptive_common_command
x4cases x2new common seeds =32full2.5s trajectories. No other settings/gains/
budgets/constraints changed. Keep frozen previous module and raw evidence.
Common-task arm uses the SAME G80 map to score each F candidate via
trace(G80 (I+F_candidate)^-1 G80^T). No case oracle/true angle/state/parameters.
All3frequencies previewed causally with current held reference and estimated
postfilter voltages; same complete100ms/5%zero-mean/RMS blocks; no fastburst.
Exact ties prefer80Hz. Missing80Hz task forecast => supervisor stop, NOT a
post-hoc substitute target; preserve all failed plans BEFORE selection. A new
version fixes the prior module's all-failed-plan diagnostic gap, without
changing previous successful trajectories or frozen source hashes.

Primary>=20%mean speed-MAE reduction against fixed80 in BOTH degraded cases;
nominal<=10%deterioration and unchanged late/current/copper/torque/flux costs,
zero1.35A/2.8A/infeasibility/numerical/clipping. Report score-task ablation against
original adaptive_command and information-only arm. ALLfailures retained.
This is a new TWO-SEED training pilot, NOT confirmation/novelty or population
safety. Never tune on107202--107209 or open110200--110219 to rescue results.

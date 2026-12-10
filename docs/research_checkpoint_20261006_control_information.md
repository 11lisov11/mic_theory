# Research checkpoint: nuisance-projected command-relevant parameter information

Read `docs/control_relevant_information_research.md` and the previous checkpoint
`docs/research_checkpoint_20261006_parameter_adaptive_speed.md` for cumulative
results. Do not repeat old holdout tuning or change frozen algorithms in place.

New isolated foundation: analytic current tangents for initial state6/log-Rs,Rr,Lm/
voltage biases2/current offsets2; data-only flat-nuisance projection; cloned FOC
command sensitivity; post-projection unit-parameter-prior voltage variance proxy.
All13 tangents checked by finite differences. Rotation/reparameterization/noise/
extra-nuisance invariance and zero-excitation checks pass.

36 deterministic synthetic-anchor cases; no new Monte Carlo confirmation seeds.
At150rad/s40ms ordinary voltage, weakest information1.19303 assuming known biases
falls to.00728238 with unknown biases(~164times). At3rad/s all tested40ms weak
eigenvalues<.005. Probes have equal energy/zero mean, but increase current and
are NOT torque-equivalent gate-level PWM. Do not call local proxy reduction a
real drive gain, global identifiability theorem or scientific novelty.

Files: `control/control_relevant_parameter_information.py`,
`tools/audit_control_relevant_information.py`, two test modules and frozen
`docs/control_relevant_information_protocol.md`; SHA-tagged artifacts in
`experiments/control_relevant_information/local_audit_20261006/`.
Expanded focused regression138passed; all audit source/input SHA256 values match.

Next: causal direction-projected adaptation/excitation with strong direct/joint
adaptive references, equal physical budgets, independent frozen seeds/motors,
calibrated uncertainty, sensor/converter bias and nonlinear saturation. Old
97200--97219 is consumed.98200/99200 were checked unused at this checkpoint,
but recheck global seed ledger before reserving or running them.

Preserve dirty config/env.py, control/scalar_vf.py, mic_ai/core/env.py and ident
changes. No firmware/hardware/commit/push/automation changes this turn.

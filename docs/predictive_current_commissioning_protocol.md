# Frozen pilot protocol: common estimated-current projection

Registered 2026-10-06 BEFORE trials. Hypothesis: the transient-current gap can be
reduced by an estimated-current voltage projection, while preserving useful
spectral commissioning effects. This is a safety/control ablation, NOT a claim
of a novel law, calibrated uncertainty, physical protection or MCU feasibility.

Training seeds107200--107201 (range107200--107209 reserved); checked unused.
Confirmation110200--110219 and99200--99219 remain unopened. Common physical
seeds/noise/load across every arm. All four frozen cases; duration2.5s/100us.
2fast profiles none/ramp100ms x4slow frequencies0/10/40/80Hz x2projection arms
off/on x4cases x2seeds =128 trajectories. SAME5% finite flux-reference budget,
joint10 observer/RsQ1e-5, torque.6Nm, current reference1.25A for ALL arms.
Projection-on predicted norm1.25A; measured extra research envelope1.35A.
The off arm is strong unfiltered FOC with identical iq-limiting anti-windup,
not an obsolete weak observer. Within-arm no-slow includes both fast profiles.

Parent current-loop anti-windup plus additional dq back-calculation for the
final voltage correction. Both arms prohibit outward speed integration when
estimated iq-reference torque is unavailable; on arm additionally prohibits
outward integration when projected q voltage is reduced. No state/parameter/
covariance/Q freeze. The projection uses only current-derived estimates,
estimated motor, known bus and raw requested voltage. It assumes frozen-speed
electrical ZOH and estimated converter drop. SLSQP is rechecked; an infeasible
result terminates the simulated trajectory and remains a reported failure.
No infeasible fallback may be applied to the plant. Host timing is diagnostic,
NOT10kHz MCU capability. No power equipment, firmware or true shaft angle.

Record EVERY cell, dense actual peak and number of>1.35A steps, copper proxy,
steady torque SD, speed dense/lateMAE, actual flux peak, projection/solver stats,
and one-step predicted-current residual RMS/max (actual current EVALUATION ONLY).
Prediction is not declared a safety guarantee even if the observed pilot is clean.
Compare candidate/no-slow within each arm and samecell on/off: four cases,
common seed pairs; failures/infeasibility never dropped. Cost thresholds remain
peak<=+5%,copper<=+1%,torqueSD<=+10%,actualflux<=+5%,lateMAE<=+5%, no2.8A/
1.35A breach, clipping or numericalfailure. Primary meaningful benefit remains
>=20%denseMAE reduction BOTH drift/composite, nominal<=+10%; per-case training
lookup is NOT an operational controller or statistical confirmation.

Freeze sources/hash before launch; retain raw traces. Do not select a safety
budget after seeing actual peaks, weaken thresholds, or tune on confirmation.

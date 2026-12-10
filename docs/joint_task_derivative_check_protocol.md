# Registered independent derivative check after the joint replay audit

2026-10-06 BEFORE this additional check. Reuse ALL40 fixed80 estimated anchors
from frozen first spectral training pilot108200--108201. No new motor trials,
holdout, gain or controller selection. Check the future20ms speed/flux task
after its full40ms observed-input prefix against central finite differences
of the structurally independent current-flux RK4 implementation.

Use the exact same estimated motor log mapping, initial states/load and recorded
input prefix; hold its last voltage for200further100us steps, as already audited.
No true motor/speed/angle fields enter. Independent-plant numerical current guard
is1000A ONLY for these diagnostic replays, not a physical/control envelope.
It must not clip the unsafe held-input counterfactual before its derivative check.

Perturb every coordinate by1e-5 times its registered physical prior standard
deviation:14 directions, two signs. Compare normalized speed/flux task tangents
over ALL200future steps. Current-offset directions are physically absent in
the known-input task and should give exactly zero. Keep all failed checks.
Tolerance: absolute error <=5e-5*(1+max absolute scaled analytic derivative),
per coordinate. Also check unperturbed future state agreement <=1e-8 absolute
plus1e-9 relative. These are numerical tolerances, not state-error guarantees.

Report40anchors/560direction checks, worst absolute normalized derivative error
and worst error/tolerance ratio. Never interpret derivative agreement as
calibration of the assumed covariance, current-only feedback validity or a
physical motor result. Do not change frozen sensitivity code or audit evidence.

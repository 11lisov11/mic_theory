# Frozen holding-voltage probe follow-up

Recorded after zero-mean probe confirmation 89200--89299. Those seeds are
consumed. New train 90200--90219 and untouched test 91200--91299; no reuse.
All 36 cases, two strata, latent priors, noise, prediction and scoring remain
as in docs/energy_probe_protocol.md. The voltage history alone changes.

Each 350 us packet contains a common 210 us SVM carrier then a 140 us ring:
zero 10 us, six active vectors 20 us each, zero 10 us. Carrier active dwells
are solved so packet-average voltage equals Rs * estimated initial current,
the voltage holding the synthetic nominal zero-speed DC equilibrium. Adjacent
vectors come from the existing two-level inverter, with zero-vector symmetry.
Long carrier dwells are divided into <=50 us sampling/integration segments.
All compared methods share identical sample times and carrier voltage history.

Each of twelve active orders has exactly the same mean voltage, RMS-voltage
integral and eight additional leg transitions. Quiet reference retains carrier
and all sample times but replaces ring voltages with zero: ordinary holding SVM
without extra probe events. Total carrier events are also reported; `events`
in the reused analyzer means additional probe events (8 or 0), not total events.
Equal voltage budget does not establish equal torque/copper cost.

Adaptive plan minimizes the same frozen worst-rho prior covariance trace;
there is no new fitting. Strong fixed order is selected among twelve on the
new 20-seed training cohort separately for each stratum, before test generation.
Primary: adaptive vs selected fixed normalized energized target loss, common
100 seed clusters, 10000 paired resamples, CI95, bootstrap seed 99314. Quiet-SVM
comparison and costs are secondary. Any failures suppress superiority claims.

This controls the earlier zero-voltage-relaxation confound; it is still a
single synthetic-anchor window, not causal EKF/FOC or measured AIR56 saturation.
No model changes, true-state feedback, firmware or hardware commands.

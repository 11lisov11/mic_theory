# Local control-relevant identifiability audit, frozen 2026-10-06

The last confidence-blended controller did not beat direct adaptive FOC.
Its covariance contraction does not distinguish a physically identified
parameter from state/sensor/converter confounding. Test that mechanism BEFORE
making a new coupled adaptation/excitation rule.

Nine-state log-Rs/Rr/Lm model. Propagate analytical initial state/parameter and
constant two-axis voltage-bias tangents through RK4; measured-current offsets
add two constant measurement columns. Nuisance projection removes all initial
states, current offsets and voltage biases. Whitening uses declared independent
anisotropic Gaussian R. Rank tolerance1e-10 after nuisance-column normalization.
No inverse regularization may supply data information absent from the projected
matrix. A unit normalized target prior enters only the residual-uncertainty proxy.

36 deterministic cases: speeds0/3/150rad/s, horizons2/10/40ms, ordinary estimated
rotating averaged voltage and three fixed zero-mean16V plans (one axis, paired
axes, cyclic axes). All added plans have equal sum-square voltage budget; they
are NOT torque-equivalent or legal gate-level switching protocols. Predicted
current peak/probe energy must be reported, not silently ignored.

Estimated anchor: rotor flux.35Wb, synthetic current/load.3Nm, steady synchronous
rotation calculated from estimated state; not a live causal EKF anchor and not
a measured AIR56 model. This is a local diagnostic, not a statistical control
superiority trial. No fresh holdout motor-control seeds are consumed.

Compute instantaneous FOC voltage sensitivity to normalized log parameters via
central differences on cloned controller state. Conditional parameter posterior
maps through this sensitivity to a voltage-variance proxy. Neither eigenvalues
nor variance reduction prove practical speed gain, bounded error, novelty or
global observability. Future controller work must use new seed cohorts and
strong direct/joint adaptive references, not tune on97200--97219.

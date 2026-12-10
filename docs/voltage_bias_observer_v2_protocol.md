# Registered adapter repair; unchanged observer ablation

2026-10-06 BEFORE v2 outcomes. Preserve the first experiment and ALL its failures.
The first adapter promotes captured x/P/Q10 to12 at controller construction, but
TimestampedCurrentObserver has already stored its time0 prior with10 dimensions.
First delayed correction then rewinds to10 and breaks Joseph12 update. ALL
new-arm delayed points fail on shape mismatch; these are implementation failures,
not a physical instability, successful current limiting or negative motor result.

V2 promotes the captured posterior BEFORE creating the replay ring. No new
observer equations, parameters, nuisance priors, physical uncertainties, controls,
samples, delay, speed, excitation, gates or seeds. Same16anchors x3arms x29points,
same independent192direction derivative prerequisite and baseline identity.
Add regression tests with actual delayed corrections in BOTH new arms, including
incomplete sample masks, and verify12D priors after rewind. Masking ALL currents
cannot detect this interface bug; retain that anti-oracle test too.

The earlier runner sets branch_changed=False only as an unused compatibility
placeholder for the old aggregation API; that is NOT measured branch stability.
V2 removes these unused per-point/summary fields from outputs. Branch statistics
are NOT collected in this ablation and must not be reported as zero.

All diagnostic gates and limitations from voltage_bias_observer_protocol.md
remain unchanged. Preserve both v1 and v2 sources/raw artifacts/manifests.
Zero failures in v2 would mean numerical completion, not statistical gain.

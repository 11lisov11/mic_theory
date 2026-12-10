# Research checkpoint: finite commissioning and equal Rs-density baselines

Read `leakage_commissioning_research.md`. This supersedes checkpoint
`research_checkpoint_20261006_probe_leakage.md`; preserve old frozen evidence.

This turn112full2.5s trials/2.8million live100us steps, no numerical failures,
2.8A breaches or clipping;217focused tests passed, JUnit in density pilot.
Both PNG/SVG figures viewed clean, all source/input hashes match. No hardware,
firmware, gitpush or automation mutations. Preserve unrelated dirty scalar,
configuration,ident changes and old .tmp_pytest deletions.

New control/leakage_commissioning_burst.py schedules100ms4V fixed d-axis words
without freezing any mean/P/Q/gain or moving250ms FOC torque enable. Profiles:
none,continuous,preflux50ms,ramp250ms,late800ms,posterior/deadline. Trigger is a
HEURISTIC using estimated logLeak variance/flux/current, no truth inputs.
48pilot trials102200--102201 CONSUMED. All short budgets1.6V2s vscontinuous36V2s
(-95.56% INPUT NORM, not electrical energy). Composite ramp leakage14.015%->.972%,
late sampledMAE-8.49%, but drift ramp lateMAE+25.63%; no profile passes BOTHcases.
All posterior bursts began60ms. Slow recoveries censored. Two seeds only.
Evidence experiments/leakage_commissioning/pilot_20261006,
rawSHA3a826a6c5054dca143cb37736a52383d45c10c63d92e63ce0f290f4c84cd7fbe.

NEW separate Rs variance-rate grid1e-5,1e-3,1e-2,1e-1 for BOTHnone/ramp100ms:
64trials103200--103201 CONSUMED. Best eligible per-case no_probe and burst
selected on TRAINING only; burst denseMAEchanges+.33%,+3.28%,+9.19%,-.04% for
nominal/drift/composite/slow. Strong calibrated baselines: no new input-policywin.
At drift Q1e-3, Rsfit20.97%->1.34% but speedMAE1.5881->2.3632 (worse).
Evidence experiments/commissioning_rs_density/pilot_20261006,
rawSHA63ba708674b4dd80400045574d06782e1422b2341a11b19b5a4ed03b5544cb56.

New parameter-band audit: actual targets in EVALUATION ONLY; nominalGaussian
1.96SD inclusion per SEED, not independent correlated timepoints. Composite
late logLeak inclusion none0%,preflux4.38%,posterior50% (paths0%/100%),ramp100%.
This is descriptive, NOT95%calibration proof. Outputs parameter_coverage_audit.*
beside timing pilot. Identification and actual control gains remain separate.

Next: new isolated protocol for two-timescale excitation: short fast leakage
burst plus SMALL slow flux-reference modulation for slowRr/Lm directions;
strong fixed/no-modulation references, fair declared flux/current/energy budgets,
four-target data-only nuisance information AND actual control/ripple/loss tests.
Do not assume observability or improvement. Not implemented yet. Recheck/reserve
fresh seed range BEFORE experimentation; unused102202--9,103202--9 are training.
Untouched110200--110219 remains LOCKED; don't open to rescue failed pilots.
Earlier100202/101202 also unused.97200 consumed;99200 previously reserved.

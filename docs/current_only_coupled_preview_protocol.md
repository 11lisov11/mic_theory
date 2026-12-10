# Registered coupled-preview prerequisite

2026-10-06 BEFORE snapshot recapture/preview runs. Previous known-input task
omitted feedback and exceeded a research current criterion. Replace that
future with the FROZEN current-only EKF, timestamp correction/replay, projected
FOC, current/speed PI and antiwindup. No new live selector/firmware or gain claim.

Replay ONLY8 old fixed80 training trajectories108200--108201 x4cases using
unchanged source/physics/seeds. Capture estimated observer x10/P10/R/Q, nominal
prior motor, PI memory/config, held commanded speed/bus/time at.35 and.8s.
Capture AFTER the baseline's current correction, before controller command.
Check replay tracking/copper/peak against old fixed80 cells, not just success.
No actual motor, speed, load, angle or physical trace goes into snapshots.

Future hypothetical physical state6 and four motor logs start at the estimated
anchor plus14perturbations; constant voltage bias2 and measured-current offset2
are separate. Controller gets ONLY the copied observer.x[:6] and its estimated
motor. It never gets hypothetical shaft speed/flux/parameters directly.
Clone real observer covariance and PI memory; recompute final voltage projection
every100us at the CURRENT estimated state. Generate only hypothetical currents,
with original indices and delay0 for nominal/drift,3 for composite/slow.
Zero-delay sample0 is already represented in the captured posterior and is
not corrected twice. Delayed pre-horizon pending samples are unavailable and
omitted; this warmup approximation MUST be reported, not called full fidelity.

For16snapshots compare full100ms whole-cycle10/40/80 futures at equal5%mean/RMS
flux-reference budget, point-model and one COMMON Gaussian-noise/dropout
realization per snapshot. Recorded covariance, future RNGseed=oldseed+310000+
startstep; dropout.005 ONLY for delayed previews. No quantization/impulses/
parameter drift/process-noise draws in this prerequisite. All failures retained.
Hypothetical current>1.35A is a diagnostic violation, not hardware validation.

For each snapshot check80Hz20ms speed/flux task sensitivities to ALL14 latent
perturbations using paired central steps1e-4 and5e-5 times registeredSTD from
joint task protocol. No feedback uncertainty receives perfect-state samples.
Report branch changes in current projection, speed antiwindup, parameter bounds
and robust NIS downweighting. Convergence tolerance .005*(1+max scaled map).
A changed branch OR poor convergence rejects that local covariance map;
do not hide it by relaxing tolerances after seeing results.20ms derivatives
do not claim complete-period input equivalence. No accepted risk optimizer yet.

Scores do NOT measure actual control improvement; no new seeds/holdout consumed.
Next: branch-aware finite-belief risk/feasibility if local maps fail; fresh
registered controller comparisons only after prerequisite validation.

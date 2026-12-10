# Why a four-parameter voltage-risk score cannot certify speed tracking

This is a local linear-algebra observation, NOT a novelty claim, a proof about
the AIR56B2 closed loop, or an explanation already verified for its trajectories.
It motivates a testable replacement for the rejected parameter-only objective.

Let z be four normalized parameter perturbations. For a locally fixed estimated
state and controller integrators, the final two-axis voltage perturbation is
du=Gz, G in R^(2x4). With posterior proxy P=(I+F)^-1, F positive semidefinite,
the proposed score is R_u=tr(G P G^T). Holding G common across candidates fixes
the moving-task problem, but does not make R_u a speed-error risk.

Since rank(G)<=2, its nullspace has dimension at least two. A task derivative h
in that nullspace can have large uncertainty without increasing R_u. In a drive,
future speed/flux sensitivity may involve such directions; whether it actually
does at a particular estimated trajectory must be computed, not assumed.

Concrete valid counterexample: G selects coordinates1 and2; h selects coordinate3.
F_A=diag(99,99,0,0), F_B=diag(9,9,9,9). Then
P_A=diag(.01,.01,1,1), P_B=.1I. Both are valid positive-definite local posteriors
under the same unit prior and positive-semidefinite information matrices.
R_u(A)=.02, R_u(B)=.2: the voltage-risk selector prefers A by a factor10.
But h P_A h^T=1 versus h P_B h^T=.1: the other-task variance is TEN TIMES worse.
Also tr(P_A)=2.02 versus tr(P_B)=.4. This refutes a universal implication from
smaller R_u to smaller variance for every other task, even with a common G.
It does not establish that this exact F/G/h occurs in the motor experiments.

The omission is broader than rank alone. The current proxy eliminates initial
state/load as data-only nuisance directions, then computes G while holding the
endpoint estimated state and PI integrators fixed. It omits their uncertain
coupling into future tracking. The forecast also holds the current speed
reference, uses a point motor and assumes future samples available. Thus the
word Bayesian here means only a LOCAL normalized-prior risk surrogate, not a
calibrated posterior for the operating drive.

Next preregistered experiment should include estimated initial state, speed,
flux, load and parameter uncertainty in a common future tracking task and
propagate the closed-loop/current-projection dynamics, with fixed80 as the
reference. Add a worst-case regret gate and budget for adaptive computation;
test whether that richer task changes ranking BEFORE claiming control gain.
Use only current-derived estimates and known voltage; physical states remain
evaluation-only. Do not adopt a case-specific switch after seeing labels.

Reproduce the synthetic check with
`python -m tools.verify_voltage_risk_counterexample --out PATH_TO_NEW_JSON`.
Matrix artifact: experiments/conditional_spectral_commissioning/voltage_risk_counterexample_20261006.json.
It is distinct from the80 full motor trials and their simulated current limits.

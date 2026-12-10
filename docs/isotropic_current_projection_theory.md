# Estimated-current constraint: conditional geometry and limits

2026-10-06. Companion to `predictive_current_commissioning_protocol.md`.
Not a theorem of physical current safety, closed-loop stability, shaft-angle
observability or scientific novelty. No hardware was operated.

## Affine prediction and the actual-current gap

For a frozen ESTIMATED speed/motor over one known interval, the linear
electrical subsystem has exact ZOH prediction

`i_hat_next = c + M u`.

The estimated held converter drop is included in `c`, not in `M`. The prototype
minimizes `0.5 ||u-u_request||^2` subject to `||c+Mu||<=I_prediction` and
`||u||<=0.95 Vdc/sqrt(3)`. Constraints are rechecked, and infeasibility terminates
the simulated trajectory instead of applying a supposedly safe fallback.
Estimated-current means CURRENT/VOLTAGE-derived EKF state, never true speed,
flux, physical parameters or absolute rotor position supplied to the policy.

Actual current satisfies the identity

`i_actual_next = c + M u + e_next`.

Therefore `||i_actual_next|| <= I_prediction + ||e_next||` if the predicted
constraint holds. Guaranteeing an actual bound requires an independently
justified residual bound AND intersample analysis, neither provided here.
The pilot maximum residual norm is0.111984A; adding this observed maximum to
1.25A gives1.361984A, already greater than the declared1.35A research envelope.
The fact that actual pilot peaks stay below1.35A is evidence for those sampled
trajectories, NOT a universal certificate. Observed maxima are not future bounds.

## Why the estimated current ellipse is a disk here

Let `J=[[0,-1],[1,0]]`. In the isotropic linear induction model every electrical
2x2 block has form `a I+b J`, with fixed estimated speed. It commutes with every
planar rotation. The matrix exponential and its input integral preserve this
property, so the current-voltage gain has form

`M=a I+b J`, hence `M^T M=(a^2+b^2) I=g^2 I`.

For invertible `M`, define `u_center=-M^(-1)c`. Then

`||c+Mu|| = g ||u-u_center||`.

The voltage/current feasible set is exactly the intersection of the disks
`B(0,V_limit)` and `B(u_center,I_prediction/g)`. The implementation numerically
checks isotropy before using this reduction. Saturated anisotropic incremental
inductances, unbalanced phases or other models require a different formulation;
they must not be approximated silently as this disk problem.

## Finite exact projection candidates

If the request is feasible, return it. Disjoint disks are explicitly infeasible.
For concentric/contained disks, project radially onto the smaller disk. Otherwise
the nearest point in the intersection is among:

- Radial projection onto the first boundary, if inside the second disk.
- Radial projection onto the second boundary, if inside the first disk.
- The two boundary-intersection points (one point for tangency).

Reason: a non-feasible request's minimizer is on the boundary of a closed convex
intersection. On a boundary arc with only one constraint active, first-order
optimality gives the radial circle projection. With both active it is a circle
intersection. Evaluating all valid candidates therefore gives the Euclidean
projection, up to numerical feasibility tolerances. For a fixed nonempty feasible
set this projection is non-expansive. This says NOTHING about stability of the
whole EKF/FOC/adapting-set loop or feasibility of the physical plant.

`control/isotropic_current_disk_projection.py` implements this finite geometry.
It still calls the frozen matrix-exponential predictor; it was NOT substituted
into the actual motor pilots.80random intersecting-disk tests compare with an
independent convex optimizer; concentric/contained/tangent/disjoint cases and
40estimated-motor/speed maps are tested.

The separate600synthetic estimated-state/request benchmark has zero feasibility
disagreements against SLSQP, maximum command difference5.25e-12V and maximum
objective difference2.70e-9V2. Paired alternating-order host median timing is
161.25us(disk) versus253.85us(SLSQP), a1.57x ratio. These timings include the
same exact predictor, were taken during other host simulation work, and are NOT
MCU deadlines or comparable to loop timings in other processes/BLAS settings.
Neither host median itself meets a100us hard-deadline requirement; no firmware
readiness claim is warranted. Evidence retains every synthetic case and hashes.

## What is already in the literature

Short flux-producing-current pulses for online induction-machine parameter
identification/vector-loop tuning are established, not a new idea of this
project: [Telford, Dunnigan and Williams,2003](https://pureportal.strath.ac.uk/en/publications/online-identification-of-induction-machine-electrical-parameters-/),
DOI10.1109/TIE.2003.809397.

Sensorless induction vector control combining online parameter estimation with
overcurrent handling was also published: [Duran et al.,2006, original paper](https://citeseerx.ist.psu.edu/document?doi=e4f0034d08773dd88bddb12513b5fd2baf55e62e&repid=rep1&type=pdf),
DOI10.1109/TIE.2005.862302. Its thermal/deep-bar/energy-based approach is not
identical to our point-estimate one-step voltage projection, but combining
adaptation with current protection by itself cannot support a novelty claim.

Predictive induction speed/flux regulation with current and voltage constraints
has an experimentally validated precedent:
[Alkorta et al.,2020](https://www.sciencedirect.com/science/article/pii/S0019057820301610),
DOI10.1016/j.isatra.2020.04.008. This search is not an exhaustive novelty review.

Our inference: fixed80Hz tuning plus a familiar prediction/projection component
is a useful baseline, not yet a defensible dissertation novelty. A potential
next contribution must outperform strong equally-excited baselines and address
calibrated uncertainty/realized information under constraints. A geometrically
exact implementation is engineering progress, not a claimed new physical law.

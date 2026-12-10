# Temporal contrast: controlled-phase sensing prerequisite

## Main Finding

Known small phase-time perturbations remove the specific unprobed
temporal/phase ambiguity in a restricted two-axis sensing TOY. This is
NOT an induction-motor dynamics experiment, mechanical-angle estimator,
new firmware or physically legal equivalent-torque PWM command.
Algorithm receives externally commanded probe coordinate, timestamps
and measured responses, not unknown true rotor angle/model parameters.

The planner selects EXACTLY the preregistered strong fixed aligned
multisine. No additional adaptive-design advantage or scientific novelty
established. Comparisons to the opposite-sign ablation must not be
advertised as superiority over the strongest fixed reference.

## Identifiability And Equal Budgets

Signal familyX=[1,cos(2phi),sin(2phi),cos(omega*t)cos(phi),sin(omega*t)cos(phi)].
Unknown coefficients5x2, known omega=2pi*4. Atphi=omega*t, fourth column
equals half of first plus half of second: DC unidentifiable. All192
unprobed rows explicitly abstain, not fabricated pseudoinverse estimates.
Controlledphase modulation makes the tested coded designs fullrank.
Faithful commanded/realized phase is an ASSUMPTION, tested as mismatch.

Every coded arm uses EXACT same .5s duration,4pi meanphaseadvance,
.0025rad^2s deviationenergy and3.55305758439rad^2/s derivativeenergy.
Aligned/opposite mixtures additionally have identical amplitude spectrum.
Analytic peakupperbounds<=.18rad and<=6rad/s hold. Actualpeakwaveforms
can differ; these are NOT motorvoltage/Cu/switching/torqueripple budgets.
Smallphase expansion shows third/fifth components sharing a difference
frequency in the ambiguous-direction contrast. Signs can reinforce or
cancel despite equal signalenergy. Conditional variance geometry, not
a general claim of arbitrary unknown timevariation identifiability.

Selected coefficients: `[0.5773502691896257, 0.7071067811865476, 0.408248290463863]`.
Feasible signed candidate entries: 72 (contains duplicate endpoint designs).
Predicted exact matched-model RMSE ratios vs single3: `[0.8900103271051444, 0.8903360475368132]`.
The exact conditional expected improvement is about11%, NOT the finite
MonteCarlo point estimate or an error bound. Preserve the larger15%
preregistered practical target; no relaxation after inspecting geometry.

## All Fresh Synthetic Outcomes

48fresh synthetic seedclusters820600--820647 x4cases x5arms=960rows.
Unknown coefficients/noise shared across arms. Same48clusters across
cases;48independent statistical units, NOT1000samples pertrial.
SensorRanisotropic; matchediid andAR1rho.6 handled by declaredGLSnoise
model. Phase-coordinate mismatch and5%temporal-frequency mismatch
are retained as failures of transfer, not corrected with truth.

| Case | Arm | Usable / 48 | Failures | DC RMSE | Median DC error |
|---|---|---:|---:|---:|---:|
| matched_iid | unprobed | 0 | 0 | NA | NA |
| matched_iid | single3 | 48 | 0 | 0.0165953619 | 0.0132472369 |
| matched_iid | fixed_plus | 48 | 0 | 0.0141772535 | 0.00870018034 |
| matched_iid | fixed_minus | 48 | 0 | 0.0186449701 | 0.012273488 |
| matched_iid | planned | 48 | 0 | 0.0141772535 | 0.00870018034 |
| matched_ar | unprobed | 0 | 0 | NA | NA |
| matched_ar | single3 | 48 | 0 | 0.0331981022 | 0.025856058 |
| matched_ar | fixed_plus | 48 | 0 | 0.028292055 | 0.0182516428 |
| matched_ar | fixed_minus | 48 | 0 | 0.0372721073 | 0.0244709963 |
| matched_ar | planned | 48 | 0 | 0.028292055 | 0.0182516428 |
| phase_mismatch | unprobed | 0 | 0 | NA | NA |
| phase_mismatch | single3 | 48 | 0 | 0.0699966812 | 0.0663392479 |
| phase_mismatch | fixed_plus | 48 | 0 | 0.0598560582 | 0.0562562152 |
| phase_mismatch | fixed_minus | 48 | 0 | 0.0207372812 | 0.017491067 |
| phase_mismatch | planned | 48 | 0 | 0.0598560582 | 0.0562562152 |
| temporal_mismatch | unprobed | 0 | 0 | NA | NA |
| temporal_mismatch | single3 | 48 | 0 | 0.156287594 | 0.124504832 |
| temporal_mismatch | fixed_plus | 48 | 0 | 0.43196752 | 0.35353001 |
| temporal_mismatch | fixed_minus | 48 | 0 | 0.694897389 | 0.564995449 |
| temporal_mismatch | planned | 48 | 0 | 0.43196752 | 0.35353001 |

No failed/abstaining row discarded. All768coded rows complete;
unprobed abstention is the expected structural-null result. Conditional
SVD variancefactor is not an empirically calibrated confidence ellipse.

## Prespecified Primary Family

One-sided paired SEED sign tests for planned versus single3 in the TWO
matched cases, HolmFWER.05. Tests direction, not a magnitude guarantee.
Fresh synthetic testing is not final motor-model or hardware validation.

matched_iid: RMSE ratio=0.854290107, point reduction=14.5710%;
signtest={'wins': 33, 'losses': 15, 'ties': 0, 'p_one_sided': 0.006641640781122504}; HolmP=0.013283282.

matched_ar: RMSE ratio=0.852219047, point reduction=14.7781%;
signtest={'wins': 32, 'losses': 16, 'ties': 0, 'p_one_sided': 0.01465247336026465}; HolmP=0.014652473.

Both directional tests pass, but BOTH observed effect ratios exceed
.85: the >=15% practical target FAILS. The exact analytical expectation
also predicts less than15%. This is not a rounding excuse to claimpass.
Planned/strongfixed aligned RMSE ratios: `[1.0, 1.0]`.
They are1.0: identical code and estimates, not a new adaptivegain.
Out-of-model planned/single3 ratios: `[0.8551270879718027, 2.7639271146165343]`.
5%temporal-frequency mismatch produces much larger errors. Restricting
nuisance frequency is essential to this toy; no universal control claim.

Registered gates: `{'all_coded_complete': True, 'equal_budgets_and_peak_bounds': True, 'matched_effect': False, 'primary_family_significant': True, 'strong_fixed_nonregret': True, 'stress_nonregret': False}`.
Full transfer gate passed: **False**.

## All48 Seed Pairs In Both Primary Cases

| Seed | IID single / planned / difference | AR single / planned / difference |
|---:|---|---|
| 820600 | 0.0160680938 / 0.00748060509 / -0.0085874887 | 0.0301019536 / 0.0136190248 / -0.0164829288 |
| 820601 | 0.0125318277 / 0.00836462294 / -0.00416720479 | 0.0261974075 / 0.017862098 / -0.00833530947 |
| 820602 | 0.0135073007 / 0.00598386484 / -0.00752343582 | 0.0251755493 / 0.0112765248 / -0.0138990245 |
| 820603 | 0.0196741216 / 0.00801153462 / -0.011662587 | 0.0386645125 / 0.0154100879 / -0.0232544247 |
| 820604 | 0.00330154299 / 0.0101471472 / 0.00684560423 | 0.00756142395 / 0.0197171921 / 0.0121557682 |
| 820605 | 0.00629932024 / 0.00599976964 / -0.000299550599 | 0.0130246438 / 0.0116036067 / -0.00142103715 |
| 820606 | 0.020652319 / 0.00845008662 / -0.0122022323 | 0.0417659686 / 0.016437127 / -0.0253288417 |
| 820607 | 0.00961159005 / 0.00261218842 / -0.00699940163 | 0.0188438402 / 0.00451284155 / -0.0143309987 |
| 820608 | 0.0113074979 / 0.0186844157 / 0.00737691781 | 0.0220354453 / 0.0376459768 / 0.0156105314 |
| 820609 | 0.00177565707 / 0.0105282519 / 0.00875259484 | 0.00380486948 / 0.0208433971 / 0.0170385276 |
| 820610 | 0.00710343171 / 0.00631126069 / -0.000792171018 | 0.0132218301 / 0.0125101687 / -0.000711661419 |
| 820611 | 0.0157751814 / 0.02061153 / 0.00483634863 | 0.0310717268 / 0.0412727666 / 0.0102010398 |
| 820612 | 0.0273501313 / 0.00425471294 / -0.0230954184 | 0.0547403822 / 0.00800341831 / -0.0467369639 |
| 820613 | 0.0140820247 / 0.00577456176 / -0.00830746295 | 0.026805482 / 0.0100115168 / -0.0167939652 |
| 820614 | 0.00297584626 / 0.00583118752 / 0.00285534126 | 0.00620789271 / 0.0111086679 / 0.00490077516 |
| 820615 | 0.00423478514 / 0.00346996164 / -0.000764823501 | 0.00935186057 / 0.00686507466 / -0.00248678592 |
| 820616 | 0.0250976428 / 0.009969994 / -0.0151276488 | 0.0492070676 / 0.019261293 / -0.0299457746 |
| 820617 | 0.0134405847 / 0.0114972569 / -0.00194332788 | 0.0266995748 / 0.0231291065 / -0.00357046832 |
| 820618 | 0.0130538891 / 0.00557566901 / -0.00747822008 | 0.0248024676 / 0.0127228934 / -0.0120795742 |
| 820619 | 0.00641073289 / 0.0117894564 / 0.00537872353 | 0.0149842195 / 0.024967832 / 0.00998361244 |
| 820620 | 0.00370849871 / 0.00790028056 / 0.00419178185 | 0.00769205629 / 0.0155324866 / 0.00784043033 |
| 820621 | 0.0175562699 / 0.00415254228 / -0.0134037276 | 0.0348048226 / 0.00777373997 / -0.0270310826 |
| 820622 | 0.0281054816 / 0.031641453 / 0.00353597137 | 0.056017891 / 0.0622798056 / 0.00626191457 |
| 820623 | 0.012937937 / 0.00942189138 / -0.00351604566 | 0.0255147085 / 0.0183223359 / -0.00719237265 |
| 820624 | 0.0191764843 / 0.0134362995 / -0.00574018472 | 0.0399995172 / 0.0286906592 / -0.011308858 |
| 820625 | 0.0127585715 / 0.00895027406 / -0.00380829742 | 0.0249136507 / 0.0198378636 / -0.00507578711 |
| 820626 | 0.0127392642 / 0.00526699175 / -0.00747227241 | 0.0249394104 / 0.00983804442 / -0.015101366 |
| 820627 | 0.0198128743 / 0.0180726991 / -0.00174017523 | 0.043349968 / 0.0385304428 / -0.00481952526 |
| 820628 | 0.0135546872 / 0.000985946767 / -0.0125687405 | 0.0279144524 / 0.00207276659 / -0.0258416858 |
| 820629 | 0.0134996465 / 0.0240025109 / 0.0105028644 | 0.0263492999 / 0.0471952036 / 0.0208459038 |
| 820630 | 0.00549899813 / 0.00713651141 / 0.00163751327 | 0.0108783069 / 0.0133991103 / 0.00252080346 |
| 820631 | 0.0115612098 / 0.00783220229 / -0.0037290075 | 0.0233149636 / 0.0162198276 / -0.00709513603 |
| 820632 | 0.00965190027 / 0.00495946358 / -0.0046924367 | 0.0192771814 / 0.0100665628 / -0.00921061865 |
| 820633 | 0.02311498 / 0.0263787576 / 0.00326377766 | 0.0458699493 / 0.0528915293 / 0.00702157998 |
| 820634 | 0.00567038431 / 0.00158706773 / -0.00408331658 | 0.0123728463 / 0.00316854675 / -0.00920429958 |
| 820635 | 0.00664676505 / 0.00244267501 / -0.00420409004 | 0.0151413449 / 0.0067395708 / -0.00840177407 |
| 820636 | 0.0112868383 / 0.0126362365 / 0.0013493982 | 0.0226082334 / 0.0241380416 / 0.0015298082 |
| 820637 | 0.0299055633 / 0.0253856121 / -0.0045199512 | 0.0613183177 / 0.0515103614 / -0.00980795626 |
| 820638 | 0.0211492913 / 0.0192633641 / -0.00188592715 | 0.0439663199 / 0.0383699109 / -0.00559640902 |
| 820639 | 0.0291677609 / 0.0320209338 / 0.00285317291 | 0.0576720924 / 0.0630832178 / 0.00541112537 |
| 820640 | 0.0209540403 / 0.0178630503 / -0.00309098998 | 0.0421647787 / 0.0361317226 / -0.00603305603 |
| 820641 | 0.0391715462 / 0.0312943064 / -0.00787723971 | 0.0774990447 / 0.060952893 / -0.0165461518 |
| 820642 | 0.0100162474 / 0.0127519745 / 0.00273572707 | 0.0201692478 / 0.0247388009 / 0.00456955316 |
| 820643 | 0.0040166195 / 0.00159332343 / -0.00242329607 | 0.00841217116 / 0.00256056829 / -0.00585160287 |
| 820644 | 0.0255979524 / 0.0179128792 / -0.00768507318 | 0.05034462 / 0.0336452827 / -0.0166993372 |
| 820645 | 0.0158288686 / 0.0198785816 / 0.00404971302 | 0.0329909188 / 0.0416588021 / 0.00866788326 |
| 820646 | 0.0157811703 / 0.0114611564 / -0.00432001394 | 0.0307657773 / 0.0230754403 / -0.00769033695 |
| 820647 | 0.00876813356 / 0.00815273691 / -0.00061539665 | 0.0162077879 / 0.0181809497 / 0.00197316178 |

## Literature Boundary

Phase-coupled multisines already appear in Tiels, Schoukens and
Schoukens, [Initial estimates for Wiener-Hammerstein models using
phase-coupled multisines](https://arxiv.org/abs/1612.04568). Constrained
multisine identification of electric drive trains is also published:
[IFAC2020paper](https://www.sciencedirect.com/science/article/pii/S2405896320317766).
Inference: a generic information-based multisinephase optimizer is not
byitself an established new scientific contribution. This limited search
does not prove that the particular conditional calculation is new.
The inductionmotor sensing route through anisotropies and switching
transients is covered in [Holtzoverview](https://ieeeiciea.org/2006/download/keynote2A.pdf).
Toycontrolledphase is not a substitute for physical angle-dependent
measurements or a mechanism validated on AIR56B2.

## Concrete Next Work

Do not keep searching relativephases in this toy: the planned code is
already identical to a strong fixed analytical reference. The open
issue is robustness to unmodeled temporal dynamics and a physically
available sensing coordinate. A useful next prerequisite is explicit
common-command logging and parallel current-only joint10/joint12
observers, then an appropriate odd/current-dependent disturbance model.
No tuning on final motorholdout; freeze fresh full-loop protocol first.

## Reproduce And Integrity

`python -m tools.study_temporal_contrast_probe --out <FRESH_DIRECTORY>`
`python -m tools.report_temporal_contrast_probe <DIRECTORY>`

RawSHA `976e679c32cd308dd9be23a695983e63f0e148548ee013063efafe957bba5b9d`; planningSHA `f2e08731d079030a53fd3303852fc038b4a79e43f84bb24e4bbc97a5279fc831`; prerequisiteSHA `387089b740e34b97471f8d24081ec6529060cfd0fd79b2bac0f11cfeaae23933`.
4 new + 70 historical source hashes unchanged.
Hostruntime0.705s, not embedded timing.
Synthetic820600--820647 NOW CONSUMED. Further synthetic820700--820747
andmotor110200--110219/99200--99219 remain LOCKEDUNOPENED.
No motorplant, actualPWMgates, hardwarecommands, novelty, mechanical
shaftangle, totaldriveefficiency, firmware or deployment validation.

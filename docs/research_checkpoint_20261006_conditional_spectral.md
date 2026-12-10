# Checkpoint: spectral risk pilot and common-task counterexample

Supersedes `research_checkpoint_20261006_current_projection.md`. Read
`conditional_spectral_commissioning_research.md` and `voltage_risk_task_limit.md`.
No hardware, firmware, git commit/push or automation changes this turn. Preserve
all unrelated dirty files/deletions and frozen source_sha256 dependencies.

80 full trajectories/2million100us steps this turn; four independent TRAINING
seed clusters across two sequential preregistered pilots, not final validation.
48trial pilot108200--108201: adaptive parameter information equals fixed80
nominal/drift/composite, slow+3.88%MAE. Own-voltage-task risk versusfixed80:
nominal+60.18%,drift+45.49%,composite+27.80%,slow+5.82%; practical screensFAIL.
Worst actual peak1.296174569A;0failures/breaches/solverfailures/clips.
RawSHA9c19a7d6cd4a16977d23acf15fca139f997057cef3a24dc2c6e8d62d539ec385.

Offline commonG80 rescoring80own-task plans changes ONLY5choices;1score inversion.
Does NOT confirm moving-task issue as main explanation. Newversion common-task
class retainsALL failed plans beforeselection, missing80preview=>supervisorSTOP.
Old ConditionalSpectralCommissioningFOC all-failed diagnosticgap left unchanged
because it is frozen; no suchfailure in actualpilot. Newclass has injectedtest.

32fresh trials108202--108203: commonG80risk MAEvsfixed80 nominal+48.89%,
drift-18.55%,composite-19.42%,slow+5.36%; vsownrisk0/-1.86/-2.57/0%.
Two favorabledegraded means DO NOT justify promotion: primary20%missed,
nominal10%regretgatefailed, previous ownrisk signreversed, only2newseedpairs.
Information arm staysfixed80outside slowcase(-.46%). Worstactualpeak1.252927057A;
0failures/forecastfailures/plannerfailures/solverfails/currentbreaches/clipping.
RawSHA184bd77af442ab33e2e1fa514ffec6bb9c7a829c73ee48f59e585fc26ce52d4b.
No new selected controller or statistically confirmed gain/novelty.

New scientific matrix counterexample: sameG2x4, PSD F_A/F_B, normalizedprior.
Voltage-risk factor.1 while another null-directiontask variancefactor10.
Refutes universal voltage-risk=>all-task improvement, NOT motor-specific proof.
No true state/angle inpolicy; actual independentplant evalonly. All3frequencies
whole100ms equalmean/RMS5%flux blocks; currentresearch1.25/1.35A vectornorms.
No calibrated safety or globalBayesianposterior. Preview9.89--12.41hostseconds
per1s excitation NOT real-time/MCU. Averagedlinearplant omitsPWMdeadtime/
saturation/skin/coreloss/hardware. F2 fittedprior not nameplate identification.

Tests297passed41.83s +counterexample1passed; finalcombinedJUnit299passed33.24s
afteraddingincomplete-planneranalysisregression,0failures/skips.
Source/bundlecheckspassed, bothmonochromePNG/SVG visuallychecked no pointclipping.
Paths: experiments/conditional_spectral_commissioning/pilot_20261006 and
common_task_pilot_20261006; syntheticvoltage_risk_counterexample_20261006.json.
No running experiment needed afterfinaltestscomplete; verify sessions closed.

Next: common MULTI-STEP tracking sensitivity including estimatedstate/speed/
flux/load/parameter uncertainty and closed-loopPI/currentprojection, notonly
fixed-state voltageG. Checkfinite-difference derivatives first; register new
pilot beforeanynewseedrun. Worst-case regretgate/costs and missedmeasurement
families. Do NOT implement caseoracle usingnominal/degradedlabels to hide failure.
Fixed80 current-projected nofastburst remains strongest benchmark. No new
law or dissertationinnovation yet; examine primary literature beforeanyclaim.

108200--108203 CONSUMED.108204--108209 currentlyunusedtraining, checkledger.
107200--107209 consumedprior.110200--110219 finalconfirmationLOCKEDUNOPENED;
99200--99219olderreservedunopened.104202--9/105202--9/106202--9previouslyunused,
recheckbeforeuse. No tuning onprevious107202--9validation.

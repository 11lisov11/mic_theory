# Checkpoint: current constraint, global candidate and equally-excited ablation

Read `predictive_current_commissioning_research.md` and theory note
`isotropic_current_projection_theory.md`. Supersedes checkpoint
`research_checkpoint_20261006_two_timescale.md`. Preserve ALL frozen sources/raw
pilots and unrelated dirty config/env.py,scalar_vf.py,mic_ai/core/env.py,ident
files and .tmp_pytest deletions. No running sessions/hardware/firmware/git changes.

New CurrentConstrainedCommissioningFOC wraps frozen two-timescale controller:
common1.25A reference; optional1.25A estimated-next-current projection; dq
backcalc after final voltage; BOTHarms estimatediq speed antiwindup; on arm
additional projection-q outward antiwindup. Infeasibility raises ValueError
supervisor stop, caught by frozen benchmark; infeasible fallback never applied.
Only estimates/current-known voltage/bus; actual current residuals in a separate
plant-step evaluation closure. Registered1.35A research criterion, NOT hardware
or nameplate rating. Parent probe norm is PREfilter request budget, not realized
input energy; don't assert equal actualfastenergy after filtering.

128full pilot107200--107201 CONSUMED, 3.2million steps/206.48s.64off cells8breach,
64on cells0breach; actualmax1.411382 vs1.280897A. RawSHA
d5d4089430bf7aab0d66ba1ed4024cb45793151de752adc8c981aee627c6aa1b.
After pilot froze ONE ramp100ms+80Hzflux+projection candidate, no case lookup.

224prospective trials on8NEWseeds107202--107209 CONSUMED,5.6millionsteps/366.09s.
Sevenfixed cells x4cases: none0/ramp0/none10/none40/none80 on, ramp80 on/off.
RawSHA694b81798c86348f59579d2e38202823994c965efb778678776e930149c41075.
Compared to equally-filtered none0, candidate denseMAE changes nominal-50.28%,
drift-62.25%,composite-57.06%,slow-33.63%; drift/composite paired97.5%bootstrap
ratio intervals .286--.560/.283--.702. Both no-slowreferences pass primarypoint
and exploratoryinterval/cost screens. ONLY8seed pairs, no finalconfirmation.
Important: slow error remains1.5676rad/s at3rad/s reference; NOT solved near-zero.

STRONGER equally-excited none80 makes novelty verdict different: candidate
speed nominal+2.08%,drift+.97%,composite+.10%,slow-.07%. Fastburst DOES NOT add
useful benefit. Don't credit it for the50--62%gain vsunmodulatedFOC. Against
unfiltered twin, speed+.48/+5.85/+7.46/+1.99%, peaks~5--6%lower.32freshoff
candidate trials15breach1.35A/399steps/max1.479549A;192onallreference/candidate
trials0breach/max1.310653A;candidate32on0breach/max1.308156A. No numerical/
infeasible/solverfailure/2.8A/clipping in ALL352trials. Different cells correlated;
these counts aren't population failure probabilities or guaranteed protection.
Worst validationpredictionresidual .140639A =>nominaltrianglecap1.390639>1.35;
observed clean peaks NOT a calibrated actual-current certificate. Copperproxy
doesn't include core/switching/acoustic/harmonic losses, not total efficiency.

1760causal local4target info windows640pilot+1120validation,0propfail.
At.8sdrift weakestinfo .02234(none0on)->.86466(none80on), trace1.97162->.77188;
fast additionnotbetter. Slowweakinfo .0068->.01777, stillpoor. These are local
estimated-anchor proxies, not calibratedposterior/controlproof/shaftangles.

New isolated isotropic_current_disk_projection.py exploits M^TM=g^2I for this
frozen-speed linear model: current constraint is translateddisk intersect
voltage disk. Finite radial/intersection-point exactgeometry, rejectsanisotropy.
NOT integrated into motorpilots.600synthetic comparisons0feasibilitydisagreement,
maxcommanddiff5.25e-12V;hostmedian1.57xfaster(161.25usvs253.85us) underpaired
syntheticbenchmark; NOT MCU100us deadline. Theorydoc includes limits/prior art.
269focusedtests pass20.15s/JUnitvalidationfolder; PNG/SVGvisualcheckedclean.

Next hypothesis: remove uselessfastburst in candidate design, retain projected
none80 as strongfixedbenchmark; adaptive10/40/80Hz whole100msblocks atsame5%
mean/RMSreferencebudget, four-target control-relevant info from REALIZED postfilter
voltage, no true states or caseoracle. Must outperform strong80Hz, not onlynone0.
Beforeconfirmation independentlyshift Rs/loadonset/phase and testdifferent
saturation/skin/separateleakage/sensor/converter families. Need calibrated/bounded
currentpredictionresidual, not Gaussianpriorassumption. DON'Tretuneusing107202--9.

107200--107209 all nowconsumed.110200--110219 finalconfirmation LOCKED/UNOPENED;
99200--19olderreservedunopened. Check fresh108xxx range before registration;
104202--9,105202--9,106202--9 previouslyunused training stillavailable butcheck
repoledger first. No universal/newlaw/scientificnovelty/hardware success claimed.

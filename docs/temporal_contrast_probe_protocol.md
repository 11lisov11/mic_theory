# Controlled-phase temporal contrast prerequisite

Preregistered2026-10-06 BEFORE MonteCarlo outcomes. Separate sensing TOY, not
inductionplant, firmware, shaftangle or legal equal-torque invertercommands.
None of the previous motor sources/raw/results modified. Motor finalholdouts
110200--110219/99200--99219 remain locked. New synthetic namespace820600--820647
reserved for ALL48seedclusters, not optionalstopping; priorprotocolsearch found
no reservation. Further synthetic820700--820747 reserved UNOPENED; do not tune
after outcomes or open it in this study. This is fresh synthetic testing only.

## Observable Coordinate And Identifiability

Externallycommanded probe coordinate phi(t), NOT trueunknown rotorangle or motor
fluxstate, is assumed faithfully realized by this toy. Response basis
X=[1,cos(2phi),sin(2phi),cos(omega*t)*cos(phi),sin(omega*t)*cos(phi)],omega=2pi*4.
TwoaxisY=X*Theta+noise;unknownTheta5x2, primary trueDC=Theta[0] evaluationonly.
Constantphase-speed phi=omega*t makes X rankdeficient because
cos(omega*t)*cos(phi)=.5+.5cos(2phi). Estimator must ABSTAIN, not pseudoinverse
invent a DC. This directly reproduces prior temporalalias. Knowncommand-phase
equals realizedresponsecoordinate ONLY in matchedtoy; mismatch explicitlytested.

No arbitrary-timevariation identifiability claim. Time nuisance restricted to
KNOWNfrequencyomega with unknown sine/cosine coefficients; unknown-frequency
and phasecoordinate error are out-of-model stresses, not silentlycorrected.
Estimator receives times, commandedphase, measured2axisresponse and declaredAR1
rho0/.6; no Theta/truerealizedphase/label/actualnuisancefrequency. GLS by whitening
timeAR1 and rank-revealingSVD; rank5,condition<=1e6 or abstain. No ridge fallback.
Variancefactor conditional on assumedbasis/noisecovariance, NOT calibration.

## Equal Budgets / Strong References

T=.5s,N1000 endpoint-exclusive samples,delta=.1rad,basephaseadvance4pi.
Deviation delta*(a1*sin(2pi*t/T)+a3*sin(6pi*t/T)+a5*sin(10pi*t/T)).
a1^2=x,a3^2=1-1.5x,a5^2=.5x,0<=x<=2/3. Thus sum(a^2)=1 and
sum(k^2*a^2)=9: EXACTequal continuous deviationenergy .0025rad^2s and
derivativeenergy9*delta^2*(2pi/T)^2*T/2 for every codedarm. Sameendpoints and
advance; upperbounds |deviation|<=.18rad,|ratevariation|<=6rad/s. Not motor
voltage/Cu/switchingloss/torqueripple equivalence. Peak shapes may differ.

Arms: unprobed(STRUCTURALNULL,notbudgetmatched), single3(x0), fixed_plus
(x1/3,allpositives: stronganalyticmixedreference), fixed_minus(sameamplitudes,
minusfifthharmonic: phase-interferenceABLATION,notstrongbenchmark), planned.
Planner chooses 9x8 signedcandidategrid, prunes analyticpeakbounds, minimizes
worst variancefactorrelative tosingle3 over declaredrho0/.6; noobservations,
truth or MonteCarlo outcomes in choice. Strongfixed_plus selectedBEFOREresults.
The search may returnthe SAMEstrongfixedcode; do not present that as novelty
or additionaladaptivebenefit. No posthoc replacement ofstrongreference.

Small-delta motivating algebra: unprobednullcombination
1+cos(2phi)-2cos(omega*t)*cos(phi)=-delta*u(t)*sin(2omega*t)+O(delta^2).
Third/fifth components times sin(2omega*t) share a differencefrequency, so
relative signs can reinforce/cancel contrast without changing power/spectrum
or derivativeenergy. This is a conditional interference observation, not a
proof that planning or multisinephase selection is absent fromliterature.

## Registered Test Grid / Failure Rules

All48seeds x4cases x5arms=960rows, commonTheta andnoise vector acrossarms within
seed/case. RNGseedcluster independent; no timepoint pseudoreplication. Theta
normal with scales[.2,.5,.5,.5,.5] perrow,2axes. Gaussianstationarynoise sensor
R=[[.01^2,.4*.01*.02],[.4*.01*.02,.02^2]]. Matchediid/rho0;matchedar/rho.6.
Stresses: phase_mismatch realizedphi=command+.05*sin(omega*t),iidnoise;
temporal_mismatch nuisanceomegaactual=1.05*omega,iidnoise. Same declaredbasis
infit; true realizedphase/nuisancefrequency evaluationmodelonly.

PRIMARYfamilytwo matchedcases: planned vsstrongsingle3 errornorm reductions,
seedpairedsignone-sidednullP(win)<=.5, Holm.05; RMSEratio<=.85both (>=15% gain).
Complete48codedpairs required; any failure/abstention prevents eligibletest,
no survivingrenormalization. No confidence intervals from1000samples.
SECONDARYstrongreference gate plannedRMSE/fixed_plus<=1.05 inbothmatchedcases;
not superiority proof. Report raw paired errors, everyarm/case andunprobed
abstentions. Descriptive stressregret must not be called matched-case success.
Fulltransfergate also <=10%planned/single3 RMSEregret inbothstresses, allcoded
usable/budgetfeasible andstrongreference gate. ALLgates retained after outcomes.
No universalclaim if stressgatefails. No optional seeds or parameter retuning.

Prerequisites before MonteCarlo: nullrankdeficiency; codedrank; exactcontinuous
budgetidentities/numericalintegration; noisefreebiasrecover underdeclaredmodel;
opposite-signmixture spectrumequal yet contrastdifferent; no truthinterface.

## Literature Boundary / Next

Multisinephasecoupling and constrained inputdesign alreadyexist, so no generic
noveltyclaim: https://arxiv.org/abs/1612.04568 (phase-coupledmultisines) and
https://www.sciencedirect.com/science/article/pii/S2405896320317766 (constrained
electricdrivetrain identification). This is an inference that genericphase
optimization is NOT byitself a defensiblenovelty, not exhaustivepriorart search.
Actualnovelty would need a precise new motor-specific mechanism/claim andmore
literatureverification. The known anisotropy/PWMtransient route is reviewed by
Holtz: https://ieeeiciea.org/2006/download/keynote2A.pdf . Ideal isotropicmotor
does not gain mechanicalshaftangle information from a toyprobingcoordinate.

Successfultoy sensing must later map to measuredcurrent/knownvoltage/estimated
flux with physical dynamicconstraints and strongfixed joint10/joint12/disturbance
observers. No hardware, actualPWM, AIR56parameters orfieldstart inferred here.

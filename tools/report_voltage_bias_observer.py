"""Explicit diagnostic limitations, matched baselines and monochrome plots."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.study_voltage_bias_observer import ROOT, CASES, MODES


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit_grid(raw):
    expected = {(c, s, t, m) for c in CASES for s in (108200, 108201) for t in (3500, 8000) for m in MODES}
    keys = [(r['scenario'], r['seed'], r['start_step'], r['mode']) for r in raw['rows']]
    if len(keys) != 48 or set(keys) != expected:
        raise ValueError('all48 distinct registered cells required')
    budget_equal = True
    for row in raw['rows']:
        if len(row['points']) != 28 or {p['point'] for p in row['points']} != set(range(28)):
            raise ValueError('all28 distinct latent points required')
        for point in row['points']+[row['center']]:
            if point['failure'] is None and point['completed_steps'] == 1000:
                budget_equal = budget_equal and bool(np.isclose(point['flux_reference_norm_budget_wb2s'], .0000153125,
                                                                rtol=0., atol=1e-12))
    return dict(reference_budget_equal=budget_equal)


def plot(raw, directory):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 10})
    labels = ['Nominal', 'Parameter\ndrift', 'Composite', 'Low-speed\ncomposite']
    arm_labels = ['Joint10 fixed80', 'Bias observer, original filter', 'Bias observer + bias-aware filter']
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 5.6))
    fig.subplots_adjust(left=.07, right=.98, bottom=.23, top=.72, wspace=.33)
    lookup = {(r['scenario'], r['mode']): r for r in raw['summary']['by_case']}
    fields = ['mean_finite_risk', 'peak_current_a', 'envelope_violations']
    titles = ['Assumed-prior estimation risk', 'Maximum hypothetical current (A)', 'Research-criterion breaches / 112']
    for axis, field, title in zip(axes, fields, titles):
        for j, (mode, color, hatch) in enumerate(zip(MODES, ('.88', '.65', '.35'), ('', '//', 'xx'))):
            values = [lookup[c, mode][field] for c in CASES]
            positions = np.arange(4)+(j-1)*.24
            bars = axis.bar(positions, [np.nan if v is None else v for v in values], width=.22,
                color=color, edgecolor='black', linewidth=.7, hatch=hatch, label=arm_labels[j])
            for b, value in zip(bars, values):
                if value is None:
                    axis.text(b.get_x()+b.get_width()/2, .5, 'FAIL', transform=axis.get_xaxis_transform(),
                              ha='center', rotation=90, fontsize=8)
                elif field == 'envelope_violations':
                    axis.text(b.get_x()+b.get_width()/2, value+.35, str(value), ha='center', fontsize=9)
        axis.set_xticks(np.arange(4), labels)
        axis.set_title(title, fontsize=11, pad=14)
        axis.grid(axis='y', alpha=.2)
        axis.set_axisbelow(True)
        if field == 'mean_finite_risk':
            axis.set_yscale('log')
            axis.set_ylabel('Speed / flux-norm estimation squared error')
        elif field == 'peak_current_a':
            axis.axhline(1.35, color='black', ls='--', linewidth=1.)
            axis.set_ylim(0., max(2., max(r['peak_current_a'] for r in lookup.values())*1.12))
        else:
            axis.set_ylim(0., max(18., max(r['envelope_violations'] for r in lookup.values())+3.))
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc='upper center', bbox_to_anchor=(.5, .87), ncol=3, frameon=False, fontsize=10)
    fig.suptitle('Current-only voltage-bias ablation at identical fixed 80 Hz excitation', fontsize=14, y=.98)
    fig.text(.5, .065, 'Old estimated anchors; assumed constant voltage bias and finite prior. Not independent confirmation or hardware validation.', ha='center', fontsize=10)
    fig.savefig(directory/'voltage_bias_ablation.png', dpi=180)
    fig.savefig(directory/'voltage_bias_ablation.svg')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    path = args.directory/'results.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    if any(digest(p) != h for p, h in raw['source_sha256'].items()):
        raise ValueError('frozen sources changed')
    checks = audit_grid(raw)
    by_case = raw['summary']['by_case']
    totals = []
    for mode in MODES:
        group = [r for r in by_case if r['mode'] == mode]
        totals.append(dict(mode=mode, breached_points=sum(r['envelope_violations'] for r in group),
            failed_points=sum(r['failed_points'] for r in group), maximum_current_a=max(r['peak_current_a'] for r in group),
            solver_unsuccessful_steps=sum(r['solver_unsuccessful_steps'] for r in group)))
    comparisons = []
    for c in raw['summary']['comparisons']:
        gates = dict(c['diagnostic_gates'], **checks)
        comparisons.append(dict(c, diagnostic_gates=gates, passed=all(gates.values())))
    analysis = dict(totals=totals, comparisons=comparisons, checks=checks, raw_sha256=digest(path),
        independent_confirmation=False, novelty_claim=False, hardware_claim=False)
    (args.directory/'analysis.json').write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding='utf-8')
    plot(raw, args.directory)
    text = '''# Stationary voltage-bias observer: fixed80 diagnostic ablation

## Scope

Added a current-only joint12 EKF: physical/current/flux/speed/load6, motor logs4,
stationary alpha/beta additive-voltage nuisance2. Measurement is current2 ONLY.
Unknown physical bias is not passed to observer/controller. Initial bias mean0,
variance1V^2, Qbias0; captured joint10 state/P/Q/R and PI retained. Third arm
also adds estimated gain*bias to current-projection offset. Same voltage/current
disks, excitation and antiwindup; no new law or deployed firmware.

## Preserved Failed Run And Repair

V1 failed all448 delayed latent-point previews in the new arms: replay's time0
prior remained10D while EKF correction was12D. Failure was recorded, never
discarded or interpreted as safe current limiting. V2 promotes the captured
posterior before constructing the replay ring. No algorithm hyperparameters,
prior, latent points, gates or seeds changed. Regression tests cover ACTUAL
delayed corrections/dropouts; previously all-masked anti-oracle tests missed it.
V1 raw evidence/sources remain frozen. Branch-change fields were unused legacy
placeholders in V1; they do NOT measure stability and are REMOVED in V2.

## Numerical And Baseline Prerequisites

16 old estimated anchors x12directions=192 known-input transition derivatives
checked against the independently implemented motor,200steps peranchor. All
state/derivative checks passed; this is not a feedback-policy derivative proof.
Zero-bias/zero-prior reduction to joint10, Joseph PSD, replay dimensions and
missing-current anti-oracle tests passed. Code and bundle checksums retained.
Baseline fixed80 latent risks/peaks/reference budgets reproduce frozen parent
within relative1e-9/absolute1e-10. No new independent motor seed or holdout opened.

## All Outcomes

16anchors x3arms x(28cubature points+center)=1392 full100ms forecasts. Each arm
has448 latent points plus16zero-bias centers. Below are 4oldanchors percase;
two times perseed are correlated, not independent replications. Risk is squared
speed-estimation error plus squared flux-norm error/.02Wb, not command tracking.

| Case | Arm | Mean assumed-prior risk | Breaches /112 | Worst current A | Mean stator copper J | Failed points |
|---|---|---:|---:|---:|---:|---:|
'''
    for row in by_case:
        risk = 'UNAVAILABLE' if row['mean_finite_risk'] is None else f"{row['mean_finite_risk']:.8g}"
        copper = 'UNAVAILABLE' if row['mean_stator_copper_j'] is None else f"{row['mean_stator_copper_j']:.6f}"
        text += f"| {row['scenario']} | {row['mode']} | {risk} | {row['envelope_violations']} | {row['peak_current_a']:.9f} | {copper} | {row['failed_points']} |\n"
    text += '\n## Registered Diagnostic Gates\n\n'
    for c in comparisons:
        text += f"{c['mode']}: {c['diagnostic_gates']}; diagnostic pass={c['passed']}.\n\n"
        for r in c['by_case']:
            text += f"- {r['scenario']}: finite risk ratio={r['risk_ratio']}; copper ratio={r['copper_ratio']}; zero-bias center-risk increase={r['center_risk_increase']}.\n"
        text += '\n'
    text += f'''
## Interpretation

The observer-only arm isolates removal of bias/parameter confounding; the
bias-aware filter arm isolates accounting for bias in predicted next current.
Do not present the difference as a newly invented control law: adding nuisance
states is the ablation. Future information-seeking policies must beat the
STRONGER bias-aware fixed80 reference, not just an unmodeled-disturbance baseline.

Any large ratio improvement is conditional on a matched CONSTANT-bias model,
assumed covariance, old estimated anchors and zero future random noise. It is
NOT a percentage reduction of actual speed tracking error, motor losses or
hardware efficiency. Stator copper here excludes rotor/core/switching losses.
Centers have exact estimated-model initial truth and zero noise, so their
near-zero regret is a numerical sanity check, not unbiased commissioning proof.

The14D spherical-radial rule uses +/-sqrt14 times covariance-factor columns;
pure voltage supports are +/-3.741657V. Prior1V does NOT mean every trial has
1V error or that an actual inverter has this disturbance. Offset and parameter
directions retained. Cubature is not worst-case or probabilistic safety.1.35A
criterion is alpha-beta research current, not phase RMS/IPM hardware acceptance.
Held reference, omitted pending pre-horizon samples, no future quantization/
noise/drift/processdraws, linear unsaturated averaged-voltage physics. No
mechanical absolute shaft angle is observed. No confirmed novelty/statistical
superiority/MCU timing/hardware authorization.

## Next

Freeze a full-loop implementation with complete12D timestamp priors and current-
only correction. BEFORE fresh common-seed trials register bias0/noisy penalties,
constant and current-dependent voltage distortions, parameter drift, measurement
offset and prior misspecification. Include actual speed ramp and current limits
from startup, not only short futures. Audit nuisance covariance/coverage and
runtime. Compare against strong bias-aware fixed80 and appropriate disturbance
observer baselines. Final holdout stays closed until primary metrics/gates and
selection are frozen; old-grid diagnostic pass is not independent confirmation.

## Reproduce

`python -m tools.study_voltage_bias_observer_v2 --out <FRESH_DIRECTORY> --jobs 8`
`python -m tools.report_voltage_bias_observer <DIRECTORY>`

Raw v2 SHA256: `{digest(path)}`.
Raw v1 SHA256: `{raw['v1_raw_sha256']}`.
Host runtime {raw['runtime_s']:.2f}s; not MCU timing. Final tests in checkpoint.
Protocols: voltage_bias_observer_protocol.md / voltage_bias_observer_v2_protocol.md.
'''
    (ROOT/'docs/voltage_bias_observer_research.md').write_text(text, encoding='utf-8')
    print(json.dumps(analysis, indent=2))


if __name__ == '__main__':
    main()

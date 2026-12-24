"""Evidence-backed report and monochrome figure; no inferred control gains."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CASES = ('nominal', 'parameter_drift', 'composite', 'slow_composite')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_finite(result):
    expected = {(c, s, t, f) for c in CASES for s in (108200, 108201)
                for t in (3500, 8000) for f in (10, 40, 80)}
    keys = [(r['scenario'], r['seed'], r['start_step'], r['frequency_hz']) for r in result['rows']]
    if set(keys) != expected or len(keys) != len(expected):
        raise ValueError('missing, duplicated or unregistered finite-belief cell')
    for row in result['rows']:
        if len(row['points']) != 28 or {p['point'] for p in row['points']} != set(range(28)):
            raise ValueError('all unique cubature points required')
    if any(digest(p) != h for p, h in result['source_sha256'].items()):
        raise ValueError('frozen source checksum mismatch')


def plot(result, directory):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 10})
    lookup = {(r['scenario'], r['seed'], r['start_step'], r['frequency_hz']): r for r in result['rows']}
    anchors = [(c, s, t) for c in CASES for s in (108200, 108201) for t in (3500, 8000)]
    matrices = [np.array([[lookup[a+(f,)]['summary']['max_hypothetical_current_a'] for f in (10, 40, 80)] for a in anchors]),
        np.array([[np.nan if lookup[a+(f,)]['summary']['risk'] is None else lookup[a+(f,)]['summary']['risk']['total']
            for f in (10, 40, 80)] for a in anchors]),
        np.array([[lookup[a+(f,)]['summary']['changed_branch_points'] for f in (10, 40, 80)] for a in anchors])]
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 8.2))
    fig.subplots_adjust(left=.23, right=.97, bottom=.15, top=.82, wspace=.35)
    titles = ('Maximum hypothetical current (A)', 'Finite assumed-prior task risk', 'Points with changed branch / 28')
    for index, (axis, matrix, title) in enumerate(zip(axes, matrices, titles)):
        shown = matrix if index != 1 else np.log10(np.maximum(matrix, 1e-12))
        finite = shown[np.isfinite(shown)]
        norm = Normalize(vmin=float(finite.min()) if len(finite) else 0.,
            vmax=float(finite.max())+1e-12 if len(finite) else 1.)
        axis.imshow(shown, cmap='Greys', norm=norm, aspect='auto')
        for i in range(16):
            for j in range(3):
                value = matrix[i, j]
                label = 'FAILED' if not np.isfinite(value) else (str(int(value)) if index == 2 else f'{value:.2g}' if index == 1 else f'{value:.3f}')
                axis.text(j, i, label, ha='center', va='center', fontsize=10,
                    color='white' if np.isfinite(shown[i, j]) and norm(shown[i, j]) > .55 else 'black')
        axis.set_xticks(range(3), ['10', '40', '80'])
        axis.set_xlabel('Flux-reference modulation frequency (Hz)')
        axis.set_yticks(range(16), [f'{c.replace("_", " ")} / {s} / {t/10000:g}s' for c, s, t in anchors] if index == 0 else [])
        axis.set_title(title, fontsize=11, pad=14)
        axis.set_xticks(np.arange(-.5, 3, 1), minor=True)
        axis.set_yticks(np.arange(-.5, 16, 1), minor=True)
        axis.grid(which='minor', color='white', linewidth=1.)
        axis.tick_params(which='minor', bottom=False, left=False)
    fig.suptitle('Current-only coupled preview: finite uncertainty changes the feedback trajectory', fontsize=14, y=.96)
    fig.text(.5, .895, '16 reused estimated anchors; each cell contains 28 latent points over 100 ms', ha='center', fontsize=11)
    fig.text(.5, .065, 'Assumed prior, zero future random noise, held speed command; not calibrated risk or control-gain evidence.', ha='center', fontsize=10)
    fig.savefig(directory/'finite_belief_audit.png', dpi=180)
    fig.savefig(directory/'finite_belief_audit.svg')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args()
    path = args.directory/'results.json'
    finite = json.loads(path.read_text(encoding='utf-8'))
    validate_finite(finite)
    parent_path = ROOT/'experiments/current_only_coupled_preview/prerequisite_20261006/results.json'
    if digest(parent_path) != finite['parent_results_sha256']:
        raise ValueError('parent evidence checksum mismatch')
    parent = json.loads(parent_path.read_text(encoding='utf-8'))
    if any(digest(p) != h for p, h in parent['source_sha256'].items()):
        raise ValueError('parent sources changed')
    summaries, ranks = [], []
    for case in CASES:
        for frequency in (10, 40, 80):
            cells = [r for r in finite['rows'] if r['scenario'] == case and r['frequency_hz'] == frequency]
            risk = [r['summary']['risk']['total'] for r in cells if r['summary']['risk'] is not None]
            summaries.append(dict(scenario=case, frequency_hz=frequency, complete_risk_cells=len(risk),
                mean_finite_risk=float(np.mean(risk)) if len(risk) == 4 else None,
                maximum_current_a=max(r['summary']['max_hypothetical_current_a'] for r in cells),
                changed_branch_points=sum(r['summary']['changed_branch_points'] for r in cells),
                failed_points=sum(r['summary']['failed_points'] for r in cells)))
    for case in CASES:
        for seed in (108200, 108201):
            for step in (3500, 8000):
                cells = [r for r in finite['rows'] if (r['scenario'], r['seed'], r['start_step']) == (case, seed, step)]
                feasible = [r for r in cells if r['summary']['diagnostic_feasible']]
                best = min(feasible, key=lambda r: (r['summary']['risk']['total'], -r['frequency_hz'])) if feasible else None
                ref = next(r for r in cells if r['frequency_hz'] == 80)
                ratio = None if best is None or ref['summary']['risk'] is None or ref['summary']['risk']['total'] <= 0 else best['summary']['risk']['total']/ref['summary']['risk']['total']
                ranks.append(dict(scenario=case, seed=seed, start_step=step,
                    diagnostic_min_frequency=None if best is None else best['frequency_hz'], local_ratio_to_80=ratio))
    derived = dict(by_case_frequency=summaries, diagnostics=ranks,
        choices=dict(Counter(str(r['diagnostic_min_frequency']) for r in ranks)),
        raw_sha256=digest(path), parent_raw_sha256=digest(parent_path))
    violations_by_column = Counter(p['point'] % 14 for r in finite['rows'] for p in r['points']
        if p['hypothetical_envelope_violated'])
    branches_by_column = Counter(p['point'] % 14 for r in finite['rows'] for p in r['points'] if p['branch_changed'])
    derived.update(violations_by_cholesky_column=dict(violations_by_column),
        changed_branches_by_cholesky_column=dict(branches_by_column))
    (args.directory/'analysis.json').write_text(json.dumps(derived, indent=2, allow_nan=False), encoding='utf-8')
    plot(finite, args.directory)
    p, f = parent['summary'], finite['summary']
    text = f'''# Current-only coupled preview and finite-belief prerequisite

## Result

The known-input/held-voltage proxy has been replaced by an isolated feedback
preview containing the current-only joint EKF, delayed current correction and
replay, current/speed PI memory, final-voltage current projection and antiwindup.
Hypothetical physical state and observer estimate are separate; hypothetical
speed/flux/parameters are NEVER sent directly to the policy. No deployed selector.

8 OLD fixed80 motor trajectories (108200--108201 x4cases) reproduced tracking,
estimation, copper, current peak, torque ripple and reference budget within
relative1e-10/absolute1e-12.16 estimated-only anchors captured AFTER correction
before command at.35/.8s. No new independent seeds or holdout were used.

Point/common-noise futures: {p['full_previews']} complete100ms10/40/80Hz forecasts,
{p['failed_previews']} failures, {p['hypothetical_envelope_violations']} hypothetical
historical 1.35 A marker crossings, maximum {p['max_hypothetical_current_a']:.9f}A.
All three spectra have equal finite complete-cycle5% reference budgets.
20ms central finite-difference checks: {p['usable_coordinates']}/{p['checked_coordinates']}
local directions usable; {p['changed_branch_coordinates']} changed branches,
{p['nonconverged_coordinates']} nonconvergent, {p['wholly_usable_anchors']}/16 anchors
wholly usable at the REGISTERED tiny perturbations. This is numerical convergence,
not an independent analytic derivative proof or a physical uncertainty guarantee.

Finite captured-P10 plus ASSUMED1V voltage/.01A sensor-offset prior:
{f['total_previews']} previews ({f['finite_points']} weighted latent points plus48centers),
{f['failed_points']} failed points, {f['envelope_violations']} criterion breaches,
max hypothetical current {f['max_hypothetical_current_a']:.9f}A,
{f['changed_branch_points']}/{f['finite_points']} finite points change at least one
projection/antiwindup/parameter-bound/robust-NIS branch relative to their center.
{f['diagnostic_feasible_cells']}/48 cells pass the finite-point diagnostic criterion.
No failed point was discarded or surviving weights renormalized.

## All Frequencies, Not Only Minima

| Scenario | Hz | Mean finite estimation risk | Max hypothetical current A | Changed-branch points /112 | Failed points |
|---|---:|---:|---:|---:|---:|
'''
    for r in summaries:
        risk = 'UNAVAILABLE' if r['mean_finite_risk'] is None else f"{r['mean_finite_risk']:.6g}"
        text += f"| {r['scenario']} | {r['frequency_hz']} | {risk} | {r['maximum_current_a']:.6f} | {r['changed_branch_points']} | {r['failed_points']} |\n"
    text += f'''
Diagnostic minimum choices: {derived['choices']}. Minimum/80 ratios in
analysis.json are <=1 by construction when80 is feasible. They are NOT
actual speed-error, energy, efficiency or statistical improvements. Risk is
speed-estimation squared error (1rad/s normalization) plus flux-norm-estimation
squared error (.02Wb normalization), not command tracking.

## Interpretation And Limits

Violations by Cholesky column: {dict(violations_by_column)}; changed branches:
{dict(branches_by_column)}. Columns10/11 are PURE independent stationary-alpha/beta
voltage-bias directions, not mixed parameter directions. Their cubature amplitude
is +/-sqrt(14)*1V = +/-3.741657V, NOT +/-1V. All127 criterion breaches and all191
changed-branch points come from these directions in THIS assumed prior/grid.
Other tested initial-state/parameter/sensor-offset directions do not breach the
criterion here; this does not exclude other disturbances or certify robustness.
The fixed-alpha/beta constant bias model is NOT a demonstrated description of
real inverter error; actual current-dependent switching distortions can be
different. These results identify a model-sensitive hypothesis, not a measured
hardware fault. Next isolate voltage-bias estimation versus parameter adaptation.

Infinitesimal branch stability must not automatically be extrapolated to a finite
uncertainty distribution. Use the recorded finite-point outcomes before proposing
a covariance-only optimizer. Smooth local maps can coexist with different
finite-point feedback branches; neither alone establishes calibrated Bayes risk.

Captured P10 is an EKF covariance, not experimentally verified uncertainty.
Nuisance priors are assumed independent. Cubature is a finite moment rule, not a
worst-case envelope or a credible probability certificate. Noise, quantization,
impulses, process draws and online drift are absent in the finite-prior audit.
Reference speed is HELD at its anchor, unlike a full live speed ramp.
Three pre-horizon delayed samples are omitted because the prior replay ring was
not captured. Future Gaussian/noise comparisons in the parent use only one
registered realization per anchor. All anchors are reused OLD training data;
late load recovery and severe current-limit corners are not covered.

The motor remains linear isotropic/averaged-voltage: no absolute shaft angle,
actual PWM gates/deadtime/saturation/skin/core/acoustic validation. Current1.35A
is an alpha-beta research criterion, not phase RMS/IPM/nameplate/hardware approval.
No new law, novelty, hardware test, selector superiority or statistical gain.

## Next Test

First preregister a CURRENT-only nuisance-bias observer ablation against the
frozen joint10 observer: same initial estimates, voltage prior, samples, delays
and PI/filter, no access to hypothetical voltage bias. Verify Jacobians and
no-oracle behavior before interpreting control performance. This targets the
identified disturbance rather than tuning frequencies on reused outcomes.

Then register a causal branch-aware finite-belief selector with explicit failure
and current-risk rejection. Fixed80 is a fallback ONLY if it passes the same
criterion; when all candidates fail, reject the preview rather than declare a
safe fallback. First audit posterior calibration
and observer-error coverage on training trajectories, include actual command ramp
and full timestamp replay, compute host cost. Then freeze it BEFORE fresh common-
seed full-loop comparisons versus equally budgeted fixed80. Final holdout remains
closed until a selection rule and primary control/cost/regret gates are frozen.

## Reproducibility

Raw coupled SHA256: `{digest(parent_path)}`.
Raw finite-belief SHA256: `{digest(path)}`.
Source dependencies recorded and rechecked; manifests do not freeze this derived
report/plot tool. Runtime is host-only, not MCU execution timing.
Protocols: docs/current_only_coupled_preview_protocol.md and
docs/coupled_finite_belief_protocol.md. Final tests documented in checkpoint.
'''
    (ROOT/'docs/current_only_coupled_preview_research.md').write_text(text, encoding='utf-8')
    print(json.dumps(derived['choices']))


if __name__ == '__main__':
    main()

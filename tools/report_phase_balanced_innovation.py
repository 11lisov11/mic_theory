"""Derived report: conditional algebra, every training diagnostic, no drive gain."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from tools.study_current_innovation_symmetry import summarize
from tools.study_voltage_bias_full_loop import digest
from tools.study_phase_balanced_innovation import PARENT, PARENT_SHA


def report(directory):
    raw_path = directory/'results.json'
    raw = json.loads(raw_path.read_text(encoding='utf-8'))
    prerequisite = json.loads((directory/'prerequisite.json').read_text(encoding='utf-8'))
    parent = json.loads(PARENT.read_text(encoding='utf-8'))
    if (digest(PARENT) != PARENT_SHA or digest(directory/'prerequisite.json') != raw['prerequisite_sha256']
            or any(digest(p) != h for p, h in raw['source_sha256'].items())
            or summarize(raw['trials']) != raw['summary']):
        raise ValueError('frozen source/evidence/summary identity changed')
    summary = raw['summary']
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 11, 'svg.fonttype': 'none',
        'axes.spines.top': False, 'axes.spines.right': False})
    figure, axes = plt.subplots(2, 4, figsize=(19, 8), sharey='col', layout='constrained')
    styles = dict(none=('o', '-'), constant=('s', '--'), current_sign=('^', ':'))
    for i, source in enumerate((parent['summary'], summary)):
        for j, cell in enumerate(source['cells']):
            axis = axes[i, j]
            for distortion, (marker, linestyle) in styles.items():
                values = cell['scores'][distortion]
                axis.plot(np.arange(1, 7), [np.nan if v is None else v for v in values], color='black',
                    marker=marker, markerfacecolor='white', markersize=4, linestyle=linestyle,
                    label=f"{distortion.replace('_', ' ')} ({sum(v is not None for v in values)}/6)")
            method = 'harmonic intercept' if i == 0 else 'phase-balanced DC'
            axis.set(title=f"{cell['scenario'].replace('_', ' ')}\n{method}", xticks=np.arange(1, 7),
                xlabel='Seed index (108204-108209)')
            if j == 0:
                axis.set_ylabel('Median diagnostic norm (sensor-R units)')
            axis.grid(axis='y', color='.85', linewidth=.6)
            axis.legend(loc='best', fontsize=9, frameon=False)
            if all(v is None for values in cell['scores'].values() for v in values):
                axis.text(.5, .42, 'No eligible scores\nInsufficient phase coverage',
                    transform=axis.transAxes, ha='center', va='center')
    for suffix in ('png', 'svg'):
        figure.savefig(directory/f'shared_history_comparison.{suffix}', dpi=180)
    plt.close(figure)
    counterexample = prerequisite['counterexample']
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
    error = [counterexample['old_vector_error'], counterexample['phase_vector_error']]
    axes[0].bar([0, 1], error, color='white', edgecolor='black', hatch=['', '///'], width=.5)
    axes[0].set(xticks=[0, 1], xticklabels=['Harmonic intercept', 'Phase-balanced DC'],
        ylabel='False DC error (identity-R units)', title='Known third-harmonic counterexample', yscale='log')
    axes[0].set_ylim(.001, 1.)
    for x, y in enumerate(error):
        axes[0].text(x, y*1.15, f'{y:.6g}', ha='center', va='bottom')
    ratios = [r['phase_vector_error']/r['integrated_error_bound'] for r in prerequisite['synthetic_rows']]
    axes[1].plot(np.arange(1, 33), ratios, color='black', marker='o', markersize=3, linewidth=.8)
    axes[1].axhline(1., color='black', linestyle='--', linewidth=.8)
    axes[1].set(title='Known smooth-function error bound', xlabel='Registered synthetic case index (1-32)',
        ylabel='Error / conditional bound', ylim=(-.03, 1.1))
    axes[1].grid(axis='y', color='.85', linewidth=.6)
    for suffix in ('png', 'svg'):
        figure.savefig(directory/f'conditional_interpolation_bound.{suffix}', dpi=180)
    plt.close(figure)
    reduction = 100*(1-prerequisite['artifact_error_ratio'])
    rejected = Counter(w['reason'] for t in raw['trials'] for w in t['windows'] if not w['accepted'])
    lines = ['# Phase-balanced current innovations: conditional repair and training replay', '',
        '## What Changed', '',
        'The previous first-harmonic fit mistook nonuniform phase sampling of an',
        'odd third harmonic for DC. This isolated variant integrates a cyclic',
        'linear interpolant with uniform PHASE weights, and separately evaluates',
        '48-node antipodal even/odd RMS. Original frozen sources unchanged.',
        'Both diagnostics see identical measured currents and timestamp-prior',
        'estimated flux phase on one unchanged fixed80 joint10 controller.',
        'No true angle/speed/bias/distortion enters either diagnostic. No mode',
        'switching is enabled; no drive tracking/efficiency improvement measured.',
        '', '## Conditional Statement And Proof', '',
        'For stationary periodic `f(phi)=b+g(phi)`, `g(phi+pi)=-g(phi)`, exact',
        'uniform-phase and antipodal means recover `b` independently of sampling',
        'density. This is NOT exact reconstruction of unresolved sampled harmonics.',
        'Assume known `||f_second_derivative||<=H`, exact phase nodes, and cyclic',
        'gaps `h_i`. On each interval linear interpolation error is bounded by',
        '`H*(phi-left)*(right-phi)/2`. Integrating, summing and dividing by2pi gives',
        '`mean_error <= H*sum(h_i^3)/(24*pi) <= H*h_max^2/12`.',
        'Bounded node contamination `eta` adds at most `eta` because trapezoidal',
        'weights are positive and sum to1. Phase error `epsilon` adds at most',
        '`K*epsilon` for a known Lipschitz constant K. Time dependence requires',
        'another explicit bound. Motor current-noise R does NOT identify these',
        'constants and does not imply calibrated confidence or physical bias.',
        '', '## Deterministic Counterexample Repair', '',
        f"False DC error: {counterexample['old_vector_error']:.9f} -> {counterexample['phase_vector_error']:.9f},",
        f"reduction **{reduction:.4f}%**. Conditional error bound={counterexample['integrated_error_bound']:.9f}.",
        'This is a noise-free synthetic analytic comparison, NOT a stochastic',
        'motor improvement, scientific novelty proof or hardware validation.',
        '', 'All32 registered synthetic cases (no subset selected):', '',
        '| Odd harmonic | Density strength | Physical toy DC | Old vector error | New vector error | Conditional bound | Pass |',
        '|---:|---:|---|---:|---:|---:|---|']
    for r in prerequisite['synthetic_rows']:
        lines.append(f"| {r['harmonic']} | {r['density_strength']} | {r['evaluated_dc']} | {r['old_vector_error']:.6g} | {r['phase_vector_error']:.6g} | {r['integrated_error_bound']:.6g} | {r['bound_passed']} |")
    lines += ['', 'Harmonic1 lies exactly in the old least-squares basis, so the old',
        'estimator can be more accurate there. The new estimator is not universally',
        'better on this grid; the benefit is reduction of a particular density alias.',
        '', '## Important Counterexamples Still Present', '',
        f"Odd13 sampled on13equal phases repeated8times gives score={prerequisite['unresolved_alias']['phase']['phase_dc_norm']:.6g}",
        f"despite true phaseDC0; gap gate accepts it. Known curvature bound={prerequisite['unresolved_alias']['known_bound']:.6g}.",
        'Finite phase coverage without bandwidth/smoothness cannot guarantee',
        'separation: these samples are indistinguishable from a constant signal.',
        'The conditional bound is correctly too large to certify this artifact.',
        'More samples repeating the same aliased phases do not add information.']
    for s in prerequisite['stress']:
        lines.append(f"- {s['name']}: nonzero apparentDC={s['phase']['phase_dc_norm']:.9f}; augmented known bound={s['conditional_bound']:.9f}; pass={s['bound_passed']}.")
    lines += ['', 'Toy temporal/phase-error constants are known by construction; the',
        'controller cannot obtain them from truth. Do not transfer them to motors.',
        '', '## All Training Replays', '',
        '72 consumed training runs,6seed clusters x4cases x3distortions. Same',
        'original2.5s noise/quantization/dropout/delay/startup/load/drift. All',
        'eight historical control metrics and every old diagnostic window/score',
        'must match before a new score is considered eligible. Physical failures',
        'and unavailable phase scores remain recorded, not survivor-filtered.',
        '', '| Case | Distortion | Old eligible / 6 | New eligible / 6 | Old score per seed | New score per seed |',
        '|---|---|---:|---:|---|---|']
    for old_cell, new_cell in zip(parent['summary']['cells'], summary['cells']):
        for distortion in styles:
            old_values, new_values = old_cell['scores'][distortion], new_cell['scores'][distortion]
            fmt = lambda v: ', '.join('NA' if x is None else f'{x:.6g}' for x in v)
            lines.append(f"| {new_cell['scenario']} | {distortion} | {sum(x is not None for x in old_values)} | {sum(x is not None for x in new_values)} | {fmt(old_values)} | {fmt(new_values)} |")
    lines += ['', f"Rejected-window reasons (whole trajectories): {dict(rejected)}.",
        f"Ineligible run scores old/new={sum(not t['diagnostic']['eligible'] for t in parent['trials'])}/{sum(not t['diagnostic']['eligible'] for t in raw['trials'])} out of72.",
        'NA means abstention, NEVER0 or no disturbance. New gate requires >=60',
        'samples and maximum phasegap30degrees; primary median of17 windows',
        'over[.8,2.5)s requires all windows represented and >=80% accepted.',
        'Strictly uniform-phase weighting need not improve coverage/noise.',
        '', '## Prespecified Exploratory Gate', '', f"Gates: `{summary['gates']}`.",
        f"Gate passed: **{summary['diagnostic_gate_passed']}**.",
        '', '| Case | Eligible | AUROC constant vs none | AUROC constant vs current-sign |',
        '|---|---|---:|---:|']
    for c in summary['cells']:
        lines.append(f"| {c['scenario']} | {c['eligible']} | {c['auc_against_none']} | {c['auc_against_current_sign']} |")
    for p in summary['primary']:
        lines += ['', f"{p['scenario']}: differences={p['paired_joint_differences']};",
            f"test={p['test']}; Holm p={p['holm_adjusted_p']}."]
    lines += ['', 'Six SEEDS, not correlated windows, are the units. Two primary tests',
        'jointly require constant score higher than BOTH alternatives for the same',
        'seed. P-values on reused training seeds are exploratory only. Missing',
        'score blocks that case; no Holm family claim from an eligible subset.',
        'AUROC is descriptive, not a tuned threshold or validation accuracy.',
        '', '## Limits And Next', '',
        'Phase balancing fixes one mechanism of density bias; it cannot invent',
        'phase excitation in100ms or calibrate an unreliable flux estimate.',
        'Next study can investigate causal adaptive windows using complete phase',
        'cycles, with explicit staleness/temporal error and abstention. Freeze',
        'that new rule BEFORE its outcomes, do not extend these windows posthoc.',
        'Actual mode-switching controllers still require shared-command parallel',
        'observers and bumplessPI against strong fixed joint10/joint12 and an',
        'appropriate disturbance observer. No such new controller tested here.',
        'Final110200--110219 and older99200--99219 remain LOCKED UNOPENED.',
        'Model is averaged-voltage isotropic induction dynamics with fitted F2',
        'prior, not unique parameters derived from passport.80Hz is flux-reference',
        'modulation, not PWMcarrier. No physical switching/transient validation.',
        'No novelty, mechanical-angle, efficiency, deployment or safety claim.',
        '', '## Reproduce', '',
        '`python -m tools.study_phase_balanced_innovation --out <FRESH_DIRECTORY> --jobs 8`',
        '`python -m tools.report_phase_balanced_innovation <DIRECTORY>`',
        '', f"Raw SHA256 `{digest(raw_path)}`. {len(raw['source_sha256'])} sources verified.",
        f"Prerequisite SHA256 `{raw['prerequisite_sha256']}`. Runtime{raw['runtime_s']:.2f}s HOST only.", '']
    target = Path(__file__).resolve().parents[1]/'docs/phase_balanced_innovation_research.md'
    target.write_text('\n'.join(lines), encoding='utf-8')
    (directory/'analysis.json').write_text(json.dumps(summary, indent=2, allow_nan=False), encoding='utf-8')
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    print(report(args.directory))


if __name__ == '__main__':
    main()

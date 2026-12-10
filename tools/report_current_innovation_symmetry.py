"""Derived training-only diagnostic report; raw frozen evidence stays untouched."""

import argparse
import json
from pathlib import Path

import numpy as np

from tools.study_current_innovation_symmetry import digest, summarize, DISTORTIONS
from control.current_innovation_symmetry import InnovationSymmetry


def odd_harmonic_counterexample():
    # Uniform time samples with nonuniform phase density, no physical DC term.
    grid = np.linspace(-np.pi, np.pi, 10001)
    cdf = (grid+np.pi+.6*np.sin(3*grid)/3)/(2*np.pi)
    phase = np.interp((np.arange(100)+.5)/100, cdf, grid)
    diagnostic = InnovationSymmetry(np.eye(2))
    for k, p in enumerate(phase):
        diagnostic.observe(sample_index=10*k, received_index=10*k,
            measured_current=[np.cos(3*p), 0.], prior_current=[0., 0.],
            prior_flux=[.35*np.cos(p), .35*np.sin(p)])
    window = diagnostic.finish(received_index=1000)[0]
    return dict(phase_density='(1+0.6*cos(3*phi))/(2*pi)',
        residual='[cos(3*phi),0]', uniform_phase_mean=[0., 0.],
        continuous_time_weighted_intercept=.3,
        exact_antipodal_defect=float(np.max(abs(np.cos(3*phase)+np.cos(3*(phase+np.pi))))),
        accepted_window=window,
        interpretation='fit intercept is NOT necessarily the antipodal-even physical component')


def report(directory):
    path = directory/'results.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    summary = summarize(raw['trials'])
    if summary != raw['summary'] or any(digest(p) != h for p, h in raw['source_sha256'].items()):
        raise ValueError('frozen evidence summary/sources changed')
    counterexample = odd_harmonic_counterexample()
    counterexample['derived_source_sha256'] = digest(__file__)
    (directory/'odd_harmonic_counterexample.json').write_text(json.dumps(counterexample, indent=2, allow_nan=False), encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 12,
        'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout='constrained')
    styles = dict(none=('o', '-'), constant=('s', '--'), current_sign=('^', ':'))
    for axis, cell in zip(axes.flat, summary['cells']):
        for distortion in DISTORTIONS:
            marker, line = styles[distortion]
            score = [np.nan if v is None else v for v in cell['scores'][distortion]]
            axis.plot(np.arange(1, 7), score, color='black', marker=marker, linestyle=line,
                markerfacecolor='white', markersize=5,
                label=f"{distortion.replace('_', ' ')} ({sum(v is not None for v in cell['scores'][distortion])}/6 scored)")
        axis.set(title=cell['scenario'].replace('_', ' '), xlabel='Training seed index (108204-108209)',
            ylabel='Fitted intercept norm (sensor-R units)', xticks=np.arange(1, 7))
        axis.grid(axis='y', color='.85', linewidth=.6)
        axis.legend(loc='best', fontsize=10, frameon=False)
    for suffix in ('png', 'svg'):
        fig.savefig(directory/f'current_innovation_symmetry.{suffix}', dpi=180)
    plt.close(fig)
    lines = ['# Current-innovation symmetry: training-only prerequisite', '',
        '## Scope', '',
        '72 unchanged fixed80 joint10 loops on six ALREADY CONSUMED training seeds.',
        'This diagnoses a possible mode-selection signal; it does not test a new',
        'controller. No new seeds, final holdout, true-angle input or hardware.',
        'Both historical fixed80 joint10 and joint12 remain strong controller',
        'references for a future control comparison; only joint10 is instrumented',
        'here. Their trajectories cannot be mixed into a common-input likelihood.',
        '', '## Algebra Versus Physical Identification', '',
        '`z(phi)=a0+ac*cos(phi)+as*sin(phi)` implies antipodal sum `2*a0`.',
        'Least squares extracts its constant component using fixed sensor-R',
        'whitening and timestamp-prior ESTIMATED rotor-flux phase. Sensor-R units',
        'are dimensionless current-noise units, NOT volts, calibrated posterior',
        'probability, independent white samples or a mechanical shaft angle.',
        'Adaptive observers may suppress stationary innovations. DC content can',
        'also arise from transient/mismatched dynamics; the algebra alone does',
        'not establish that its magnitude identifies stationary voltage bias.',
        '', '## Every Case And Coverage', '',
        '| Case | Extra voltage | Eligible seeds / 6 | Accepted windows per seed / 17 | Score per seed |',
        '|---|---|---:|---|---|']
    for cell in summary['cells']:
        for distortion in DISTORTIONS:
            trials = [t for t in raw['trials'] if t['row']['scenario'] == cell['scenario'] and t['row']['distortion'] == distortion]
            n = sum(t['diagnostic']['eligible'] for t in trials)
            score = ['NA' if v is None else f'{v:.6g}' for v in cell['scores'][distortion]]
            lines.append(f"| {cell['scenario']} | {distortion} | {n} | {cell['accepted_windows'][distortion]} | {', '.join(score)} |")
    lines += ['', 'NA means abstention/incomplete evidence, NOT zero error. Seed order',
        '108204 through108209. Primary fixed score is the median even norm over',
        'accepted100ms windows in[.8,2.5)s; >=80% coverage of all17 windows.',
        'No substitution of a favorable secondary score after viewing outcomes.',
        '', '## Exploratory Separation', '',
        '| Case | All comparisons eligible | AUROC constant vs none | AUROC constant vs current-sign |',
        '|---|---|---:|---:|']
    for cell in summary['cells']:
        lines.append(f"| {cell['scenario']} | {cell['eligible']} | {cell['auc_against_none']} | {cell['auc_against_current_sign']} |")
    for primary in summary['primary']:
        lines += ['', f"{primary['scenario']}: joint paired differences={primary['paired_joint_differences']};",
            f"sign test={primary['test']}; Holm adjusted p={primary['holm_adjusted_p']}."]
    lines += ['', 'Differences = max(none,current-sign)-constant for the SAME seed.',
        'Negative means constant is higher than BOTH alternatives. Six seeds',
        'are units, NOT1700windows/time samples. Holm family includes TWO',
        'prespecified degraded cases. These seeds are reused training data;',
        'even small p-values here are not fresh independent confirmation.',
        'AUROC is descriptive and no threshold classifier has been validated.',
        '', '## Registered Gate', '', f"Gates: `{summary['gates']}`.",
        f"Diagnostic gate passed: **{summary['diagnostic_gate_passed']}**.",
        '', f"Ineligible diagnostic runs: {sum(not t['diagnostic']['eligible'] for t in raw['trials'])}/72.",
        'All72 physical loops complete and all historical metric identities match.',
        'Abstention means missing reliable phase coverage, not simulation failure.',
        'Do not calculate AUROC/sign tests after removing these runs.',
        '', 'Controller identity must match all historical metric rows at',
        'rtol1e-9/atol1e-10. Both original successes and failures remain.',
        'The diagnostic is not automatically allowed to control mode switches.',
        'Even a diagnostic pass would need causal closed-loop comparison against',
        'fixed joint10/joint12 and a disturbance observer, common voltage histories',
        'for parallel observers, bumpless PI state, and fresh frozen validation.',
        '', '## Analytic Counterexample To Unqualified Symmetry Interpretation', '',
        'Let `z(phi)=[cos(3*phi),0]` and phase sampling density be',
        '`w(phi)=(1+0.6*cos(3*phi))/(2*pi)`. This residual is strictly',
        'antipodal-ODD: `z(phi)+z(phi+pi)=0`, and its uniform-phase DC is zero.',
        'Nevertheless `E_w[z]=[0.3,0]`, while cos/sin first harmonics are',
        'orthogonal to this DC under this density. The sampled first-harmonic',
        'regression therefore recovers a nonzero intercept. This is an exact',
        'conditional analytic counterexample, not a stochastic motor result.',
        f"100 deterministic samples: fitted intercept norm={counterexample['accepted_window']['even_norm']:.9f};",
        f"even fraction={counterexample['accepted_window']['even_fraction']:.12f};",
        f"antipodal defect={counterexample['exact_antipodal_defect']:.3g};",
        f"phase bins={counterexample['accepted_window']['phase_bins']}, condition={counterexample['accepted_window']['design_condition']:.6g}.",
        'The existing coverage gate accepts this window. Accordingly the',
        'variable named even_norm is a fitted-intercept proxy, not a guaranteed',
        'physical even component for general harmonic signals. Preserve frozen',
        'evidence; do not patch the old algorithm or redefine its primary score.',
        'Next isolated variant should explicitly equalize phase-sector weights',
        'and/or compare opposite-phase bins; stress higher odd harmonics and',
        'partial coverage, timestamps and flux-phase errors before motor use.',
        'Any new variant must retain abstention and current-only inputs. No',
        'threshold/classifier retuning on a final holdout.',
        '', '## Reproduce And Limits', '',
        '`python -m tools.study_current_innovation_symmetry --out <FRESH_DIRECTORY> --jobs 8`',
        '`python -m tools.report_current_innovation_symmetry <DIRECTORY>`',
        '', f"Raw SHA256 `{digest(path)}`; {len(raw['source_sha256'])} frozen sources verified.",
        f"Host runtime{raw['runtime_s']:.2f}s, NOT MCU timing.",
        'Model: linear averaged-voltage isotropic motor, fitted AIR56B2 F2 prior.',
        '80Hz is flux-reference modulation, NOT actual PWM carrier; no switching',
        'deadtime/gate-timing/saturation/core-loss/bearing-current validation.',
        'No total-efficiency, novelty, absolute-angle, hardware approval claim.',
        'Final110200--110219 and older99200--99219 remain unopened.', '']
    target = Path(__file__).resolve().parents[1]/'docs/current_innovation_symmetry_research.md'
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

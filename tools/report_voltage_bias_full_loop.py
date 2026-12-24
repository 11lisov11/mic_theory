"""Show every distortion/case, paired seed tests and failed generalization gates."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A
from tools.analyze_voltage_bias_full_loop import summarize, CASES, DISTORTIONS

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(raw):
    summary = summarize(raw['rows'])
    if summary != raw['summary']:
        raise ValueError('seed summary not reproducible')
    if any(digest(p) != h for p, h in raw['source_sha256'].items()):
        raise ValueError('frozen sources changed')
    return summary


def plot(summary, directory):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 10})
    labels = ['Nominal', 'Parameter\ndrift', 'Composite', 'Low-speed\ncomposite']
    lookup = {(c['scenario'], c['distortion']): c for c in summary['cells']}
    fig, axes = plt.subplots(2, 3, figsize=(13.8, 8.))
    fig.subplots_adjust(left=.08, right=.98, top=.85, bottom=.13, hspace=.65, wspace=.35)
    for j, distortion in enumerate(DISTORTIONS):
        axis, current_axis = axes[0, j], axes[1, j]
        for mode, offset, color, hatch, label in (
                ('joint10', -.15, '.88', '', 'Joint10 fixed80'),
                ('bias_projected', .15, '.5', '//', 'Joint12 bias-aware fixed80')):
            means = [lookup[c, distortion]['arms'][mode]['tracking_mae_rad_s'] for c in CASES]
            currents = [lookup[c, distortion]['arms'][mode]['peak_current_a'] for c in CASES]
            positions = np.arange(4)+offset
            axis.bar(positions, [np.nan if v is None else v for v in means], width=.28,
                     color=color, edgecolor='black', hatch=hatch, label=label)
            current_axis.bar(positions, currents, width=.28, color=color, edgecolor='black', hatch=hatch)
            for i, case in enumerate(CASES):
                failures = lookup[case, distortion]['arms'][mode]['failed_runs']
                if failures:
                    axis.text(positions[i], .5, f'{failures}/6 failed', transform=axis.get_xaxis_transform(),
                              rotation=90, ha='center', va='center', fontsize=9)
                    current_axis.text(positions[i], .65, 'partial', transform=current_axis.get_xaxis_transform(),
                                      rotation=90, ha='center', fontsize=8)
        axis.set_title(f'Extra voltage distortion: {distortion.replace("_", " ")}', fontsize=11, pad=12)
        axis.set_yscale('symlog', linthresh=.1)
        current_axis.axhline(OCTOBER_ALPHA_BETA_MARKER_A, label="October simulation marker", color='black', ls='--', lw=1)
        if j == 0:
            axis.set_ylabel('Actual speed tracking MAE (rad/s)')
            current_axis.set_ylabel('Maximum alpha-beta current (A)')
        for ax in (axis, current_axis):
            ax.set_xticks(np.arange(4), labels)
            ax.grid(axis='y', alpha=.2)
            ax.set_axisbelow(True)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', bbox_to_anchor=(.5, .94), ncol=2, frameon=False)
    fig.suptitle('Full noisy startup on six fresh exploratory seed clusters', fontsize=14, y=.99)
    fig.text(.5, .035, 'Same physical/noise seeds and fixed 80 Hz budget; failure bars are partial, not safety evidence. Final holdout unopened.', ha='center', fontsize=10)
    fig.savefig(directory/'full_loop_comparison.png', dpi=180)
    fig.savefig(directory/'full_loop_comparison.svg')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    path = args.directory/'results.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    summary = validate(raw)
    plot(summary, args.directory)
    lines = ['# Fresh-seed noisy full-startup voltage-bias comparison', '',
        '## Registered Scope', '',
        '144 runs: six NEW exploratory seedclusters108204--108209 x4cases x3distortions',
        'x2fixed80 arms;2.5s perrun. Full physical startup/load/Rsdrift and actual',
        'speed ramp, Gaussiancurrentnoise/impulses/quantization/dropouts/delay where',
        'applicable. Timestamp ring starts at0 with full10/12D priors; no missing',
        'pre-horizon history. Policy receives currents only, never true voltagebias,',
        'speed, flux or motor parameters. True state is evaluation/model only.', '',
        'Same6seeds are shared across cases/arms/distortions. Six seedclusters, NOT',
        'millions of time samples, are the statistical units. Final holdoutUNOPENED.',
        'Constant extra bias is a seeded normal(0,1V) two-axis vector. current_sign',
        'is the assumed mismatched1V*tanh(actualcurrent/.05A) disturbance. Neither',
        'is identified hardware behavior. Current1.35A is a research alpha-beta',
        'criterion, not phase RMS/IPM authorization. F2prior is fitted, not uniquely',
        'deduced from nameplate. Linear averaged-voltage isotropic model only.', '',
        'Initial shadow attempt aborted BEFORE newseed opening: global/reference',
        'phase versus frozen block-local phase altered quantized samples. Reused',
        'the original fixed80 block implementation; no tolerance relaxation.',
        'Two registered old reference runs then reproduced six metrics within',
        'relative1e-9/absolute1e-10. Aborted prerequisite evidence retained.', '',
        '## All Case Outcomes', '',
        '| Case | Extra voltage | Complete runs base/new | Tracking MAE base/new rad/s | Tracking ratio | Copper ratio | Voltage-cost ratio | Peak base/new A | Breach steps base/new |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    def fmt(value):
        return 'UNAVAILABLE' if value is None else f'{value:.6g}'
    for c in summary['cells']:
        b, a = c['arms']['joint10'], c['arms']['bias_projected']
        lines.append(f"| {c['scenario']} | {c['distortion']} | {6-b['failed_runs']}/{6-a['failed_runs']} | {fmt(b['tracking_mae_rad_s'])}/{fmt(a['tracking_mae_rad_s'])} | {fmt(c['ratios']['tracking_mae_rad_s'])} | {fmt(c['ratios']['copper_energy_j'])} | {fmt(c['ratios']['command_voltage_norm_integral_v2s'])} | {b['peak_current_a']:.6f}/{a['peak_current_a']:.6f} | {b['criterion_breach_steps']}/{a['criterion_breach_steps']} |")
    lines += ['', '## Prespecified Primary Tests', '',
        'One-sided paired SEED sign test: improvement probability null<=.5 under',
        'the specified independent simulated seed distribution. Holm family of TWO',
        'cases (parameter_drift/composite,constant distortion),alpha.05. Direction',
        'test, not a confidence bound on the mean percentage or universal behavior.',
        'No failed pair discarded, no optional seed additions, no test of timepoints.', '']
    for p in summary['primary']:
        lines.append(f"{p['scenario']}: eligible={p['eligible']}; tracking ratio={fmt(p['tracking_ratio'])}; test={p['test']}; Holm p={p['holm_adjusted_p']}.")
        valid_ratios = [pair['candidate_mae']/pair['baseline_mae'] for pair in p['pairs']
            if pair['eligible'] and pair['baseline_mae'] is not None and pair['baseline_mae'] > 0 and pair['candidate_mae'] is not None]
        if len(valid_ratios) == 6:
            lines.append(f"Supplementary DESCRIPTIVE median paired ratio={np.median(valid_ratios):.9f}; not a preregistered significance test or effect confidence interval.")
        for pair in p['pairs']:
            lines.append(f"- Seed{pair['seed']}: baseline={fmt(pair['baseline_mae'])}, candidate={fmt(pair['candidate_mae'])}, difference={fmt(pair['difference'])}; eligible={pair['eligible']}.")
        lines.append('')
    lines += ['## Full Gate', '', f"Registered gates: {summary['gates']}.",
        f"Full gate passed: {summary['full_gate_passed']}. Completed trials{summary['complete_trials']}/144; failed{summary['failed_trials']}.", '',
        'Primary benefit does NOT imply transfer if no-bias/mismatch/current/cost',
        'gates fail. Cost/noninferiority gates are finite-sample descriptive, not',
        'additional certified confidence tests. Current peaks for failed runs are',
        'partial trajectories, not evidence of safe operation. Report all effects,',
        'not just the most favorable case. This compares nuisance augmentation',
        'against a bias-unmodeled reference, not a new information-seeking law.', '',
        'Mean tracking ratios can be dominated by a catastrophic baseline seed:',
        'seed108204 has very large errors under constant bias. Six paired values',
        'and supplementary median ratios are retained to avoid advertising a',
        'mean-ratio improvement as a typical improvement or an error bound.',
        'A primary sign-test result is conditional statistical evidence for the',
        'specified simulated distortion distribution, not final confirmation.',
        'No claim of universal superiority when ANY registered full gate fails.',
        '80Hz is FLUX-REFERENCE modulation, not PWM switching carrier. Actual',
        'gate timing/deadtime/saturation/core/switching losses are not simulated.', '',
        '## Posterior Check', '',
        'For complete candidate none/constant runs, bias95%ellipse occupancy below',
        'uses the2D Gaussian chi-square cutoff. Timepoints are correlated; the',
        'occupancy is diagnostic, NOT a calibrated independent coverage interval.',
        'Parameter/model mismatch and Qchoice can invalidate a Gaussian posterior.', '']
    for case in CASES:
        for distortion in ('none', 'constant'):
            group = [r for r in raw['rows'] if r['scenario'] == case and r['distortion'] == distortion and r['mode'] == 'bias_projected']
            lines.append(f"- {case}/{distortion}: perseedoccupancy="+str([{k: r[k] for k in ('seed', 'failure', 'bias_95_ellipse_occupancy', 'bias_ellipse_invalid_samples')} for r in group]))
    lines += ['', '## Next', '',
        'Do not reopen these seeds as confirmation or retune on the final holdout.',
        'If fullgate fails, isolate the failing noise/mismatch regime using old',
        'training trajectories and current-only confidence diagnostics. Preserve',
        'a strong fixed80 baseline and include disturbance-observer alternatives',
        'before claiming an information-seeking law superior. Freeze any new rule',
        'and primary gates BEFORE reserving fresh experiments. No novelty, final',
        'confirmation, absolute shaft-angle observability or hardware approval.', '',
        '## Reproduce', '',
        '`python -m tools.study_voltage_bias_full_loop --out <FRESH_DIRECTORY> --jobs 8`',
        '`python -m tools.analyze_voltage_bias_full_loop <DIRECTORY>`',
        '`python -m tools.report_voltage_bias_full_loop <DIRECTORY>`', '',
        f"Raw SHA256 `{digest(path)}`. Host runtime{raw['runtime_s']:.2f}s; no MCU timing claim.",
        'Source hashes and bundle frozen/rechecked. Final tests in checkpoint.']
    (ROOT/'docs/voltage_bias_full_loop_research.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(json.dumps(dict(primary=summary['primary'], gates=summary['gates']), indent=2))


if __name__ == '__main__':
    main()

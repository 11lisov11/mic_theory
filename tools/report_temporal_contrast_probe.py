"""All-outcome report for restricted synthetic sensing; no motor/PWM claim."""

import argparse
import json
from pathlib import Path

import numpy as np

from tools.study_temporal_contrast_probe import digest, summarize, arm_coefficients, CASES, SEEDS
from control.temporal_contrast_probe import TIMES, BASE_OMEGA, schedule, coefficients, geometry


def report(directory):
    path = directory/'results.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    planning = json.loads((directory/'planning.json').read_text(encoding='utf-8'))
    pre = json.loads((directory/'prerequisite.json').read_text(encoding='utf-8'))
    if (summarize(raw['rows']) != raw['summary'] or digest(directory/'planning.json') != raw['planning_sha256']
            or digest(directory/'prerequisite.json') != raw['prerequisite_sha256']
            or any(digest(p) != h for p, h in raw['source_sha256'].items())
            or any(digest(p) != h for p, h in raw['historical_source_sha256'].items())):
        raise ValueError('frozen sources/planning/outcomes changed')
    summary = raw['summary']
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 12, 'svg.fonttype': 'none',
        'axes.spines.top': False, 'axes.spines.right': False})
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout='constrained')
    p0 = BASE_OMEGA*TIMES
    pp = schedule(TIMES, coefficients(1/3))
    pm = schedule(TIMES, coefficients(1/3, (1, 1, -1)))
    for p, line, label in ((p0, ':', 'Unprobed'), (pp, '-', 'Aligned signs'), (pm, '--', 'Opposite fifth sign')):
        discrepancy = .5+.5*np.cos(2*p)-np.cos(BASE_OMEGA*TIMES)*np.cos(p)
        axes[0].plot(TIMES, discrepancy, color='black', linestyle=line, linewidth=1., label=label)
    axes[0].set(title='Specific two-hypothesis contrast', xlabel='Time (s)', ylabel='Noise-free response difference')
    axes[0].legend(loc='upper left', frameon=False, fontsize=10)
    axes[0].grid(axis='y', color='.85', linewidth=.6)
    arms = arm_coefficients(planning)
    names = ['single3', 'fixed_plus', 'fixed_minus', 'planned']
    labels = ['Single 3', 'Fixed aligned', 'Fixed opposite', 'Planned']
    factors = [geometry(TIMES, schedule(TIMES, arms[a]))['dc_variance_factor'] for a in names]
    axes[1].bar(np.arange(4), factors, color='white', edgecolor='black', hatch=['', '//', 'xx', '..'])
    axes[1].set(xticks=np.arange(4), xticklabels=labels, title='Exact conditional variance factor (iid)',
        ylabel='DC covariance scale factor')
    axes[1].tick_params(axis='x', rotation=15)
    axes[1].grid(axis='y', color='.85', linewidth=.6)
    for suffix in ('png', 'svg'):
        figure.savefig(directory/f'controlled_phase_geometry.{suffix}', dpi=180)
    plt.close(figure)
    figure, axes = plt.subplots(2, 2, figsize=(12, 8), layout='constrained')
    for axis, cell in zip(axes.flat, summary['cells']):
        values = [cell['arms'][a]['rmse'] for a in names]
        axis.bar(np.arange(4), values, color='white', edgecolor='black', hatch=['', '//', 'xx', '..'])
        axis.set(xticks=np.arange(4), xticklabels=labels, title=cell['case'].replace('_', ' '),
            ylabel='Two-axis DC RMSE (toy response units)')
        axis.tick_params(axis='x', rotation=15)
        axis.grid(axis='y', color='.85', linewidth=.6)
    for suffix in ('png', 'svg'):
        figure.savefig(directory/f'fresh_synthetic_outcomes.{suffix}', dpi=180)
    plt.close(figure)
    lines = ['# Temporal contrast: controlled-phase sensing prerequisite', '', '## Main Finding', '',
        'Known small phase-time perturbations remove the specific unprobed',
        'temporal/phase ambiguity in a restricted two-axis sensing TOY. This is',
        'NOT an induction-motor dynamics experiment, mechanical-angle estimator,',
        'new firmware or physically legal equivalent-torque PWM command.',
        'Algorithm receives externally commanded probe coordinate, timestamps',
        'and measured responses, not unknown true rotor angle/model parameters.',
        '', 'The planner selects EXACTLY the preregistered strong fixed aligned',
        'multisine. No additional adaptive-design advantage or scientific novelty',
        'established. Comparisons to the opposite-sign ablation must not be',
        'advertised as superiority over the strongest fixed reference.',
        '', '## Identifiability And Equal Budgets', '',
        'Signal familyX=[1,cos(2phi),sin(2phi),cos(omega*t)cos(phi),sin(omega*t)cos(phi)].',
        'Unknown coefficients5x2, known omega=2pi*4. Atphi=omega*t, fourth column',
        'equals half of first plus half of second: DC unidentifiable. All192',
        'unprobed rows explicitly abstain, not fabricated pseudoinverse estimates.',
        'Controlledphase modulation makes the tested coded designs fullrank.',
        'Faithful commanded/realized phase is an ASSUMPTION, tested as mismatch.',
        '', 'Every coded arm uses EXACT same .5s duration,4pi meanphaseadvance,',
        '.0025rad^2s deviationenergy and3.55305758439rad^2/s derivativeenergy.',
        'Aligned/opposite mixtures additionally have identical amplitude spectrum.',
        'Analytic peakupperbounds<=.18rad and<=6rad/s hold. Actualpeakwaveforms',
        'can differ; these are NOT motorvoltage/Cu/switching/torqueripple budgets.',
        'Smallphase expansion shows third/fifth components sharing a difference',
        'frequency in the ambiguous-direction contrast. Signs can reinforce or',
        'cancel despite equal signalenergy. Conditional variance geometry, not',
        'a general claim of arbitrary unknown timevariation identifiability.',
        '', f"Selected coefficients: `{planning['selected']['coefficients']}`.",
        f"Feasible signed candidate entries: {len(planning['candidates'])} (contains duplicate endpoint designs).",
        f"Predicted exact matched-model RMSE ratios vs single3: `{pre['predicted_matched_rmse_ratios']}`.",
        'The exact conditional expected improvement is about11%, NOT the finite',
        'MonteCarlo point estimate or an error bound. Preserve the larger15%',
        'preregistered practical target; no relaxation after inspecting geometry.',
        '', '## All Fresh Synthetic Outcomes', '',
        '48fresh synthetic seedclusters820600--820647 x4cases x5arms=960rows.',
        'Unknown coefficients/noise shared across arms. Same48clusters across',
        'cases;48independent statistical units, NOT1000samples pertrial.',
        'SensorRanisotropic; matchediid andAR1rho.6 handled by declaredGLSnoise',
        'model. Phase-coordinate mismatch and5%temporal-frequency mismatch',
        'are retained as failures of transfer, not corrected with truth.',
        '', '| Case | Arm | Usable / 48 | Failures | DC RMSE | Median DC error |',
        '|---|---|---:|---:|---:|---:|']
    for cell in summary['cells']:
        for arm, data in cell['arms'].items():
            fmt = lambda x: 'NA' if x is None else f'{x:.9g}'
            lines.append(f"| {cell['case']} | {arm} | {48-data['abstentions']} | {data['failures']} | {fmt(data['rmse'])} | {fmt(data['median_error'])} |")
    lines += ['', 'No failed/abstaining row discarded. All768coded rows complete;',
        'unprobed abstention is the expected structural-null result. Conditional',
        'SVD variancefactor is not an empirically calibrated confidence ellipse.',
        '', '## Prespecified Primary Family', '',
        'One-sided paired SEED sign tests for planned versus single3 in the TWO',
        'matched cases, HolmFWER.05. Tests direction, not a magnitude guarantee.',
        'Fresh synthetic testing is not final motor-model or hardware validation.']
    for p in summary['primary']:
        lines += ['', f"{p['case']}: RMSE ratio={p['rmse_ratio']:.9f}, point reduction={100*(1-p['rmse_ratio']):.4f}%;",
            f"signtest={p['test']}; HolmP={p['holm_p']:.9f}."]
    lines += ['', 'Both directional tests pass, but BOTH observed effect ratios exceed',
        '.85: the >=15% practical target FAILS. The exact analytical expectation',
        'also predicts less than15%. This is not a rounding excuse to claimpass.',
        f"Planned/strongfixed aligned RMSE ratios: `{summary['strong_reference_ratios']}`.",
        'They are1.0: identical code and estimates, not a new adaptivegain.',
        f"Out-of-model planned/single3 ratios: `{summary['stress_reference_ratios']}`.",
        '5%temporal-frequency mismatch produces much larger errors. Restricting',
        'nuisance frequency is essential to this toy; no universal control claim.',
        '', f"Registered gates: `{summary['gates']}`.",
        f"Full transfer gate passed: **{summary['full_transfer_gate_passed']}**.",
        '', '## All48 Seed Pairs In Both Primary Cases', '',
        '| Seed | IID single / planned / difference | AR single / planned / difference |',
        '|---:|---|---|']
    for s in SEEDS:
        entries = []
        for case in CASES[:2]:
            old, new = [next(r for r in raw['rows'] if r['seed'] == s and r['case'] == case and r['arm'] == a)['error_norm'] for a in ('single3', 'planned')]
            entries.append(f'{old:.9g} / {new:.9g} / {new-old:.9g}')
        lines.append(f"| {s} | {entries[0]} | {entries[1]} |")
    lines += ['', '## Literature Boundary', '',
        'Phase-coupled multisines already appear in Tiels, Schoukens and',
        'Schoukens, [Initial estimates for Wiener-Hammerstein models using',
        'phase-coupled multisines](https://arxiv.org/abs/1612.04568). Constrained',
        'multisine identification of electric drive trains is also published:',
        '[IFAC2020paper](https://www.sciencedirect.com/science/article/pii/S2405896320317766).',
        'Inference: a generic information-based multisinephase optimizer is not',
        'byitself an established new scientific contribution. This limited search',
        'does not prove that the particular conditional calculation is new.',
        'The inductionmotor sensing route through anisotropies and switching',
        'transients is covered in [Holtzoverview](https://ieeeiciea.org/2006/download/keynote2A.pdf).',
        'Toycontrolledphase is not a substitute for physical angle-dependent',
        'measurements or a mechanism validated on AIR56B2.',
        '', '## Concrete Next Work', '',
        'Do not keep searching relativephases in this toy: the planned code is',
        'already identical to a strong fixed analytical reference. The open',
        'issue is robustness to unmodeled temporal dynamics and a physically',
        'available sensing coordinate. A useful next prerequisite is explicit',
        'common-command logging and parallel current-only joint10/joint12',
        'observers, then an appropriate odd/current-dependent disturbance model.',
        'No tuning on final motorholdout; freeze fresh full-loop protocol first.',
        '', '## Reproduce And Integrity', '',
        '`python -m tools.study_temporal_contrast_probe --out <FRESH_DIRECTORY>`',
        '`python -m tools.report_temporal_contrast_probe <DIRECTORY>`',
        '', f"RawSHA `{digest(path)}`; planningSHA `{raw['planning_sha256']}`; prerequisiteSHA `{raw['prerequisite_sha256']}`.",
        f"{len(raw['source_sha256'])} new + {len(raw['historical_source_sha256'])} historical source hashes unchanged.",
        f"Hostruntime{raw['runtime_s']:.3f}s, not embedded timing.",
        'Synthetic820600--820647 NOW CONSUMED. Further synthetic820700--820747',
        'andmotor110200--110219/99200--99219 remain LOCKEDUNOPENED.',
        'No motorplant, actualPWMgates, hardwarecommands, novelty, mechanical',
        'shaftangle, totaldriveefficiency, firmware or deployment validation.', '']
    target = Path(__file__).resolve().parents[1]/'docs/temporal_contrast_probe_research.md'
    target.write_text('\n'.join(lines), encoding='utf-8')
    (directory/'analysis.json').write_text(json.dumps(summary, indent=2, allow_nan=False), encoding='utf-8')
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    print(report(parser.parse_args().directory))

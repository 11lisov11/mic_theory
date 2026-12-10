"""Derived all-outcome acquisition report, not controller-gain evidence."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from tools.study_cycle_window_innovation import analyze, PARENT, PARENT_SHA
from tools.study_voltage_bias_full_loop import digest, CASES, DISTORTIONS, SEEDS
from control.cycle_window_innovation import ARMS


def acquisition_by_seed(raw_trials, case, arm=None):
    result = []
    for seed in SEEDS:
        group = [t for t in raw_trials if t['row']['scenario'] == case and t['row']['seed'] == seed]
        if len(group) != 3:
            raise ValueError('three distortion rows per seed required')
        result.append(float(np.mean([t['diagnostics'][arm]['coverage'] if arm else t['diagnostic']['coverage'] for t in group])))
    return result


def report(directory):
    path = directory/'results.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    parent = json.loads(PARENT.read_text(encoding='utf-8'))
    pre = json.loads((directory/'prerequisite.json').read_text(encoding='utf-8'))
    if (digest(PARENT) != PARENT_SHA or any(digest(p) != h for p, h in raw['source_sha256'].items())
            or digest(directory/'observations.json') != raw['observations_sha256']
            or digest(directory/'prerequisite.json') != raw['prerequisite_sha256']
            or analyze(raw['trials']) != raw['summary']):
        raise ValueError('frozen evidence/source/summary identity changed')
    summary = raw['summary']
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 12,
        'svg.fonttype': 'none', 'axes.spines.top': False, 'axes.spines.right': False})
    figure, axis = plt.subplots(figsize=(11, 5), layout='constrained')
    patterns = ['', '///', 'xx']
    labels = ('Fixed 100 ms', 'Adaptive geometry', 'Adaptive guarded')
    acquisition_rows = []
    for method_index, arm in enumerate((None, *ARMS)):
        source = parent['trials'] if arm is None else raw['trials']
        means, lower, upper = [], [], []
        for case in CASES:
            values = acquisition_by_seed(source, case, arm)
            mean = float(np.mean(values))
            means.append(mean)
            lower.append(mean-min(values))
            upper.append(max(values)-mean)
            acquisition_rows.append(dict(method=labels[method_index], scenario=case,
                mean_tick_coverage=mean, seed_cluster_coverage=values))
        axis.bar(np.arange(4)+.23*(method_index-1), means, width=.22, color='white', edgecolor='black',
            hatch=patterns[method_index], label=labels[method_index], yerr=[lower, upper],
            error_kw=dict(capsize=3, linewidth=.8))
    axis.set(xticks=np.arange(4), xticklabels=['Nominal', 'Parameter drift', 'Composite', 'Low speed'],
        ylabel='Accepted tick fraction', ylim=(0., 1.15),
        title='Diagnostic acquisition only; whiskers show six-seed range')
    axis.legend(loc='upper right', frameon=False, fontsize=10)
    axis.grid(axis='y', color='.85', linewidth=.6)
    for suffix in ('png', 'svg'):
        figure.savefig(directory/f'acquisition_comparison.{suffix}', dpi=180)
    plt.close(figure)
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
    for ax, kind in zip(axes, ('step', 'temporal_alias')):
        from tools.study_cycle_window_innovation import synthetic_observations
        toy = np.array(synthetic_observations(kind))
        ax.plot(toy[:, 0]*.0001, toy[:, 3], color='black', linewidth=1., label='Observed innovation alpha')
        ax.set(xlabel='Sample time (s)', ylabel='Toy innovation (identity-R units)',
            title='Abrupt change: guard abstains' if kind == 'step' else
                'Temporal alias: guard accepts\nIdentical trace for phase DC 0.5 and instantaneous DC 0')
        ax.grid(axis='y', color='.85', linewidth=.6)
        if kind == 'step':
            ax.legend(loc='upper left', frameon=False, fontsize=9)
    for suffix in ('png', 'svg'):
        figure.savefig(directory/f'temporal_guard_limits.{suffix}', dpi=180)
    plt.close(figure)
    lines = ['# Causal adaptive current-innovation acquisition', '', '## Scope', '',
        'Two NEW acquisition diagnostics, NOT controllers. Same72 consumed',
        'training loops and common current-prior histories as frozen fixed80',
        'joint10. Fixed100ms phase diagnostic is the acquisition reference.',
        'All historical controller and harmonic/phase-diagnostic identities are',
        'retained. No new seed, final holdout, hardware or actual mode switching.',
        '', '## Rule Frozen Before Outcomes', '',
        'At each100ms endpoint, try past100/200/300/400/500/600ms. Require >=60',
        'valid measured-current innovations and maximum estimated-flux phasegap',
        '30deg; oldestactualsampleage including receipt delay <=601ms.',
        'Geometry arm uses shortest passing whole-window phaseDCnorm.',
        'Guarded arm additionally requires full phasecoverage in BOTH timehalves',
        'and vector disagreement <=0.25+0.1*max(earlyDCnorm,lateDCnorm). Its primary',
        'score is the shortest passing window LATEHALF DCnorm. No tuning.',
        'Threshold is exploratory engineering, not calibrated confidence.',
        'Insufficient coverage/disagreement means abstention, NEVER0.',
        '', '## Conditional Time Bound And Counterexample', '',
        'If a KNOWN temporalLipschitz L bounds residual change versus sampleage,',
        'positive phaseweights add at most L*oldestage to the conditional',
        'interpolation bound. L is unknown in motor runs. Early/late agreement',
        'cannot identify L or certify instantaneous bias. Scores average history.',
        '', 'Toy stable250ms phaseperiod: fixed100ms rejects; geometry and guarded',
        'acquire in300/500ms. Their vector errors versus toyDC[.2,-.1]:',
        f"`{pre['stable_vector_errors']}`. No noise/physicalmotor gain claim.",
        'Toy +1alphaDC step at550ms: geometry accepts a stale mixture while the',
        'guarded arm rejects. This is a controlled prerequisite, not calibration.',
        '', 'Crucial retained counterexample: for phi(t)=omega*t,',
        '`cos(phi(t))^2` can be generated by stationaryf(phi)=.5+.5*cos(2phi)',
        'with phaseDC.5 OR time-varying oddf(t,phi)=cos(omega*t)*cos(phi) with',
        'instantaneous uniformphaseDC0. Observations on this trajectory are',
        'IDENTICAL. Early/late means agree and the guard ACCEPTS both. Thus the',
        'guard is NOT a general stationarity/detection certificate. This is an',
        'analytic signal-model counterexample, not validated inverter physics.',
        '', '## Acquisition On Every Case', '',
        '| Method | Case | Mean accepted tick fraction | Six seed-cluster values |',
        '|---|---|---:|---|']
    for r in acquisition_rows:
        lines.append(f"| {r['method']} | {r['scenario']} | {r['mean_tick_coverage']:.6g} | {r['seed_cluster_coverage']} |")
    lines += ['', 'Each seed-cluster value averages the three distortion conditions.',
        'Figure whiskers are min/max of SIX seed-cluster values, NOT confidence',
        'intervals or tests of windows/timepoints. Outcomes on reused training',
        'seeds are descriptive, not fresh independent validation.',
        '', f"Registered low-speed acquisition gate passed: **{summary['acquisition_gate_passed']}**.",
        f"Low-speed summaries: `{summary['slow_acquisition']}`.",
        '', '## Every Score And Delay', '',
        '| Arm | Case | Distortion | Eligible / 6 | Accepted windows / 17 | Scores per seed | Mean nominal span per seed (s) |',
        '|---|---|---|---:|---|---|---|']
    for arm in ARMS:
        for case in CASES:
            for distortion in DISTORTIONS:
                group = sorted([t for t in raw['trials'] if t['row']['scenario'] == case and t['row']['distortion'] == distortion], key=lambda t: t['row']['seed'])
                d = [t['diagnostics'][arm] for t in group]
                fmt = lambda values: ', '.join('NA' if x is None else f'{x:.6g}' for x in values)
                lines.append(f"| {arm} | {case} | {distortion} | {sum(s['eligible'] for s in d)} | {[s['accepted_windows'] for s in d]} | {fmt([s['score'] for s in d])} | {fmt([s['mean_span_s'] for s in d])} |")
    lines += ['', 'NA is missing phase/temporal evidence, not zero or harmless bias.',
        'All17 evaluation ticks[.8,2.5)s must be represented, >=80% accepted for',
        'run score. Older past samples permitted, but actualage cannot be hidden.']
    for arm in ARMS:
        rejected = Counter(w['arms'][arm]['reason'] for t in raw['trials'] for w in t['windows'] if not w['arms'][arm]['accepted'])
        maxage = max((w['arms'][arm]['oldest_age_s'] for t in raw['trials'] for w in t['windows'] if w['arms'][arm]['accepted']), default=None)
        lines += ['', f"{arm}: rejected-window reasons={dict(rejected)}; maximum actualoldestage={maxage}s.",
            f"Registered classification gates: `{summary['arms'][arm]['gates']}`.",
            f"Full classification gate passed: **{summary['arms'][arm]['diagnostic_gate_passed']}**."]
        for c in summary['arms'][arm]['cells']:
            lines.append(f"- {c['scenario']}: eligible={c['eligible']}, AUROCconstant/none={c['auc_against_none']}, AUROCconstant/current_sign={c['auc_against_current_sign']}.")
        for p in summary['arms'][arm]['primary']:
            lines.append(f"- {p['scenario']} primary: differences={p['paired_joint_differences']}; test={p['test']}; HolmP={p['holm_adjusted_p']}.")
    lines += ['', f"ALL registered acquisition/classification gates passed: **{summary['full_diagnostic_gate_passed']}**.",
        'Six SEEDS, never dependent timepoints/windows, are statistical units.',
        'Two-test drift/composite sign/Holm family requires allpairs available;',
        'missing case means no eligible-family inference, no survivor p-values.',
        'AUROC is descriptive on reusedtraining data; no detection threshold',
        'validated or controller benefit measured. No universal superiority.',
        '', '## Evidence And Reproduce', '',
        'Observations are exported ONLY from measuredcurrents and timestamp-prior',
        'estimates: sampleindex/receivedindex/estimatedfluxphase/whitenedinnovation2.',
        'This enables causal offline alternatives without rerunning the plant.',
        'Never reconstruct missing oppositephase from true state or labels.',
        '', '`python -m tools.study_cycle_window_innovation --out <FRESH_DIRECTORY> --jobs 8`',
        '`python -m tools.report_cycle_window_innovation <DIRECTORY>`',
        '', f"RawSHA `{digest(path)}`; {len(raw['source_sha256'])} frozen source hashes checked.",
        f"ObservationsSHA `{raw['observations_sha256']}`; prerequisiteSHA `{raw['prerequisite_sha256']}`.",
        f"Hostruntime{raw['runtime_s']:.2f}s, not MCU timing.",
        'Next actualcontrol research still needs strongfixed joint10/joint12 and',
        'disturbanceobserver comparators, common-command observers and bumplessPI.',
        'Additional probing must distinguish timevariation from phase effects;',
        'agreement on one natural trajectory is insufficient. Freeze before tests.',
        'Final110200--110219/99200--99219 remain LOCKEDUNOPENED. Linearaveraged',
        'isotropic motor with fittedF2prior, not identified solely by nameplate.',
        '80Hz is fluxreference modulation, not PWMcarrier. No mechanicalshaftangle,',
        'novelty, totaldriveefficiency, physicalgate, safety or deployment claim.', '']
    audit_path = directory/'causal_observation_audit.json'
    if audit_path.exists():
        audit = json.loads(audit_path.read_text(encoding='utf-8'))
        if audit['raw_sha256'] != digest(path) or audit['observations_sha256'] != raw['observations_sha256']:
            raise ValueError('causal auditor evidence identity changed')
        lines += ['## Current-Only Observation Audit', '',
            f"Causal observation-prefix replay passed: {audit['causal_replay_passed']}; jobs={audit['checked_jobs']}, windows={audit['checked_windows']}.",
            f"Exported measured-current-prior samples: {audit['current_prior_samples']}.",
            'At eachendpoint the auditor filters the file to samples already',
            'received then, reconstructs every attempted window and verifies',
            'all outputs EXACTLY. No labels/truestates enter reconstruction.',
            '`python -m tools.audit_cycle_window_observations <DIRECTORY>`', '']
    target = Path(__file__).resolve().parents[1]/'docs/cycle_window_innovation_research.md'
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

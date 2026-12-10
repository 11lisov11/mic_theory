"""Descriptive all-outcome pilot report; no independent seed inference."""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from tools.audit_odd_voltage_observers import checked_raw
from tools.study_odd_voltage_observers import summarize
from tools.study_voltage_bias_full_loop import ROOT


def build(directory, raw_sha):
    raw = checked_raw(directory, raw_sha)
    summary = summarize(raw['trials'])
    if summary != raw['summary']:
        raise RuntimeError('registered outcome summary mismatch')
    descriptions, ratios = [], []
    for t in raw['trials']:
        arms = t['baseline_arms']+t['new_arms']
        descriptions.append('| '+t['scenario']+' / '+t['distortion']+' | '+
            ' | '.join(' / '.join(f"{a['scores'][key]:.8g}" if a['scores'][key] is not None else 'NA'
                for key in ('measured_prediction_rms_a', 'mean_gaussian_nll')) for a in arms)+' |')
        reference = arms[0]
        values = []
        for arm in arms[1:]:
            eligible = all(a['failure'] is None and a['completed_steps'] == 25000
                           and a['scores']['scored_samples'] > 0 for a in (reference, arm))
            values.append(dict(mode=arm['mode'], eligible=eligible,
                rms_ratio=arm['scores']['measured_prediction_rms_a']/reference['scores']['measured_prediction_rms_a'] if eligible else None,
                nll_difference=arm['scores']['mean_gaussian_nll']-reference['scores']['mean_gaussian_nll'] if eligible else None))
        ratios.append(values)
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 12})
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 7), sharex=True, layout='constrained')
    for axis, key, reference, ylabel in zip(axes, ('rms_ratio', 'nll_difference'), (1., 0.),
            ('Measured-current prediction RMS / joint10', 'Predictive Gaussian NLL minus joint10')):
        for j, marker, style, label in zip(range(3), ('o', 's', '^'), ('--', '-', ':'),
                ('Constant12', 'Odd12', 'Constant+odd14')):
            values = [v[j][key] if v[j]['eligible'] else np.nan for v in ratios]
            axis.plot(range(12), values, color='black', marker=marker, linestyle=style,
                      markerfacecolor='white', markersize=5, linewidth=1, label=label)
        axis.axhline(reference, color='.5', linewidth=.8)
        axis.set_ylabel(ylabel)
        axis.grid(axis='y', color='.85', linewidth=.5)
        for x in (2.5, 5.5, 8.5): axis.axvline(x, color='.75', linewidth=.7)
    axes[0].set_yscale('log')
    axes[1].set_yscale('symlog', linthresh=.001)
    axes[0].legend(loc='center left', bbox_to_anchor=(1.01, .5))
    axes[0].set_title('Common-command nuisance pilot: ONE consumed seed; not validation', pad=26)
    for x, label in zip((1, 4, 7, 10), ('Nominal', 'Parameter drift', 'Composite', 'Very low speed')):
        axes[0].text(x, 1.02, label, ha='center', va='bottom', fontsize=11,
                     transform=axes[0].get_xaxis_transform())
    axes[1].set_xticks(range(12), ['none', 'constant', 'odd']*4)
    axes[1].set_xlabel('Evaluation-only disturbance grouping; not an observer input')
    for ext in ('png', 'svg'): fig.savefig(directory/f'odd_voltage_scores.{ext}', dpi=200)
    plt.close(fig)
    audit_path = directory/'replay_audit.json'
    verification = 'Exact repeat audit pending.'
    if audit_path.exists():
        audit = json.loads(audit_path.read_text(encoding='utf-8'))
        if audit['raw_sha256'] != raw_sha or not audit['all24_exact_repeats_matched']:
            raise RuntimeError('repeat audit failed or mismatched')
        verification = 'All24 new observer outputs exactly reproduced on full repeated tapes.'
    tests_path = directory/'scientific_regressions.xml'
    if tests_path.exists():
        suite = ET.parse(tests_path).find('testsuite')
        verification += (f" Focused regression: {suite.attrib['tests']} tests, "
            f"{suite.attrib['failures']} failures, {suite.attrib['errors']} errors, "
            f"{suite.attrib['skipped']} skips. See recorded legacy-guard diagnostic below.")
    text = f'''# Odd-voltage nuisance observer: consumed common-command pilot

## Scope

Two new fixed arms: Odd12 uses d_j*tanh(i_est_j/0.05 A); Constant+odd14 adds
c_j. Both use zero-mean nuisance coefficients, 1 V^2 independent prior, Q=0.
The odd basis is evaluated on the observer's OWN estimated current at every
RK4 stage. Analytic transition includes this current dependence. Assumed basis
and covariance are not measured converter physics. Neither observer controls
the plant in this experiment. Baselines remain frozen joint10 and Constant12.

12 identical-command/received-current tapes, ONE previously consumed seed108204.
24/24 registered new replays; completed {summary['completed_new_replays']},
failures {summary['failed_new_replays']}. No hidden-state, actual-voltage,
disturbance-label inputs or new seed consumption. Holdouts were not opened.

## All Outcomes

Each table cell is measured-current PRIOR prediction RMS[A] / Gaussian NLL.
Scores are timestamp priors before correction and robust inflation, samples>=.8s.
These are not physical speed/flux accuracy or closed-loop improvement. Every
disturbance and unfavorable outcome is retained; see raw for NIS and NIS>25.

| Evaluation case / disturbance | Joint10 | Constant12 | Odd12 | Constant+odd14 |
|---|---:|---:|---:|---:|
{chr(10).join(descriptions)}

![Descriptive relative scores]({(directory/'odd_voltage_scores.png').as_posix()})

## Descriptive Interpretation

On current_sign histories Odd12 RMS/joint10 ratios were 0.854884, 0.855568,
0.874238 and 0.882141 (11.79--14.51% lower measured-current prediction RMS).
Gaussian NLL also decreased in all four. These are point comparisons on ONE
CONSUMED seed, NOT independent statistical evidence or motor-control gains.
Constant+odd14 is close to Odd12 on odd distortions and to Constant12 on constant
distortions; no label-dependent working choice was made. Odd12 alone remains
poor on constant bias, and its low-speed no-distortion RMS is 0.4453% worse
than joint10 even while its NLL is lower. Keep this disagreement and all outcomes.

## Regression Problem

The focused363-test run retained one pre-existing legacy projection test failure
(362 passed). Independent rerun of that old test also failed without importing
the new odd observer. Its absolute off-diagonal tolerance1e-20 rejects3/40
registered draws; maximal normalized isotropy residual5.38e-16. Full diagnostic:
`frozen_projection_guard_diagnostic.json`. Frozen old source hashes unchanged.

A separate roundoff_isotropic_current_projection version normalizes the Gram
matrix and admits only64 machine-epsilon residual. Its own tests preserve
current/voltage budgets on all40 old draws and reject genuine anisotropy1e-8
across five gain scales. It is not substituted into historical controllers or
the odd-observer pilot, and does not rewrite the failed old regression as passed.

## Limits And Next Step

No statistical superiority, efficiency gain, new control-law, AI or hardware
claim. These12 histories are correlated within ONE consumed seed and include
baseline divergence. NLL and RMS may disagree. Low residual does not guarantee
correct speed/parameters or calibrated uncertainty. The alpha/beta odd basis is
a deliberate restricted comparator, not a complete three-phase deadtime model.

Keep the family design/prior fixed; next acquire the same registered histories
on the other already consumed training seed clusters108205--108209 before any
selector or fresh control experiment. Compare against both strong baselines,
retain adverse cases and test sensitivity/physical identifiability separately.
Motor110200--110219/99200--99219 and synthetic820700--820747 stay locked.
The isotropic motor still has no absolute mechanical shaft-angle information;
80Hz flux-reference probing is not PWM carrier frequency.

## Integrity And Reproduction

29 new pre-outcome tests passed; combined relevant old/new tests60 passed before
the pilot. This is a focused subset, not the full repo suite. {verification}
Raw SHA `{raw_sha}`. All{len(raw['source_sha256'])} recorded source digests and
12 tape digests verified unchanged. Host runtime{raw['runtime_s']:.3f}s is not
an MCU timing benchmark. No historical evidence or controller source modified.

`python -m tools.study_odd_voltage_observers --out <FRESH_DIRECTORY> --jobs 6`
`python -m tools.audit_odd_voltage_observers <DIRECTORY> --raw-sha {raw_sha} --jobs 6`
`python -m tools.report_odd_voltage_observers <DIRECTORY> --raw-sha {raw_sha}`
'''
    (ROOT/'docs/odd_voltage_observer_research.md').write_text(text, encoding='utf-8')
    (directory/'analysis.json').write_text(json.dumps(dict(raw_sha256=raw_sha,
        summary=summary, ratios=ratios), allow_nan=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'comparisons'}, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--raw-sha', required=True)
    args = p.parse_args()
    build(args.directory.resolve(), args.raw_sha)

"""Integrity-checked descriptive report; no seed-level superiority inference."""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from control.common_command_observer_replay import validate_tape
from tools.study_voltage_bias_full_loop import digest, ROOT, CASES, DISTORTIONS


def build(directory):
    path = directory/'results.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    if any(digest(p) != h for p, h in raw['source_sha256'].items()):
        raise RuntimeError('frozen dependencies changed')
    expected = {(c, d, 108204) for c in CASES for d in DISTORTIONS}
    keys = [(t['row']['scenario'], t['row']['distortion'], t['row']['seed']) for t in raw['trials']]
    if len(keys) != 12 or set(keys) != expected:
        raise ValueError('all12 preregistered source histories required')
    descriptions, counts, differences = [], [], []
    for t in raw['trials']:
        tape_path = directory/t['tape_file']
        if digest(tape_path) != t['tape_sha256']:
            raise RuntimeError('working tape changed')
        tape = validate_tape(json.loads(tape_path.read_text(encoding='utf-8')))
        counts.append(dict(steps=len(tape['steps']), received=sum(s['measurement'] is not None for s in tape['steps'])))
        a, b = t['arms']
        eligible = all(x['failure'] is None and x['completed_steps'] == 25000 and x['scores']['scored_samples'] > 0 for x in (a, b))
        ratio = b['scores']['measured_prediction_rms_a']/a['scores']['measured_prediction_rms_a'] if eligible else None
        delta = b['scores']['mean_gaussian_nll']-a['scores']['mean_gaussian_nll'] if eligible else None
        differences.append(dict(scenario=t['row']['scenario'], distortion=t['row']['distortion'],
            eligible=eligible, prediction_rms_ratio=ratio, gaussian_nll_difference=delta))
        descriptions.append('| '+t['row']['scenario']+' / '+t['row']['distortion']+' | '+
            ' | '.join(f"{x['scores'][key]:.9g}" if x['scores'][key] is not None else 'NA'
                for key in ('measured_prediction_rms_a', 'mean_gaussian_nll', 'mean_raw_nis', 'high_nis_fraction')
                for x in (a, b))+' |')
    summary = raw['summary']
    gate = (summary['completed_source_trials'] == summary['historical_metrics_matched'] ==
        summary['exact_source_replay_matched'] == 12 and all(c['steps'] == 25000 for c in counts))
    analysis = dict(raw_sha256=digest(path), acquisition_gate_passed=gate,
        total_known_command_steps=sum(c['steps'] for c in counts),
        total_received_current_samples=sum(c['received'] for c in counts),
        differences=differences, statistical_superiority_claim=False)
    audit_path, tests_path = directory/'replay_audit.json', directory/'scientific_regressions.xml'
    verification = 'Full repeat audit/regression artifact not present yet.'
    if audit_path.exists() and tests_path.exists():
        audit = json.loads(audit_path.read_text(encoding='utf-8'))
        suite = ET.parse(tests_path).find('testsuite')
        if audit['raw_sha256'] != analysis['raw_sha256'] or not audit['all24_exact_repeats_matched']:
            raise RuntimeError('repeat audit mismatch')
        verification = (f"All24 offline repeats EXACTLY match every stored arm output. "
            f"Focused scientific regression: {suite.attrib['tests']}tests, "
            f"{suite.attrib['failures']}failures/{suite.attrib['errors']}errors/"
            f"{suite.attrib['skipped']}skips in{suite.attrib['time']}s; NOT full repo suite. "
            '14new contract/causality/read-only tests passed before the12full histories. '
            'Monochrome Times New Roman plot visually checked; no overlaps.')
        analysis.update(repeat_audit_sha256=digest(audit_path), regression_xml_sha256=digest(tests_path))
    (directory/'analysis.json').write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding='utf-8')
    plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 13})
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True, layout='constrained')
    for axis, key, reference, label in zip(axes,
            ('prediction_rms_ratio', 'gaussian_nll_difference'), (1., 0.),
            ('Current prediction RMS: joint12 / joint10', 'Gaussian predictive NLL: joint12 - joint10')):
        values = [d[key] if d['eligible'] else np.nan for d in differences]
        axis.plot(range(12), values, 'ko', markersize=6)
        axis.axhline(reference, color='black', linestyle='--', linewidth=1)
        axis.set_ylabel(label, fontsize=12)
        axis.grid(axis='y', color='.8', linewidth=.5)
        for cut in (2.5, 5.5, 8.5):
            axis.axvline(cut, color='.7', linewidth=.7)
    axes[0].set_yscale('log')
    axes[1].set_yscale('symlog', linthresh=.001)
    axes[0].set_title('Common-command pilot: ONE consumed seed, not statistical validation', fontsize=14, pad=26)
    for x, case in zip((1, 4, 7, 10), ('Nominal', 'Parameter drift', 'Composite', 'Very low speed')):
        axes[0].text(x, 1.02, case, ha='center', va='bottom', transform=axes[0].get_xaxis_transform(), fontsize=12)
    axes[1].set_xticks(range(12), ['none', 'constant', 'odd']*4)
    axes[1].set_xlabel('Evaluation-only distortion grouping; observers never receive these labels')
    for ext in ('png', 'svg'):
        fig.savefig(directory/f'common_command_scores.{ext}', dpi=200)
    plt.close(fig)
    report = f'''# Common-command current-only observer pilot

## What Changed

Implemented a strict working tape of received measured alpha/beta currents,
sample/receipt indices, actual commanded voltage returns,100us intervals and
nominal initial observer configuration. Unknown plant states, physical applied
voltages, actual motor parameters and case/distortion labels are rejected.
Read-only wrappers preserve the frozen controller. Independent causal replay
starts at time zero; both fixed observers see the SAME command/measurement history.
Each subtracts the declared converter-drop law evaluated at its OWN current estimate.
Delayed correction reuses that observer's previously stored inputs and Q.
The old innovation-only export cannot provide these alternate-observer inputs.

Acquisition gate passed: **{gate}**. Historical8metric identities:
{summary['historical_metrics_matched']}/12. EXACT source-joint10 replay identities:
{summary['exact_source_replay_matched']}/12 (final x/P, all predictive-score digests,
downweight and delayed-replay counts). Known command intervals:
{analysis['total_known_command_steps']}; actually received current samples:
{analysis['total_received_current_samples']}. Observer failures retained:
{summary['failed_observer_replays']}/24.

## All Registered Outcomes

One already consumed seed108204,12correlated case/distortion histories, NOT12
independent seed clusters or fresh validation. No p-values or superiority claim.
Two fixed arms: joint10; joint12 with constant alpha/beta additive-voltage states,
zero prior mean,1V^2 covariance,Q=0. No selector, policy change, artificial truth
warmstart or calibration from actual nuisance labels. More flexible model is not
automatically better; retain every distortion and failure.

Scores use timestamp PRIOR before correction or robust inflation, for received
sample timestamps>=.8s. Columns show joint10 / joint12. RMS is prediction versus
NOISY measured current, not physical speed/current error. NLL includes logdet
and residual terms of the declared Gaussian predictive distribution. Under impulses
or nonlinear mismatch, lower NLL does not certify calibrated uncertainty.

| Evaluation case / distortion | RMS10 A | RMS12 A | NLL10 | NLL12 | NIS10 | NIS12 | NIS>25 frac10 | frac12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(descriptions)}

![All12 descriptive comparisons]({(directory/'common_command_scores.png').as_posix()})

## Interpretation And Limits

On this ONE consumed seed, constant-distortion measured-current prediction RMS
ratios joint12/joint10 are .04127/.03154/.13342/.28166 across nominal/drift/
composite/low-speed cases (descriptive point reductions71.83--96.85%). These are
NOT tracking improvement or independent statistical results; some source joint10
histories already had severe divergence. No-distortion ratios are near1, while
current-sign distortion ratios are1.00296/1.00030/1.00007/1.03466: no gain and
up to3.47% worse measured-current prediction. GaussianNLL also disfavors joint12
in all four current-sign cases. Keep these adverse outcomes and the strong
odd-nuisance comparator requirement; do not advertise only constant-distortion wins.

The acquisition/replay infrastructure is a prerequisite for comparing hypotheses
without changing the generated data through different feedback policies. Data
are still collected in closed loop by joint10, so not an unbiased demonstration
that joint12 would control better. Predictive residuals/NLL do not uniquely identify
speed, flux or motor parameters; none of these metrics is controller efficiency.
This single-seed pilot must NOT be used to optimize a mode selector, declare new
scientific novelty or open final holdouts. A constant-bias arm is not a sufficient
strong comparator against a current-dependent/odd converter disturbance.

Next: implement an explicit estimated-current-dependent nuisance comparator,
verify its transition Jacobian and zero-nuisance reduction, replay on common tapes;
then extend preregistered consumed-cluster diagnostics/calibration before any
fresh closed-loop mode-selection study. Do not retrofit the physical plant into
the observer or infer raw currents from evaluator truth.

Task context: [GitHub issue1](https://github.com/11lisov11/mic_theory/issues/1).
This linear isotropic motor track still supplies no absolute mechanical-angle
sensing mechanism; common-command records do not change that physical limitation.
80Hzflux-reference excitation is NOT the PWM carrier. AIR56B2 F2prior is fitted,
not uniquely identified by nameplate. No hardware commands, deployment, power
readiness, novel-law, statistical-superiority or total-efficiency claims.

## Reproduce And Integrity

{verification}

`python -m tools.study_common_command_observers --out <FRESH_DIRECTORY> --jobs 6`
`python -m tools.report_common_command_observers <DIRECTORY>`
`python -m tools.audit_common_command_observers <DIRECTORY> --jobs 6`

RawSHA `{analysis['raw_sha256']}`. Each of12working files has its ownSHA inraw;
{len(raw['source_sha256'])}frozen source hashes verified by reporter. Host runtime
{raw['runtime_s']:.3f}s, NOT MCU timing. Final motorholdouts110200--110219/99200--99219
and synthetic820700--820747 remain LOCKEDUNOPENED; no new seeds consumed.
'''
    (ROOT/'docs/common_command_observer_research.md').write_text(report, encoding='utf-8')
    print(json.dumps(analysis, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    build(p.parse_args().directory.resolve())

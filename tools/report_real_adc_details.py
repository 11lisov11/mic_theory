"""Supplementary trajectory/seed views; no retuning or rerunning the pilot."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    p = argparse.ArgumentParser(); p.add_argument('out', type=Path); out = p.parse_args().out
    data = json.loads((out/'results.json').read_text()); rows = data['rows']
    arms = data['arms']; profiles = data['profiles']; seeds = data['seeds']
    colors = ('#425f96', '#df9731', '#318a6a')
    names = ('АЦП у границы', 'Адаптивный АЦП', 'АЦП + выбор модели')
    selected = {}; snapshot_groups = defaultdict(lambda: dict(trajectories=0, any_wrong_snapshot=0, any_definite_snapshot=0))
    for row in rows:
        filename = f'{row["seed"]}_{row["scenario"]}_{row["profile"]}_{row["arm"]}.json'
        trace = json.loads((out/filename).read_text())
        defined = [v for v in trace if v['decision'] != 'uncertain']
        group = snapshot_groups[(row['profile'], row['arm'])]
        group['trajectories'] += 1
        group['any_definite_snapshot'] += bool(defined)
        group['any_wrong_snapshot'] += any(v['decision'] != row['true_family'] for v in defined)
        selected[(row['seed'], row['scenario'], row['profile'], row['arm'])] = trace
    cluster_rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for col, profile in enumerate(profiles):
        for j, arm in enumerate(arms):
            y = []
            for seed in seeds:
                group = [r for r in rows if (r['seed'], r['profile'], r['arm']) == (seed, profile, arm)]
                mean = np.mean([r['tracking_mae_rad_s'] for r in group]); y.append(mean)
                cluster_rows.append(dict(seed=seed, profile=profile, arm=arm, mean_tracking_mae_rad_s=float(mean)))
            axes[col].plot(range(4), y, 'o-', color=colors[j], label=names[j])
        axes[col].set_xticks(range(4), seeds); axes[col].set_title(profile)
        axes[col].set_ylabel('Средняя MAE по восьми случаям, rad/s')
        axes[col].grid(alpha=.2); axes[col].legend(fontsize=8)
    fig.suptitle('Разброс по четырём seed: средний выигрыш АЦП зависит от отдельных траекторий')
    fig.tight_layout(rect=[0, 0, 1, .92]); fig.savefig(out/'seed_overview.png', dpi=170); fig.savefig(out/'seed_overview.svg'); plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    pair = [selected[(seeds[0], c, 'normal', 'boundary_motor')] for c in ('motor_Rs', 'inverter_resistive')]
    for trace, style, label in zip(pair, ('-', '--'), ('Rs увеличено', 'Инвертор: Δu = −k·i')):
        axes[0].plot([v['time_s'] for v in trace], [v['true_speed'] for v in trace], style, label=label)
        axes[1].plot([v['time_s'] for v in trace], [v['current'] for v in trace], style, label=label)
    axes[0].set_ylabel('Физическая скорость, rad/s')
    axes[1].set_ylabel('Ток на границах периодов, A')
    for ax in axes: ax.set_xlabel('Время, s'); ax.grid(alpha=.2); ax.legend()
    fig.suptitle('Разные причины дают одинаковую историю измерений: проверены 24 пары записей')
    fig.tight_layout(rect=[0, 0, 1, .92]); fig.savefig(out/'resistive_pair.png', dpi=170); fig.savefig(out/'resistive_pair.svg'); plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5))
    for col, profile in enumerate(profiles):
        for j, arm in enumerate(arms):
            trace = selected[(seeds[0], 'mixed', profile, arm)]
            t = np.array([v['time_s'] for v in trace])
            error = [abs(v['true_speed']-v['reference']) for v in trace]
            axes[0, col].plot(t, error, color=colors[j], label=names[j])
            axes[1, col].plot(t, [sum(v['weights'][5:]) for v in trace], color=colors[j], label=names[j])
        axes[0, col].set_xlim(.6, 1.2); axes[0, col].set_title(profile)
        axes[0, col].set_ylabel('|ω − задание|, rad/s')
        axes[1, col].set_ylabel('Условный вес mixed моделей'); axes[1, col].set_ylim(0, 1.05)
        for ax in axes[:, col]: ax.set_xlabel('Время, s'); ax.grid(alpha=.2); ax.legend(fontsize=8)
    fig.suptitle(f'Пример смешанной ошибки · seed {seeds[0]} · пик до выбора модели остаётся в итоговом критерии')
    fig.tight_layout(rect=[0, 0, 1, .94]); fig.savefig(out/'mixed_control.png', dpi=170); fig.savefig(out/'mixed_control.svg'); plt.close(fig)
    ratios = []
    raw = {(r['seed'], r['scenario'], r['profile'], r['arm']): r for r in rows}
    for r in rows:
        if r['scenario'] == 'motor_Rs':
            b = raw[(r['seed'], 'inverter_resistive', r['profile'], r['arm'])]
            expected = 1+.3*np.random.default_rng(r['seed']).uniform(.9, 1.1)
            ratio = r['stator_copper_j']/b['stator_copper_j']
            assert abs(ratio-expected) < 1e-6
            ratios.append(dict(seed=r['seed'], profile=r['profile'], arm=r['arm'],
                               stator_copper_ratio=ratio, expected_ratio=float(expected)))
    result = dict(seed_metrics=cluster_rows, snapshot_sample_period_s=.01,
        snapshot_diagnostics=[dict(profile=k[0], arm=k[1], **v) for k, v in snapshot_groups.items()],
        resistive_pair_stator_copper=ratios,
        stator_copper_ratio_range=[min(r['stator_copper_ratio'] for r in ratios), max(r['stator_copper_ratio'] for r in ratios)])
    (out/'supplementary_analysis.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(dict(snapshot_diagnostics=result['snapshot_diagnostics'],
                         stator_copper_ratio_range=result['stator_copper_ratio_range']), indent=2))


if __name__ == '__main__': main()

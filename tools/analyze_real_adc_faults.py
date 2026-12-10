"""Trajectory-level analysis; failures and uncertainty are retained."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from tools.study_real_adc_faults import CASES, PROFILES, ARMS, SEEDS
from control.current_fault_bank import NAMES

LABELS = ('nominal', 'motor', 'inverter', 'mixed', 'uncertain', 'failed')
RU = dict(nominal='Без доп. ошибки', motor='Двигатель', inverter='Инвертор',
          mixed='Оба', uncertain='Неопределённо', failed='Сбой')
ARM_RU = dict(boundary_motor='АЦП у границы', adaptive_motor='Адаптивный АЦП',
              adaptive_selected='АЦП + выбор модели')
CASE_RU = dict(nominal='Без ошибки', motor_Rs='Rs +30%', motor_Rr='Rr +25%',
               motor_Lm='Lm −15%', inverter_constant='Δu const',
               inverter_phase='Δu phase', mixed='Lm + Δu phase', inverter_resistive='−k·i')


def effective(row):
    return 'failed' if row['failure'] else row['classification']


def diagnosis(rows):
    matrix = np.zeros((4, 6), int)
    for row in rows:
        matrix[LABELS.index(row['true_family']), LABELS.index(effective(row))] += 1
    defined = int(matrix[:, :4].sum()); correct = int(np.trace(matrix[:, :4]))
    structural = [r for r in rows if r['scenario'] in ('motor_Rs', 'inverter_resistive')]
    false_definite_resistive = sum(effective(r) in LABELS[:4] for r in structural)
    eligible = [r for r in rows if r['scenario'] not in ('motor_Rs', 'inverter_resistive')]
    eligible_defined = sum(effective(r) in LABELS[:4] for r in eligible)
    return dict(trials=len(rows), matrix=matrix.tolist(), defined=defined, correct=correct,
        wrong=defined-correct, coverage=defined/max(1, len(rows)),
        accuracy=correct/defined if defined else None,
        uncertain=int(matrix[:, 4].sum()), failed=int(matrix[:, 5].sum()),
        structural_pair_trials=len(structural), structural_pair_definite=false_definite_resistive,
        max_possible_coverage_if_structural_pair_abstains=1-len(structural)/max(1, len(rows)),
        registered_coverage_gate_feasible=bool(1-len(structural)/max(1, len(rows)) >= .8),
        nonstructural_trials=len(eligible), nonstructural_defined=eligible_defined,
        nonstructural_coverage=eligible_defined/max(1, len(eligible)),
        passed=bool(len(rows) and defined/len(rows) >= .8 and defined > 0 and correct/defined >= .95 and false_definite_resistive == 0 and matrix[:, 5].sum() == 0))


def paired(rows, arm, baseline, profile, cases=CASES):
    values = []
    keys = ('tracking_mae_rad_s', 'stator_copper_j', 'peak_current_a', 'measured_current_rmse_a')
    for seed in SEEDS:
        selected = {a: [r for r in rows if r['seed'] == seed and r['profile'] == profile
                       and r['scenario'] in cases and r['arm'] == a] for a in (arm, baseline)}
        if any(len(v) != len(cases) or any(r['failure'] for r in v) for v in selected.values()):
            return dict(arm=arm, baseline=baseline, profile=profile, cases=list(cases), complete=False)
        values.append([[np.mean([r[key] for r in selected[a]]) for key in keys] for a in (arm, baseline)])
    data = np.array(values)
    ratios = data[:, 0].mean(axis=0)/data[:, 1].mean(axis=0)
    rng = np.random.default_rng(20261014)
    sample = rng.integers(0, len(SEEDS), size=(10000, len(SEEDS)))
    resampled = data[sample].mean(axis=1)
    ci = np.quantile(resampled[:, 0]/resampled[:, 1], [.025, .975], axis=0)
    breach = {a: sum(r['criterion_violated'] for r in rows if r['profile'] == profile
                    and r['scenario'] in cases and r['arm'] == a) for a in (arm, baseline)}
    passed = (ratios[0] <= .95 and ratios[1] <= 1.01 and ratios[2] <= 1.05
              and breach[arm] <= breach[baseline])
    return dict(arm=arm, baseline=baseline, profile=profile, cases=list(cases), complete=True,
        seed_clusters=len(SEEDS), ratios=dict(zip(keys, ratios.tolist())),
        bootstrap95={key: ci[:, i].tolist() for i, key in enumerate(keys)},
        breach_trials=breach, passed=bool(passed))


def analyze(result):
    rows = result['rows']
    groups = []
    for profile in PROFILES:
        for arm in ARMS:
            subset = [r for r in rows if r['profile'] == profile and r['arm'] == arm]
            groups.append(dict(profile=profile, arm=arm, **diagnosis(subset)))
    metrics = []
    for profile in PROFILES:
        for case in CASES:
            for arm in ARMS:
                subset = [r for r in rows if r['profile'] == profile and r['scenario'] == case and r['arm'] == arm]
                def mean(key):
                    return float(np.mean([r[key] for r in subset])) if all(r[key] is not None and not r['failure'] for r in subset) else None
                metrics.append(dict(profile=profile, scenario=case, arm=arm, trials=len(subset),
                    classifications={k: sum(effective(r) == k for r in subset) for k in LABELS},
                    tracking_mae_rad_s=mean('tracking_mae_rad_s'), peak_current_mean_a=mean('peak_current_a'),
                    peak_current_max_a=max(r['peak_current_a'] for r in subset),
                    stator_copper_j=mean('stator_copper_j'), adc_missing_fraction=mean('missed_fraction'),
                    measurement_rmse_a=mean('measured_current_rmse_a'),
                    selected_fraction=mean('selected_fraction'),
                    criterion_breach_trials=sum(r['criterion_violated'] for r in subset),
                    failures=sum(r['failure'] is not None for r in subset),
                    observer_mae_rad_s=np.mean([r['observer_mae_rad_s'] for r in subset], axis=0).tolist()
                        if all(all(v is not None for v in r['observer_mae_rad_s']) for r in subset) else None))
    comparisons = [paired(rows, a, b, p) for p in PROFILES
                   for a, b in (('adaptive_motor', 'boundary_motor'), ('adaptive_selected', 'adaptive_motor'))]
    return dict(diagnosis=groups, metrics=metrics, paired=comparisons,
                trajectories=len(rows), failures=sum(r['failure'] is not None for r in rows))


def number(v, digits=3):
    return '—' if v is None else f'{v:.{digits}f}'


def report(result, analysis):
    lines = ['# Исправленный АЦП и различение ошибок двигателя и инвертора', '',
        'Результаты нового исследовательского пилота от 14 октября 2026 года.', '',
        f'Завершено {analysis["trajectories"]} зарегистрированных прогонов; численных/аварийных отказов {analysis["failures"]}. '
        'Четыре независимых seed-кластера, восемь ошибок, два режима и три ветви. '
        'Ошибки двигателя и инвертора сравниваются внутри каждого прогона на одинаковых командах и отсчётах.', '',
        'Устойчивые итоговые диагнозы получены для смешанной Lm/phase-voltage ошибки. '
        'Для остальных семи сценариев итог неопределён. Сужение электрического шума АЦП '
        'и улучшение скорости в отдельных сравнениях не обеспечили абсолютный предел тока. '
        '[Краткий разбор и выводы](../../../docs/real_adc_fault_results_20261014.md).', '',
        '## Что исправлено', '',
        'АЦП отсчитывает settling от настоящих фронтов текущего и предыдущего периода. '
        'Граница счётчика сама по себе не создаёт фронта. Усреднение тока за 2 мкс и jitter ±0.2 мкс '
        'включены в физическую модель, наблюдатель корректирует средний ток после получения конверсий. '
        'Пульсация от идеальных переключений присутствует; база измеряет возле тихой границы периода. '
        'Прежние 35.74% остаются отозванными: новый опыт имеет другую корректную физику и сильную базу.', '',
        'Проверка первоначального численного варианта 25/12.5 мкс не прошла. Она сохранена отдельно. '
        'В окончательной версии перенос процессного шума интегрируется внутри шага и шаг автоматически уменьшается '
        'при быстром изменении модели возле нуля фазного тока. Также введён устойчивый выбор при равной стоимости '
        'пар шунтов: округление больше не меняет измеряемые каналы и скрытую реализацию шума. '
        'Численные предпосылки окончательной версии проверены до свежих seed.', '',
        '## Точность различения', '',
        '| Режим | Метод | Определённые ответы | Верных / определённых | Неопределённых | Ошибочных | Критерий протокола |',
        '| --- | --- | ---: | ---: | ---: | ---: | --- |']
    for g in analysis['diagnosis']:
        lines.append(f'| {g["profile"]} | {ARM_RU[g["arm"]]} | {g["defined"]}/{g["trials"]} '
            f'({100*g["coverage"]:.1f}%) | {g["correct"]}/{g["defined"]} | {g["uncertain"]} '
            f'| {g["wrong"]} | {"Пройден" if g["passed"] else "Не пройден"} |')
    lines += ['', 'Первичный критерий требовал ≥80% покрытия, ≥95% точности среди определённых ответов и ноль '
              'определённых диагнозов в неразличимой резистивной паре. Uncertain — отказ от конкретного диагноза, '
              'а не правильное распознавание причины. Веса EKF условны на принятых моделях и не калиброваны '
              'как вероятность реальной неисправности.', '',
              '**Ошибка постановки первичного критерия:** два из восьми случаев обязаны остаться uncertain, '
              'поэтому максимальное покрытие всего набора равно 75%, а порог 80% недостижим. '
              'Замороженный протокол и все данные сохранены. Ниже отдельно показано покрытие шести остальных '
              'случаев; это вторичное описательное оценивание, без переобучения и изменения запущенной политики.', '',
              '| Режим | Метод | Определённые / шесть остальных случаев | Покрытие |',
              '| --- | --- | ---: | ---: |']
    for g in analysis['diagnosis']:
        lines.append(f'| {g["profile"]} | {ARM_RU[g["arm"]]} | {g["nonstructural_defined"]}/{g["nonstructural_trials"]} | {100*g["nonstructural_coverage"]:.1f}% |')
    lines += ['', '![Матрицы диагнозов](confusion.png)', '',
              '### Результат по каждому случаю', '',
              '| Режим | Ошибка | Метод | Нет ошибки / двигатель / инвертор / оба / uncertain / отказ | MAE скорости rad/s | Пик max A | >1.35 A |',
              '| --- | --- | --- | --- | ---: | ---: | ---: |']
    for g in analysis['metrics']:
        counts = '/'.join(str(g['classifications'][k]) for k in LABELS)
        lines.append(f'| {g["profile"]} | {g["scenario"]} | {ARM_RU[g["arm"]]} | {counts} '
            f'| {number(g["tracking_mae_rad_s"])} | {number(g["peak_current_max_a"])} | {g["criterion_breach_trials"]}/4 |')
    lines += ['', '## Влияние АЦП и выбора модели на управление', '',
              '| Режим | Сравнение | MAE / база | 95% bootstrap по seed | Медь статора / база | Средний пик / база | Сравнительный критерий |',
              '| --- | --- | ---: | --- | ---: | ---: | --- |']
    for g in analysis['paired']:
        if not g['complete']:
            lines.append(f'| {g["profile"]} | {g["arm"]}/{g["baseline"]} | Незавершённые пары | — | — | — | Не пройден |')
            continue
        r = g['ratios']; ci = g['bootstrap95']['tracking_mae_rad_s']
        lines.append(f'| {g["profile"]} | {g["arm"]}/{g["baseline"]} '
            f'| {r["tracking_mae_rad_s"]:.4f} | [{ci[0]:.4f}, {ci[1]:.4f}] '
            f'| {r["stator_copper_j"]:.4f} | {r["peak_current_a"]:.4f} | {"Пройден" if g["passed"] else "Не пройден"} |')
    lines += ['', 'MAE tracking оценивает физическую скорость относительно задания после 0.6 s. '
              'Средний пик в отношении и максимальный пик в таблице — разные показатели. '
              'Порог 1.35 A проверяется по физическому току с коммутационной пульсацией. '
              'Настройка current_limit=1.25 A не обеспечивает даже полного ограничения d/q задания: '
              'id_ref=flux_reference/Lm не обрезается при низком Lm, ограничивается только q. '
              'В диагностическом повторе уже использованного прогона подтверждены максимум задания '
              '1.461 A и 594 шага выше 1.25 A. '
              '[Отклонение от протокола](CONTROL_REFERENCE_DEVIATION_RU.md). '
              'Поэтому сравнительный экран метрик не подтверждает выигрыш при соблюдённом токовом бюджете. '
              'Медь — потери статора, без ротора, стали и ключей. '
              'Четыре seed дают только предварительную оценку разброса; bootstrap не создаёт новые физические испытания. '
              'Пройденный сравнительный критерий требует не увеличить число превышений, но не требует нуля '
              'превышений. Поэтому он не означает соблюдение абсолютного предела. Максимум серии 2.425 A; '
              'ветвь с выбором модели превышает 1.35 A в 12/32 normal и 9/32 low_speed траекториях.', '',
              '![АЦП и замкнутый контур](adc_control.png)', '',
              'Большое среднее уменьшение ошибки от одного выбора АЦП при normal определяется двумя '
              'срывами базового контура. Его bootstrap интервал [0.097; 2.314] включает ухудшение; '
              'универсальный выигрыш не установлен. Срывы слежения сохранены даже при отсутствии численной аварии.', '',
              '![Разброс по seed](seed_overview.png)', '',
              '## Строгое ограничение различимости', '',
              'В уравнении тока u_actual − Rs·i ошибка инвертора u_actual=u_command−k·i '
              'точно эквивалентна Rs_actual=Rs+k. При общих входах совпадают ток, поток и скорость '
              'на всей траектории. Более длинный токовый лог и дополнительный такой же EKF не отделяют '
              'эти две причины. Наш unit-контрпример проверяет равенство независимой физики. '
              'Требуется иное измерение напряжения/температуры либо независимое ограничение модели инвертора.', '',
              'Все 24 пары PWM/ADC историй имеют одинаковые SHA256. При этом потери меди статора отличаются '
              'на 28.1–32.8%; полные потери инвертора здесь не рассчитывались. '
              '[Дополнительное оценивание](supplementary_analysis.json).', '',
              '![Неразличимая пара](resistive_pair.png)', '',
              '## Границы выводов и применение к диссертации', '',
              'Цель состоит в условиях различимости и честном отказе от диагноза. Сам банк EKF не является '
              'новым научным результатом. Числа приведены для линейного AIR56 prior, идеальной коммутации '
              'и предположенных шумовых параметров; они не разрешают новый силовой пуск и не квалифицируют стенд. '
              'При изменении settling, offset, насыщения или формы инверторной ошибки результат может измениться.', '',
              'Обязательные следующие проверки: независимая калибровка АЦП и gate/ADC времён; '
              'добавление измеренного напряжения для резистивной неоднозначности; '
              'план возбуждения, при котором моторные и инверторные модели дают существенно разные прогнозы; '
              'сравнение со стандартным IMM и voltage-error commissioning после фиксации такого опыта.', '',
              '## Данные и воспроизводимость', '',
              '[Замороженный протокол](../../../docs/real_adc_fault_protocol_20261014.md), '
              '[manifest](manifest.json), [сырые строки](rows.jsonl), [анализ](analysis.json), '
              '[таблица метрик](metrics.csv), [проверка воспроизводимости](verification.json). '
              'Source SHA256 проверены после всех прогонов. Прежние пилоты сохранены; контрольные выборки не открывались.']
    return '\n'.join(lines)+'\n'


def figures(analysis, out):
    plt.rcParams.update({'font.size': 10})
    fig, axes = plt.subplots(2, 3, figsize=(16, 9))
    for ax, g in zip(axes.flat, analysis['diagnosis']):
        m = np.array(g['matrix']); ax.imshow(m, cmap='Blues', vmin=0, vmax=max(1, m.max()))
        for i in range(4):
            for j in range(6): ax.text(j, i, str(m[i, j]), ha='center', va='center', color='white' if m[i, j] > m.max()/2 else 'black')
        ax.set_xticks(range(6), [RU[k] for k in LABELS], rotation=40, ha='right')
        ax.set_yticks(range(4), [RU[k] for k in LABELS[:4]])
        ax.set_title(f'{g["profile"]} · {ARM_RU[g["arm"]]}\nПокрытие {100*g["coverage"]:.1f}%')
        ax.set_xlabel('Решение'); ax.set_ylabel('Физическая причина')
    fig.suptitle('Диагностика по траекториям · 4 seed на случай · неопределённость сохранена')
    fig.tight_layout(rect=[0, 0, 1, .95]); fig.savefig(out/'confusion.png', dpi=160); fig.savefig(out/'confusion.svg'); plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    colors = ('#425f96', '#df9731', '#318a6a')
    for col, profile in enumerate(PROFILES):
        for j, arm in enumerate(ARMS):
            groups = [next(g for g in analysis['metrics'] if g['profile'] == profile and g['scenario'] == c and g['arm'] == arm) for c in CASES]
            x = np.arange(len(CASES))+(j-1)*.24
            axes[0, col].bar(x, [g['tracking_mae_rad_s'] if g['tracking_mae_rad_s'] is not None else np.nan for g in groups], width=.24, color=colors[j], label=ARM_RU[arm])
            axes[1, col].plot(range(len(CASES)), [1000*g['measurement_rmse_a'] if g['measurement_rmse_a'] is not None else np.nan for g in groups], 'o-', color=colors[j], label=ARM_RU[arm])
        axes[0, col].set_title(profile); axes[0, col].set_ylabel('MAE tracking, rad/s')
        axes[1, col].set_ylabel('RMSE среднего измеренного тока, мА')
        for row in range(2):
            axes[row, col].set_xticks(range(len(CASES)), [CASE_RU[c] for c in CASES], rotation=35, ha='right')
            axes[row, col].grid(axis='y', alpha=.2); axes[row, col].legend(fontsize=8)
    fig.suptitle('Исправленный АЦП и управление · физическая PWM пульсация включена')
    fig.tight_layout(rect=[0, 0, 1, .95]); fig.savefig(out/'adc_control.png', dpi=160); fig.savefig(out/'adc_control.svg'); plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('out', type=Path); args = p.parse_args()
    result = json.loads((args.out/'results.json').read_text())
    rows = result['rows']; expected = {(s, c, f, a) for s in SEEDS for c in CASES for f in PROFILES for a in ARMS}
    actual = [(r['seed'], r['scenario'], r['profile'], r['arm']) for r in rows]
    if len(actual) != len(expected) or set(actual) != expected or len(set(actual)) != len(actual):
        raise ValueError('all unique preregistered combinations required')
    hashes = {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest for path, digest in result['source_sha256'].items()}
    if not all(hashes.values()): raise ValueError('source changed')
    analysis = analyze(result)
    audit_path = args.out/'current_reference_audit.json'
    if audit_path.exists():
        audit = json.loads(audit_path.read_text())
        analysis['current_reference_protocol_audit'] = audit
        for comparison in analysis['paired']:
            comparison['metric_screen_passed'] = comparison.get('passed', False)
            comparison['within_registered_reference_budget_confirmed'] = False
            comparison['qualified_gain_under_registered_limits'] = False
    (args.out/'analysis.json').write_text(json.dumps(analysis, indent=2, allow_nan=False), encoding='utf-8')
    with (args.out/'metrics.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        keys = [k for k in analysis['metrics'][0] if k not in ('classifications', 'observer_mae_rad_s')]
        writer = csv.DictWriter(stream, fieldnames=keys); writer.writeheader()
        writer.writerows({k: r[k] for k in keys} for r in analysis['metrics'])
    figures(analysis, args.out)
    (args.out/'RESULTS_RU.md').write_text(report(result, analysis), encoding='utf-8')
    verification = dict(unique_expected_combinations=len(expected), complete=all(r['completed_steps'] == r['expected_steps'] for r in rows),
                        source_hash_checks=hashes, hardware_operated=False, holdout_opened=False,
                        analysis_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.out/'verification.json').write_text(json.dumps(verification, indent=2), encoding='utf-8')
    print(json.dumps(dict(diagnosis=analysis['diagnosis'], paired=analysis['paired']), indent=2), flush=True)


if __name__ == '__main__': main()

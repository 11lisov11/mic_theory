"""Summarize all new exploratory cohorts without dropping failures."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
ARM_LABELS={'joint10':'Адаптивный FOC без extra bias','bias_projected':'Постоянное смещение',
    'signed_projected':'Модель знака тока','adaptive_foc':'Адаптивный FOC',
    'voltage_only':'Только напряжение','timing_only':'Только выборка','joint':'Совместный выбор',
    'constant_flux':'Постоянный поток','fixed_slow':'Фиксированный темп 0.5','fixed_fast':'Фиксированный темп 2.0','adaptive_slew':'Адаптивный темп'}
METRICS=('tracking_mae_rad_s','peak_current_a','copper_energy_j','steady_torque_std_nm')


def group_rows(study,rows):
    groups={}
    for row in rows:
        case=row['scenario']+('/'+row['distortion'] if study=='inverter' else '')
        groups.setdefault((case,row['mode']),[]).append(row)
    return groups


def summarize(study,rows):
    result=[]
    for (case,arm),group in sorted(group_rows(study,rows).items()):
        full=[r for r in group if r['failure'] is None]
        expected=25000 if study!='flux' else 30000
        assert all(r['completed_steps']==expected for r in full),'unflagged incomplete run'
        entry=dict(study=study,case=case,arm=arm,n=len(group),complete=len(full),
            failures=[dict(seed=r['seed'],reason=r['failure'],completed_steps=r['completed_steps']) for r in group if r['failure']],
            breached_runs=sum(r['criterion_violated'] for r in group),
            max_current_a=max(r['peak_current_a'] for r in group),
            mean_missed_adc_fraction=np.mean([r['missed_adc_fraction'] for r in full]).item() if full and study=='adc' else None)
        # These means are explicitly successful-run descriptive summaries.
        for metric in (*METRICS,'total_copper_energy_j','rotor_copper_energy_j','measured_current_rmse_a'):
            values=[r.get(metric) for r in full]
            entry['mean_'+metric]=float(np.mean(values)) if values and all(v is not None for v in values) else None
        entry['legacy_october_peak_marker_pass']=len(full)==len(group) and entry['max_current_a']<=OCTOBER_ALPHA_BETA_MARKER_A
        # Deprecated archive alias only. No hardware current evaluation.
        entry['absolute_1_35a_envelope']=entry['legacy_october_peak_marker_pass']
        result.append(entry)
    return result


def paired_comparison(study,case,candidate,baseline,a,b):
    ma={r['seed']:r for r in a}; mb={r['seed']:r for r in b}
    seeds=sorted(ma)
    assert seeds==sorted(mb),'paired seed mismatch'
    result=dict(study=study,case=case,candidate=candidate,baseline=baseline,seeds=seeds,
        failed_seed_pairs=[s for s in seeds if ma[s]['failure'] or mb[s]['failure']],
        candidate_breached_runs=sum(ma[s]['criterion_violated'] for s in seeds),
        baseline_breached_runs=sum(mb[s]['criterion_violated'] for s in seeds))
    if result['failed_seed_pairs']:
        result.update(screen_pass=False,reason='At least one failed pair; no complete paired gain estimate')
        return result
    rng=np.random.default_rng(130913)
    indices=rng.integers(0,len(seeds),size=(5000,len(seeds)))
    for metric in ('tracking_mae_rad_s','peak_current_a','copper_energy_j','total_copper_energy_j'):
        av=np.array([ma[s].get(metric) for s in seeds],dtype=float)
        bv=np.array([mb[s].get(metric) for s in seeds],dtype=float)
        if not np.all(np.isfinite(av)) or not np.all(np.isfinite(bv)): continue
        ratios=av/np.maximum(bv,1e-12)
        boot_ratio=av[indices].mean(axis=1)/np.maximum(bv[indices].mean(axis=1),1e-12)
        result[metric]=dict(candidate_mean=float(av.mean()),baseline_mean=float(bv.mean()),
            ratio_of_means=float(av.mean()/max(bv.mean(),1e-12)),median_paired_ratio=float(np.median(ratios)),
            descriptive_bootstrap_ci95_ratio=np.quantile(boot_ratio,[.025,.975]).tolist(),
            candidate_better_seeds=int(np.sum(av<bv)),per_seed=[dict(seed=s,candidate=float(x),baseline=float(y)) for s,x,y in zip(seeds,av,bv)])
    speed=result['tracking_mae_rad_s']['ratio_of_means']
    peak=result['peak_current_a']['ratio_of_means']
    current=result['candidate_breached_runs']<=result['baseline_breached_runs']
    if study=='flux':
        cost=result['total_copper_energy_j']['ratio_of_means']
        gates=dict(energy=cost<=.95,tracking=speed<=1.05,peak=peak<=1.05,no_new_breaches=current)
    else:
        cost=result['copper_energy_j']['ratio_of_means']
        gates=dict(tracking=speed<=.95,copper=cost<=1.01,peak=peak<=1.05,no_new_breaches=current)
    marker_pass=all(ma[s]['peak_current_a']<=OCTOBER_ALPHA_BETA_MARKER_A for s in seeds)
    result.update(gates=gates,screen_pass=all(gates.values()),legacy_peak_marker_pass=marker_pass,
                  absolute_current_pass=marker_pass, hardware_overcurrent=None)  # legacy alias
    return result


def analyze(datasets):
    summaries=[]; comparisons=[]
    for study,data in datasets.items():
        rows=data['rows']; groups=group_rows(study,rows)
        assert len(rows)==data['expected_trials'] and len({(r['seed'],r['scenario'],r.get('distortion'),r['mode']) for r in rows})==len(rows)
        assert all(sorted(r['seed'] for r in group)==sorted(data['seeds']) for group in groups.values()),'incomplete seed cluster'
        summaries+=summarize(study,rows)
        if study=='inverter': pairs=[('signed_projected','joint10'),('signed_projected','bias_projected')]
        elif study=='adc': pairs=[('joint','voltage_only'),('joint','timing_only'),('joint','adaptive_foc')]
        else: pairs=[('adaptive_slew','fixed_slow'),('adaptive_slew','fixed_fast'),('fixed_slow','constant_flux'),('fixed_fast','constant_flux')]
        for case in sorted({key[0] for key in groups}):
            for a,b in pairs: comparisons.append(paired_comparison(study,case,a,b,groups[(case,a)],groups[(case,b)]))
    return dict(summaries=summaries,comparisons=comparisons,
        total_trials=sum(len(d['rows']) for d in datasets.values()),
        computational_failures=sum(r['failure'] is not None for d in datasets.values() for r in d['rows']),
        independent_seed_clusters=6,exploratory=True,confirmation_claim=False,hardware_claim=False,novelty_claim=False)


def fmt(value): return '-' if value is None else f'{value:.4g}'


def write_report(result,out):
    lines=['# Результаты первичных симуляций по Антиучебнику','',
        f"Выполнено {result['total_trials']} новых полных сравнительных прогонов; вычислительных отказов {result['computational_failures']}. Шесть общих независимых seed-кластеров. Это exploratory пилот, финальный holdout не открывался.",'',
        'Средние MAE и энергия в таблицах относятся к завершённым траекториям. Отказы показаны отдельно; они автоматически запрещают положительный screen по соответствующей паре. Max current включает и частичные траектории. Время отдельных отсчётов не является независимой выборкой.','']
    for study,title in [('inverter','Ошибки напряжения инвертора'),('adc','Напряжение и окна АЦП'),('flux','Изменение потока при насыщении')]:
        lines+=['## '+title,'','| Режим | Метод | Полные | MAE скорости rad/s | Статор J | Статор и ротор J | Max A | Выше архивной отметки 1,35 А | Пропуски АЦП |','| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
        for r in result['summaries']:
            if r['study']!=study: continue
            missed='-' if r['mean_missed_adc_fraction'] is None else f"{100*r['mean_missed_adc_fraction']:.2f}%"
            lines.append(f"| {r['case']} | {ARM_LABELS[r['arm']]} | {r['complete']}/{r['n']} | {fmt(r['mean_tracking_mae_rad_s'])} | {fmt(r['mean_copper_energy_j'])} | {fmt(r['mean_total_copper_energy_j'])} | {fmt(r['max_current_a'])} | {r['breached_runs']}/{r['n']} | {missed} |")
        lines+=['','| Режим | Кандидат / база | Изменение MAE | Изменение меди энергии | Изменение среднего пика | Diagnostic screen |','| --- | --- | --- | --- | --- | --- |']
        for c in result['comparisons']:
            if c['study']!=study: continue
            if c['failed_seed_pairs']:
                lines.append(f"| {c['case']} | {ARM_LABELS[c['candidate']]} / {ARM_LABELS[c['baseline']]} | - | - | - | Провал из-за отказов |")
                continue
            cost='total_copper_energy_j' if study=='flux' else 'copper_energy_j'
            values=[100*(c[m]['ratio_of_means']-1) for m in ('tracking_mae_rad_s',cost,'peak_current_a')]
            lines.append(f"| {c['case']} | {ARM_LABELS[c['candidate']]} / {ARM_LABELS[c['baseline']]} | {values[0]:+.2f}% | {values[1]:+.2f}% | {values[2]:+.2f}% | {'Пройден' if c['screen_pass'] else 'Не пройден'} |")
        lines+=['','Diagnostic screen - заранее заданная оценка пользы на этих шести seed, не статистическое подтверждение. Счётчик по отметке 1,35 А относится исключительно к историческому сравнению симуляций. Аппаратная защита здесь не оценивается.','']
    lines+=['## Ограничения и воспроизведение','',
        'Опыт инвертора использует усреднённое напряжение и условное tanh-искажение по alpha/beta. Совпадение формы модели и генератора не устанавливает поведение реального IPM. ADC pilot имеет идеальную геометрию доступности шунтов и точечную выборку без switching ripple и реального deadtime. Flux pilot использует общее энергетическое семейство predictor/plant; проверка шага не является независимой проверкой физики. Потери стали и силовых ключей отсутствуют, полный КПД не вычислялся.','',
        'Для опыта АЦП сильная база joint10 адаптирует параметры; для потока общий nonlinear EKF оценивает состояния, но не параметры. Результаты разных опытов не сравниваются как единый рейтинг контроллеров. В парных отношениях и bootstrap CI используются все шесть завершённых seed; при отказе хотя бы одного пары gain не вычисляется. CI95 описательные, без поправки на семейство сравнений и без заявления подтверждения.','',
        '[Исходный протокол](../../../docs/antiuchebnik_simulation_protocol_20261013.md), [численные условия АЦП и потока](../../../docs/antiuchebnik_adc_flux_protocol_20261013.md). Все manifests и raw results сохранены рядом в родительских каталогах. analysis.json содержит все парные значения и bootstrap CI95.','']
    (out/'RESULTS_RU.md').write_text('\n'.join(lines),encoding='utf-8')


def plot(datasets,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    fig,axes=plt.subplots(3,2,figsize=(13,10))
    specs=[('inverter','composite','current_sign',['joint10','bias_projected','signed_projected']),
           ('adc','voltage_limited',None,list(ADC_ORDER)),('flux','saturated',None,['constant_flux','fixed_slow','fixed_fast','adaptive_slew'])]
    for i,(study,case,distortion,arms) in enumerate(specs):
        rows=datasets[study]['rows']
        for j,metric in enumerate(('tracking_mae_rad_s','total_copper_energy_j' if study=='flux' else 'copper_energy_j')):
            ax=axes[i,j]; values=[]
            for arm in arms:
                selected=[r for r in rows if r['scenario']==case and r['mode']==arm and (distortion is None or r['distortion']==distortion)]
                full=[r for r in selected if not r['failure']]
                values.append(np.mean([r[metric] for r in full]) if len(full)==len(selected) else np.nan)
                for r in full: ax.plot(len(values)-1,r[metric],'k.',alpha=.4)
            ax.bar(range(len(arms)),values,color=['#718096','#3182ce','#dd6b20','#38a169'][:len(arms)],alpha=.65)
            ax.set_xticks(range(len(arms)),[ARM_LABELS[a].replace(' ','\n') for a in arms],fontsize=8)
            ax.set_ylabel('MAE скорости, rad/s' if j==0 else ('Медные потери статора+ротора, J' if study=='flux' else 'Медные потери статора, J'))
            ax.set_title(f'{study}: {case}'+(' / '+distortion if distortion else ''))
            ax.grid(axis='y',alpha=.2)
    fig.suptitle('Первичный пилот: шесть общих seed, точки показывают отдельные прогоны\nВыбранные зарегистрированные режимы; остальные и все отказы приведены в отчёте',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.94))
    fig.savefig(out/'pilot_overview.png',dpi=160)
    fig.savefig(out/'pilot_overview.svg')
    plt.close(fig)


ADC_ORDER=('adaptive_foc','voltage_only','timing_only','joint')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT/'experiments/antiuchebnik')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists(): parser.error('fresh analysis directory required')
    datasets={}; inputs={}
    for study in ('inverter','adc','flux'):
        path=args.root/f'{study}_pilot_20261013/results.json'
        data=json.loads(path.read_text(encoding='utf-8'))
        for name,digest in data['source_sha256'].items():
            assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,'frozen raw dependency mismatch'
        datasets[study]=data; inputs[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    result=analyze(datasets)
    result['input_sha256']=inputs
    result['analysis_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.out.mkdir(parents=True)
    (args.out/'analysis.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    with (args.out/'summary.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        keys=[k for k in result['summaries'][0] if k!='failures']
        writer=csv.DictWriter(stream,fieldnames=keys);writer.writeheader()
        writer.writerows({k:r[k] for k in keys} for r in result['summaries'])
    write_report(result,args.out);plot(datasets,args.out)
    print(json.dumps(dict(total_trials=result['total_trials'],failures=result['computational_failures'],out=str(args.out))))


if __name__=='__main__':main()

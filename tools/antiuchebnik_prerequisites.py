"""Deterministic numerical check on an already-used seed, before fresh cohorts."""
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
from tools.study_antiuchebnik_adc_flux import run_flux,nominal_motor,DEFAULT_BUNDLE


def execute(job):
    row,_=run_flux(**job)
    return row,job['plant_substeps']


if __name__=='__main__':
    m=nominal_motor(json.loads(DEFAULT_BUNDLE.read_text()))
    jobs=[dict(nominal=m,seed=108200,case=c,arm='adaptive_slew',plant_substeps=n)
          for c in ('linear','saturation_mismatch') for n in (2,4)]
    rows={}; checks=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for future in as_completed([pool.submit(execute,j) for j in jobs]):
            row,n=future.result(); rows[(row['scenario'],n)]=row
            print(f'Numerical prerequisite: {row["scenario"]}, substeps={n}, failure={row["failure"]}',flush=True)
    for case in ('linear','saturation_mismatch'):
        a,b=rows[(case,2)],rows[(case,4)]
        differences={k:abs(a[k]-b[k])/max(abs(b[k]),1e-9) if a[k] is not None and b[k] is not None else None
                     for k in ('tracking_mae_rad_s','peak_current_a','total_copper_energy_j')}
        passed=not a['failure'] and not b['failure'] and all(v is not None and v<=.01 for v in differences.values())
        checks.append(dict(case=case,relative_differences=differences,passed=passed,rows=[a,b]))
    report=dict(passed=all(c['passed'] for c in checks),old_seed=108200,new_cohort_opened=False,checks=checks,
                contract='controller/observer/noise unchanged; physical integrator half step only; 1% numerical criterion')
    path=Path('experiments/antiuchebnik/prerequisites_20261013.json')
    if path.exists(): raise RuntimeError('do not overwrite prerequisite evidence')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(f'Numerical prerequisites passed={report["passed"]}',flush=True)
    if not report['passed']: raise SystemExit(1)

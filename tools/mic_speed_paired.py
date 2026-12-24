"""Follow-up paired calibration comparison. All first-stage seeds, no exclusions."""
from pathlib import Path
import csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.mic_speed_suite import metrics,trial


def run(folder, dest):
    def records(tag):
        with (folder/tag/'results.csv').open() as f:
            return {int(r['seed']):r for r in csv.DictReader(f)}
    first,second=records('first'),records('second')
    with dest.open('x',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['seed','first_mae','second_mae','delta_mae','first_result','second_result','second_tail','second_min','second_work_j','second_sha256'])
        for seed in range(361710,361722):
            r=first[seed]
            if seed in second:
                row=second[seed]
            else:
                a,*_=trial(seed=seed,precise=True,long_cycle=True,reps=50)
                row=metrics(a)
            out.writerow([seed,r['mae'],row['mae'],float(row['mae'])-float(r['mae']),r['result'],
                          row['result'],row['tail_mean'],row['min_signed'],row['shaft_work_j'],row['response_sha256']])
            f.flush()


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))


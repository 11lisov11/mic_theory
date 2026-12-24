import copy
import pytest
from tools.compare_pilot_checkpoints import CASE, deltas


def sample():
    points = [dict(time_s=i/100, reference=3., current=.1, true_speed=1.,
                   model_speeds=[1.]*8, weights=[.125]*8, decision="uncertain",
                   active_model="motor") for i in range(1,121)]
    row = dict(zip(("seed","scenario","profile","arm"),CASE),failure=None,completed_steps=12000)
    return points, dict(row=row,trace=copy.deepcopy(points))


def test_first_saved_point_is_step_100():
    a,b=sample()
    b["trace"][0].update(current=.11)
    b["trace"][-1].update(decision="mixed")
    result=deltas(a,b)
    assert result[0]["time_ms"]==10 and result[0]["completed_steps"]==100
    assert result[0]["abs_current_a"]==pytest.approx(.01)
    assert sum(r["decision_changed"] for r in result)==1
    assert result[-1]["completed_steps"]==12000


@pytest.mark.parametrize("bad",["step","nan","sample","trial","time"])
def test_bad_comparisons_rejected(bad):
    a,b=sample()
    if bad=="step":
        b["row"]["completed_steps"]-=1
    elif bad=="nan":
        a[0]["weights"][1]=float("nan")
    elif bad=="sample":
        b["trace"].pop()
    elif bad=="trial":
        b["row"]["seed"]+=1
    else:
        a[1]["time_s"]=a[0]["time_s"]
    with pytest.raises(ValueError):
        deltas(a,b)


def test_common_outlier_is_visible_even_with_no_replay_difference():
    a, b = sample()
    for trace in (a, b["trace"]):
        trace[15]["model_speeds"][7] = 250.
        trace[15]["weights"][7] = 0.
    item = deltas(a, b)[15]
    assert item["max_abs_model_speeds"] == 0.
    for run in ("archive", "replay"):
        assert item[run+"_speed_rad_s"] == 1.
        assert item[run+"_mixed_resistive_rad_s"] == 250.
        assert item[run+"_mixed_resistive_weight"] == 0.

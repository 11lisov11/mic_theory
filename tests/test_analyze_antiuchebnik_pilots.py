import numpy as np
from tools.analyze_antiuchebnik_pilots import paired_comparison,summarize


def rows(mae,copper=10.,failed=False):
    return [dict(seed=j,scenario='case',mode='arm',failure='numerical failure' if failed and j==0 else None,
        tracking_mae_rad_s=v,peak_current_a=1.2,copper_energy_j=copper,total_copper_energy_j=copper,
        criterion_violated=False,completed_steps=30000,steady_torque_std_nm=.01) for j,v in enumerate(mae)]


def test_failure_is_retained_and_blocks_gain_estimate():
    a=rows([.1]*6,failed=True); b=rows([1.]*6)
    result=paired_comparison('flux','case','new','base',a,b)
    assert result['failed_seed_pairs']==[0] and not result['screen_pass']
    assert 'tracking_mae_rad_s' not in result
    summary=summarize('flux',a)[0]
    assert summary['n']==6 and summary['complete']==5 and len(summary['failures'])==1
    assert not summary['absolute_1_35a_envelope']


def test_energy_screen_requires_energy_gain_not_only_speed():
    base=rows([1.]*6,copper=10.)
    a=rows([.8]*6,copper=10.)
    assert not paired_comparison('flux','case','new','base',a,base)['screen_pass']
    a=rows([1.04]*6,copper=9.4)
    result=paired_comparison('flux','case','new','base',a,base)
    assert result['screen_pass']
    np.testing.assert_allclose(result['total_copper_energy_j']['descriptive_bootstrap_ci95_ratio'],[.94,.94])


def test_median_is_separate_from_ratio_of_means_and_breach_blocks_screen():
    a=rows([1.]*6); b=rows([100.,1.,1.,1.,1.,1.])
    result=paired_comparison('adc','case','new','base',a,b)
    assert result['tracking_mae_rad_s']['median_paired_ratio']==1.
    assert result['tracking_mae_rad_s']['ratio_of_means']<.1
    a[0]['criterion_violated']=True; a[0]['peak_current_a']=1.6
    assert not paired_comparison('adc','case','new','base',a,b)['screen_pass']

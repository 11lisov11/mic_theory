from tools.analyze_real_adc_faults import diagnosis, paired
from tools.study_real_adc_faults import SEEDS


def row(seed=SEEDS[0], scenario='motor_Rs', arm='adaptive_motor', classification='uncertain', failure=None):
    return dict(seed=seed, scenario=scenario, arm=arm, profile='normal', true_family='motor',
                classification=classification, failure=failure, criterion_violated=False,
                tracking_mae_rad_s=2., stator_copper_j=10., peak_current_a=1., measured_current_rmse_a=.02)


def test_abstention_is_not_accuracy_and_failures_are_not_dropped():
    rows = [row(), row(classification='motor'), row(classification='inverter'), row(failure='numerical stop')]
    g = diagnosis(rows)
    assert g['trials'] == 4 and g['defined'] == 2 and g['correct'] == 1
    assert g['coverage'] == .5 and g['accuracy'] == .5
    assert g['uncertain'] == 1 and g['failed'] == 1
    assert g['structural_pair_definite'] == 2 and not g['passed']


def test_pairing_uses_seed_clusters_and_retains_failed_pair():
    rows = [row(seed=s, arm=a) for s in SEEDS for a in ('adaptive_motor', 'boundary_motor')]
    g = paired(rows, 'adaptive_motor', 'boundary_motor', 'normal', cases=('motor_Rs',))
    assert g['complete'] and g['seed_clusters'] == 4
    assert g['ratios']['tracking_mae_rad_s'] == 1.
    assert g['bootstrap95']['tracking_mae_rad_s'] == [1., 1.]
    rows[-1]['failure'] = 'numerical stop'
    assert not paired(rows, 'adaptive_motor', 'boundary_motor', 'normal', cases=('motor_Rs',))['complete']

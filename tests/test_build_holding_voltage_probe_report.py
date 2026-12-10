import hashlib
import json

import pytest

import tools.build_holding_voltage_probe_report as report


def prepare(tmp_path, monkeypatch):
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    bundle = tmp_path/"bundle.json"
    bundle.write_text("{}", encoding="utf-8")
    source = tmp_path/"source.py"
    source.write_text("# frozen", encoding="utf-8")
    selected = dict(nominal_scale="forward_0", drift="forward_0")
    common = dict(source_sha256={str(source): sha(source)}, bundle_sha256=sha(bundle), selected_fixed=selected, failures=[])
    training = tmp_path/"training.json"
    training.write_text(json.dumps(dict(common, stage="train", rows=[])), encoding="utf-8")
    rows = [dict(method=m, total_events=2 if m == "passive" else 10) for m in ("selected_fixed", "adaptive", "passive")]
    raw = tmp_path/"results.json"
    raw.write_text(json.dumps(dict(common, stage="test", geometry="holding-SVM plus optional ring",
                                   training_sha256=sha(training), rows=rows)), encoding="utf-8")
    primary = dict(difference=0., difference_interval=[0., 0.], relative_reduction_percent=0.)
    aggregates = [dict(method=m, normalized_loss=1., flux_phase_rmse_rad=.1, speed_rmse_rad_s=1.,
                       current_rms_a=.2, sampled_torque_sd_nm=.1, copper_energy_j=.01,
                       events=0 if m == "passive" else 8) for m in ("selected_fixed", "adaptive", "passive")]
    computed = dict(primary=primary, by_stratum=[dict(stratum="nominal_scale", **aggregates[0])],
                    by_case=[dict(case="debug", **aggregates[0])], exploratory_passive=primary,
                    verdict="DEBUG_ONLY", failures=[], aggregate=aggregates)
    saved = dict(computed, aggregate=[dict(r, mean_total_events=2 if r["method"] == "passive" else 10) for r in aggregates],
                 provenance=dict(raw_results_sha256=sha(raw)))
    (tmp_path/"analysis.json").write_text(json.dumps(saved), encoding="utf-8")
    monkeypatch.setattr(report, "DEFAULT_BUNDLE", bundle)
    monkeypatch.setattr(report, "choose_fixed", lambda _: (selected, {}))
    monkeypatch.setattr(report, "analyze", lambda _: computed)
    monkeypatch.setattr(report, "plot", lambda *args, **kwargs: None)
    return training


def test_report_recomputes_saved_statistics_and_preserves_cost_semantics(tmp_path, monkeypatch):
    training = prepare(tmp_path, monkeypatch)
    report.build(tmp_path, training)
    text = (tmp_path/"results_report.md").read_text(encoding="utf-8")
    assert "holding-SVM only" in text
    assert "8.000 / 10.000" in text and "0.000 / 2.000" in text


def test_changed_statistic_or_frozen_source_cannot_be_reported(tmp_path, monkeypatch):
    training = prepare(tmp_path, monkeypatch)
    path = tmp_path/"analysis.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved["primary"] = dict(saved["primary"], difference=-.3)
    path.write_text(json.dumps(saved), encoding="utf-8")
    with pytest.raises(ValueError, match="recomputation"):
        report.build(tmp_path, training)
    (tmp_path/"source.py").write_text("# changed", encoding="utf-8")
    with pytest.raises(ValueError, match="provenance"):
        report.build(tmp_path, training)

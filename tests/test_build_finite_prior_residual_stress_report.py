import hashlib
import json

import pytest

import tools.build_finite_prior_residual_stress_report as report


def prepared(tmp_path):
    source = tmp_path/"source.py"
    source.write_text("# frozen\n", encoding="utf-8")
    bundle = tmp_path/"bundle.json"
    bundle.write_text("{}", encoding="utf-8")
    training = tmp_path/"training.json"
    training.write_text("{}", encoding="utf-8")
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    data = dict(failures=[], source_sha256={str(source): sha(source)},
                bundle_sha256=sha(bundle), training_sha256=sha(training))
    raw = tmp_path/"results.json"
    raw.write_text(json.dumps(data), encoding="utf-8")
    analyzed = dict(primary=[dict(difference=-.01)], provenance=dict(results_sha256=sha(raw)))
    (tmp_path/"analysis.json").write_text(json.dumps(analyzed), encoding="utf-8")
    return bundle, training, source, analyzed


def test_verify_accepts_matching_sources_and_recomputed_statistics(tmp_path, monkeypatch):
    bundle, training, _, analyzed = prepared(tmp_path)
    monkeypatch.setattr(report, "analyze", lambda _: dict(primary=analyzed["primary"]))
    assert report.verify(tmp_path, training, bundle) == analyzed


@pytest.mark.parametrize("file", ["source.py", "bundle.json", "training.json", "results.json"])
def test_changed_provenance_is_rejected(tmp_path, file):
    bundle, training, _, _ = prepared(tmp_path)
    path = tmp_path/file
    path.write_text(path.read_text(encoding="utf-8")+" ", encoding="utf-8")
    with pytest.raises(ValueError):
        report.verify(tmp_path, training, bundle)


def test_modified_statistics_are_rejected(tmp_path, monkeypatch):
    bundle, training, _, _ = prepared(tmp_path)
    monkeypatch.setattr(report, "analyze", lambda _: dict(primary=[dict(difference=0.)]))
    with pytest.raises(ValueError, match="recomputation"):
        report.verify(tmp_path, training, bundle)

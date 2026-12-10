import pytest

from tools import study_flux_corner_commissioning as study


def test_explicit_frequency_dispatch_does_not_mutate_historical_module(monkeypatch):
    original = study.frozen.FREQUENCIES
    def fake(job):
        assert study.frozen.FREQUENCIES == study.FREQUENCIES
        assert job["frequency"] == 40 and job["density_name"] == "q00001"
        return dict(method="none_f40_q00001"), []
    monkeypatch.setattr(study.frozen, "execute", fake)
    row, _ = study.execute(dict(frequency=40))
    assert row["method"] == "none_f40_q00001"
    assert study.frozen.FREQUENCIES is original
    with pytest.raises(ValueError):
        study.execute(dict(frequency=160))

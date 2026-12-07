"""Cho2017 loader registration and MI window shape."""

from pathlib import Path

import pytest

from dataset_loaders import create_loader, get_loader_class_by_id


ROOT = Path(__file__).resolve().parents[1] / "data" / "moabb" / "NEMAR" / "nm000245" / "sourcedata"
S01 = ROOT / "s01.mat"


@pytest.mark.skipif(not S01.exists(), reason="Cho2017 s01.mat not downloaded")
def test_cho2017_loads_two_hundred_mi_epochs() -> None:
    assert get_loader_class_by_id("cho2017") is not None
    loader = create_loader("cho2017")
    subjects = loader.list_subjects(ROOT)
    assert len(subjects) == 52
    path = loader.resolve_subject_file(ROOT, "S01")
    assert path == S01
    trials = loader.load_trials(path)
    assert len(trials) == 200
    assert {t["label"] for t in trials} == {"left", "right"}
    assert trials[0]["samples"].shape == (64, 1536)
    events = loader.load_events(path)
    assert len(events) == 200
    assert events[0].sample_index == 1023

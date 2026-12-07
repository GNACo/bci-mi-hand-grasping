"""Lee2019 MI loader registration and train-split epochs."""

from pathlib import Path

import pytest

from dataset_loaders import create_loader, get_loader_class_by_id


ROOT = Path(__file__).resolve().parents[1] / "data" / "moabb" / "NEMAR" / "nm000338" / "sourcedata"
S01 = ROOT / "session1" / "s1" / "sess01_subj01_EEG_MI.mat"


@pytest.mark.skipif(not S01.exists(), reason="Lee2019 sess01_subj01_EEG_MI.mat not downloaded")
def test_lee2019_loads_one_hundred_train_epochs() -> None:
    assert get_loader_class_by_id("lee2019_mi") is not None
    loader = create_loader("lee2019_mi")
    subjects = loader.list_subjects(ROOT)
    assert len(subjects) == 54
    assert subjects[0].runs == ["1", "2"]
    path = loader.resolve_subject_file(ROOT, "S01", "1")
    assert path == S01
    trials = loader.load_trials(path)
    assert len(trials) == 100
    assert {t["label"] for t in trials} == {"left", "right"}
    assert trials[0]["samples"].shape == (62, 4000)
    events = loader.load_events(path)
    assert len(events) == 100
    assert events[0].sample_index == 198717

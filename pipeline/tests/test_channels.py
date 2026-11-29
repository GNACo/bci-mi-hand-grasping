"""Channel montage presets and name resolution."""

import numpy as np
import pytest

from pipeline.channels import (
    PROPOSAL_CHANNELS,
    parse_channel_spec,
    pick_samples,
    resolve_channel_names,
)


def test_proposal_preset_expands_to_eight() -> None:
    assert parse_channel_spec("proposal") == list(PROPOSAL_CHANNELS)
    assert len(PROPOSAL_CHANNELS) == 8


def test_resolve_is_case_insensitive_keeps_dataset_spelling() -> None:
    available = ["Fc5", "Fc3", "C3", "Cz", "C4", "Cp3", "Cp4", "Fz", "Fc4"]
    got = resolve_channel_names(
        available, ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4", "Fz"]
    )
    assert got == ["Fc3", "Fc4", "C3", "Cz", "C4", "Cp3", "Cp4", "Fz"]


def test_resolve_missing_raises() -> None:
    with pytest.raises(ValueError, match="Unknown channels"):
        resolve_channel_names(["C3", "C4"], ["C3", "Fz"])


def test_pick_samples_reorders_columns() -> None:
    available = ["A", "B", "C"]
    samples = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    picked = pick_samples(samples, available, ["C", "A"])
    assert picked.tolist() == [[3.0, 1.0], [6.0, 4.0]]

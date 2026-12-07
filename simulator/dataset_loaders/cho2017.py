"""Cho 2017 / GIST motor imagery loader.

Reads the NEMAR/GigaDB ``sXX.mat`` files. EEG channels are the first 64 rows.
EMG rows 64–67 are ignored for classification. Units in the MAT are microvolts;
this loader yields volts (×1e-6), matching MOABB 1.7.2.

The published arrays store left imagery and right imagery as separate blocks.
Chronological interleaving of the original session is not present in those
blocks, so a continuous causal replay of the acquisition order cannot be
reconstructed from this file alone. Offline left/right trials remain valid.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

import numpy as np
from scipy.io import loadmat

from .base import BaseDatasetLoader, DatasetMetadata, SubjectRunInfo, standard_data_root
from .events import TrialEvent

# Same order as moabb.datasets.gigadb.Cho2017
CHANNEL_NAMES = (
    "Fp1", "AF7", "AF3", "F1", "F3", "F5", "F7", "FT7", "FC5", "FC3", "FC1",
    "C1", "C3", "C5", "T7", "TP7", "CP5", "CP3", "CP1", "P1", "P3", "P5", "P7",
    "P9", "PO7", "PO3", "O1", "Iz", "Oz", "POz", "Pz", "CPz", "Fpz", "Fp2",
    "AF8", "AF4", "AFz", "Fz", "F2", "F4", "F6", "F8", "FT8", "FC6", "FC4",
    "FC2", "FCz", "Cz", "C2", "C4", "C6", "T8", "TP8", "CP6", "CP4", "CP2",
    "P2", "P4", "P6", "P8", "P10", "PO8", "PO4", "O2",
)

_FILE = re.compile(r"^s(\d{2})\.mat$", re.IGNORECASE)
MI_SECONDS = 3.0
DEFAULT_DATA_CANDIDATES = (
    Path("data/moabb/NEMAR/nm000245/sourcedata"),
    Path("data/cho2017"),
)


class Cho2017Loader(BaseDatasetLoader):
    """One subject MAT from Cho et al. 2017."""

    id = "cho2017"
    label = "Cho 2017 GIST MI"

    def __init__(
        self,
        n_channels: int | None = None,
        sampling_rate: float | None = None,
        stream_name: str | None = None,
    ) -> None:
        count = n_channels if n_channels is not None else len(CHANNEL_NAMES)
        if count < 1 or count > len(CHANNEL_NAMES):
            raise ValueError(f"cho2017 has {len(CHANNEL_NAMES)} EEG channels")
        rate = 512.0 if sampling_rate is None else float(sampling_rate)
        self._metadata = DatasetMetadata(
            name=stream_name or "Cho2017_EEG",
            n_channels=count,
            sampling_rate=rate,
            channel_names=list(CHANNEL_NAMES[:count]),
        )

    @property
    def metadata(self) -> DatasetMetadata:
        return self._metadata

    def iter_samples(self, file_path: str | Path) -> Iterator[list[float]]:
        """Yield samples from left then a short zero gap then right.

        Matches the MOABB continuous construction. It is not the original
        chronological order of the session.
        """
        eeg = _load_eeg(file_path)
        left = eeg.imagery_left[: self._metadata.n_channels] * 1e-6
        right = eeg.imagery_right[: self._metadata.n_channels] * 1e-6
        gap = np.zeros((self._metadata.n_channels, 500), dtype=np.float64)
        stacked = np.hstack([left, gap, right])
        for column in range(stacked.shape[1]):
            yield stacked[:, column].astype(float).tolist()

    def load_events(self, file_path: str | Path) -> list[TrialEvent]:
        eeg = _load_eeg(file_path)
        n_trials = int(eeg.n_imagery_trials)
        samples_per = int(np.asarray(eeg.imagery_left).shape[1] // n_trials)
        onset_inside = _mi_onset_sample(eeg, samples_per)
        events: list[TrialEvent] = []
        for index in range(n_trials):
            sample = index * samples_per + onset_inside
            events.append(TrialEvent(sample, "1", "left", "trial_start"))
        left_len = int(np.asarray(eeg.imagery_left).shape[1])
        gap = 500
        for index in range(n_trials):
            sample = left_len + gap + index * samples_per + onset_inside
            events.append(TrialEvent(sample, "2", "right", "trial_start"))
        return events

    def load_trials(
        self,
        file_path: str | Path,
        *,
        mi_seconds: float = MI_SECONDS,
        apply_published_bad: bool = False,
    ) -> list[dict]:
        """Return MI epochs shaped ``(channels, samples)`` with labels."""
        eeg = _load_eeg(file_path)
        n_trials = int(eeg.n_imagery_trials)
        samples_per = int(np.asarray(eeg.imagery_left).shape[1] // n_trials)
        onset = _mi_onset_sample(eeg, samples_per)
        length = int(round(float(mi_seconds) * float(eeg.srate)))
        if onset + length > samples_per:
            raise ValueError("MI window does not fit inside the published trial segment")
        bad_left, bad_right = _bad_sets(eeg) if apply_published_bad else (set(), set())
        trials: list[dict] = []
        left = np.asarray(eeg.imagery_left, dtype=np.float64)[: self._metadata.n_channels]
        right = np.asarray(eeg.imagery_right, dtype=np.float64)[: self._metadata.n_channels]
        for index in range(n_trials):
            if (index + 1) in bad_left:
                continue
            start = index * samples_per + onset
            segment = left[:, start : start + length] * 1e-6
            trials.append(
                {
                    "label": "left",
                    "trial_index": index + 1,
                    "samples": segment,
                    "excluded": False,
                }
            )
        for index in range(n_trials):
            if (index + 1) in bad_right:
                continue
            start = index * samples_per + onset
            segment = right[:, start : start + length] * 1e-6
            trials.append(
                {
                    "label": "right",
                    "trial_index": index + 1,
                    "samples": segment,
                    "excluded": False,
                }
            )
        return trials

    @classmethod
    def detect_from_path(cls, file_path: str | Path) -> bool:
        return _FILE.match(Path(file_path).name) is not None

    @classmethod
    def default_data_root(cls) -> Path | None:
        for candidate in DEFAULT_DATA_CANDIDATES:
            resolved = Path.cwd() / candidate
            if resolved.exists():
                return resolved
        return standard_data_root(cls.id)

    @classmethod
    def list_subjects(cls, data_root: str | Path) -> list[SubjectRunInfo]:
        root = Path(data_root)
        subjects = []
        for path in sorted(root.glob("s*.mat")):
            match = _FILE.match(path.name)
            if match is None:
                continue
            subjects.append(SubjectRunInfo(subject_id=f"S{match.group(1)}", runs=["0"]))
        return subjects

    @classmethod
    def resolve_subject_file(
        cls,
        data_root: str | Path,
        subject_id: str,
        run: str | None = None,
    ) -> Path | None:
        digits = "".join(ch for ch in subject_id if ch.isdigit())
        if not digits:
            return None
        path = Path(data_root) / f"s{int(digits):02d}.mat"
        return path if path.exists() else None


def _load_eeg(file_path: str | Path):
    mat = loadmat(
        Path(file_path),
        squeeze_me=True,
        struct_as_record=False,
        verify_compressed_data_integrity=False,
    )
    return mat["eeg"]


def _mi_onset_sample(eeg, samples_per: int) -> int:
    """Sample index of the MI pulse inside one 7 s segment.

    ``imagery_event`` carries a one-sample pulse near 2 s (paper cue). MOABB
    epochs ``[0, 3]`` s from that pulse.
    """
    event = np.asarray(eeg.imagery_event).reshape(-1)
    if event.size >= samples_per:
        pulse = np.flatnonzero(event[:samples_per])
        if pulse.size:
            return int(pulse[0])
    return int(round(2.0 * float(eeg.srate)))


def _bad_sets(eeg) -> tuple[set[int], set[int]]:
    bad = eeg.bad_trial_indices

    def one(side) -> set[int]:
        arr = np.asarray(side)
        if arr.size == 0:
            return set()
        return {int(x) for x in np.atleast_1d(arr).tolist()}

    mi = list(np.atleast_1d(bad.bad_trial_idx_mi))
    left = one(mi[0]) if len(mi) > 0 else set()
    right = one(mi[1]) if len(mi) > 1 else set()
    volt = list(np.atleast_1d(bad.bad_trial_idx_voltage))
    left |= one(volt[0]) if len(volt) > 0 else set()
    right |= one(volt[1]) if len(volt) > 1 else set()
    return left, right

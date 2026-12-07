"""Lee 2019 / OpenBMI motor imagery loader.

Reads NEMAR ``sessXX_subjYY_EEG_MI.mat`` files. Each file holds
``EEG_MI_train`` and ``EEG_MI_test``. MOABB 1.7.2 uses the train split for
classification (``test_run=False``); this loader follows that default.

``smt`` is already epoched at 1000 Hz for 4.0 s (samples × trials × channels).
Continuous ``x`` plus onset indices ``t`` support causal replay. Units in the
MAT are microvolts; this loader yields volts (×1e-6).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

import numpy as np
from scipy.io import loadmat

from .base import BaseDatasetLoader, DatasetMetadata, SubjectRunInfo, standard_data_root
from .events import TrialEvent

# OpenBMI / MOABB Lee2019_MI channel order from the published MAT ``chan`` field.
CHANNEL_NAMES = (
    "Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "FC5", "FC1", "FC2", "FC6",
    "T7", "C3", "Cz", "C4", "T8", "TP9", "CP5", "CP1", "CP2", "CP6", "TP10",
    "P7", "P3", "Pz", "P4", "P8", "PO9", "O1", "Oz", "O2", "PO10", "FC3", "FC4",
    "C5", "C1", "C2", "C6", "CP3", "CPz", "CP4", "P1", "P2", "POz", "FT9",
    "FTT9h", "TTP7h", "TP7", "TPP9h", "FT10", "FTT10h", "TPP8h", "TP8",
    "TPP10h", "F9", "F10", "AF7", "AF3", "AF4", "AF8", "PO3", "PO4",
)

# MOABB event_id: right_hand=1, left_hand=2
_LABEL = {1: "right", 2: "left"}
_CODE = {1: "1", 2: "2"}
MI_SECONDS = 4.0
DEFAULT_RUN = "1"
DEFAULT_DATA_CANDIDATES = (
    Path("data/moabb/NEMAR/nm000338/sourcedata"),
    Path("data/lee2019_mi"),
)
_FILE = re.compile(
    r"^sess(?P<session>\d{2})_subj(?P<subject>\d{2})_EEG_MI\.mat$",
    re.IGNORECASE,
)


class Lee2019MILoader(BaseDatasetLoader):
    """One Lee2019 MI session MAT (train split by default)."""

    id = "lee2019_mi"
    label = "Lee 2019 OpenBMI MI"

    def __init__(
        self,
        n_channels: int | None = None,
        sampling_rate: float | None = None,
        stream_name: str | None = None,
        *,
        use_test_run: bool = False,
    ) -> None:
        count = n_channels if n_channels is not None else len(CHANNEL_NAMES)
        if count < 1 or count > len(CHANNEL_NAMES):
            raise ValueError(f"lee2019_mi has {len(CHANNEL_NAMES)} EEG channels")
        rate = 1000.0 if sampling_rate is None else float(sampling_rate)
        self._use_test_run = bool(use_test_run)
        self._metadata = DatasetMetadata(
            name=stream_name or "Lee2019_MI_EEG",
            n_channels=count,
            sampling_rate=rate,
            channel_names=list(CHANNEL_NAMES[:count]),
        )

    @property
    def metadata(self) -> DatasetMetadata:
        return self._metadata

    def iter_samples(self, file_path: str | Path) -> Iterator[list[float]]:
        block = _load_split(file_path, self._use_test_run)
        continuous = np.asarray(block.x, dtype=np.float64)[:, : self._metadata.n_channels]
        continuous = continuous * 1e-6
        for row in continuous:
            yield row.astype(float).tolist()

    def load_events(self, file_path: str | Path) -> list[TrialEvent]:
        block = _load_split(file_path, self._use_test_run)
        onsets = np.asarray(block.t).astype(int)
        labels = np.asarray(block.y_dec).astype(int)
        events: list[TrialEvent] = []
        for onset, code in zip(onsets, labels, strict=True):
            label = _LABEL.get(int(code))
            if label is None:
                continue
            events.append(
                TrialEvent(
                    sample_index=int(onset),
                    code=_CODE[int(code)],
                    label=label,
                    kind="trial_start",
                )
            )
        return events

    def load_trials(
        self,
        file_path: str | Path,
        *,
        mi_seconds: float = MI_SECONDS,
    ) -> list[dict]:
        """Return MI epochs shaped ``(channels, samples)`` with labels."""
        block = _load_split(file_path, self._use_test_run)
        rate = float(block.fs)
        length = int(round(float(mi_seconds) * rate))
        smt = np.asarray(block.smt, dtype=np.float64)
        # smt: (time, trial, channel)
        if smt.ndim != 3:
            raise ValueError(f"Unexpected smt shape {smt.shape}")
        if length > smt.shape[0]:
            raise ValueError("MI window longer than published epoch")
        labels = np.asarray(block.y_dec).astype(int)
        trials: list[dict] = []
        for index, code in enumerate(labels):
            label = _LABEL.get(int(code))
            if label is None:
                continue
            segment = smt[:length, index, : self._metadata.n_channels].T * 1e-6
            trials.append(
                {
                    "label": label,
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
        by_subject: dict[str, set[str]] = {}
        for path in sorted(root.rglob("*_EEG_MI.mat")):
            match = _FILE.match(path.name)
            if match is None:
                continue
            subject = f"S{int(match.group('subject')):02d}"
            run = str(int(match.group("session")))
            by_subject.setdefault(subject, set()).add(run)
        return [
            SubjectRunInfo(subject_id=subject, runs=sorted(runs, key=int))
            for subject, runs in sorted(by_subject.items())
        ]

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
        sid = int(digits)
        session = int(run) if run not in (None, "") else int(DEFAULT_RUN)
        path = (
            Path(data_root)
            / f"session{session}"
            / f"s{sid}"
            / f"sess{session:02d}_subj{sid:02d}_EEG_MI.mat"
        )
        return path if path.exists() else None


def _load_split(file_path: str | Path, use_test_run: bool):
    mat = loadmat(
        Path(file_path),
        squeeze_me=True,
        struct_as_record=False,
        verify_compressed_data_integrity=False,
    )
    key = "EEG_MI_test" if use_test_run else "EEG_MI_train"
    if key not in mat:
        raise KeyError(f"{file_path} missing {key}")
    return mat[key]

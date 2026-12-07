"""Load MI trials in-process from simulator loaders.

Avoids serializing multi-hundred-MB JSON through ``simopenbci --dump-trials``.
Falls back is handled by the caller.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_DATA_CANDIDATES = {
    "cho2017": (
        Path("data/moabb/NEMAR/nm000245/sourcedata"),
        Path("data/cho2017"),
    ),
    "lee2019_mi": (
        Path("data/moabb/NEMAR/nm000338/sourcedata"),
        Path("data/lee2019_mi"),
    ),
}


def load_trials_direct(
    simulator_project: Path,
    *,
    dataset: str,
    subject: str | None,
    session_dir: str | None,
    trial_seconds: float,
) -> dict[str, Any]:
    """Return the same shape as ``query_simulator_trials`` using ``load_trials``."""
    root = Path(simulator_project).resolve()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from dataset_loaders import create_loader

    loader = create_loader(dataset)
    if not callable(getattr(loader, "load_trials", None)):
        raise RuntimeError(f"{dataset} has no load_trials()")
    if session_dir:
        path = Path(session_dir)
    else:
        data_root = None
        for candidate in _DATA_CANDIDATES.get(dataset, (Path("data") / dataset,)):
            probe = root / candidate
            if probe.exists():
                data_root = probe
                break
        if data_root is None:
            raise RuntimeError(f"No data root for {dataset} under {root}")
        if subject is None:
            raise RuntimeError("subject is required for direct trial load")
        path = loader.resolve_subject_file(data_root, subject)
        if path is None:
            raise RuntimeError(f"Could not resolve {dataset} subject {subject} in {data_root}")
    packed = loader.load_trials(path, mi_seconds=float(trial_seconds))
    events = loader.load_events(path) if callable(getattr(loader, "load_events", None)) else []
    rate = float(loader.metadata.sampling_rate)
    onsets = [float(event.sample_index) / rate for event in events]
    trials = []
    for index, trial in enumerate(packed):
        # (channels, time) → (time, channels) for imagery_trials.
        rows = trial["samples"].T.astype(float, copy=False)
        trials.append(
            {
                "onset": onsets[index] if index < len(onsets) else float(index),
                "kind": "trial_start",
                "label": str(trial["label"]),
                "samples": rows,
            }
        )
    if not trials:
        raise RuntimeError(f"no trials in {path}")
    return {
        "sample_rate_hz": rate,
        "channels": list(loader.metadata.channel_names or []),
        "trials": trials,
    }

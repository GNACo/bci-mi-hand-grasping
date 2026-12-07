"""EEG channel name resolution and montage presets."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from pipeline.research.montages import M3, M8F, M8P, M16, M32

# Master's proposal Table 4 — Cyton-compatible sensorimotor 8-ch montage.
PROPOSAL_CHANNELS: tuple[str, ...] = M8F

PRESETS: dict[str, tuple[str, ...]] = {
    "proposal": PROPOSAL_CHANNELS,
    "m3": M3,
    "m8f": M8F,
    "m8p": M8P,
    "m16": M16,
    "m32": M32,
}


def parse_channel_spec(value: str | Sequence[str] | None) -> list[str] | None:
    """CLI/list → channel names. ``proposal`` expands to the 8-ch montage.

    Empty / None keeps the full dataset montage.
    """
    if value is None:
        return None
    if isinstance(value, str):
        parts = [item.strip() for item in value.split(",") if item.strip()]
    else:
        parts = [str(item).strip() for item in value if str(item).strip()]
    if not parts:
        return None
    if len(parts) == 1 and parts[0].lower() in PRESETS:
        return list(PRESETS[parts[0].lower()])
    return parts


def resolve_channel_names(
    available: Sequence[str], wanted: Sequence[str]
) -> list[str]:
    """Match ``wanted`` to ``available`` case-insensitively; keep dataset spelling."""
    index = {str(name).upper(): int(i) for i, name in enumerate(available)}
    resolved: list[str] = []
    missing: list[str] = []
    for name in wanted:
        key = str(name).strip().upper()
        if key not in index:
            missing.append(str(name))
            continue
        resolved.append(str(available[index[key]]))
    if missing:
        raise ValueError(
            "Unknown channels "
            + ", ".join(missing)
            + ". Available: "
            + ", ".join(str(name) for name in available)
        )
    return resolved


def pick_samples(
    samples: np.ndarray, available: Sequence[str], selected: Sequence[str]
) -> np.ndarray:
    """Keep columns of ``(time, channels)`` that match ``selected``."""
    index = {str(name).upper(): int(i) for i, name in enumerate(available)}
    columns = [index[str(name).upper()] for name in selected]
    array = np.asarray(samples, dtype=np.float64)
    if array.ndim != 2:
        raise ValueError(f"expected (time, channels), got shape {array.shape}")
    return array[:, columns]

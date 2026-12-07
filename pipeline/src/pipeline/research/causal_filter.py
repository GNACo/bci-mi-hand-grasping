"""Causal SOS bandpass for the new streaming path.

Order 4 Butterworth matches the existing :class:`FilterSpec` default as an
engineering choice of this repository. It is not a parameter prescribed by a
paper. The legacy ``filtfilt`` path is left unchanged.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi


def bandpass_sos(
    sample_rate_hz: float,
    low_hz: float = 8.0,
    high_hz: float = 30.0,
    order: int = 4,
) -> np.ndarray:
    rate = float(sample_rate_hz)
    if rate <= 0 or order < 1:
        raise ValueError("Sample rate and order must be positive")
    if not 0 < low_hz < high_hz < rate / 2:
        raise ValueError("Band edges must lie inside the Nyquist interval")
    return butter(order, [low_hz, high_hz], btype="band", fs=rate, output="sos")


def filter_causal(samples: np.ndarray, sos: np.ndarray, state: np.ndarray | None = None):
    """Filter ``(samples, channels)`` without using future samples. Returns state."""
    array = np.asarray(samples, dtype=np.float64)
    if array.ndim != 2 or array.shape[0] < 1:
        raise ValueError("Causal filter expects a non-empty (samples, channels) array")
    if state is None:
        zi = sosfilt_zi(sos)
        state = np.stack([zi * array[0, channel] for channel in range(array.shape[1])], axis=1)
    filtered = np.empty_like(array)
    next_state = np.empty_like(state)
    for channel in range(array.shape[1]):
        filtered[:, channel], next_state[:, channel] = sosfilt(
            sos, array[:, channel], zi=state[:, channel]
        )
    return filtered, next_state

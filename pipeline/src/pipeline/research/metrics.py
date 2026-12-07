"""Subject-level scores and Holm adjustment. Windows are not subjects."""

from __future__ import annotations

import math

import numpy as np


def subject_balanced_accuracy(
    labels: np.ndarray,
    predicted: np.ndarray,
    *,
    positive: str = "right",
    negative: str = "left",
) -> float:
    """Mean of the two class recalls. Missing a class returns NaN, not 0.5."""
    y_true = np.asarray(labels)
    y_pred = np.asarray(predicted)
    if y_true.shape != y_pred.shape:
        raise ValueError("Labels and predictions differ in length")
    recalls = []
    for name in (negative, positive):
        mask = y_true == name
        if not np.any(mask):
            return float("nan")
        recalls.append(float(np.mean(y_pred[mask] == name)))
    return float(np.mean(recalls))


def mean_subject_ba(values: list[float]) -> float:
    finite = [value for value in values if value == value]
    if not finite:
        return float("nan")
    return float(np.mean(finite))


def holm_adjust(p_values: list[float]) -> list[float]:
    """Step-down Holm adjusted p-values, capped at 1, in the input order."""
    cleaned = [float(value) for value in p_values]
    if any(not math.isfinite(value) or value < 0.0 or value > 1.0 for value in cleaned):
        raise ValueError("Holm input must be probabilities in [0, 1]")
    count = len(cleaned)
    order = sorted(range(count), key=lambda index: (cleaned[index], index))
    running = 0.0
    adjusted = [0.0] * count
    for rank, index in enumerate(order):
        factor = count - rank
        running = max(running, min(1.0, factor * cleaned[index]))
        adjusted[index] = running
    return adjusted


def cohen_style_paired_mean(differences: np.ndarray) -> dict[str, float]:
    """Mean paired difference in the units of ``differences`` plus a normal IC.

    The normal interval is descriptive. It is not a cross-validation standard error.
    """
    values = np.asarray(differences, dtype=np.float64)
    values = values[np.isfinite(values)]
    n = int(values.size)
    if n < 2:
        return {"n": float(n), "mean": float("nan"), "ci95_low": float("nan"), "ci95_high": float("nan")}
    mean = float(values.mean())
    scale = float(values.std(ddof=1) / math.sqrt(n))
    z = 1.959963984540054
    return {
        "n": float(n),
        "mean": mean,
        "ci95_low": mean - z * scale,
        "ci95_high": mean + z * scale,
    }

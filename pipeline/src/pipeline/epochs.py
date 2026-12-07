"""Windows cut from one motor-imagery activity.

The activity lasts 4 s. Five overlapping 2 s windows step by 0.5 s:
0–2 s, 0.5–2.5 s, 1–3 s, 1.5–3.5 s, and 2–4 s.
"""

from __future__ import annotations

WINDOW_SECONDS = 2.0
STEP_SECONDS = 0.5
ACTIVITY_SECONDS = 4.0

# Offline MI epoch length per dataset. Shuqfa and Lee match the 4 s activity
# used by the historical nested grid. Cho2017 follows MOABB's 3 s interval.
_ACTIVITY_BY_DATASET = {
    "shuqfa2024": 4.0,
    "recorded_session": 4.0,
    "lee2019_mi": 4.0,
    "cho2017": 3.0,
}


def activity_seconds(dataset: str | None = None) -> float:
    """MI epoch length for dump-trials / nested offline scoring."""
    if not dataset:
        return ACTIVITY_SECONDS
    return float(_ACTIVITY_BY_DATASET.get(dataset, ACTIVITY_SECONDS))


def activity_windows(onset: float, *, activity: float | None = None) -> list[tuple[float, float]]:
    """Absolute ``(start, end)`` of each window, measured from ``onset``."""
    length = ACTIVITY_SECONDS if activity is None else float(activity)
    windows: list[tuple[float, float]] = []
    offset = 0.0
    while offset + WINDOW_SECONDS <= length + 1e-9:
        start = float(onset) + offset
        windows.append((start, start + WINDOW_SECONDS))
        offset += STEP_SECONDS
    return windows


# Shuqfa task periods that are the activity. Rest codes stay out.
_SHUQFA_ACTIVITY = frozenset({"left", "right", "both_fists", "both_feet"})
_HANDS = frozenset({"left", "right"})


def is_activity_onset(dataset: str, kind: str, label: str) -> bool:
    """Whether a dataset marker is the start of motor imagery.

    Shuqfa publishes each task period as ``trial_start`` and rest as ``rest``.
    A recorded session uses the same ``trial_start`` hand labels it stored.
    """
    if dataset == "shuqfa2024":
        return kind == "trial_start" and label in _SHUQFA_ACTIVITY
    if dataset in {"cho2017", "lee2019_mi"}:
        return kind == "trial_start" and label in _HANDS
    if dataset == "recorded_session":
        return kind == "trial_start" and label in _HANDS
    return False

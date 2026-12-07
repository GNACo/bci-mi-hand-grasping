"""Target-reference policies defined by this study's protocol, section E05.

``trial_covariance`` is the legacy centered estimator (divide by ``T-1``).
References never read labels. ``EA_HIST`` excludes the current trial.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from pipeline.alignment.euclidean import trial_covariance
from pipeline.research.ea_linalg import inverse_square_root


@dataclass
class ReferenceTrace:
    trial_index: int
    policy: str
    n_history: int
    used_source_fallback: bool
    reference: np.ndarray


@dataclass
class HistoricalReference:
    """Cold-start state for one session. Update only after the trial is finished."""

    policy: str
    source: np.ndarray
    kappa: float = 1.0
    _sum: np.ndarray = field(init=False)
    _n: int = 0
    _traces: list[ReferenceTrace] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.policy not in {"EA_HIST", "EA_PRIOR_HIST", "EA_SOURCE", "EA_CAL"}:
            raise ValueError(f"Unsupported historical policy {self.policy!r}")
        self.source = np.asarray(self.source, dtype=np.float64)
        if self.policy == "EA_PRIOR_HIST" and self.kappa <= 0:
            raise ValueError("kappa must be positive")
        self._sum = np.zeros_like(self.source)

    def reference_for_trial(self, trial_index: int) -> np.ndarray:
        """``trial_index`` starts at 1. Does not consume the current trial."""
        if trial_index < 1:
            raise ValueError("Trial index starts at 1")
        if trial_index != self._n + 1:
            raise ValueError("Trials must be presented in chronological order")
        reference, used_source = self._current()
        self._traces.append(
            ReferenceTrace(trial_index, self.policy, self._n, used_source, reference.copy())
        )
        return reference

    def commit_completed_trial(self, trial: np.ndarray) -> None:
        if len(self._traces) != self._n + 1:
            raise ValueError("Commit requires a reference emitted for this trial")
        self._sum = self._sum + trial_covariance(trial)
        self._n += 1

    def traces(self) -> tuple[ReferenceTrace, ...]:
        return tuple(self._traces)

    def _current(self) -> tuple[np.ndarray, bool]:
        if self.policy in {"EA_SOURCE", "EA_CAL"}:
            return self.source.copy(), True
        if self._n == 0:
            return self.source.copy(), True
        if self.policy == "EA_HIST":
            return self._sum / self._n, False
        return (self.kappa * self.source + self._sum) / (self.kappa + self._n), False


def batch_reference(trials: list[np.ndarray]) -> np.ndarray:
    """Transductive mean covariance. The caller must pass only authorized trials."""
    if not trials:
        raise ValueError("EA_BATCH needs at least one trial")
    covariances = [trial_covariance(trial) for trial in trials]
    return sum(covariances) / len(covariances)


def calibration_reference(
    trials_in_order: list[np.ndarray],
    k: int,
    source: np.ndarray,
) -> np.ndarray:
    """Freeze the mean of the first ``k`` trials. ``k=0`` returns the source reference."""
    if k < 0:
        raise ValueError("Calibration budget cannot be negative")
    if k == 0:
        return np.asarray(source, dtype=np.float64).copy()
    if k > len(trials_in_order):
        raise ValueError("Calibration budget exceeds the available prefix")
    return batch_reference(trials_in_order[:k])


def population_source(per_subject_trials: list[list[np.ndarray]]) -> np.ndarray:
    """Mean of per-subject mean covariances. Subjects are weighted equally."""
    if not per_subject_trials:
        raise ValueError("Source reference needs at least one subject")
    subject_means = [batch_reference(trials) for trials in per_subject_trials if trials]
    if len(subject_means) != len(per_subject_trials):
        raise ValueError("A source subject has no trials")
    return sum(subject_means) / len(subject_means)


def apply_reference(trial: np.ndarray, reference: np.ndarray) -> np.ndarray:
    weights = inverse_square_root(reference)
    return weights @ np.asarray(trial, dtype=np.float64)

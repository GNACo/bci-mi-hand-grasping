"""Rank-aware inverses and shrinkage used by the new alignment policies.

The legacy transform remains :func:`pipeline.alignment.euclidean.alignment_matrix`.
Eigenvalue floors here are engineering tolerances, not scientific findings.
"""

from __future__ import annotations

import numpy as np
from sklearn.covariance import LedoitWolf

_EIGEN_FLOOR = 1e-10


def inverse_square_root(reference: np.ndarray, *, floor: float = _EIGEN_FLOOR) -> np.ndarray:
    """Symmetric ``R^{-1/2}``. Raises if ``R`` is non-finite or not symmetric."""
    matrix = np.asarray(reference, dtype=np.float64)
    _require_symmetric(matrix)
    eigenvalues, eigenvectors = np.linalg.eigh(matrix)
    if not np.all(np.isfinite(eigenvalues)):
        raise ValueError("Covariance eigendecomposition is not finite")
    if np.any(eigenvalues < -floor):
        raise ValueError("Covariance is not positive semidefinite within the eigenvalue floor")
    clipped = np.clip(eigenvalues, floor, None)
    scale = 1.0 / np.sqrt(clipped)
    weights = eigenvectors @ np.diag(scale) @ eigenvectors.T
    if np.iscomplexobj(weights) or not np.all(np.isfinite(weights)):
        raise ValueError("Inverse square root is not a finite real matrix")
    return np.real(weights)


def numerical_rank(reference: np.ndarray, *, floor: float = _EIGEN_FLOOR) -> int:
    matrix = np.asarray(reference, dtype=np.float64)
    _require_symmetric(matrix)
    eigenvalues = np.linalg.eigvalsh(matrix)
    return int(np.sum(eigenvalues > floor))


def ridge_shrink(reference: np.ndarray, lam: float) -> np.ndarray:
    """``(1-lambda) R + lambda * tr(R) / d * I``. ``lambda`` is chosen by the caller."""
    matrix = np.asarray(reference, dtype=np.float64)
    _require_symmetric(matrix)
    if not 0.0 <= float(lam) <= 1.0:
        raise ValueError("Shrinkage lambda must lie in [0, 1]")
    dimension = matrix.shape[0]
    eye = np.eye(dimension, dtype=np.float64)
    target = (np.trace(matrix) / dimension) * eye
    return (1.0 - float(lam)) * matrix + float(lam) * target


def ledoit_wolf_from_trial(trial: np.ndarray) -> tuple[np.ndarray, float]:
    """Sklearn Ledoit–Wolf on time samples by channel. Not the legacy ``T-1`` scatter."""
    array = np.asarray(trial, dtype=np.float64)
    if array.ndim != 2 or array.shape[0] < 1 or array.shape[1] < 2:
        raise ValueError("Ledoit-Wolf input must be shaped (channels, samples)")
    estimator = LedoitWolf().fit(array.T)
    covariance = np.asarray(estimator.covariance_, dtype=np.float64)
    return covariance, float(estimator.shrinkage_)


def car_basis(channel_count: int) -> np.ndarray:
    """Orthonormal basis ``Q`` of the CAR projector, shape ``(C, C-1)``."""
    if channel_count < 2:
        raise ValueError("CAR basis needs at least 2 channels")
    eye = np.eye(channel_count, dtype=np.float64)
    projector = eye - np.ones((channel_count, channel_count), dtype=np.float64) / channel_count
    _u, singular, vt = np.linalg.svd(projector, full_matrices=True)
    keep = singular > _EIGEN_FLOOR
    if int(np.sum(keep)) != channel_count - 1:
        raise ValueError("CAR projector rank is not C-1")
    basis = vt[keep].T
    return basis


def _require_symmetric(matrix: np.ndarray) -> None:
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("Covariance must be square")
    if not np.all(np.isfinite(matrix)):
        raise ValueError("Covariance contains non-finite values")
    if not np.allclose(matrix, matrix.T, atol=1e-8, rtol=1e-6):
        raise ValueError("Covariance is not symmetric")

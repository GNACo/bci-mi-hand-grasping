"""Algebra and metric checks. Synthetic signals are not scientific results."""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfiltfilt

from pipeline.alignment.euclidean import align_trials, mean_covariance
from pipeline.research.causal_filter import bandpass_sos, filter_causal
from pipeline.research.ea_linalg import car_basis, inverse_square_root, numerical_rank
from pipeline.research.ea_policies import (
    HistoricalReference,
    calibration_reference,
    population_source,
)
from pipeline.research.metrics import holm_adjust, subject_balanced_accuracy
from pipeline.research.montages import LEGACY_M8F_AS_STORED, M8F, canonical
from pipeline.research.pipelines import PIPELINES, require_runnable, resolve_dataset
from pipeline.spatial.car import matrix as car_matrix


def test_car_rank_and_spatial_sum() -> None:
    names = ["C3", "Cz", "C4"]
    operator, kept = car_matrix(names)
    assert kept == names
    assert numerical_rank(operator) == 2
    signal = np.arange(30, dtype=np.float64).reshape(10, 3)
    referenced = signal @ operator.T
    assert np.allclose(referenced.sum(axis=1), 0.0, atol=1e-10)
    basis = car_basis(3)
    assert basis.shape == (3, 2)
    assert np.allclose(basis.T @ basis, np.eye(2), atol=1e-8)


def test_legacy_ea_mean_covariance_is_identity() -> None:
    rng = np.random.default_rng(7)
    trials = [rng.normal(size=(8, 160)) for _ in range(12)]
    aligned, _weights = align_trials(trials)
    assert np.allclose(mean_covariance(aligned), np.eye(8), atol=1e-6)


def test_inverse_square_root_rejects_indefinite_matrix() -> None:
    bad = np.diag([1.0, -1.0])
    try:
        inverse_square_root(bad)
    except ValueError:
        return
    raise AssertionError("indefinite covariance was accepted")


def test_historical_reference_excludes_current_trial() -> None:
    source = np.eye(2)
    state = HistoricalReference("EA_HIST", source)
    first = np.array([[1.0, 4.0, 2.0, 0.0], [0.2, 1.0, -1.0, 3.0]])
    assert np.allclose(state.reference_for_trial(1), source)
    state.commit_completed_trial(first)
    from pipeline.alignment.euclidean import trial_covariance

    second_reference = state.reference_for_trial(2)
    assert np.allclose(second_reference, trial_covariance(first))
    changed = first * np.array([[3.0], [0.25]])
    state_b = HistoricalReference("EA_HIST", source)
    assert np.allclose(state_b.reference_for_trial(1), source)
    state_b.commit_completed_trial(changed)
    assert not np.allclose(state_b.reference_for_trial(2), second_reference)


def test_calibration_k0_is_source() -> None:
    source = np.eye(3) * 2
    trial = np.ones((3, 8))
    frozen = calibration_reference([trial], 0, source)
    assert np.allclose(frozen, source)


def test_population_source_weights_subjects_equally() -> None:
    from pipeline.alignment.euclidean import trial_covariance

    rng = np.random.default_rng(1)
    short = [rng.normal(size=(2, 40))]
    long = [rng.normal(size=(2, 40)) for _ in range(5)]
    reference = population_source([short, long])
    mean_short = trial_covariance(short[0])
    mean_long = sum(trial_covariance(trial) for trial in long) / len(long)
    assert np.allclose(reference, (mean_short + mean_long) / 2)


def test_subject_ba_and_holm() -> None:
    labels = np.array(["left", "left", "right", "right"])
    predicted = np.array(["left", "right", "right", "right"])
    assert subject_balanced_accuracy(labels, predicted) == 0.75
    missing = subject_balanced_accuracy(np.array(["left"]), np.array(["left"]))
    assert missing != missing
    adjusted = holm_adjust([0.01, 0.04, 0.03])
    assert adjusted[0] == 0.03
    assert adjusted[1] == 0.06
    assert adjusted[2] == 0.06


def test_causal_bandpass_is_prefix_invariant() -> None:
    rng = np.random.default_rng(3)
    whole = rng.normal(size=(2000, 2))
    sos = bandpass_sos(160.0)
    cut = 800
    prefix, _ = filter_causal(whole[:cut], sos)
    full, _ = filter_causal(whole, sos)
    altered = whole.copy()
    altered[cut:] += 10.0
    altered_full, _ = filter_causal(altered, sos)
    assert np.allclose(prefix, full[:cut])
    assert np.allclose(full[:cut], altered_full[:cut])
    zero_phase = sosfiltfilt(butter(4, [8, 30], btype="band", fs=160, output="sos"), whole, axis=0)
    zero_altered = sosfiltfilt(
        butter(4, [8, 30], btype="band", fs=160, output="sos"), altered, axis=0
    )
    assert not np.allclose(zero_phase[:cut], zero_altered[:cut])


def test_legacy_channel_names_match_m8f() -> None:
    assert tuple(canonical(name) for name in LEGACY_M8F_AS_STORED) == M8F


def test_comparator_pipelines_map_to_existing_heads() -> None:
    assert resolve_dataset("CHO_MI") == "cho2017"
    assert resolve_dataset("LEE_MI") == "lee2019_mi"
    assert resolve_dataset("PN_FULL") == "shuqfa2024"
    p01 = require_runnable("P01")
    assert (p01.features, p01.classifier) == ("csp", "logistic_regression")
    assert PIPELINES["P08"].runnable is False
    assert PIPELINES["P09"].runnable is False

"""Executable E03--E08 protocol cells.

This module deliberately writes prediction-derived metrics only.  P08/P09 are
rejected by :func:`require_runnable`; they are never substituted with CSP.
PN_FULL resolves to the 103-subject Shuqfa SIG_02 adapter currently available
in this repository.
"""

from __future__ import annotations

import argparse
import json
import time
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
from scipy.signal import resample_poly, welch
from sklearn.metrics import balanced_accuracy_score
from sklearn.preprocessing import StandardScaler

from pipeline.application.batch.cohort import derive_cohort
from pipeline.classify.evaluate_types import SubjectTrials
from pipeline.classify.metrics import summarize
from pipeline.classify.models import build_model, scales_features
from pipeline.features.encode import make_encoder
from pipeline.params import ModelParams
from pipeline.research.ea_policies import (
    HistoricalReference,
    apply_reference,
    batch_reference,
    calibration_reference,
    population_source,
)
from pipeline.research.montages import MONTAGES
from pipeline.research.pipelines import require_runnable, resolve_dataset
from pipeline.research.populations import assert_transfer_pair
from pipeline.service import PipelineService, default_recordings_root

ALIASES = {"PN": "PN_FULL", "LEE": "LEE_MI", "CHO": "CHO_MI"}
DEFAULT_DATASETS = ("PN_FULL", "LEE_MI", "CHO_MI")
EA_POLICIES = ("NONE", "EA_BATCH", "EA_CAL", "EA_HIST", "EA_PRIOR_HIST")


def _csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _dataset(value: str) -> str:
    return ALIASES.get(value.upper(), value)


def _channels(montage: str) -> list[str] | None:
    return None if montage.upper() == "FULL_NATIVE" else list(MONTAGES[montage.upper()])


def _copy_group(group: SubjectTrials, trials: Sequence[np.ndarray]) -> SubjectTrials:
    return SubjectTrials(
        group.subject,
        list(trials),
        list(group.labels),
        group.dataset_id,
        group.session_id,
        group.trial_ids,
    )


def _resample(groups: Sequence[SubjectTrials], old_rate: float, new_rate: float) -> list[SubjectTrials]:
    if np.isclose(old_rate, new_rate):
        return list(groups)
    ratio = Fraction(new_rate / old_rate).limit_denominator(1000)
    return [
        _copy_group(
            group,
            [
                np.ascontiguousarray(
                    resample_poly(trial, ratio.numerator, ratio.denominator, axis=1)
                )
                for trial in group.trials
            ],
        )
        for group in groups
    ]


def _load(
    service: PipelineService,
    dataset_id: str,
    montage: str,
    spatial: str,
    workers: int,
) -> dict[str, Any]:
    cohort = service.load_cohort(
        dataset=resolve_dataset(dataset_id),
        spatial="none",
        alignment="none",
        channels=_channels(montage),
        workers=workers,
    )
    return derive_cohort(cohort, spatial.lower(), "none", None)


def _source_reference(groups: Sequence[SubjectTrials]) -> np.ndarray:
    return population_source([list(group.trials) for group in groups])


def _align_training(groups: Sequence[SubjectTrials], enabled: bool) -> list[SubjectTrials]:
    if not enabled:
        return list(groups)
    return [
        _copy_group(
            group,
            [apply_reference(trial, batch_reference(list(group.trials))) for trial in group.trials],
        )
        for group in groups
    ]


def _target_trials(
    group: SubjectTrials,
    policy: str,
    source_reference: np.ndarray,
    calibration_k: int,
) -> tuple[list[np.ndarray], list[str], int]:
    trials = list(group.trials)
    labels = list(group.labels)
    if policy == "NONE":
        return trials, labels, 0
    if policy == "EA_BATCH":
        reference = batch_reference(trials)
        return [apply_reference(trial, reference) for trial in trials], labels, 0
    if policy == "EA_CAL":
        k = min(calibration_k, max(0, len(trials) - 1))
        reference = calibration_reference(trials, k, source_reference)
        return [apply_reference(trial, reference) for trial in trials[k:]], labels[k:], k
    state = HistoricalReference(policy, source_reference)
    aligned: list[np.ndarray] = []
    for index, trial in enumerate(trials, start=1):
        aligned.append(apply_reference(trial, state.reference_for_trial(index)))
        state.commit_completed_trial(trial)
    return aligned, labels, 0


def _join(groups: Sequence[SubjectTrials]) -> tuple[list[np.ndarray], list[str]]:
    trials: list[np.ndarray] = []
    labels: list[str] = []
    for group in groups:
        trials.extend(group.trials)
        labels.extend(group.labels)
    return trials, labels


def _score_targets(
    train_groups: Sequence[SubjectTrials],
    targets: Sequence[SubjectTrials],
    *,
    rate: float,
    channels: Sequence[str],
    pipeline_id: str,
    policy: str,
    calibration_k: int = 8,
) -> dict[str, Any]:
    spec = require_runnable(pipeline_id)
    align_source = policy != "NONE"
    source_reference = _source_reference(train_groups)
    fitted_groups = _align_training(train_groups, align_source)
    train_trials, train_labels = _join(fitted_groups)
    if len(set(train_labels)) < 2:
        raise ValueError("Source population does not contain both left and right classes")
    encoder = make_encoder(spec.features, rate, channels, ModelParams())
    encoder.fit(train_trials, train_labels)
    learned = encoder.transform(train_trials)
    scaler: StandardScaler | None = None
    if scales_features(spec.classifier):
        scaler = StandardScaler()
        learned = scaler.fit_transform(learned)
    model = build_model(spec.classifier, len(train_labels), ModelParams())
    model.fit(learned, np.asarray(train_labels))

    all_true: list[np.ndarray] = []
    all_pred: list[np.ndarray] = []
    subject_rows: list[dict[str, Any]] = []
    predict_seconds = 0.0
    target_processing_seconds = 0.0
    for target in targets:
        target_started = time.perf_counter()
        trials, labels, excluded = _target_trials(
            target, policy, source_reference, calibration_k
        )
        if not trials:
            continue
        held = encoder.transform(trials)
        if scaler is not None:
            held = scaler.transform(held)
        started = time.perf_counter()
        predicted = np.asarray(model.predict(held))
        predict_seconds += time.perf_counter() - started
        target_processing_seconds += time.perf_counter() - target_started
        true = np.asarray(labels)
        score = float(balanced_accuracy_score(true, predicted))
        subject_rows.append(
            {
                "subject": target.subject,
                "trials_scored": len(labels),
                "calibration_trials_excluded": excluded,
                "balanced_accuracy": score,
            }
        )
        all_true.append(true)
        all_pred.append(predicted)
    if not all_true:
        raise ValueError("No target trials were scored")
    true = np.concatenate(all_true)
    predicted = np.concatenate(all_pred)
    labels, matrix, metrics = summarize(true, predicted, None)
    return {
        "subjects_scored": len(subject_rows),
        "trials_scored": int(true.size),
        "balanced_accuracy": float(np.mean([row["balanced_accuracy"] for row in subject_rows])),
        "pooled_balanced_accuracy": float(balanced_accuracy_score(true, predicted)),
        "metrics": metrics,
        "labels": labels,
        "confusion_matrix": matrix,
        "prediction_seconds": predict_seconds,
        "milliseconds_per_trial": 1000.0 * predict_seconds / true.size,
        "target_processing_seconds": target_processing_seconds,
        "end_to_end_milliseconds_per_trial": 1000.0 * target_processing_seconds / true.size,
        "subject_scores": subject_rows,
    }


def _sliding_groups(
    groups: Sequence[SubjectTrials],
    rate: float,
    seconds: float = 2.0,
    step_seconds: float = 0.5,
) -> list[SubjectTrials]:
    width = max(2, int(round(seconds * rate)))
    step = max(1, int(round(step_seconds * rate)))
    output: list[SubjectTrials] = []
    for group in groups:
        windows: list[np.ndarray] = []
        labels: list[str] = []
        for trial, label in zip(group.trials, group.labels, strict=True):
            starts = range(0, max(1, trial.shape[1] - width + 1), step)
            made = False
            for start in starts:
                stop = start + width
                if stop <= trial.shape[1]:
                    windows.append(np.ascontiguousarray(trial[:, start:stop]))
                    labels.append(label)
                    made = True
            if not made and trial.shape[1] >= 2:
                windows.append(np.ascontiguousarray(trial[:, -min(width, trial.shape[1]):]))
                labels.append(label)
        output.append(_copy_group(group, windows))
        output[-1].labels[:] = labels
    return output


def _erd_summary(groups: Sequence[SubjectTrials], rate: float) -> dict[str, Any]:
    """Observed 8--30 Hz left-vs-right log-power contrast; no baseline is invented."""
    by_label: dict[str, list[np.ndarray]] = {"left": [], "right": []}
    for group in groups:
        for trial, label in zip(group.trials, group.labels, strict=True):
            if label not in by_label:
                continue
            frequencies, power = welch(trial, fs=rate, axis=1, nperseg=min(256, trial.shape[1]))
            band = (frequencies >= 8.0) & (frequencies <= 30.0)
            by_label[label].append(np.log(np.maximum(power[:, band].mean(axis=1), 1e-20)))
    if not by_label["left"] or not by_label["right"]:
        raise ValueError("PSD contrast needs left and right trials")
    left = np.mean(np.stack(by_label["left"]), axis=0)
    right = np.mean(np.stack(by_label["right"]), axis=0)
    return {
        "psd_method": "Welch log power, 8-30 Hz; observed class contrast, no baseline",
        "left_minus_right_log_power_by_channel": (left - right).tolist(),
    }


def _write(path: Path, rows: list[dict[str, Any]], *, finished: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps({"finished": finished, "results": rows}, indent=2), encoding="utf-8"
    )
    temporary.replace(path)


def _existing(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return list(json.loads(path.read_text(encoding="utf-8")).get("results", []))


def _key(row: dict[str, Any]) -> str:
    return str(row["cell_id"])


def _run_cell(path: Path, rows: list[dict[str, Any]], cell: dict[str, Any], fn: Any) -> None:
    prior = next((row for row in rows if _key(row) == _key(cell)), None)
    if prior is not None and (
        prior.get("status") == "COMPLETE" or prior.get("protocol_valid") is False
    ):
        return
    if prior is not None:
        rows.remove(prior)
    started = time.perf_counter()
    try:
        measured = fn()
        valid = measured.get("protocol_valid", True)
        row = {
            **cell,
            **measured,
            "status": "COMPLETE" if valid else "BLOCKED",
            "seconds": time.perf_counter() - started,
        }
        if not valid:
            row["reason"] = str(measured.get("protocol_limitation") or "Protocol-invalid run")
    except (ValueError, RuntimeError, OSError, np.linalg.LinAlgError) as exc:
        row = {
            **cell,
            "status": "BLOCKED",
            "reason": str(exc),
            "seconds": time.perf_counter() - started,
        }
    rows.append(row)
    _write(path, rows)
    print(f"{row['status']} {row['cell_id']}", flush=True)


def run_transfer(args: argparse.Namespace) -> None:
    service = PipelineService(default_recordings_root())
    output = Path(args.output)
    rows = _existing(output)
    datasets = [_dataset(item) for item in _csv(args.datasets)]
    directions: list[tuple[tuple[str, ...], str, str]] = []
    for source in datasets:
        for target in datasets:
            if source != target:
                assert_transfer_pair(resolve_dataset(source), resolve_dataset(target))
                directions.append(((source,), target, f"{source}>{target}"))
    if args.lodo:
        for target in datasets:
            sources = tuple(item for item in datasets if item != target)
            for source in sources:
                assert_transfer_pair(resolve_dataset(source), resolve_dataset(target))
            directions.append((sources, target, f"LODO>{target}"))
    for montage in _csv(args.montages):
        cohorts = {
            (dataset, spatial): _load(service, dataset, montage, spatial, args.workers)
            for spatial in _csv(args.spatial)
            for dataset in datasets
        }
        for sources, target, direction in directions:
            for spatial in _csv(args.spatial):
                source_cohorts = [cohorts[(source, spatial)] for source in sources]
                target_cohort = cohorts[(target, spatial)]
                rate = min(
                    [float(item["rate"]) for item in source_cohorts]
                    + [float(target_cohort["rate"])]
                )
                train_groups = [
                    group
                    for cohort in source_cohorts
                    for group in _resample(cohort["groups"], float(cohort["rate"]), rate)
                ]
                target_groups = _resample(
                    target_cohort["groups"], float(target_cohort["rate"]), rate
                )
                for pipeline_id in _csv(args.pipelines):
                    for alignment in _csv(args.alignment):
                        policy = "NONE" if alignment == "none" else "EA_BATCH"
                        cell = {
                            "experiment_id": "E03",
                            "dataset": direction,
                            "montage": montage.upper(),
                            "pipeline": pipeline_id.upper(),
                            "spatial_ref": spatial,
                            "ea_policy": policy,
                            "regime": "transfer",
                        }
                        cell["cell_id"] = "|".join(str(cell[name]) for name in (
                            "experiment_id", "dataset", "montage", "pipeline",
                            "spatial_ref", "ea_policy", "regime"
                        ))
                        _run_cell(
                            output,
                            rows,
                            cell,
                            lambda tg=train_groups, targets=target_groups, p=pipeline_id,
                            pol=policy, r=rate, ch=target_cohort["channels"]: _score_targets(
                                tg, targets, rate=r, channels=ch, pipeline_id=p.upper(), policy=pol
                            ),
                        )
    _write(output, rows, finished=True)


def _within_cells(args: argparse.Namespace, experiment: str) -> None:
    service = PipelineService(default_recordings_root())
    output = Path(args.output)
    rows = _existing(output)
    policies = _csv(args.policies)
    for dataset_id in [_dataset(item) for item in _csv(args.datasets)]:
        for montage in _csv(args.montages):
            for spatial in _csv(args.spatial):
                cohort = _load(service, dataset_id, montage, spatial, args.workers)
                rate = float(cohort["rate"])
                groups = list(cohort["groups"])
                if experiment == "E06":
                    groups = _sliding_groups(groups, rate)
                for pipeline_id in _csv(args.pipelines):
                    require_runnable(pipeline_id.upper())
                    for policy in policies:
                        regime = {
                            "E04": "representation",
                            "E05": "calibration",
                            "E06": "replay_2s_0.5s",
                            "E07": "psd_erd",
                            "E08": "latency",
                        }[experiment]
                        cell = {
                            "experiment_id": experiment,
                            "dataset": dataset_id,
                            "montage": montage.upper(),
                            "pipeline": pipeline_id.upper(),
                            "spatial_ref": spatial,
                            "ea_policy": policy,
                            "regime": regime,
                        }
                        cell["cell_id"] = "|".join(str(cell[name]) for name in (
                            "experiment_id", "dataset", "montage", "pipeline",
                            "spatial_ref", "ea_policy", "regime"
                        ))

                        def evaluate(
                            gs: list[SubjectTrials] = groups,
                            p: str = pipeline_id,
                            pol: str = policy,
                        ) -> dict[str, Any]:
                            results = []
                            for index, target in enumerate(gs):
                                train = gs[:index] + gs[index + 1 :]
                                if not train:
                                    raise ValueError("LOSO needs at least two subjects")
                                results.append(
                                    _score_targets(
                                        train,
                                        [target],
                                        rate=rate,
                                        channels=cohort["channels"],
                                        pipeline_id=p.upper(),
                                        policy=pol,
                                        calibration_k=args.calibration_k,
                                    )
                                )
                            subject_scores = [
                                item["subject_scores"][0] for item in results
                            ]
                            return {
                                "subjects_scored": len(subject_scores),
                                "trials_scored": sum(item["trials_scored"] for item in results),
                                "balanced_accuracy": float(
                                    np.mean([item["balanced_accuracy"] for item in results])
                                ),
                                "prediction_seconds": sum(
                                    item["prediction_seconds"] for item in results
                                ),
                                "milliseconds_per_trial": float(
                                    np.mean([item["milliseconds_per_trial"] for item in results])
                                ),
                                "end_to_end_milliseconds_per_trial": float(
                                    np.mean(
                                        [
                                            item["end_to_end_milliseconds_per_trial"]
                                            for item in results
                                        ]
                                    )
                                ),
                                "subject_scores": subject_scores,
                                "calibration_k": args.calibration_k,
                                "window_seconds": 2.0 if experiment == "E06" else None,
                                "step_seconds": 0.5 if experiment == "E06" else None,
                                "protocol_valid": experiment != "E06",
                                "protocol_limitation": (
                                    "Exploratory overlapping-window score only: cohort loading "
                                    "uses offline zero-phase filtering, so the confirmatory "
                                    "causal replay cell remains BLOCKED."
                                    if experiment == "E06"
                                    else ""
                                ),
                                **(_erd_summary(gs, rate) if experiment == "E07" else {}),
                            }

                        _run_cell(output, rows, cell, evaluate)
    _write(output, rows, finished=True)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    sub = root.add_subparsers(dest="command", required=True)
    transfer = sub.add_parser("transfer")
    transfer.add_argument("--datasets", default="PN_FULL,LEE_MI,CHO_MI")
    transfer.add_argument("--montages", default="M8F,M8P,M16")
    transfer.add_argument("--pipelines", default="P01,P02,P03,P04,P05,P06,P07")
    transfer.add_argument("--spatial", default="none,car")
    transfer.add_argument("--alignment", default="none,euclidean")
    transfer.add_argument("--lodo", action="store_true")
    transfer.add_argument("--workers", type=int, default=4)
    transfer.add_argument("--output", required=True)
    transfer.set_defaults(function=run_transfer)
    for name in ("representation", "calibration", "replay", "psd-erd", "latency"):
        command = sub.add_parser(name)
        experiment = {
            "representation": "E04",
            "calibration": "E05",
            "replay": "E06",
            "psd-erd": "E07",
            "latency": "E08",
        }[name]
        command.add_argument("--datasets", default=",".join(DEFAULT_DATASETS))
        command.add_argument("--montages", default="M8F")
        command.add_argument(
            "--pipelines", default="P01,P02,P03" if experiment in {"E05", "E06"} else "P01"
        )
        command.add_argument("--spatial", default="none")
        command.add_argument(
            "--policies",
            default=",".join(EA_POLICIES) if experiment in {"E04", "E05"} else (
                "EA_HIST" if experiment in {"E06", "E08"} else "NONE"
            ),
        )
        command.add_argument("--calibration-k", type=int, default=8)
        command.add_argument("--workers", type=int, default=4)
        command.add_argument("--output", required=True)
        command.set_defaults(
            function=lambda args, selected=experiment: _within_cells(args, selected)
        )
    return root


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    args.function(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

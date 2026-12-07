"""Design matrix for experiments that still require EEG or the cluster."""

from __future__ import annotations

DATASETS = ("PN_FULL", "LEE_MI", "CHO_MI")
MONTAGES = ("M3", "M8F", "M8P", "M16", "M32", "FULL_NATIVE")
REFS = ("none", "CAR")
EA = ("NONE", "EA_BATCH")
PIPELINES = tuple(f"P0{index}" for index in range(1, 9))


def blocked_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for dataset in DATASETS:
        for montage in MONTAGES:
            for pipeline in PIPELINES:
                for spatial in REFS:
                    for alignment in EA:
                        rows.append(
                            _row(
                                "E02",
                                dataset,
                                montage,
                                pipeline,
                                spatial,
                                alignment,
                                "within_dataset_nested",
                                "BLOCKED",
                                "Not executed. Shuqfa run-02 CSVs exist locally; this cell was not scored",
                            )
                        )
    for dataset in DATASETS:
        for montage in ("M8F", "M16", "FULL_NATIVE"):
            rows.append(
                _row(
                    "E02",
                    dataset,
                    montage,
                    "P09",
                    "publication",
                    "publication",
                    "sbtacsp",
                    "BLOCKED",
                    "Elsevier full text of SBTACSP was not retrieved; method not implemented",
                )
            )
    for dataset in ("PN_LEGACY",):
        for montage in ("M8F", "FULL_NATIVE"):
            for pipeline in ("P01", "P02", "P03"):
                for spatial in REFS:
                    for alignment in EA:
                        rows.append(
                            _row(
                                "E02",
                                dataset,
                                montage,
                                pipeline,
                                spatial,
                                alignment,
                                "paired_with_article",
                                "BLOCKED",
                                "Shuqfa run-02 CSVs are on disk; this paired cell was not scored",
                            )
                        )
    directions = (
        "PN_FULL>LEE_MI",
        "PN_FULL>CHO_MI",
        "LEE_MI>PN_FULL",
        "LEE_MI>CHO_MI",
        "CHO_MI>PN_FULL",
        "CHO_MI>LEE_MI",
        "LODO>PN_FULL",
        "LODO>LEE_MI",
        "LODO>CHO_MI",
    )
    for direction in directions:
        for montage in ("M8F", "M8P", "M16"):
            for pipeline in PIPELINES:
                for spatial in REFS:
                    for alignment in ("NONE", "EA_BATCH"):
                        rows.append(
                            _row(
                                "E03",
                                direction,
                                montage,
                                pipeline,
                                spatial,
                                alignment,
                                "transfer",
                                "BLOCKED",
                                "Not executed. Lee2019 and Cho2017 were not found; PhysioNet was not rescored",
                            )
                        )
    rows.extend(blocked_rows_later())
    return rows


def blocked_rows_later() -> list[dict[str, str]]:
    """E04–E08 cells. Status is blocked because the EEG was not available."""
    rows: list[dict[str, str]] = []
    reason = "Not executed in this run. Local Shuqfa and a PhysioNet EDF cache were not scored"
    for dataset in DATASETS:
        for montage in ("M8F", "M16", "FULL_NATIVE"):
            for spatial in REFS:
                for policy in ("NONE", "EA_BATCH", "EA_CAL", "EA_HIST", "EA_PRIOR_HIST"):
                    rows.append(
                        _row("E04", dataset, montage, "P01", spatial, policy, "representation", "BLOCKED", reason)
                    )
    policies = (
        "NONE",
        "EA_BATCH",
        "EA_SOURCE",
        "EA_CAL",
        "EA_HIST",
        "EA_PRIOR_HIST",
    )
    for dataset in DATASETS:
        for montage in ("M8F", "M16", "FULL_NATIVE"):
            for pipeline in ("P01", "P02", "P03"):
                for spatial in REFS:
                    for policy in policies:
                        rows.append(
                            _row("E05", dataset, montage, pipeline, spatial, policy, "calibration", "BLOCKED", reason)
                        )
    for dataset in ("PN_LEGACY", "PN_FULL", "LEE_MI", "CHO_MI"):
        for montage in ("M8F", "M16"):
            for pipeline in ("P01", "P02", "P03"):
                rows.append(
                    _row(
                        "E06",
                        dataset,
                        montage,
                        pipeline,
                        "none",
                        "EA_HIST",
                        "replay_2s_0.5s",
                        "BLOCKED",
                        reason,
                    )
                )
    for dataset in DATASETS:
        rows.append(_row("E07", dataset, "M8F", "P01", "none", "NONE", "psd_erd", "BLOCKED", reason))
        rows.append(
            _row("E08", dataset, "M8F", "P01", "none", "EA_HIST", "latency", "BLOCKED", reason)
        )
    return rows


def _row(
    experiment: str,
    dataset: str,
    montage: str,
    pipeline: str,
    spatial: str,
    alignment: str,
    regime: str,
    status: str,
    reason: str,
) -> dict[str, str]:
    cell = "|".join((experiment, dataset, montage, pipeline, spatial, alignment, regime))
    return {
        "cell_id": cell,
        "experiment_id": experiment,
        "dataset": dataset,
        "montage": montage,
        "pipeline": pipeline,
        "spatial_ref": spatial,
        "ea_policy": alignment,
        "regime": regime,
        "status": status,
        "reason": reason,
    }

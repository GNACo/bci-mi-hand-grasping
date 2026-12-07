"""Recompute balanced accuracy from archived nested predictions.

Stored ranking values are checked, not overwritten. An error row stays an error.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from pipeline.research.metrics import mean_subject_ba, subject_balanced_accuracy


def subject_table(predictions: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in predictions:
        grouped[str(row["subject_id"])].append(row)
    table = []
    for subject in sorted(grouped):
        rows = grouped[subject]
        labels = np.asarray([str(row["label"]) for row in rows])
        predicted = np.asarray([str(row["predicted"]) for row in rows])
        ba = subject_balanced_accuracy(labels, predicted)
        correct = int(np.sum(labels == predicted))
        table.append(
            {
                "subject_id": subject,
                "fold": int(rows[0].get("fold") or 0),
                "n_trials": len(rows),
                "n_correct": correct,
                "accuracy": correct / len(rows),
                "balanced_accuracy": ba,
                "n_left": int(np.sum(labels == "left")),
                "n_right": int(np.sum(labels == "right")),
            }
        )
    return table


def check_result(result: dict) -> dict:
    error = str(result.get("error") or "")
    base = {
        "dataset": result.get("dataset"),
        "spatial": result.get("spatial"),
        "alignment": result.get("alignment"),
        "features": result.get("features"),
        "classifier": result.get("classifier"),
        "error": error,
    }
    if error:
        base.update(
            {
                "status": "archived_error",
                "stored_ba": None,
                "recomputed_mean_subject_ba": None,
                "abs_diff": None,
                "n_predictions": 0,
                "n_subjects": 0,
            }
        )
        return base
    predictions = list(result.get("predictions") or [])
    table = subject_table(predictions)
    recomputed = mean_subject_ba([row["balanced_accuracy"] for row in table])
    stored = (result.get("metrics") or {}).get("balanced_accuracy")
    stored_value = None if stored is None else float(stored)
    diff = None if stored_value is None else abs(recomputed - stored_value)
    base.update(
        {
            "status": "recomputed",
            "stored_ba": stored_value,
            "recomputed_mean_subject_ba": recomputed,
            "abs_diff": diff,
            "n_predictions": len(predictions),
            "n_subjects": len(table),
            "subjects": table,
        }
    )
    return base


def csp_alignment_summary(checked: list[dict]) -> dict[str, dict]:
    """52 CSP rows per alignment: four spatial methods times 13 classifiers."""
    summary = {}
    for alignment in ("euclidean", "none"):
        rows = [
            row
            for row in checked
            if row["features"] == "csp"
            and row["alignment"] == alignment
            and row["status"] == "recomputed"
            and row["spatial"] != "spherical_spline"
        ]
        values = [float(row["recomputed_mean_subject_ba"]) for row in rows]
        summary[alignment] = {
            "n": len(values),
            "mean_ba": float(np.mean(values)) if values else float("nan"),
            "max_ba": float(np.max(values)) if values else float("nan"),
        }
    return summary

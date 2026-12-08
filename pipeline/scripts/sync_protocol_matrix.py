#!/usr/bin/env python3
"""Mark matrix cells COMPLETE only when a real result row exists."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    args = parser.parse_args()
    matrix = args.base / "execution_matrix.csv"
    measured: dict[str, dict] = {}
    for experiment in range(3, 9):
        result = args.base / f"E{experiment:02d}" / "results.json"
        if not result.exists():
            continue
        payload = json.loads(result.read_text(encoding="utf-8"))
        for row in payload.get("results", []):
            if (
                row.get("status") == "COMPLETE"
                and row.get("protocol_valid", True)
                and isinstance(row.get("balanced_accuracy"), float)
            ):
                measured[str(row["cell_id"])] = row

    with matrix.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
        fields = list(rows[0]) if rows else []
    changed = 0
    for row in rows:
        if row["pipeline"] == "P08":
            row["status"] = "BLOCKED"
            row["reason"] = (
                "Named RCSP variant not identified; ordinary CSP is not substituted"
            )
        elif row["pipeline"] == "P09":
            row["status"] = "BLOCKED"
            row["reason"] = "SBTACSP publication implementation unavailable"
        result = measured.get(row["cell_id"])
        if result is None:
            continue
        row["status"] = "COMPLETE"
        row["reason"] = (
            f"Measured {result['trials_scored']} trials across "
            f"{result['subjects_scored']} subjects; balanced_accuracy="
            f"{result['balanced_accuracy']:.6f}; see {row['experiment_id']}/results.json"
        )
        changed += 1
    temporary = matrix.with_suffix(".csv.tmp")
    with temporary.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(matrix)

    summary = {
        "result_rows_complete": len(measured),
        "matrix_rows_updated": changed,
        "matrix_complete": sum(row["status"] == "COMPLETE" for row in rows),
        "matrix_blocked": sum(row["status"] == "BLOCKED" for row in rows),
        "blocked_comparators": {
            "P08": "Named RCSP variant not identified; ordinary CSP is not substituted",
            "P09": "SBTACSP publication implementation unavailable",
        },
        "pn_full_adapter": "shuqfa2024 SIG_02 (103 subjects), not PhysioNet EDF",
    }
    (args.base / "protocol_completion.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

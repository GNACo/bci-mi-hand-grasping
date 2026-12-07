"""Documents that record what was and was not executed."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from pipeline.research.matrix_rows import blocked_rows


def write_blocked_matrix(out_dir: Path, legacy_status: str) -> int:
    rows = [
        {
            "cell_id": "E01|PN_LEGACY|M8F|grid650|archived|archived|recompute_predictions",
            "experiment_id": "E01",
            "dataset": "PN_LEGACY",
            "montage": "M8F",
            "pipeline": "grid650",
            "spatial_ref": "archived",
            "ea_policy": "archived",
            "regime": "recompute_predictions",
            "status": legacy_status,
            "reason": "Balanced accuracy recomputed from shuqfa-proposal8.json predictions",
        }
    ]
    rows.extend(blocked_rows())
    path = out_dir / "execution_matrix.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def write_completion(out_dir: Path, audit: dict, n_cells: int) -> None:
    blocked = n_cells - 1
    legacy_ok = audit["n_ba_beyond_1e-4"] == 0 and audit["n_recomputed"] == 520
    payload = {
        "run_id": out_dir.name,
        "article_pdf_present": False,
        "local_eeg_cache": False,
        "hpc_session": "not_authenticated_this_run",
        "E01_archive_recompute": "COMPLETE" if legacy_ok else "FAILED",
        "E02_to_E08_eeg": "BLOCKED",
        "P09_SBTACSP": "BLOCKED",
        "n_execution_cells": n_cells,
        "n_complete_cells": 1 if legacy_ok else 0,
        "n_blocked_cells": blocked if legacy_ok else n_cells,
        "n_failed_cells": 0 if legacy_ok else 1,
        "audit": {
            "n_recomputed": audit["n_recomputed"],
            "n_errors": audit["n_errors"],
            "n_ba_beyond_1e-4": audit["n_ba_beyond_1e-4"],
            "max_abs_ba_diff": audit["max_abs_ba_diff"],
            "csp_alignment": audit["csp_alignment"],
            "source_sha256": audit["source_sha256"],
        },
        "limits": [
            "Cross-dataset, density, causal-calibration, population replay, "
            "neurophysiology and runtime experiments were not executed.",
            "Shuqfa SIG_02 CSVs for 103 subjects are under simulator/data/shuqfa2024.",
            "A PhysioNet EDF cache with 108 subject folders and 864 files is under Downloads.",
            "Lee2019 and Cho2017 were not found. The PDF hash matches the protocol.",
            "No balanced accuracy was imputed for those cells.",
            "SBTACSP was not implemented because the Elsevier full text was not obtained.",
            "The execution_matrix.csv indexes the primary blocks that were coded.",
            "It does not expand every window, stride, kappa and transfer combination.",
            "Unexpanded combinations are BLOCKED as well; they were not scored.",
            "The manuscript PDF is /Users/manueljurado/Downloads/article.pdf.",
            "Its SHA-256 matches the protocol hash 82e923f68490d96547371a0f1d75b87e60e70606ab807c8343abf2de6f20f29d.",
        ],
    }
    (out_dir / "completion_report.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    lines = [
        "# Completion report",
        "",
        "This run verified the archived eight-electrode grid by recomputing",
        "balanced accuracy from stored predictions. It did not score Lee2019,",
        "Cho2017 or a new PhysioNet cohort, and it did not open an HPC session.",
        "Shuqfa run-02 CSVs and a PhysioNet EDF cache were later found on disk;",
        "finding them did not execute E02–E08.",
        "",
        f"- E01 archive recompute: **{payload['E01_archive_recompute']}**",
        f"- E02–E08 EEG cells: **BLOCKED** ({blocked} design rows)",
        f"- P09 SBTACSP: **BLOCKED**",
        f"- Configs with |ΔBA| ≥ 0.0001: {audit['n_ba_beyond_1e-4']}",
        f"- Largest |ΔBA|: {audit['max_abs_ba_diff']:.6e}",
        "",
        "Do not read blocked rows as accuracies. They have no scores.",
        "",
    ]
    (out_dir / "completion_report.md").write_text("\n".join(lines), encoding="utf-8")

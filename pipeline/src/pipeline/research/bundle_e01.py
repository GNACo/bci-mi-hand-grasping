"""Write the archived-run audit under ``research_results``."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from pipeline.research.legacy_recompute import check_result, csp_alignment_summary
from pipeline.research.replay_recount import recount_jsonl

_SCORE_FIELDS = (
    "spatial",
    "alignment",
    "features",
    "classifier",
    "status",
    "error",
    "n_subjects",
    "n_predictions",
    "stored_ba",
    "recomputed_mean_subject_ba",
    "abs_diff",
)


def audit_proposal8(json_path: Path, replay_dir: Path, out_dir: Path) -> dict:
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    checked = [check_result(row) for row in payload["results"]]
    e01 = out_dir / "E01"
    e01.mkdir(parents=True, exist_ok=True)
    _write_scores(e01 / "legacy_pipeline_scores.csv", checked)
    _write_failures(e01 / "legacy_failures.tsv", checked)
    _write_subjects(e01 / "legacy_subject_scores.csv", checked)
    summary = csp_alignment_summary(checked)
    diffs = [float(row["abs_diff"]) for row in checked if row["abs_diff"] is not None]
    max_abs = max(diffs) if diffs else 0.0
    n_beyond_storage = sum(diff >= 1e-4 for diff in diffs)
    replays = [recount_jsonl(path) for path in sorted(replay_dir.glob("*.jsonl"))]
    manifest = payload["manifests"]["shuqfa2024:nested"]
    report = {
        "source_json": str(json_path),
        "source_sha256": _sha256(json_path),
        "finished_flag": payload.get("finished"),
        "n_results": len(checked),
        "n_recomputed": sum(row["status"] == "recomputed" for row in checked),
        "n_errors": sum(row["status"] == "archived_error" for row in checked),
        "n_ba_beyond_1e-4": n_beyond_storage,
        "max_abs_ba_diff": max_abs,
        "csp_alignment": summary,
        "channels": payload["datasets"][0].get("channels"),
        "participants": payload["datasets"][0].get("participants"),
        "seed": manifest.get("seed"),
        "outer_folds": manifest.get("outer_folds"),
        "inner_folds": manifest.get("inner_folds"),
        "replays": replays,
    }
    (e01 / "legacy_reconciliation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    _write_markdown(e01 / "legacy_reconciliation.md", report)
    return report


def _write_scores(path: Path, checked: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=_SCORE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in checked:
            writer.writerow(row)


def _write_failures(path: Path, checked: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        handle.write("spatial\talignment\tfeatures\tclassifier\terror\n")
        for row in checked:
            if row["status"] != "archived_error":
                continue
            handle.write(
                f"{row['spatial']}\t{row['alignment']}\t{row['features']}\t"
                f"{row['classifier']}\t{row['error']}\n"
            )


def _write_subjects(path: Path, checked: list[dict]) -> None:
    fields = (
        "spatial",
        "alignment",
        "features",
        "classifier",
        "subject_id",
        "fold",
        "n_trials",
        "n_left",
        "n_right",
        "n_correct",
        "accuracy",
        "balanced_accuracy",
    )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in checked:
            if row["status"] != "recomputed":
                continue
            for subject in row["subjects"]:
                writer.writerow(
                    {
                        "spatial": row["spatial"],
                        "alignment": row["alignment"],
                        "features": row["features"],
                        "classifier": row["classifier"],
                        **subject,
                    }
                )


def _write_markdown(path: Path, report: dict) -> None:
    csp = report["csp_alignment"]
    lines = [
        "# Legacy reconciliation",
        "",
        "Metrics below were recomputed from archived trial predictions.",
        "They are not a new EEG run.",
        "",
        f"- Source SHA-256: `{report['source_sha256']}`",
        f"- `finished` flag in the JSON: `{report['finished_flag']}`",
        f"- Rows: {report['n_results']}; recomputed: {report['n_recomputed']}; "
        f"archived errors: {report['n_errors']}",
        f"- Largest |recomputation − stored| BA: {report['max_abs_ba_diff']:.6e}",
        f"- Configs with absolute difference ≥ 0.0001: {report['n_ba_beyond_1e-4']}",
        f"- Channels stored: {report['channels']}",
        f"- Seed {report['seed']}, outer {report['outer_folds']}, inner {report['inner_folds']}",
        "",
        "## CSP alignment summary from recomputed subject means",
        "",
        f"- euclidean: n={csp['euclidean']['n']}, "
        f"mean={csp['euclidean']['mean_ba']:.4f}, max={csp['euclidean']['max_ba']:.4f}",
        f"- none: n={csp['none']['n']}, "
        f"mean={csp['none']['mean_ba']:.4f}, max={csp['none']['max_ba']:.4f}",
        "",
        "Stored balanced accuracy is printed to 4 decimals. Differences below 0.0001",
        "are rounding residuals of the subject-mean recomputation, not excluded trials.",
        "",
    ]
    for replay in report["replays"]:
        lines.append(
            f"- Replay `{Path(replay['path']).name}`: trials={replay['n_trials_with_windows']}, "
            f"windows/trial={replay['windows_per_trial_values']}, "
            f"correct={replay['n_trial_correct_true']}/"
            f"{replay['n_trial_correct_events']}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()

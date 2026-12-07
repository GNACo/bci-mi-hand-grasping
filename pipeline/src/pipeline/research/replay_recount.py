"""Recount archived replay JSONL events. Does not re-decode EEG."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


def recount_jsonl(path: Path) -> dict:
    events = Counter()
    windows_per_trial: dict[int, int] = Counter()
    gates = []
    corrects = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            row = json.loads(text)
            kind = str(row.get("event") or "")
            events[kind] += 1
            if kind == "window":
                windows_per_trial[int(row.get("trial_index", -1))] += 1
            if kind == "trial_end" and "correct" in row:
                corrects.append(bool(row["correct"]))
            if kind == "gate":
                gates.append(row.get("gate") or {})
    window_counts = sorted(set(windows_per_trial.values()))
    return {
        "path": str(path),
        "n_lines": int(sum(events.values())),
        "events": dict(events),
        "n_trials_with_windows": len(windows_per_trial),
        "windows_per_trial_values": window_counts,
        "n_gate": len(gates),
        "n_trial_correct_true": int(sum(corrects)),
        "n_trial_correct_false": int(len(corrects) - sum(corrects)),
        "n_trial_correct_events": len(corrects),
    }

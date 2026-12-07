"""Download Lee2019_MI and Cho2017 with the installed MOABB API.

Shuqfa and PhysioNet are not downloaded here. They are one population and
their files are already on disk.
"""

from __future__ import annotations

import json
from pathlib import Path

from moabb.datasets import Cho2017, Lee2019_MI

ROOT = Path(__file__).resolve().parents[4] / "simulator" / "data" / "moabb"


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    lee = Lee2019_MI(train_run=True, test_run=False, resting_state=False)
    cho = Cho2017()
    note = {
        "moabb": "1.7.2",
        "root": str(ROOT),
        "lee_event_id": dict(lee.event_id),
        "cho_event_id": dict(cho.event_id),
        "lee_interval_s": list(lee.interval),
        "cho_interval_s": list(cho.interval),
        "lee_subjects": list(lee.subject_list),
        "cho_subjects": list(cho.subject_list),
        "lee_test_run_default": False,
        "lee_test_run_note": (
            "Installed Lee2019_MI docstring: MI test runs have no trial labels "
            "and are not used for classification. The .mat still contains EEG_MI_test."
        ),
        "lee_license_field": lee.metadata.documentation.license,
        "cho_license_field": cho.metadata.documentation.license,
        "population_note": "shuqfa2024 and eegmmidb are one population and are not a transfer pair",
    }
    (ROOT / "download_plan.json").write_text(json.dumps(note, indent=2), encoding="utf-8")
    cho.download(path=str(ROOT), accept=True, verbose=True)
    lee.download(path=str(ROOT), accept=True, verbose=True)


if __name__ == "__main__":
    main()

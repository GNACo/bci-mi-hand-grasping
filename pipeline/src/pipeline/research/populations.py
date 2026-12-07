"""One population id for Shuqfa and PhysioNet. They are not two cohorts."""

from __future__ import annotations

PHYSIONET_IDS = frozenset({"shuqfa2024", "eegmmidb", "PN_LEGACY", "PN_FULL"})
LEE_IDS = frozenset({"lee2019_mi", "LEE_MI"})
CHO_IDS = frozenset({"cho2017", "CHO_MI"})

POPULATIONS = {
    "physionet": PHYSIONET_IDS,
    "lee2019": LEE_IDS,
    "cho2017": CHO_IDS,
}


def population_of(dataset_id: str) -> str:
    for name, members in POPULATIONS.items():
        if dataset_id in members:
            return name
    raise KeyError(f"Unknown dataset id {dataset_id!r}")


def same_population(left: str, right: str) -> bool:
    return population_of(left) == population_of(right)


def assert_transfer_pair(source: str, target: str) -> None:
    """Reject a split that puts one PhysioNet recording on each side."""
    if same_population(source, target):
        raise ValueError(
            f"{source} and {target} belong to population {population_of(source)}; "
            "they are not a cross-dataset transfer"
        )


def physionet_subject_id(raw: str) -> str:
    """Map ``SUB_001``, ``S001`` and ``1`` onto ``S001``."""
    text = raw.strip().upper().replace("SUB_", "").replace("S", "")
    if not text.isdigit():
        raise ValueError(f"Unrecognised PhysioNet subject id {raw!r}")
    number = int(text)
    if not 1 <= number <= 109:
        raise ValueError(f"PhysioNet subject number out of range: {number}")
    return f"S{number:03d}"

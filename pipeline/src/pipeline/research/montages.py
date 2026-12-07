"""Pre-specified anatomical montages. Names are not a claim of optimality."""

from __future__ import annotations

M3 = ("C3", "Cz", "C4")
M8F = ("FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4", "Fz")
M8P = ("FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4", "Pz")
M16 = M8F + ("FC1", "FC2", "C1", "C2", "CP1", "CP2", "C5", "C6")
M32 = M16 + (
    "FC5",
    "FC6",
    "CP5",
    "CP6",
    "F3",
    "F4",
    "P3",
    "P4",
    "F7",
    "F8",
    "P7",
    "P8",
    "Fp1",
    "Fp2",
    "O1",
    "O2",
)

MONTAGES = {
    "M3": M3,
    "M8F": M8F,
    "M8P": M8P,
    "M16": M16,
    "M32": M32,
}

# Archived Shuqfa proposal-8 names used title case on the first letter only.
LEGACY_M8F_AS_STORED = ("Fc3", "Fc4", "C3", "Cz", "C4", "Cp3", "Cp4", "Fz")


def canonical(name: str) -> str:
    """Map ``Fc3`` and ``FC3`` onto the same 10-10 token. Does not invent electrodes."""
    text = name.strip()
    if not text:
        return text
    lower = text.lower()
    for prefix in ("fc", "cp", "fp", "af", "po", "tp"):
        if lower.startswith(prefix) and len(text) > len(prefix):
            return prefix.upper() + text[len(prefix) :]
    return text[0].upper() + text[1:]

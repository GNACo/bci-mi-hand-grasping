"""Fixed comparator pipelines for confirmatory cells.

P09 (SBTACSP) stays blocked until the Elsevier full text is retrieved.
P08 (named RCSP) is listed but not runnable until the published variant
is identified in the codebase or recovered from its source.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PipelineSpec:
    pipeline_id: str
    features: str
    classifier: str
    runnable: bool
    note: str = ""


PIPELINES: dict[str, PipelineSpec] = {
    "P01": PipelineSpec("P01", "csp", "logistic_regression", True),
    "P02": PipelineSpec("P02", "csp", "linear_svm", True),
    "P03": PipelineSpec("P03", "csp", "rusboosted_trees", True),
    "P04": PipelineSpec("P04", "csp", "slda", True),
    "P05": PipelineSpec("P05", "fbcsp", "slda", True),
    "P06": PipelineSpec("P06", "fbcsp", "logistic_regression", True),
    "P07": PipelineSpec("P07", "ts", "logistic_regression", True, "tangent space"),
    "P08": PipelineSpec(
        "P08",
        "csp",
        "slda",
        False,
        "Named RCSP variant not identified; do not label ordinary CSP as RCSP",
    ),
    "P09": PipelineSpec(
        "P09",
        "sbtacsp",
        "publication",
        False,
        "SBTACSP blocked: Elsevier full text not retrieved",
    ),
}

DATASET_ALIASES = {
    "PN_FULL": "shuqfa2024",
    "PN_LEGACY": "shuqfa2024",
    "CHO_MI": "cho2017",
    "LEE_MI": "lee2019_mi",
    "shuqfa2024": "shuqfa2024",
    "cho2017": "cho2017",
    "lee2019_mi": "lee2019_mi",
}


def resolve_dataset(name: str) -> str:
    try:
        return DATASET_ALIASES[name]
    except KeyError as exc:
        raise KeyError(f"Unknown dataset id {name!r}") from exc


def require_runnable(pipeline_id: str) -> PipelineSpec:
    spec = PIPELINES[pipeline_id]
    if not spec.runnable:
        raise ValueError(f"{pipeline_id} is not runnable: {spec.note}")
    return spec

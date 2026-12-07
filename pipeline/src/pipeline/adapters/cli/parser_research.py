"""Parser for ``pipeline research``."""

from __future__ import annotations

import argparse


def register_research_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "research",
        help="Audit archived MI results and record blocked protocol cells",
    )
    nested = parser.add_subparsers(dest="research_command", required=True)
    audit = nested.add_parser("audit-legacy", help="Recompute BA from proposal8 predictions")
    root = PathDefault()
    audit.add_argument("--json", default=root.json)
    audit.add_argument("--replay-dir", default=root.replay)
    audit.add_argument("--out", default=root.out)


class PathDefault:
    json = "batch-results/shuqfa-proposal8.json"
    replay = "batch-results/shuqfa-proposal8-top3-replay-20261129-230427"
    out = "research_results/20261207-protocol-audit"

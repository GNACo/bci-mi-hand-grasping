"""``pipeline research`` subcommands."""

from __future__ import annotations

import argparse
from pathlib import Path

from pipeline.research.bundle_docs import write_blocked_matrix, write_completion
from pipeline.research.bundle_e01 import audit_proposal8


def cmd_research(args: argparse.Namespace) -> int:
    action = args.research_command
    if action == "audit-legacy":
        audit = audit_proposal8(Path(args.json), Path(args.replay_dir), Path(args.out))
        status = "COMPLETE" if audit["n_ba_beyond_1e-4"] == 0 else "FAILED"
        n_cells = write_blocked_matrix(Path(args.out), status)
        write_completion(Path(args.out), audit, n_cells)
        print(
            f"recomputed={audit['n_recomputed']} errors={audit['n_errors']} "
            f"beyond_1e-4={audit['n_ba_beyond_1e-4']} "
            f"max_abs={audit['max_abs_ba_diff']:.3e} cells={n_cells}"
        )
        return 0 if audit["n_ba_beyond_1e-4"] == 0 else 1
    raise ValueError(f"Unknown research command {action}")

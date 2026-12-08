#!/usr/bin/env bash
# Minimum real-data coverage requested for E04--E08: M8F/P01 on all datasets.
# Each JSON checkpoint is independently resume-safe.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
BASE="${BASE:-research_results/20261207-protocol-audit}"
WORKERS="${WORKERS:-2}"
DATASETS="${DATASETS:-PN_FULL,LEE_MI,CHO_MI}"
mkdir -p "$BASE"/{E04,E05,E06,E07,E08}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

uv run python -m pipeline.research.protocol_runner representation \
  --datasets "$DATASETS" --montages M8F --pipelines P01 --spatial none \
  --workers "$WORKERS" --output "$BASE/E04/results.json"
uv run python -m pipeline.research.protocol_runner calibration \
  --datasets "$DATASETS" --montages M8F --pipelines P01 --spatial none \
  --workers "$WORKERS" --output "$BASE/E05/results.json"
uv run python -m pipeline.research.protocol_runner replay \
  --datasets "$DATASETS" --montages M8F --pipelines P01 \
  --workers "$WORKERS" --output "$BASE/E06/results.json"
uv run python -m pipeline.research.protocol_runner psd-erd \
  --datasets "$DATASETS" --montages M8F --pipelines P01 \
  --workers "$WORKERS" --output "$BASE/E07/results.json"
uv run python -m pipeline.research.protocol_runner latency \
  --datasets "$DATASETS" --montages M8F --pipelines P01 \
  --workers "$WORKERS" --output "$BASE/E08/results.json"
uv run python scripts/sync_protocol_matrix.py --base "$BASE"

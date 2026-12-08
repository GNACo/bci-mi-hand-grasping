#!/usr/bin/env bash
# Resume-safe E03--E08 execution. Override the environment variables for a
# smoke subset; defaults describe the full runnable protocol matrix.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
BASE="${BASE:-research_results/20261207-protocol-audit}"
WORKERS="${WORKERS:-4}"
DATASETS="${DATASETS:-PN_FULL,LEE_MI,CHO_MI}"
MONTAGES="${MONTAGES:-M8F,M8P,M16}"
PIPELINES="${PIPELINES:-P01,P02,P03,P04,P05,P06,P07}"
mkdir -p "$BASE"/{E03,E04,E05,E06,E07,E08}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

uv run python -m pipeline.research.protocol_runner transfer \
  --datasets "$DATASETS" --montages "$MONTAGES" --pipelines "$PIPELINES" \
  --spatial none,car --alignment none,euclidean --lodo --workers "$WORKERS" \
  --output "$BASE/E03/results.json"

uv run python -m pipeline.research.protocol_runner representation \
  --datasets "$DATASETS" --montages M8F,M16,FULL_NATIVE --pipelines P01 \
  --spatial none,car --workers "$WORKERS" --output "$BASE/E04/results.json"

uv run python -m pipeline.research.protocol_runner calibration \
  --datasets "$DATASETS" --montages M8F,M16,FULL_NATIVE --pipelines P01,P02,P03 \
  --spatial none,car --workers "$WORKERS" --output "$BASE/E05/results.json"

uv run python -m pipeline.research.protocol_runner replay \
  --datasets "$DATASETS" --montages M8F,M16 --pipelines P01,P02,P03 \
  --workers "$WORKERS" --output "$BASE/E06/results.json"

uv run python -m pipeline.research.protocol_runner psd-erd \
  --datasets "$DATASETS" --montages M8F --pipelines P01 \
  --workers "$WORKERS" --output "$BASE/E07/results.json"

uv run python -m pipeline.research.protocol_runner latency \
  --datasets "$DATASETS" --montages M8F --pipelines P01 \
  --workers "$WORKERS" --output "$BASE/E08/results.json"

uv run python scripts/sync_protocol_matrix.py --base "$BASE"

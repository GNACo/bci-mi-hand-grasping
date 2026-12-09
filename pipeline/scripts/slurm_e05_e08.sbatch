#!/bin/bash
# Continue E05–E08 if the combined e03-e08 job times out after E03/E04.
#SBATCH --job-name=e05-e08
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=batch-results/slurm-e05-e08-%j.out
#SBATCH --error=batch-results/slurm-e05-e08-%j.err

set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"
BASE="${BASE:-research_results/20261207-protocol-audit}"
mkdir -p batch-results "$BASE"/{E05,E06,E07,E08}
export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export WORKERS="${WORKERS:-${SLURM_CPUS_PER_TASK:-16}}"
DATASETS="${DATASETS:-PN_FULL,LEE_MI,CHO_MI}"

echo "host=$(hostname) job=${SLURM_JOB_ID} workers=$WORKERS"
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
echo "done $(date -u +%Y-%m-%dT%H:%M:%SZ) job=${SLURM_JOB_ID}"

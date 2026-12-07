#!/bin/bash
# E02 CHO_MI · M8F · P01 (CSP + logistic regression)
# none/CAR × none/euclidean — same cell as the local smoke.
#
# Submit from pipeline/ after Cho mats are on disk:
#   sbatch scripts/slurm_cho_e02_p01.sbatch

#SBATCH --job-name=cho-e02-p01
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=batch-results/slurm-cho-e02-p01-%j.out
#SBATCH --error=batch-results/slurm-cho-e02-p01-%j.err

set -euo pipefail

ROOT="${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"
mkdir -p batch-results research_results/20261207-protocol-audit/E02

export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

if ! command -v uv >/dev/null 2>&1; then
  echo "error: uv missing" >&2
  exit 1
fi

WORKERS="${WORKERS:-${SLURM_CPUS_PER_TASK:-16}}"
OUT="${OUT:-research_results/20261207-protocol-audit/E02/cho_m8f_p01.json}"

# Prefer NEMAR/GigaDB mats under simulator/data/moabb
CHO_ROOT="../simulator/data/moabb/NEMAR/nm000245/sourcedata"
GIGA_ROOT="../simulator/data/moabb/MNE-gigadb-data/gigadb-datasets/live/pub/10.5524/100001_101000/100295/mat_data"
if [ ! -d "$CHO_ROOT" ] && [ ! -d "$GIGA_ROOT" ]; then
  echo "error: Cho2017 mats not found under simulator/data/moabb" >&2
  exit 1
fi

echo "host=$(hostname) job=${SLURM_JOB_ID:-local} workers=${WORKERS}"
echo "E02 CHO_MI M8F P01 nested · out=${OUT}"

uv sync --all-groups
uv sync --project ../simulator --all-groups

uv run pipeline batch \
  --datasets cho2017 \
  --channels m8f \
  --spatial none,car \
  --alignment none,euclidean \
  --features csp \
  --classifiers logistic_regression \
  --evaluations nested \
  --workers "${WORKERS}" \
  --run \
  --output "${OUT}"

echo "done $(date -Is) out=${OUT}"

#!/bin/bash
# E02 LEE_MI · M8F · P01 (CSP + logistic regression)
# none/CAR × none/euclidean — same cell as the local smoke.
#
# Submit from pipeline/ after Lee mats are on disk:
#   sbatch scripts/slurm_lee_e02_p01.sbatch

#SBATCH --job-name=lee-e02-p01
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=batch-results/slurm-lee-e02-p01-%j.out
#SBATCH --error=batch-results/slurm-lee-e02-p01-%j.err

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
OUT="${OUT:-research_results/20261207-protocol-audit/E02/lee_m8f_p01.json}"

LEE_ROOT="../simulator/data/moabb/NEMAR/nm000338/sourcedata"
if [ ! -d "$LEE_ROOT" ]; then
  echo "error: Lee2019 mats not found under ${LEE_ROOT}" >&2
  exit 1
fi
# NEMAR layout: sourcedata/session{1,2}/sNN/sessXX_subjYY_EEG_MI.mat
N_MATS=$(find "$LEE_ROOT" -type f -name 'sess*_subj*_EEG_MI.mat' | wc -l | tr -d ' ')
if [ "${N_MATS}" -lt 108 ]; then
  echo "error: expected 108 Lee MI mats, found ${N_MATS}" >&2
  exit 1
fi

echo "host=$(hostname) job=${SLURM_JOB_ID:-local} workers=${WORKERS} lee_mats=${N_MATS}"
echo "E02 LEE_MI M8F P01 nested · out=${OUT}"

uv sync --all-groups
uv sync --project ../simulator --all-groups

uv run pipeline batch \
  --datasets lee2019_mi \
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

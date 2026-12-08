#!/bin/bash
# E02 Lee-only expansion: montages × P01–P07 (csp/fbcsp/ts) × none/CAR × EA
#SBATCH --job-name=e02-lee-exp
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=batch-results/slurm-e02-lee-expand-%j.out
#SBATCH --error=batch-results/slurm-e02-lee-expand-%j.err

set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"
mkdir -p batch-results research_results/20261207-protocol-audit/E02
export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export WORKERS="${WORKERS:-${SLURM_CPUS_PER_TASK:-16}}"
export DATASETS=lee2019_mi
export OUT=research_results/20261207-protocol-audit/E02
export LOG="$OUT/run_e02_lee_fsb_${SLURM_JOB_ID}.log"

bash scripts/run_e02_all_local.sh
echo "done $(date -u +%Y-%m-%dT%H:%M:%SZ) job=${SLURM_JOB_ID}"

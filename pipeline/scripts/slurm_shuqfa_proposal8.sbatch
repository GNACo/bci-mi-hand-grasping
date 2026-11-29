#!/bin/bash
# Phase 1 — Full nested grid on Shuqfa with the 8-channel proposal montage.
# Same axes as c7-full Shuqfa classical batch: 5×2×5×13 = 650 configs.
# Evaluation: nested (5 outer group folds) — same protocol as c7-full.
# (Full nested_loso on 650 configs is ~20× cost / ~10 days; LOSO is Phase 2.)
#
# spatial:     none,car,hjorth,large_laplacian,spherical_spline
# alignment:   none,euclidean
# features:    ts,tdp,psd,csp,fbcsp
# classifiers: 13 classical
# channels:    proposal = FC3,FC4,C3,Cz,C4,CP3,CP4,Fz
#
# Submit from pipeline/ after git pull:
#   sbatch scripts/slurm_shuqfa_proposal8.sbatch
#
# Phase 2 (after this finishes): top-3 online Leave-One-Out
#   sbatch scripts/slurm_shuqfa_proposal8_top3_online.sbatch

#SBATCH --job-name=shuqfa-p8
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=16:00:00
#SBATCH --output=batch-results/slurm-%j.out
#SBATCH --error=batch-results/slurm-%j.err

set -euo pipefail

ROOT="${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"
mkdir -p batch-results

export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

if ! command -v uv >/dev/null 2>&1; then
  echo "==> Installing uv into ~/.local"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  # shellcheck disable=SC1091
  source "${HOME}/.local/bin/env" 2>/dev/null || true
  export PATH="${HOME}/.local/bin:${PATH}"
fi
command -v uv >/dev/null 2>&1 || { echo "error: uv still missing after install" >&2; exit 1; }

WORKERS="${WORKERS:-${SLURM_CPUS_PER_TASK:-16}}"
OUT="${OUT:-batch-results/shuqfa-proposal8.json}"

SPATIAL="none,car,hjorth,large_laplacian,spherical_spline"
ALIGNMENT="none,euclidean"
FEATURES="ts,tdp,psd,csp,fbcsp"
CLASSIFIERS="lda,slda,logistic_regression,linear_svm,knn,gaussian_nb,decision_tree,svm_rbf,random_forest,random_subspace_knn,boosted_trees,bagged_trees,rusboosted_trees"

echo "host=$(hostname) job=${SLURM_JOB_ID:-local} cpus=${SLURM_CPUS_PER_TASK:-?} workers=${WORKERS}"
echo "PHASE1 FULL GRID nested · shuqfa2024 · proposal8 · 650 configs"
echo "channels=FC3,FC4,C3,Cz,C4,CP3,CP4,Fz out=${OUT}"
echo "uv=$(command -v uv)"

uv sync --all-groups
uv sync --project ../simulator --all-groups

uv run pipeline batch \
  --datasets shuqfa2024 \
  --channels proposal \
  --spatial "${SPATIAL}" \
  --alignment "${ALIGNMENT}" \
  --features "${FEATURES}" \
  --classifiers "${CLASSIFIERS}" \
  --evaluations nested \
  --workers "${WORKERS}" \
  --run \
  --output "${OUT}"

echo "done $(date -Is) out=${OUT}"

#!/bin/bash
# E03–E08 protocol runners (transfer → representation → calibration → replay → psd → latency)
# Requires Shuqfa + Lee + Cho mats on disk under simulator/data.
#SBATCH --job-name=e03-e08
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=batch-results/slurm-e03-e08-%j.out
#SBATCH --error=batch-results/slurm-e03-e08-%j.err

set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"
mkdir -p batch-results research_results/20261207-protocol-audit/{E03,E04,E05,E06,E07,E08}
export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export WORKERS="${WORKERS:-${SLURM_CPUS_PER_TASK:-16}}"

LEE=$(find ../simulator/data/moabb/NEMAR/nm000338/sourcedata -type f -name 'sess*_subj*_EEG_MI.mat' | wc -l | tr -d ' ')
CHO=$(find ../simulator/data/moabb/NEMAR/nm000245 -type f -name 's*.mat' 2>/dev/null | wc -l | tr -d ' ')
PN=$(ls ../simulator/data/shuqfa2024/eegmmidb/SUB_*_SIG_02.csv 2>/dev/null | wc -l | tr -d ' ')
echo "host=$(hostname) job=${SLURM_JOB_ID} lee=$LEE cho=$CHO pn=$PN workers=$WORKERS"
if [ "$LEE" -lt 108 ] || [ "$CHO" -lt 52 ] || [ "$PN" -lt 100 ]; then
  echo "error: missing datasets (need Lee>=108 Cho>=52 PN>=100)" >&2
  exit 1
fi

bash scripts/run_e03_e08_local.sh
echo "done $(date -u +%Y-%m-%dT%H:%M:%SZ) job=${SLURM_JOB_ID}"

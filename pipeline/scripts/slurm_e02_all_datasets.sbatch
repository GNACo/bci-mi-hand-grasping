#!/bin/bash
# E02 full within-dataset matrix: Shuqfa + Cho + Lee × montages × P01–P07
#SBATCH --job-name=e02-all
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=batch-results/slurm-e02-all-%j.out
#SBATCH --error=batch-results/slurm-e02-all-%j.err

set -euo pipefail
ROOT="${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"
mkdir -p batch-results research_results/20261207-protocol-audit/E02
export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export WORKERS="${WORKERS:-${SLURM_CPUS_PER_TASK:-16}}"
export DATASETS=shuqfa2024,cho2017,lee2019_mi
export OUT=research_results/20261207-protocol-audit/E02
export LOG="$OUT/run_e02_all_fsb_${SLURM_JOB_ID}.log"

LEE=$(find ../simulator/data/moabb/NEMAR/nm000338/sourcedata -type f -name 'sess*_subj*_EEG_MI.mat' | wc -l | tr -d ' ')
CHO=$(find ../simulator/data/moabb/NEMAR/nm000245 -type f -name 's*.mat' 2>/dev/null | wc -l | tr -d ' ')
PN=$(ls ../simulator/data/shuqfa2024/eegmmidb/SUB_*_SIG_02.csv 2>/dev/null | wc -l | tr -d ' ')
echo "host=$(hostname) job=${SLURM_JOB_ID} lee=$LEE cho=$CHO pn=$PN"
if [ "$LEE" -lt 108 ] || [ "$CHO" -lt 52 ] || [ "$PN" -lt 100 ]; then
  echo "error: missing datasets" >&2
  exit 1
fi

bash scripts/run_e02_all_local.sh
echo "done $(date -u +%Y-%m-%dT%H:%M:%SZ) job=${SLURM_JOB_ID}"

#!/usr/bin/env bash
# Run every protocol-faithful E02 within-dataset nested cell that batch can score:
# datasets PN/LEE/CHO × montages × P01–P06 (csp/fbcsp) × none/CAR × none/euclidean.
# Separate output per montage so channel selection is not collapsed in checkpoints.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
OUT="${OUT:-research_results/20261207-protocol-audit/E02}"
LOG="${LOG:-$OUT/run_e02_all_local.log}"
WORKERS="${WORKERS:-8}"
DATASETS="${DATASETS:-shuqfa2024,cho2017,lee2019_mi}"
mkdir -p "$OUT"
export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
echo "$(ts) start datasets=$DATASETS workers=$WORKERS" | tee -a "$LOG"

for montage in m3 m8f m8p m16 m32 full_native; do
  channel_args=()
  if [ "$montage" != full_native ]; then
    channel_args=(--channels "$montage")
  fi

  for pack in p01_p04:csp:logistic_regression,linear_svm,rusboosted_trees,slda \
              p05_p06:fbcsp:slda,logistic_regression; do
    name="${pack%%:*}"
    rest="${pack#*:}"
    features="${rest%%:*}"
    classifiers="${rest#*:}"
    json="$OUT/${montage}-${name}.json"
    echo "$(ts) BEGIN $montage $name -> $json" | tee -a "$LOG"
    # Train only (batch resumes completed rows in the same output).
    uv run pipeline batch \
      --datasets "$DATASETS" \
      --features "$features" \
      --classifiers "$classifiers" \
      --spatial none,car \
      --alignment none,euclidean \
      --evaluations nested \
      --workers "$WORKERS" \
      --run \
      "${channel_args[@]}" \
      --output "$json" \
      >>"$LOG" 2>&1
    echo "$(ts) DONE $montage $name" | tee -a "$LOG"
  done
done

# P07 as currently wired (feature id ts). Note: not true Riemannian tangent space.
for montage in m3 m8f m8p m16 m32 full_native; do
  channel_args=()
  if [ "$montage" != full_native ]; then
    channel_args=(--channels "$montage")
  fi
  json="$OUT/${montage}-p07-ts.json"
  echo "$(ts) BEGIN $montage p07 -> $json" | tee -a "$LOG"
  uv run pipeline batch \
    --datasets "$DATASETS" \
    --features ts \
    --classifiers logistic_regression \
    --spatial none,car \
    --alignment none,euclidean \
    --evaluations nested \
    --workers "$WORKERS" \
    --run \
    "${channel_args[@]}" \
    --output "$json" \
    >>"$LOG" 2>&1
  echo "$(ts) DONE $montage p07" | tee -a "$LOG"
done

echo "$(ts) E02_ALL_LOCAL_DONE" | tee -a "$LOG"
touch "$OUT/E02_ALL_LOCAL_DONE"

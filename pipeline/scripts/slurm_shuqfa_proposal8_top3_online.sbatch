#!/bin/bash
# Phase 2 — Top-3 pipelines from Phase 1 → offline LOSO export + online-replay.
# Hold out ONLINE_SUBJECT (default S001), train on the rest, replay online.
#
# Requires Phase 1 output:
#   batch-results/shuqfa-proposal8-comparison.csv
#
# Submit from pipeline/:
#   sbatch scripts/slurm_shuqfa_proposal8_top3_online.sbatch
# Optional:
#   ONLINE_SUBJECT=S001 TOP_N=3 sbatch scripts/slurm_shuqfa_proposal8_top3_online.sbatch

#SBATCH --job-name=shuqfa-p8-top3
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=batch-results/slurm-%j.out
#SBATCH --error=batch-results/slurm-%j.err

set -euo pipefail

ROOT="${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"
mkdir -p batch-results

export PATH="${HOME}/.local/bin:${PATH}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-8}"
export OPENBLAS_NUM_THREADS="${OMP_NUM_THREADS}"
export MKL_NUM_THREADS="${OMP_NUM_THREADS}"
export NUMEXPR_NUM_THREADS="${OMP_NUM_THREADS}"

if ! command -v uv >/dev/null 2>&1; then
  echo "==> Installing uv into ~/.local"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  # shellcheck disable=SC1091
  source "${HOME}/.local/bin/env" 2>/dev/null || true
  export PATH="${HOME}/.local/bin:${PATH}"
fi
command -v uv >/dev/null 2>&1 || { echo "error: uv still missing after install" >&2; exit 1; }

ONLINE_SUBJECT="${ONLINE_SUBJECT:-S001}"
DATASET="${DATASET:-shuqfa2024}"
TOP_N="${TOP_N:-3}"
COMPARISON="${COMPARISON:-batch-results/shuqfa-proposal8-comparison.csv}"
STAMP="$(date -u +%Y%m%d-%H%M%S)"
OUT_DIR="batch-results/shuqfa-proposal8-top${TOP_N}-loso-${STAMP}"
mkdir -p "$OUT_DIR"

echo "host=$(hostname) job=${SLURM_JOB_ID:-local} hold_out=${ONLINE_SUBJECT} top=${TOP_N}"
echo "comparison=${COMPARISON}"

if [[ ! -f "$COMPARISON" ]]; then
  echo "error: missing $COMPARISON — run Phase 1 first" >&2
  exit 1
fi

uv sync --all-groups
uv sync --project ../simulator --all-groups

WORK_CONFIG="${OUT_DIR}/modes.json"
python - <<PY
import csv
import json
from pathlib import Path

comparison = Path(${COMPARISON@Q})
out = Path(${WORK_CONFIG@Q})
online_subject = ${ONLINE_SUBJECT@Q}
dataset = ${DATASET@Q}
top_n = int(${TOP_N@Q})

rows = list(csv.DictReader(comparison.open(encoding="utf-8")))
# Frozen online packs support CSP + logistic_regression / linear_svm only.
_online_heads = {"logistic_regression", "linear_svm"}
rows = [
    r
    for r in rows
    if (r.get("dataset") or "") == dataset
    and not (r.get("error") or "").strip()
    and (r.get("features") or "").strip().lower() == "csp"
    and (r.get("classifier") or "").strip().lower() in _online_heads
]
rows.sort(key=lambda r: float(r.get("balanced_accuracy") or 0), reverse=True)
chosen = rows[:top_n]
if len(chosen) < top_n:
    raise SystemExit(f"only {len(chosen)} successful CSP rows, need {top_n}")

modes = []
for index, row in enumerate(chosen, start=1):
    spatial = (row.get("spatial") or "none").strip() or "none"
    alignment = (row.get("alignment") or "none").strip() or "none"
    features = (row.get("features") or "").strip()
    classifier = (row.get("classifier") or "").strip()
    name = f"p8-top{index}-{spatial}-{alignment}-{features}-{classifier}"
    mode = {
        "name": name,
        "dataset": dataset,
        "cross_subject": True,
        "hold_out_online_subject": True,
        "online_subject": online_subject,
        "spatial": spatial,
        "alignment": alignment,
        "features": features,
        "classifiers": [classifier],
        "control_classifier": classifier,
        "channels": "proposal",
        "filter": {
            "notch_hz": 50,
            "band_low_hz": 8,
            "band_high_hz": 30,
            "order": 4,
        },
    }
    modes.append(mode)
    print(
        f"top{index}: BA={row.get('balanced_accuracy')} "
        f"{spatial}/{alignment}/{features}/{classifier} → {name}"
    )

out.write_text(json.dumps({"modes": modes}, indent=2) + "\n", encoding="utf-8")
print(out)
PY

echo "==> LOSO offline-export (hold out ${ONLINE_SUBJECT})"
uv run pipeline offline-export --config "$WORK_CONFIG" | tee "$OUT_DIR/offline-export.log"

echo "==> Registered packs"
uv run pipeline offline-list --dataset "$DATASET" | tee "$OUT_DIR/offline-list.txt"

mapfile -t NAMES < <(python - <<PY
import json
from pathlib import Path
payload = json.loads(Path(${WORK_CONFIG@Q}).read_text(encoding="utf-8"))
for mode in payload["modes"]:
    print(mode["name"])
PY
)

for name in "${NAMES[@]}"; do
  log="$OUT_DIR/online-${name}.jsonl"
  echo "==> Online replay subject=${ONLINE_SUBJECT} registry=${name}"
  uv run pipeline online-replay \
    --registry "$name" \
    --dataset "$DATASET" \
    --subject "$ONLINE_SUBJECT" \
    --log "$log" | tee "$OUT_DIR/online-${name}.log"
done

echo "==> Done. Results under $OUT_DIR"
ls -la "$OUT_DIR"

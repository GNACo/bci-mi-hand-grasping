#!/usr/bin/env bash
# Poll FSB Lee download, then sbatch lee-e02-p01 and wait for COMPLETED.
set -euo pipefail

MARKER="/Users/manueljurado/master_project/pipeline/research_results/20261207-protocol-audit"
SSH=(ssh -o ControlPath="${HOME}/.ssh/cm/fsb22106" fsb22106@login.hpc.strath.ac.uk)

echo "watch_start $(date -Is)"

while true; do
  out="$("${SSH[@]}" bash -s <<'REMOTE' || echo SSH_FAIL
set +e
cd /users/fsb22106/manuel-project
n=$(find simulator/data/moabb/NEMAR/nm000338/sourcedata -type f -name 'sess*_subj*_EEG_MI.mat' 2>/dev/null | wc -l | tr -d ' ')
echo "MATS=$n"
if [ -f pipeline/research_results/20261207-protocol-audit/FSB_LEE_DOWNLOAD_DONE ]; then
  echo DONE_FLAG
  cat pipeline/research_results/20261207-protocol-audit/FSB_LEE_DOWNLOAD_DONE
fi
tail -5 logs/lee_download.log 2>/dev/null
if ! pgrep -af 'Lee2019|lee_download|moabb' 2>/dev/null | head -3; then
  echo NO_DL_PROC
fi
mmlsquota -u fsb22106 2>/dev/null | awk '/gpfs.*USR/{print "USED_KB",$4,"SOFT",$5}'
REMOTE
)"
  echo "$(date -Is) $out"

  if echo "$out" | grep -q 'DONE_FLAG'; then
    break
  fi
  if echo "$out" | grep -qE 'MATS=108([[:space:]]|$)'; then
    break
  fi

  mats="$(echo "$out" | sed -n 's/.*MATS=\([0-9][0-9]*\).*/\1/p' | head -1)"
  mats="${mats:-0}"
  if echo "$out" | grep -q 'NO_DL_PROC' && [ "$mats" -lt 108 ]; then
    echo "download_maybe_dead mats=$mats — recheck in 45s"
    sleep 45
    out2="$("${SSH[@]}" bash -s <<'REMOTE2' || true
cd /users/fsb22106/manuel-project
pgrep -af 'Lee2019|uv run python|download' | head -8
find simulator/data/moabb/NEMAR/nm000338/sourcedata -type f -name 'sess*_subj*_EEG_MI.mat' 2>/dev/null | wc -l
tail -30 logs/lee_download.log
REMOTE2
)"
    echo "$out2"
    n2="$(echo "$out2" | grep -E '^[0-9]+$' | head -1)"
    n2="${n2:-0}"
    if [ "$n2" -ge 108 ]; then
      break
    fi
    if echo "$out2" | grep -q 'LEE_DOWNLOAD_OK'; then
      break
    fi
    if ! echo "$out2" | grep -qE 'Lee2019|lee\.download|Downloading|uv run'; then
      echo FAIL_DOWNLOAD
      exit 1
    fi
  fi
  sleep 120
done

echo "download_ok $(date -u +%Y-%m-%dT%H:%M:%SZ)"
"${SSH[@]}" bash -s <<'REMOTE_FLAG'
cd /users/fsb22106/manuel-project
n=$(find simulator/data/moabb/NEMAR/nm000338/sourcedata -type f -name 'sess*_subj*_EEG_MI.mat' | wc -l | tr -d ' ')
echo "mats=$n"
date -u +%Y-%m-%dT%H:%M:%SZ > pipeline/research_results/20261207-protocol-audit/FSB_LEE_DOWNLOAD_DONE
echo "mats=$n" >> pipeline/research_results/20261207-protocol-audit/FSB_LEE_DOWNLOAD_DONE
REMOTE_FLAG

job="$("${SSH[@]}" 'cd /users/fsb22106/manuel-project/pipeline && sbatch scripts/slurm_lee_e02_p01.sbatch')"
echo "$job"
jid="$(echo "$job" | awk '{print $NF}')"
echo "JOB=$jid"
echo "$jid" > "$MARKER/FSB_LEE_JOBID"
date -Is > "$MARKER/FSB_LEE_DOWNLOAD_DONE"
echo "mats=108 remote_job=$jid" >> "$MARKER/FSB_LEE_DOWNLOAD_DONE"

while true; do
  st="$("${SSH[@]}" bash -s <<REMOTE_JOB
jid=$jid
squeue -j "\$jid" -h -o '%T %M %R' 2>/dev/null || true
sacct -j "\$jid" --format=JobID,State,ExitCode,Elapsed -n -P 2>/dev/null | head -5
tail -20 "/users/fsb22106/manuel-project/pipeline/batch-results/slurm-lee-e02-p01-\${jid}.out" 2>/dev/null || true
REMOTE_JOB
)"
  echo "$(date -Is) $st"
  if echo "$st" | grep -qE "${jid}\|COMPLETED|${jid}\\.batch\\|COMPLETED"; then
    echo FSB_LEE_E02_P01_DONE
    "${SSH[@]}" bash -s <<REMOTE_DONE
jid=$jid
tail -50 "/users/fsb22106/manuel-project/pipeline/batch-results/slurm-lee-e02-p01-\${jid}.out"
echo ===CSV===
cat /users/fsb22106/manuel-project/pipeline/research_results/20261207-protocol-audit/E02/lee_m8f_p01-comparison.csv 2>/dev/null || true
REMOTE_DONE
    date -Is > "$MARKER/FSB_LEE_E02_P01_DONE"
    break
  fi
  if echo "$st" | grep -qE "${jid}\\|(FAILED|CANCELLED|TIMEOUT|NODE_FAIL)|${jid}\\.batch\\|(FAILED|CANCELLED|TIMEOUT)"; then
    echo FSB_LEE_E02_P01_FAILED
    "${SSH[@]}" bash -s <<REMOTE_FAIL
jid=$jid
tail -100 "/users/fsb22106/manuel-project/pipeline/batch-results/slurm-lee-e02-p01-\${jid}.err"
tail -100 "/users/fsb22106/manuel-project/pipeline/batch-results/slurm-lee-e02-p01-\${jid}.out"
REMOTE_FAIL
    exit 1
  fi
  sleep 60
done

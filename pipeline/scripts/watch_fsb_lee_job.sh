#!/usr/bin/env bash
# Wait for an already-submitted FSB lee-e02-p01 Slurm job.
set -euo pipefail

jid="${1:?job id required}"
MARKER="/Users/manueljurado/master_project/pipeline/research_results/20261207-protocol-audit"
SSH=(ssh -o ControlPath="${HOME}/.ssh/cm/fsb22106" fsb22106@login.hpc.strath.ac.uk)

echo "watch_job_start jid=$jid"
echo "$jid" > "$MARKER/FSB_LEE_JOBID"

while true; do
  st="$("${SSH[@]}" bash -s <<REMOTE
jid=$jid
squeue -j "\$jid" -h -o '%T %M %R' 2>/dev/null || true
sacct -j "\$jid" --format=JobID,State,ExitCode,Elapsed -n -P 2>/dev/null | head -5
tail -20 "/users/fsb22106/manuel-project/pipeline/batch-results/slurm-lee-e02-p01-\${jid}.out" 2>/dev/null || true
REMOTE
)"
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $st"
  if echo "$st" | grep -qE "${jid}\|COMPLETED|${jid}\\.batch\\|COMPLETED"; then
    echo FSB_LEE_E02_P01_DONE
    "${SSH[@]}" bash -s <<REMOTE_DONE
jid=$jid
tail -50 "/users/fsb22106/manuel-project/pipeline/batch-results/slurm-lee-e02-p01-\${jid}.out"
echo ===CSV===
cat /users/fsb22106/manuel-project/pipeline/research_results/20261207-protocol-audit/E02/lee_m8f_p01-comparison.csv 2>/dev/null || true
REMOTE_DONE
    date -u +%Y-%m-%dT%H:%M:%SZ > "$MARKER/FSB_LEE_E02_P01_DONE"
    exit 0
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

#!/bin/bash
# Replay (and chart mode, for comparison) time by sentence length on Redwoods dev, for a question about replay's
# complexity: per-sentence step times (orca_parse.py records them since e53d050). One GPU, one process, on a quiet
# machine (waits for load < 2). Run on flash in ~/orca after syncing scripts/ and orca/ from main.
cd ${WORKDIR:-$HOME/orca}
until [ "$(awk '{print int($1)}' /proc/loadavg)" -lt 2 ]; do sleep 60; done
export CUDA_VISIBLE_DEVICES=${GPU:-0} HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export ORCA_ACE=${ORCA_ACE:-$HOME/orca/tools/ace}
L=logs/length-time.log; echo "start $(date) load $(cat /proc/loadavg)" >> $L
for m in replay chart; do
  .venv/bin/python scripts/orca_parse.py --tagger data/models/tagger-2025bothsurf-debertav3large --eval data/profiles-2025/dev \
    --gold data/encoded-2025-bothall-surface/dev.jsonl --mode $m --out analysis/mrs/dev-length-time-$m.json >> $L 2>&1
  echo "$m done $(date) load $(cat /proc/loadavg)" >> $L
done
echo "all done $(date)" >> $L

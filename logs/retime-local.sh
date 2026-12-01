#!/bin/bash
# Walkthrough speeds on the local ERG (1 Dec): the O114 plain timing runs (replay, fallback, chart; no --all-mrs, GPU 1)
# and the O76 several-cores run (4 processes, 2 per GPU), current main, quiet kesha, one job at a time.
cd /mnt/kesha/orca
export HF_HUB_OFFLINE=1
L=logs/retime-local.log; echo "start $(date) load $(cat /proc/loadavg)" >> $L
A="--tagger data/models/tagger-2025bothsurf-debertav3large --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl"
for m in replay fallback chart; do
  CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/orca_parse.py $A --mode $m --save-mrs --out analysis/mrs/dev-retime-local-plain-$m.json >> $L 2>&1
  echo "$m done $(date) load $(cat /proc/loadavg)" >> $L
done
for k in 0 1 2 3; do
  CUDA_VISIBLE_DEVICES=$((k % 2)) .venv/bin/python scripts/orca_parse.py $A --mode replay --shard $k/4 --out analysis/mrs/dev-local-cores-shard$k.json > logs/retime-local-cores-shard$k.log 2>&1 &
done
wait
echo "cores done $(date) load $(cat /proc/loadavg)" >> $L
echo "RETIME LOCAL DONE $(date)" >> $L

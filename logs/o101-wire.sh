#!/bin/bash
# O101: replay on Redwoods dev with Orca's own token chart (--preprocess native) and with ACE's, same code, GPU 1, one at a time
cd /mnt/kesha/orca/.claude/worktrees/agent-ad23426bf72a56155
export HF_HUB_OFFLINE=1
PY=/mnt/kesha/orca/.venv/bin/python
A="--tagger data/models/tagger-2025bothsurf-debertav3large --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --mode replay --save-mrs"
L=logs/o101/wire.log
for p in native ace; do
  echo "$p start $(date) load $(cat /proc/loadavg)" >> $L
  CUDA_VISIBLE_DEVICES=1 nice -n 10 $PY scripts/orca_parse.py $A --preprocess $p --out analysis/native-preprocessing/dev-replay-$p.json > logs/o101/dev-$p.log 2>&1
  echo "$p done $(date) load $(cat /proc/loadavg)" >> $L
done

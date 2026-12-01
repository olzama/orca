#!/bin/bash
# O101: the native run again after the ACE run (the first native run overlapped the test suite), for a fair timing
cd /mnt/kesha/orca/.claude/worktrees/agent-ad23426bf72a56155
export HF_HUB_OFFLINE=1
PY=/mnt/kesha/orca/.venv/bin/python
A="--tagger data/models/tagger-2025bothsurf-debertav3large --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --mode replay --save-mrs"
L=logs/o101/wire.log
while pgrep -f "o101-wire.sh" > /dev/null; do sleep 20; done
echo "native2 start $(date) load $(cat /proc/loadavg)" >> $L
CUDA_VISIBLE_DEVICES=1 nice -n 10 $PY scripts/orca_parse.py $A --preprocess native --out analysis/native-preprocessing/dev-replay-native2.json > logs/o101/dev-native2.log 2>&1
echo "native2 done $(date) load $(cat /proc/loadavg)" >> $L

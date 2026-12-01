#!/bin/bash
# O101: native preprocessing without ACE's unifier quirk (--clean-token-mapping), after the other runs
cd /mnt/kesha/orca/.claude/worktrees/agent-ad23426bf72a56155
export HF_HUB_OFFLINE=1
PY=/mnt/kesha/orca/.venv/bin/python
A="--tagger data/models/tagger-2025bothsurf-debertav3large --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --mode replay --save-mrs"
L=logs/o101/wire.log
while ! grep -q "native2 done" $L; do sleep 20; done
echo "clean start $(date) load $(cat /proc/loadavg)" >> $L
CUDA_VISIBLE_DEVICES=1 nice -n 10 $PY scripts/orca_parse.py $A --preprocess native --clean-token-mapping --out analysis/native-preprocessing/dev-replay-native-clean.json > logs/o101/dev-native-clean.log 2>&1
echo "clean done $(date) load $(cat /proc/loadavg)" >> $L

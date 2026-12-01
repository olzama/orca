#!/bin/bash
# Walkthrough: generated round 3 speed on the local ERG (1 Dec), replay and chart, quiet machine, GPU 1, plain runs (no --all-mrs);
# dev speeds of the same session: logs/retime-local.sh (replaces the loaded-machine timings of 24 Nov).
cd /mnt/kesha/orca
export HF_HUB_OFFLINE=1
L=logs/retime-local.log; D=data/generated/round3
for m in replay chart; do
  CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/orca_parse.py --tagger data/models/tagger-2025bothsurf-debertav3large --eval $D/profiles --gold $D/train.jsonl --mode $m --save-mrs --out analysis/mrs/gen-round3-retime-local-plain-$m.json >> $L 2>&1
  echo "gen round3 $m done $(date) load $(cat /proc/loadavg)" >> $L
done
echo "RETIME LOCAL GEN DONE $(date)" >> $L

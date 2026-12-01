#!/bin/bash
# O73: end-to-end speed of the seven-tagger average (headline + seed 2 + five folds) on Redwoods dev, local ERG, current main,
# same conventions as logs/retime-local.sh (plain timing runs, GPU 1, quiet machine, one job at a time). Extra taggers in fp16.
cd /mnt/kesha/orca
export HF_HUB_OFFLINE=1
L=logs/o73-ens-speed.log
quiet() { n=0; while [ $n -lt 5 ]; do if [ "$(awk '{print ($1 < 2)}' /proc/loadavg)" = 1 ]; then n=$((n+1)); else n=0; fi; sleep 60; done; }
M=data/models/tagger-2025bothsurf-debertav3large
E="$M-seed2 $M-cv0 $M-cv1 $M-cv2 $M-cv3 $M-cv4"
A="--tagger $M --ensemble $E --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl"
echo "waiting for a quiet machine $(date)" >> $L
for m in replay chart; do
  quiet; echo "$m start $(date) load $(cat /proc/loadavg)" >> $L
  CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/orca_parse.py $A --mode $m --save-mrs --out analysis/ensemble/dev-ens7-endtoend-$m.json >> logs/o73-ens-$m.log 2>&1
  echo "$m done $(date) load $(cat /proc/loadavg)" >> $L
done
echo "O73 ENS SPEED DONE $(date)" >> $L

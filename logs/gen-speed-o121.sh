#!/bin/bash
# O121 follow-up: generated round 3 timed with the derived POS tags (raw-text default), replay and chart mode,
# one GPU and one CPU core on a quiet machine (mafalda), plain runs (no --save-mrs), local ERG image.
cd $HOME/orca
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=0 ORCA_ACE=${ORCA_ACE:-$HOME/orca/tools/ace}
G=data/generated/round3; M=data/models/tagger-2025bothsurf-debertav3large; L=logs/gen-speed-o121.log; mkdir -p logs analysis/mrs; : > $L
for MODE in replay chart; do
  echo "$MODE start $(date +%T) $(uptime | sed 's/.*load/load/')" >> $L
  taskset -c 2 .venv/bin/python scripts/orca_parse.py --tagger $M --eval $G/profiles-o121 --gold $G/train.jsonl --mode $MODE \
      --pos-tags consistent --tag-from-supertagger retry --out analysis/mrs/gen-round3-speed-o121-$MODE.json > logs/gen-speed-o121-$MODE.out 2>&1
  echo "$MODE end $(date +%T) $(uptime | sed 's/.*load/load/') rc $?" >> $L
done
echo DONE >> $L

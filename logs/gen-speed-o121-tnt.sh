#!/bin/bash
# Control for gen-speed-o121.sh on the same machine: round 3 with TnT's tags (the profiles ACE parsed), as on 1 Dec.
cd $HOME/orca
until grep -q DONE logs/gen-speed-o121.log; do sleep 30; done
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=0 ORCA_ACE=${ORCA_ACE:-$HOME/orca/tools/ace}
G=data/generated/round3; M=data/models/tagger-2025bothsurf-debertav3large; L=logs/gen-speed-o121-tnt.log; : > $L
for MODE in replay chart; do
  echo "$MODE start $(date +%T) $(uptime | sed 's/.*load/load/')" >> $L
  taskset -c 2 .venv/bin/python scripts/orca_parse.py --tagger $M --eval $G/profiles --gold $G/train.jsonl --mode $MODE \
      --out analysis/mrs/gen-round3-speed-tnt-$MODE.json > logs/gen-speed-o121-tnt-$MODE.out 2>&1
  echo "$MODE end $(date +%T) $(uptime | sed 's/.*load/load/') rc $?" >> $L
done
echo DONE >> $L

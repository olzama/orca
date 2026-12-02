#!/bin/bash
# O121 follow-up (2 Dec, code reverted after this run: no gain): derived POS tags reusing the first REPP and TnT pass (one-sentence memo); replay and chart on
# generated round 3, same machine and settings as gen-speed-o121.sh, to compare speed and check identical results.
cd $HOME/orca
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=0 ORCA_ACE=${ORCA_ACE:-$HOME/orca/tools/ace}
G=data/generated/round3; M=data/models/tagger-2025bothsurf-debertav3large; L=logs/gen-speed-o121-memo.log; : > $L
for MODE in replay chart; do
  echo "$MODE start $(date +%T) $(uptime | sed 's/.*load/load/')" >> $L
  taskset -c 2 .venv/bin/python scripts/orca_parse.py --tagger $M --eval $G/profiles-o121 --gold $G/train.jsonl --mode $MODE \
      --pos-tags consistent --tag-from-supertagger retry --out analysis/mrs/gen-round3-speed-o121memo-$MODE.json > logs/gen-speed-o121memo-$MODE.out 2>&1
  echo "$MODE end $(date +%T) rc $?" >> $L
done
echo DONE >> $L

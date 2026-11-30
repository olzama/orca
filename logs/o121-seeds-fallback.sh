#!/bin/bash
# O121 follow-up, for the walkthrough's seed table: the three headline seeds (kesha's model copies), replay with the
# word fallback on (default) and off, --all-mrs for "gold among accepted"; mortimer, ~/orca-o121 (current code with
# the ordered-spellings fix, local ERG).
cd ~/orca-o121
export LC_ALL=C.UTF-8 ORCA_ACE=$HOME/orca/tools/ace/ace HF_HUB_OFFLINE=1
R=runs/seeds-fallback; mkdir -p $R
M=data/models/tagger-2025bothsurf-debertav3large
g=0
for s in 1 2 3; do
  T=$M; [ $s != 1 ] && T=$M-seed$s
  for fb in on off; do
    opt=""; [ $fb = off ] && opt="--no-word-fallback"
    for k in 0 1 2; do
      CUDA_VISIBLE_DEVICES=$((g % 3)) nice -n 19 .venv/bin/python scripts/orca_parse.py --tagger $T --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --save-mrs --all-mrs --out $R/dev-seed$s-fb$fb-$k.json --shard $k/3 $opt > $R/dev-seed$s-fb$fb-$k.log 2>&1 &
      g=$((g + 1))
    done
  done
done
wait
echo "SEEDS DONE $(date)" >> $R/done.log

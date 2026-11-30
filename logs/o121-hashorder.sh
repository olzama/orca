#!/bin/bash
# O121 follow-up: is Orca's output independent of Python's string hashing? The headline tagger, default settings,
# on Redwoods dev and the unseen news sample, under three PYTHONHASHSEED values (mortimer, ~/orca-o121 with the
# branch's code and the local ERG). Compared with each other and with the O119 runs.
cd ~/orca-o121
export LC_ALL=C.UTF-8 ORCA_ACE=$HOME/orca/tools/ace/ace HF_HUB_OFFLINE=1
R=runs/${1:-hashorder}; mkdir -p $R
g=0
for h in 11 22 33; do
  for k in 0 1 2; do
    PYTHONHASHSEED=$h CUDA_VISIBLE_DEVICES=$((g % 3)) nice -n 19 .venv/bin/python scripts/orca_parse.py --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --save-mrs --out $R/dev-h$h-$k.json --shard $k/3 > $R/dev-h$h-$k.log 2>&1 &
    g=$((g + 1))
  done
  PYTHONHASHSEED=$h CUDA_VISIBLE_DEVICES=$((g % 3)) nice -n 19 .venv/bin/python scripts/corpus_modes.py run --out analysis/corpus-modes-unseen --mode replay --suffix=-${1:-hashorder}-h$h > $R/news-h$h.log 2>&1 &
  g=$((g + 1))
done
wait
echo "HASHORDER DONE $(date)" >> $R/done.log

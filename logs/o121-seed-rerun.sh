#!/bin/bash
# O121: a seed again on dev and news, with and without retry (usage: o121-seed-rerun.sh 2|3). Seed 2: its
# labels.json on mortimer lacked the "forms": "surface" flag that kesha's copy has, so Orca gave the tagger
# normalized forms. Seed 3: mortimer had the unfinished training run (5 epochs); now kesha's finished model.
cd ~/orca-o121
export LC_ALL=C.UTF-8 ORCA_ACE=$HOME/orca/tools/ace/ace HF_HUB_OFFLINE=1
S=${1:?seed}
R=runs/seed${S}fix; mkdir -p $R
T=data/models/tagger-2025bothsurf-debertav3large-seed$S
for m in off retry; do
  opt=""; [ $m = retry ] && opt="--tag-from-supertagger retry"
  for k in 0 1 2; do
    CUDA_VISIBLE_DEVICES=$k nice -n 19 .venv/bin/python scripts/orca_parse.py --tagger $T --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --save-mrs --out $R/dev-$m-$k.json --shard $k/3 $opt > $R/dev-$m-$k.log 2>&1 &
  done
  CUDA_VISIBLE_DEVICES=2 nice -n 19 .venv/bin/python scripts/corpus_modes.py run --out analysis/corpus-modes-unseen --mode replay --tagger $T --suffix=-o121s${S}fix-$m $opt > $R/news-$m.log 2>&1 &
done
wait
echo "SEED$S DONE $(date)" >> $R/done.log

#!/bin/bash
# O121 part 1 (mortimer, ~/orca-o121 = current code and local ERG): retry mode (--tag-from-supertagger retry)
# against no option, on two more tagger seeds (dev, news) and the three generated sets (headline), plus the headline
# on dev and news as a paired reference.
cd ~/orca-o121
export LC_ALL=C.UTF-8 ORCA_ACE=$HOME/orca/tools/ace/ace HF_HUB_OFFLINE=1
R=runs/part1; mkdir -p $R
M=data/models
jobs=$R/jobs.txt; : > $jobs
n=0
add() { echo "CUDA_VISIBLE_DEVICES=$((n % 3)) nice -n 19 .venv/bin/python $*" >> $jobs; n=$((n+1)); }
for t in 2025bothsurf-debertav3large 2025bothsurf-debertav3large-seed2 2025bothsurf-debertav3large-seed3; do
  for m in off retry; do
    opt=""; [ $m = retry ] && opt="--tag-from-supertagger retry"
    for k in 0 1 2; do
      add "scripts/orca_parse.py --tagger $M/tagger-$t --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --save-mrs --out $R/dev-$t-$m-$k.json --shard $k/3 $opt > $R/dev-$t-$m-$k.log 2>&1"
    done
  done
done
for g in pilot1 round2 round3; do
  for m in off retry; do
    opt=""; [ $m = retry ] && opt="--tag-from-supertagger retry"
    for k in 0 1 2; do
      add "scripts/orca_parse.py --tagger $M/tagger-2025bothsurf-debertav3large --eval data/generated/$g/profiles --gold data/generated/$g/train.jsonl --save-mrs --out $R/gen-$g-$m-$k.json --shard $k/3 $opt > $R/gen-$g-$m-$k.log 2>&1"
    done
  done
done
for t in 2025bothsurf-debertav3large 2025bothsurf-debertav3large-seed2; do
  for m in off retry; do
    opt=""; [ $m = retry ] && opt="--tag-from-supertagger retry"
    add "scripts/corpus_modes.py run --out analysis/corpus-modes-unseen --mode replay --tagger $M/tagger-$t --suffix=-o121p1-$t-$m $opt > $R/news-$t-$m.log 2>&1"
  done
done
xargs -P 22 -I{} bash -c '{}' < $jobs
echo "PART1 DONE $(date)" >> $R/done.log

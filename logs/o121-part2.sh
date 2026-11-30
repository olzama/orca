#!/bin/bash
# O121 step 2 (mortimer, ~/orca-o121): POS tags from the supertagger (orca/postag.py).
#  a) Orca replay with --pos-tags consistent|full (with and without retry) on Redwoods dev and the unseen news sample;
#     the runs without --pos-tags are part 1's (logs/o121-part1.sh).
#  (and part 1's generated-set runs, which first failed for want of the gold files)
#  b) ACE given the tags as YY input (scripts/pos_from_supertagger.py): TnT's tags (control), consistent, full,
#     and the oracle variants (tags from the gold lexical types) on dev.
cd ~/orca-o121
export LC_ALL=C.UTF-8 ORCA_ACE=$HOME/orca/tools/ace/ace HF_HUB_OFFLINE=1
R=runs/part2; mkdir -p $R
P=".venv/bin/python"
T=data/pos-from-supertagger/table.json
jobs=$R/jobs.txt; : > $jobs
n=0
add() { echo "CUDA_VISIBLE_DEVICES=$((n % 3)) nice -n 19 $P $*" >> $jobs; n=$((n+1)); }
for m in consistent consistent-retry full; do
  opt="--pos-tags ${m%-retry}"; [ $m = consistent-retry ] && opt="$opt --tag-from-supertagger retry"
  for k in 0 1 2; do
    add "scripts/orca_parse.py --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --save-mrs --out $R/dev-$m-$k.json --shard $k/3 $opt > $R/dev-$m-$k.log 2>&1"
  done
  add "scripts/corpus_modes.py run --out analysis/corpus-modes-unseen --mode replay --suffix=-o121p2-$m $opt > $R/news-$m.log 2>&1"
done
cat runs/part1/jobs-gen.txt >> $jobs     # part 1's generated-set runs, redone after their gold files were copied
xargs -P 18 -I{} bash -c '{}' < $jobs &
# the native chart with TnT's own tags must be ACE's chart, as text
for s in dev news; do
  CUDA_VISIBLE_DEVICES=2 nice -n 19 $P analysis/tag-from-supertagger/native_identity.py $s > $R/identity-$s.log 2>&1
done &
# ACE with YY input; the derived modes parse only the sentences whose tags changed
until [ "$(wc -l < runs/pos/pred-dev.jsonl)" -ge 2062 ] && ! pgrep -f "predict --set dev" > /dev/null; do sleep 30; done
for s in dev news; do
  modes="tnt consistent full"; [ $s = dev ] && modes="$modes oracle-consistent oracle-full"
  for m in $modes; do
    $P scripts/pos_from_supertagger.py yy --pred runs/pos/pred-$s.jsonl --table $T --mode $m --out $R/yy-$s-$m.jsonl > $R/yy-$s-$m.log 2>&1
  done
  nice -n 19 $P scripts/pos_from_supertagger.py ace --yy $R/yy-$s-tnt.jsonl --out $R/ace-$s-tnt.jsonl --workers 8 > $R/ace-$s-tnt.log 2>&1
  for m in $modes; do
    [ $m = tnt ] && continue
    nice -n 19 $P scripts/pos_from_supertagger.py ace --yy $R/yy-$s-$m.jsonl --out $R/ace-$s-$m.jsonl --workers 8 --only-changed > $R/ace-$s-$m.log 2>&1
  done
done
wait
echo "PART2 DONE $(date)" >> $R/done.log

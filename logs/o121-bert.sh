#!/bin/bash
# O121: rerun of the BERT-base parts (the first run lacked the bert-base-cased weights on flash).
cd ~/orca
export LC_ALL=C.UTF-8 HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export ORCA_ACE=$HOME/orca/tools/ace ORCA_ACE_PATCHED=$PWD/third_party/ace-orca/ace
PY="nice -n 19 .venv/bin/python"; L=logs/o121-rawtext; A=analysis/mrs; M=data/models
note() { echo "$(date '+%d %T') $*" >> $L/progress.log; }
note "bert rerun start"
D=analysis/agreement-attractors-bert-o121
CUDA_VISIBLE_DEVICES=0 $PY scripts/agreement_test.py orca --out $D --tagger $M/tagger-2025bothsurf-bert --mode replay > $L/agree-bert.log 2>&1 &
g=1
for r in pilot1 round2 round3; do for i in 0 1; do
  CUDA_VISIBLE_DEVICES=$g $PY scripts/orca_parse.py --tagger $M/tagger-2025bothsurf-bert --eval data/generated/$r/profiles-o121 --gold data/generated/$r/train.jsonl \
    --save-mrs --pos-tags consistent --tag-from-supertagger retry --shard $i/2 --out $A/gen-$r-bothsurf-bert-o121-rawtext.shard$i.json > $L/gen-$r-bert-$i.log 2>&1 &
  g=$((1 - g))
done; done
wait
$PY scripts/agreement_test.py score --out $D > $L/agree-score-bert.log 2>&1
for r in pilot1 round2 round3; do b=$A/gen-$r-bothsurf-bert-o121-rawtext
  $PY analysis/tag-from-supertagger/merge_eval_shards.py data/generated/$r/train.jsonl $b.json $b.shard*.json >> $L/merge.log 2>&1
  $PY scripts/check_properties.py $b.json data/generated/$r/profiles-o121 ${b%-rawtext}-properties.json > /dev/null 2>&1
  $PY scripts/check_icons.py $b.json data/generated/$r/profiles-o121 ${b%-rawtext}-icons.json > /dev/null 2>&1
done
note "bert rerun ALL DONE"

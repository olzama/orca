#!/bin/bash
# O119: rerun every walkthrough table on the local ERG (2025 plus Orca's accepted lexical entries), same defaults.
# (lexical filtering, word fallback, chart lexical filtering). Outputs carry -o119; the page switches to them afterwards.
# Two GPU lanes in parallel (accuracy only); speeds come from a quiet pass at the end (o119-speed.sh).
cd /mnt/kesha/orca
export HF_HUB_OFFLINE=1
PY=.venv/bin/python; M=data/models; P=data/profiles-2025/dev; G=data/encoded-2025-bothall-surface/dev.jsonl; A=analysis/mrs
L=logs/o119; mkdir -p $L
ev() {  # ev GPU TAGGER OUT [extra args]
  local gpu=$1 tagger=$2 out=$3; shift 3
  [ -s $out ] && { echo "skip $out"; return; }
  echo "$(date +%T) start $out"
  CUDA_VISIBLE_DEVICES=$gpu $PY scripts/orca_parse.py --tagger $tagger --eval ${EVAL:-$P} --gold ${GOLD:-$G} --save-mrs "$@" --out $out > $L/$(basename $out .json).log 2>&1
  echo "$(date +%T) done $out $(python3 -c "import json;c=json.load(open('$out'))['counts'];print(c['same MRS'],c['with MRS'])" 2>&1)"
}
lane1() {   # chart mode, generated sentences, corpus, agreement
  for cut in 0.01 0.0001; do ev 1 $M/tagger-2025bothsurf-debertav3large $A/dev-2025bothsurf-debertav3large-rawtext-chart-$cut-o119.json --mode chart --chart-min-prob $cut; done
  ev 1 $M/tagger-2025bothsurf-debertav2xlarge $A/dev-2025bothsurf-debertav2xlarge-rawtext-o119.json --all-mrs
  ev 1 $M/tagger-2025bothsurf-debertav2xlarge $A/dev-2025bothsurf-debertav2xlarge-rawtext-chart-0.001-o119.json --mode chart
  ev 1 $M/tagger-2025bothgen12surf-debertav3large $A/dev-2025bothsurf-debertav3large-gen12-rawtext-o119.json --all-mrs
  for R in pilot1 round2 round3; do
    D=data/generated/$R
    EVAL=$D/profiles GOLD=$D/train.jsonl ev 1 $M/tagger-2025bothsurf-debertav3large $A/gen-$R-bothsurf-debertav3large-o119-rawtext.json
    EVAL=$D/profiles GOLD=$D/train.jsonl ev 1 $M/tagger-2025bothsurf-debertav3large $A/gen-$R-bothsurf-debertav3large-chart-o119-rawtext.json --mode chart
    EVAL=$D/profiles GOLD=$D/train.jsonl ev 1 $M/tagger-2025bothsurf-bert $A/gen-$R-bothsurf-bert-o119-rawtext.json
  done
  EVAL=data/generated/round3/profiles GOLD=data/generated/round3/train.jsonl ev 1 $M/tagger-2025bothgen12surf-debertav3large $A/gen-round3-bothsurf-debertav3large-gen12-o119-rawtext.json
  O=analysis/corpus-modes-unseen
  for m in chart fallback; do
    [ -s $O/run-$m-o119.json ] || CUDA_VISIBLE_DEVICES=1 $PY scripts/corpus_modes.py run --out $O --mode $m --suffix=-o119 > $L/corpus-$m.log 2>&1
    echo "$(date +%T) done corpus $m"
  done
  [ -s $O/run-replay-o119.json ] || CUDA_VISIBLE_DEVICES=1 $PY scripts/corpus_modes.py run --out $O --mode replay --suffix=-o119 > $L/corpus-replay.log 2>&1
  $PY scripts/corpus_modes.py score --out $O --suffix=-o119 > $L/corpus-score.log 2>&1
  for m in replay chart; do
    D=analysis/agreement-attractors-debertav3large-$m-o119; mkdir -p $D
    cp -n analysis/agreement-attractors-debertav3large-$m/items.jsonl analysis/agreement-attractors-debertav3large-$m/ace.jsonl $D/
    [ -s $D/orca.jsonl ] || CUDA_VISIBLE_DEVICES=1 $PY scripts/agreement_test.py orca --out $D --tagger $M/tagger-2025bothsurf-debertav3large --mode $m > $D/orca.log 2>&1
    $PY scripts/agreement_test.py score --out $D > $D/score.log 2>&1
    echo "$(date +%T) done agreement $m"
  done
  echo "LANE1 DONE $(date)"
}
lane0() {   # other encoders and BERT comparisons
  for K in bert xlmrlarge robertalarge; do ev 0 $M/tagger-2025bothsurf-$K $A/dev-2025bothsurf-$K-rawtext-o119.json --all-mrs; done
  for K in bertbase debertav3large robertalarge xlmrlarge; do ev 0 $M/tagger-2025surf-$K $A/dev-2025surf-$K-rawtext-o119.json; done
  ev 0 $M/tagger-2025bothhalfsurf-bert $A/dev-2025bothhalfsurf-rawtext-o119.json
  ev 0 $M/tagger-2025bothall-bert $A/dev-2025bothall-rawtext-o119.json
  D=analysis/agreement-attractors-bert-o119; mkdir -p $D
  cp -n analysis/agreement-attractors/items.jsonl analysis/agreement-attractors/ace.jsonl $D/ 2>/dev/null
  [ -s $D/orca.jsonl ] || CUDA_VISIBLE_DEVICES=0 $PY scripts/agreement_test.py orca --out $D --tagger $M/tagger-2025bothsurf-bert --mode replay > $D/orca.log 2>&1
  $PY scripts/agreement_test.py score --out $D > $D/score.log 2>&1
  echo "LANE0 DONE $(date)"
}
lane1 > $L/lane1.log 2>&1 &
lane0 > $L/lane0.log 2>&1 &
wait
# properties and ICONS of the new runs (CPU)
for f in $A/dev-2025bothsurf-bert-rawtext-o119.json $A/dev-2025bothsurf-debertav3large-gen12-rawtext-o119.json; do
  $PY scripts/check_properties.py $f $P ${f%-rawtext-o119.json}-o119-properties.json > /dev/null 2>&1
done
for R in pilot1 round2 round3; do
  for k in debertav3large debertav3large-chart bert; do
    f=$A/gen-$R-bothsurf-$k-o119-rawtext.json
    $PY scripts/check_properties.py $f data/generated/$R/profiles ${f%-rawtext.json}-properties.json > /dev/null 2>&1
    $PY scripts/check_icons.py $f data/generated/$R/profiles ${f%-rawtext.json}-icons.json > /dev/null 2>&1
  done
done
echo "O119 GPU PHASE DONE $(date)" >> $L/lane1.log

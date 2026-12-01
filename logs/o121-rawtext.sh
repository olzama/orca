#!/bin/bash
# O121, decided 1 Dec: raw text is parsed with POS tags derived from the supertagger (consistent) and the retry for
# generic entries; ACE, where it is the reference or the baseline on raw text, gets the same tags as YY input
# (tags derived from the headline tagger's first labels on TnT's chart, scripts/pos_from_supertagger.py).
# Reruns every raw-text table of the walkthrough: the corpus modes (held-out novels, unseen news), the generated
# rounds (headline, BERT-base, chart mode, the gen12 tagger on round 3) and the agreement stimuli.
# Where: WORKDIR (a checkout with data/ in place), GPUS (the GPUs jobs take in turn; empty = CPU), MAXJOBS parallel
# jobs, MARGIN GB left free, ACEW x ACEMEM for ACE (one ACE run at a time), SHARDS per generated run. 1 Dec: started
# on kesha (GPUS=1 MAXJOBS=1 ACEW=4 ACEMEM=5000: the predictions and half of the news ACE run), finished on flash:
#   WORKDIR=~/orca GPUS='0 1' MAXJOBS=8 MARGIN=12 ACEW=12 ACEMEM=5000 SHARDS=2, niced.
# Outputs carry -o121; the judges run on kesha afterwards (logs/o121-rawtext-judge.sh).
cd ${WORKDIR:-$HOME/orca-o121d}
export LC_ALL=C.UTF-8 HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
read -ra GPUL <<< "${GPUS:-}"; JOBN=0
export CUDA_VISIBLE_DEVICES=${GPUL[0]:-}
export ORCA_ACE=${ORCA_ACE:-$HOME/orca/tools/ace/ace} ORCA_ACE_PATCHED=$PWD/third_party/ace-orca/ace
ACEW=${ACEW:-6}; ACEMEM=${ACEMEM:-6000}
PY="nice -n 19 .venv/bin/python"; T=data/pos-from-supertagger/table.json
L=logs/o121-rawtext; P=runs/o121-pos; A=analysis/mrs; M=data/models
mkdir -p $L $P
MAXJOBS=${MAXJOBS:-12}; MARGIN=${MARGIN:-40}   # GB left free for other users of the machine
note() { echo "$(date '+%d %T') $*" >> $L/progress.log; }
avail() { awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo; }
run() {  # run NEED_GB NAME COMMAND...: in the background, once fewer than MAXJOBS run and NEED_GB are free
  local need=$1 name=$2; shift 2
  while [ "$(jobs -rp | wc -l)" -ge $MAXJOBS ] || [ "$(avail)" -lt $((need + MARGIN)) ]; do sleep 20; done
  local g=; [ ${#GPUL[@]} -gt 0 ] && g=${GPUL[$((JOBN % ${#GPUL[@]}))]}; JOBN=$((JOBN + 1))
  note "start $name (GPU ${g:-none})"
  ( CUDA_VISIBLE_DEVICES=$g "$@" > $L/$name.log 2>&1; note "done $name ($?)" ) &
  sleep 30     # let it allocate before the next memory check
}

# 1. the supertagger's first labels on TnT's chart, for the YY input
SETS="novels:analysis/corpus-modes-novels news:analysis/corpus-modes-unseen pilot1:gen:pilot1 round2:gen:round2 round3:gen:round3 agree:analysis/agreement-attractors/items.jsonl"
for x in $SETS; do n=${x%%:*}; s=${x#*:}
  [ -s $P/pred-$n.jsonl ] || run 5 pred-$n $PY scripts/pos_from_supertagger.py predict --set $s --out $P/pred-$n.jsonl
done
wait
# 2. ACE with the derived tags (YY input), first reading, on the current local ERG
for x in $SETS; do n=${x%%:*}
  $PY scripts/pos_from_supertagger.py yy --pred $P/pred-$n.jsonl --table $T --mode consistent --out $P/yy-$n.jsonl > $L/yy-$n.log 2>&1
done
# corpus samples and agreement stimuli: every sentence (the new reference, on the current grammar);
# generated rounds: only the sentences whose tags change (the others keep ACE's parse, as the tags are the same)
ace() { note "start ace-$1"; $PY scripts/pos_from_supertagger.py ace --yy $P/yy-$1.jsonl --out $P/ace-$1.jsonl --workers $ACEW --timeout 60 "${@:2}" > $L/ace-$1.log 2>&1; note "done ace-$1"; }
for n in news novels; do ace $n --memory $ACEMEM; done
ace agree --memory 3000
for r in pilot1 round2 round3; do ace $r --memory $ACEMEM --only-changed; done
cp $P/ace-novels.jsonl analysis/corpus-modes-novels/reference-o121.jsonl
cp $P/ace-news.jsonl analysis/corpus-modes-unseen/reference-o121.jsonl
for r in pilot1 round2 round3; do
  $PY scripts/pos_from_supertagger.py swap --profiles data/generated/$r/profiles --ace $P/ace-$r.jsonl --out data/generated/$r/profiles-o121 > $L/swap-$r.log 2>&1
done
note "references ready"

# 3. Orca on raw text with the derived tags
for d in novels unseen; do O=analysis/corpus-modes-$d
  for m in replay fallback chart; do
    [ -s $O/run-$m-o121.json ] || run 6 corpus-$d-$m $PY scripts/corpus_modes.py run --out $O --mode $m --suffix=-o121 --reference $O/reference-o121.jsonl
  done
done
for k in bert debertav3large-replay debertav3large-chart; do D=analysis/agreement-attractors-$k-o121; mkdir -p $D
  cp analysis/agreement-attractors/items.jsonl $D/; cp $P/ace-agree.jsonl $D/ace.jsonl
  tg=$M/tagger-2025bothsurf-debertav3large; [ $k = bert ] && tg=$M/tagger-2025bothsurf-bert
  md=${k#debertav3large-}; [ $k = bert ] && md=replay
  [ -s $D/orca.jsonl ] || run 6 agree-$k $PY scripts/agreement_test.py orca --out $D --tagger $tg --mode $md
done
N=${SHARDS:-3}
gen() {  # gen ROUND KEY TAGGER [args]
  local r=$1 k=$2 tg=$3; shift 3
  for i in $(seq 0 $((N - 1))); do
    out=$A/gen-$r-bothsurf-$k-o121-rawtext.shard$i.json
    [ -s $out ] || run 6 gen-$r-$k-$i $PY scripts/orca_parse.py --tagger $tg --eval data/generated/$r/profiles-o121 --gold data/generated/$r/train.jsonl \
      --save-mrs --pos-tags consistent --tag-from-supertagger retry --shard $i/$N --out $out "$@"
  done
}
for r in pilot1 round2 round3; do
  gen $r debertav3large $M/tagger-2025bothsurf-debertav3large
  gen $r debertav3large-chart $M/tagger-2025bothsurf-debertav3large --mode chart
  gen $r bert $M/tagger-2025bothsurf-bert
done
gen round3 debertav3large-gen12 $M/tagger-2025bothgen12surf-debertav3large
wait
note "runs done"

# 4. scores
for d in novels unseen; do $PY scripts/corpus_modes.py score --out analysis/corpus-modes-$d --suffix=-o121 --reference analysis/corpus-modes-$d/reference-o121.jsonl > $L/score-$d.log 2>&1; done
for k in bert debertav3large-replay debertav3large-chart; do $PY scripts/agreement_test.py score --out analysis/agreement-attractors-$k-o121 > $L/agree-score-$k.log 2>&1; done
for f in $A/gen-*-o121-rawtext.shard0.json; do
  b=${f%.shard0.json}; r=$(basename $b | cut -d- -f2)
  $PY analysis/tag-from-supertagger/merge_eval_shards.py data/generated/$r/train.jsonl $b.json $b.shard*.json >> $L/merge.log 2>&1
  $PY scripts/check_properties.py $b.json data/generated/$r/profiles-o121 ${b%-rawtext}-properties.json > /dev/null 2>&1
  $PY scripts/check_icons.py $b.json data/generated/$r/profiles-o121 ${b%-rawtext}-icons.json > /dev/null 2>&1
done
note "ALL DONE"

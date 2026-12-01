#!/bin/bash
# O121 raw-text reruns (logs/o121-rawtext.sh, on mortimer; outputs copied back): the LLM judge with the published
# settings (scripts/adjudicate.py defaults: claude-opus-5-5, batch 5, parallel 4). A pair unchanged since the -o119
# judging (same facts on both sides) keeps its verdict (scripts/judge_reuse.py); only new or changed pairs are judged.
# Corpus pairs: same selection as before (corpus_modes.py judgeitems, seed 23, at most 150), ACE's side now the parse
# with derived tags. Generated rounds: the reference is ACE's parse with derived tags (profiles-o121).
cd ${ORCA_DIR:-/mnt/kesha/orca}
PY="nice .venv/bin/python"; L=logs/o121-rawtext/judge.log; mkdir -p logs/o121-rawtext
for d in novels unseen; do O=analysis/corpus-modes-$d
  for p in fallback-ace chart-ace chart-replay; do
    A=$O/judge-$p-o121; [ -s $A/score.json ] && continue
    $PY scripts/corpus_modes.py judgeitems --out $O --pair $p --max 150 --run-suffix=-o121 --suffix=-o121 --reference $O/reference-o121.jsonl >> $L 2>&1
    if [ $d = unseen ]; then OLD=$O/judge-$p-o119; else OLD=analysis/corpus-modes/judge-${p/fallback-ace/fallback}; fi
    $PY scripts/judge_reuse.py $OLD $A >> $L 2>&1
    $PY scripts/adjudicate.py run --out $A > $A.run.log 2>&1
    $PY scripts/adjudicate.py score --out $A 2>&1 | grep -v by_id >> $L
    echo "done $A $(date)" >> $L
  done
done
one() {  # round, key
  R=$1; K=$2; G=data/generated/$R
  E=analysis/mrs/gen-$R-bothsurf-$K-o121-rawtext.json; A=analysis/adjudicate/gen-$R-$K-o121
  [ -s $A/score.json ] && return
  $PY scripts/adjudicate.py prepare --eval $E --profiles $G/profiles-o121 --sentences $G/sentences.txt --out $A 2>&1 | grep -v -i "warn\|links = \|top = " | tail -3 >> $L
  $PY scripts/judge_reuse.py analysis/adjudicate/gen-$R-$K-o119 $A >> $L 2>&1
  $PY scripts/adjudicate.py run --out $A > $A.run.log 2>&1
  $PY scripts/adjudicate.py score --out $A 2>&1 | grep -v by_id >> $L
  echo "done $A $(date)" >> $L
}
for R in pilot1 round2 round3; do
  one $R debertav3large; one $R bert; one $R debertav3large-chart
done
one round3 debertav3large-gen12
echo "O121 JUDGE DONE $(date)" >> $L

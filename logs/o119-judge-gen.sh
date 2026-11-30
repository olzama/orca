#!/bin/bash
# O119 follow-up: the LLM judge on the generated rounds, local-ERG Orca runs (analysis/mrs/gen-*-o119-rawtext.json).
# Same settings as the published gen-* runs (adjudicate.py defaults: claude-opus-5-5, batch 5, parallel 4).
# Pairs unchanged since the published run keep its verdict (scripts/judge_reuse.py); only new pairs are judged.
# Off core 7 (LKB), niced. Outputs analysis/adjudicate/gen-<round>-<key>-o119/.
cd /mnt/kesha/orca
PY="taskset -c 0-6 nice .venv/bin/python"; L=logs/o119/judge-gen.log
one() {  # round, key of the o119 eval, published dir
  R=$1; K=$2; OLD=analysis/adjudicate/$3; G=data/generated/$R
  E=analysis/mrs/gen-$R-bothsurf-$K-o119-rawtext.json; A=analysis/adjudicate/gen-$R-$K-o119
  [ -s $A/score.json ] && return
  rm -rf $A    # a partial run from the stopped dev script: start clean
  $PY scripts/adjudicate.py prepare --eval $E --profiles $G/profiles --sentences $G/sentences.txt --out $A 2>&1 | grep -v -i "warn\|links = \|top = " | tail -3 >> $L
  $PY scripts/judge_reuse.py $OLD $A >> $L 2>&1
  $PY scripts/adjudicate.py run --out $A > $A.run.log 2>&1
  $PY scripts/adjudicate.py score --out $A 2>&1 | grep -v by_id >> $L
  echo "done $A $(date)" >> $L
}
for R in pilot1 round2 round3; do
  one $R debertav3large gen-$R-debertav3large-current
  one $R bert gen-$R-bert-current
  one $R debertav3large-chart gen-$R-debertav3large-chart
done
one round3 debertav3large-gen12 gen-round3-debertav3large-gen12
echo "O119 GEN JUDGE DONE $(date)" >> $L

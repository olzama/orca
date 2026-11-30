#!/bin/bash
# O119 follow-up: the LLM judge (scripts/adjudicate.py, defaults: claude-opus-5-5, batch 5, parallel 4, no paraphrase,
# as for every published judge number) on the local-ERG runs. Dev: the headline replay run (quiet phase), ACE alone,
# BERT-base; generated rounds: headline, BERT-base, round 3 chart and gen12. Outputs analysis/adjudicate/*-o119/.
# Kept off core 7 (the LKB baseline) and niced.
cd /mnt/kesha/orca
PY="taskset -c 0-6 nice .venv/bin/python"; L=logs/o119/judge.log
one() {  # eval, profiles, out dir, [sentences]
  E=$1; P=$2; A=$3; S=${4:+--sentences $4}
  [ -s $A/score.json ] && return
  $PY scripts/adjudicate.py prepare --eval $E --profiles $P $S --out $A 2>&1 | grep -v -i "warn\|links = \|top = " | tail -3 >> $L
  $PY scripts/adjudicate.py run --out $A > $A.run.log 2>&1
  $PY scripts/adjudicate.py score --out $A 2>&1 | grep -v by_id >> $L
  echo "done $A $(date)" >> $L
}
D=data/profiles-2025/dev
one analysis/mrs/dev-modes-speed-quiet4-replay.json $D analysis/adjudicate/dev-quiet4-replay-o119
one analysis/mrs/dev-ace-o119-as-eval.json $D analysis/adjudicate/dev-ace-o119
for R in pilot1 round2 round3; do G=data/generated/$R
  one analysis/mrs/gen-$R-bothsurf-debertav3large-o119-rawtext.json $G/profiles analysis/adjudicate/gen-$R-debertav3large-o119 $G/sentences.txt; done
one analysis/mrs/dev-2025bothsurf-bert-rawtext-o119.json $D analysis/adjudicate/dev-bothsurf-bert-o119
for R in pilot1 round2 round3; do G=data/generated/$R
  one analysis/mrs/gen-$R-bothsurf-bert-o119-rawtext.json $G/profiles analysis/adjudicate/gen-$R-bert-o119 $G/sentences.txt; done
G=data/generated/round3
one analysis/mrs/gen-round3-bothsurf-debertav3large-chart-o119-rawtext.json $G/profiles analysis/adjudicate/gen-round3-debertav3large-chart-o119 $G/sentences.txt
one analysis/mrs/gen-round3-bothsurf-debertav3large-gen12-o119-rawtext.json $G/profiles analysis/adjudicate/gen-round3-debertav3large-gen12-o119 $G/sentences.txt
echo "O119 JUDGE DONE $(date)" >> $L

#!/bin/bash
# O119 follow-up for O71: the LLM judge (adjudicate.py defaults, claude-opus-5-5) on the three unseen-news pairs,
# from the local-ERG runs run-<mode>-o119.json; same item selection as the published run (seed 23, at most 150).
# ACE's side is the sample's ACE parse, as before. Waits for logs/o119-judge.sh. Off core 7, niced.
cd /mnt/kesha/orca
PY="taskset -c 0-6 nice .venv/bin/python"; O=analysis/corpus-modes-unseen; L=logs/o119/judge.log
until grep -q "O119 JUDGE DONE" $L; do sleep 60; done
for p in fallback-ace chart-ace chart-replay; do
  A=$O/judge-$p-o119
  [ -s $A/score.json ] && continue
  $PY scripts/corpus_modes.py judgeitems --out $O --pair $p --max 150 --run-suffix=-o119 --suffix=-o119 >> $L 2>&1
  $PY scripts/adjudicate.py run --out $A > $A.run.log 2>&1
  $PY scripts/adjudicate.py score --out $A 2>&1 | grep -v by_id >> $L
  echo "done $A $(date)" >> $L
done
echo "O119 NEWS JUDGE DONE $(date)" >> $L

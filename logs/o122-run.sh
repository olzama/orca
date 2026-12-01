#!/bin/bash
# O122: same-type entry choice on Redwoods dev and the unseen news sample, fixed order vs treebank frequency
# (replay mode, CPU tagger, two processes at a time with 4 threads each). Outputs analysis/entry-choice/.
cd "$(dirname "$0")/.."
PY=/mnt/kesha/orca/.venv/bin/python; O=analysis/entry-choice; mkdir -p $O logs/o122
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for set in dev news; do
  for pol in fixed freq; do
    nice $PY scripts/entry_choice.py run --set $set --policy $pol --out $O/$set-$pol.json > logs/o122/$set-$pol.log 2>&1 &
  done
  wait
done
echo "O122 DONE $(date)" >> logs/o122/done.log

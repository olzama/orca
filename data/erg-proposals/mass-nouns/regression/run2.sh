#!/bin/bash
# O118 dependent-licensed mass nouns: V1 (plain count entries) and V2 (n_-_c-indiv_le) against base.dat,
# all Redwoods 2025 dev and test items, first-ranked reading. Starts after the count-entry run.
export LC_ALL=C.UTF-8 ORCA_ACE=$HOME/orca/tools/ace/ace PYTHONPATH=$HOME/o118-variants/pylib
cd $HOME/o118-mass-reg
until [ -f ALLDONE ]; do sleep 30; done
for v in v2 v1; do
  mkdir -p build-$v
  for s in dev test; do
    nice -n 19 python3 scripts/test_erg_proposals.py parse --build build-$v --base base.dat --new $v.dat --n 100000 --workers 16 --split $s > build-$v/parse-$s.log 2>&1
    nice -n 19 python3 scripts/test_erg_proposals.py report --build build-$v --split $s --out build-$v/report-$s.json > build-$v/report-$s.log 2>&1
  done
done
echo done > ALLDONE2

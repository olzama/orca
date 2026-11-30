#!/bin/bash
# O118 mass nouns: count entries (mass.dat) against the same local ERG source without them (base.dat),
# all Redwoods 2025 dev and test items, first-ranked reading.
export LC_ALL=C.UTF-8 ORCA_ACE=$HOME/orca/tools/ace/ace PYTHONPATH=$HOME/o118-variants/pylib
V=$HOME/o118-variants
cd $HOME/o118-mass-reg
ln -sfn $V/data data
ln -sfn $V/scripts scripts
mkdir -p build
for s in dev test; do
  nice -n 19 python3 scripts/test_erg_proposals.py parse --build build --base base.dat --new mass.dat --n 100000 --workers 16 --split $s > build/parse-$s.log 2>&1
  nice -n 19 python3 scripts/test_erg_proposals.py report --build build --split $s --out build/report-$s.json > build/report-$s.log 2>&1
done
echo done > ALLDONE

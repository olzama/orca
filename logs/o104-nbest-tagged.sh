#!/bin/bash
# O104: the 100-best pass with tagged input (ACE's POS tags via orca/preprocess.py, given to LKB-FOS's token mapping), so
# unknown words reach the ERG's generic entries as in ACE; reranked with the full model. Quiet kesha, core 7, no DISPLAY.
cd /mnt/kesha/orca; unset DISPLAY
PY=.venv/bin/python; L=logs/o104; D=data/lkb/o104-dev/nbest100-tagged
echo "n-best tagged start $(date)" >> $L/run.log
$PY scripts/lkb_tsdb.py make --dir $D --chunk 100 >> $L/run.log 2>&1
$PY scripts/lkb_tsdb.py tags --dir $D >> $L/run.log 2>&1
$PY scripts/lkb_tsdb.py run --dir $D --edges 1000000 --timeout 60 --core 7 --nbest 100 --tags >> $L/run.log 2>&1
$PY scripts/lkb_tsdb.py score --dir $D --out analysis/lkb/dev-o104-nbest100-tagged-rerank.json --ace data/ace/dev-ace-1best.jsonl --rerank >> $L/run.log 2>&1
echo "O104 NBEST TAGGED DONE $(date)" >> $L/run.log

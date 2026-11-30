#!/bin/bash
# O104: the 100-best pass again, without DISPLAY (the first run crashed in LKB's GUI code on 1,834 of 2,062 items).
cd /mnt/kesha/orca; unset DISPLAY
PY=.venv/bin/python; L=logs/o104; D=data/lkb/o104-dev
echo "n-best rerun start $(date)" >> $L/run.log
$PY scripts/lkb_tsdb.py make --dir $D/nbest100 --chunk 100 >> $L/run.log 2>&1
$PY scripts/lkb_tsdb.py run --dir $D/nbest100 --edges 1000000 --timeout 60 --core 7 --nbest 100 >> $L/run.log 2>&1
$PY scripts/lkb_tsdb.py score --dir $D/nbest100 --out analysis/lkb/dev-o104-nbest100-rerank.json --ace data/ace/dev-ace-1best.jsonl --rerank >> $L/run.log 2>&1
echo "O104 NBEST RERUN DONE $(date)" >> $L/run.log

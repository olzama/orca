#!/bin/bash
# O104: LKB-FOS baseline on Redwoods dev (2,062 items with gold) through [incr tsdb()], one CPU core.
# Waits for a quiet machine (O119 finished and 1-minute load below 2, polled every 60 s), then
#  1) LKB's own first-ranked reading (selective unpacking, first only): coverage, same MRS, seconds per sentence
#  2) the 100 best readings by LKB's ranking, reranked with the full model (mem_score.py), untimed
# and scores both. Writes only new files: data/lkb/o104-dev/, analysis/lkb/dev-o104*.json, logs/o104/.
# Settings: ERG 2025 release (data/erg/2025-release), 1,000,000 edges, 60 s per item, core 7. See analysis/lkb/README.md.
cd /mnt/kesha/orca
PY=.venv/bin/python; L=logs/o104; D=data/lkb/o104-dev
S=$L/py; [ -f $S/lkb_tsdb.py ] || S=scripts     # copies of scripts/lkb_tsdb.py and mem_score.py frozen when the job was queued
mkdir -p $L analysis/lkb
echo "waiting for O119 and a quiet machine $(date)" >> $L/run.log
until grep -q "O119 ALL DONE" logs/o119/quiet.log 2>/dev/null && [ "$(awk '{print ($1 < 2)}' /proc/loadavg)" = 1 ]; do sleep 60; done
echo "start $(date) load $(cat /proc/loadavg)" >> $L/run.log
[ -d $D/first ] || $PY $S/lkb_tsdb.py make --dir $D/first --chunk 100 >> $L/run.log 2>&1
$PY $S/lkb_tsdb.py run --dir $D/first --edges 1000000 --timeout 60 --core 7 >> $L/run.log 2>&1
echo "first-only done $(date) load $(cat /proc/loadavg)" >> $L/run.log
$PY $S/lkb_tsdb.py score --dir $D/first --out analysis/lkb/dev-o104.json --ace data/ace/dev-ace-1best.jsonl >> $L/run.log 2>&1
[ -d $D/nbest100 ] || $PY $S/lkb_tsdb.py make --dir $D/nbest100 --chunk 100 >> $L/run.log 2>&1
$PY $S/lkb_tsdb.py run --dir $D/nbest100 --edges 1000000 --timeout 60 --core 7 --nbest 100 >> $L/run.log 2>&1
$PY $S/lkb_tsdb.py score --dir $D/nbest100 --out analysis/lkb/dev-o104-nbest100-rerank.json --ace data/ace/dev-ace-1best.jsonl --rerank >> $L/run.log 2>&1
echo "O104 LKB DONE $(date)" >> $L/run.log

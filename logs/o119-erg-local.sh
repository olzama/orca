#!/bin/bash
# O119: every walkthrough table again on the local ERG (data/erg/2025 = branch orca-local: ERG 2025 plus the accepted
# lexical entries), same parser defaults. 1) accuracy runs on both GPUs (as O117), then the CPU tables;
#   meanwhile on GPU 0 after its lane: the clean raw-text tagger (O82) and the headline on unseen and hard news;
# 2) on a quiet machine: replay / fallback / chart on dev (speeds), ACE alone with its memory retries;
# 3) the scoring that depends on them (EDM, Orca-ACE, hybrid, readings, relaxed, properties).
cd /mnt/kesha/orca
export HF_HUB_OFFLINE=1
PY=.venv/bin/python; L=logs/o119; mkdir -p $L
M=data/models; CLEAN=$M/tagger-2025bothraw1selcleansurf-debertav3large
bash logs/o119-refresh.sh &
GPU=$!
( until grep -q "LANE0 DONE" $L/lane0.log 2>/dev/null; do sleep 60; done
  export CUDA_VISIBLE_DEVICES=0
  $PY scripts/orca_parse.py --tagger $CLEAN --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl --save-mrs \
      --out analysis/mrs/dev-2025bothraw1selcleansurf-debertav3large-rawtext-o119.json > $L/clean-dev.log 2>&1
  for O in analysis/corpus-modes-unseen analysis/corpus-modes-hard; do
    $PY scripts/corpus_modes.py run --out $O --mode replay --tagger $CLEAN --suffix=-o119-clean > $L/clean-$(basename $O).log 2>&1
    $PY scripts/corpus_modes.py score --out $O --suffix=-o119-clean >> $L/clean-$(basename $O).log 2>&1
  done
  $PY scripts/corpus_modes.py run --out analysis/corpus-modes-hard --mode replay --suffix=-o119 > $L/hard-headline.log 2>&1
  $PY scripts/corpus_modes.py score --out analysis/corpus-modes-hard --suffix=-o119 >> $L/hard-headline.log 2>&1
  echo "O82 CLEAN DONE $(date)" >> $L/o82.log ) &
wait $GPU
bash logs/o119-cpu.sh >> $L/cpu.log 2>&1
wait
# quiet machine for the speeds: wait up to 6 hours for load < 2
for i in $(seq 360); do [ "$(awk '{print int($1)}' /proc/loadavg)" -lt 2 ] && break; sleep 60; done
echo "quiet phase start $(date) load $(cat /proc/loadavg)" >> $L/quiet.log
export CUDA_VISIBLE_DEVICES=1
for m in replay fallback chart; do
  $PY scripts/orca_parse.py --tagger $M/tagger-2025bothsurf-debertav3large --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl \
      --mode $m --save-mrs --all-mrs --out analysis/mrs/dev-modes-speed-quiet4-$m.json >> $L/quiet.log 2>&1
  echo "$m done $(date) load $(cat /proc/loadavg)" >> $L/quiet.log
done
A=/home/olga/delphin/tools/ACE/ace-0.9.34/ace; G=data/ace/erg-2025.dat; O=data/ace/o119; mkdir -p $O
$PY scripts/run_ace.py --ace $A --grammar $G --profiles data/profiles-2025/dev --out $O/dev-ace-1best.jsonl >> $O/run.log 2>&1
echo "ACE pass done $(date) load $(cat /proc/loadavg)" >> $L/quiet.log
$PY scripts/run_ace.py --ace $A --grammar $G --profiles data/profiles-2025/dev --out $O/dev-ace-retry16.jsonl --memory 16000 --timeout 120 --only $O/dev-ace-1best.jsonl >> $O/run.log 2>&1
$PY scripts/ace_as_eval.py --passes $O/dev-ace-1best.jsonl $O/dev-ace-retry16.jsonl --out $O/after16-as-eval.json >> $O/run.log 2>&1
$PY - <<'P'
import json
a = {json.loads(l)['id']: json.loads(l) for l in open('data/ace/o119/dev-ace-1best.jsonl')}
for l in open('data/ace/o119/dev-ace-retry16.jsonl'):
    r = json.loads(l)
    if r.get('mrs'): a[r['id']] = r
open('data/ace/o119/dev-ace-after16.jsonl', 'w').write(''.join(json.dumps(r) + '\n' for r in a.values()))
P
$PY scripts/run_ace.py --ace $A --grammar $G --profiles data/profiles-2025/dev --out $O/dev-ace-retry28.jsonl --memory 28000 --timeout 300 --only $O/dev-ace-after16.jsonl >> $O/run.log 2>&1
echo "ACE done $(date) load $(cat /proc/loadavg)" >> $L/quiet.log
$PY scripts/ace_as_eval.py --passes $O/dev-ace-1best.jsonl $O/dev-ace-retry16.jsonl $O/dev-ace-retry28.jsonl --out analysis/mrs/dev-ace-o119-as-eval.json >> $L/quiet.log 2>&1
bash logs/o119-score.sh > $L/score.log 2>&1
echo "O119 ALL DONE $(date)" >> $L/quiet.log

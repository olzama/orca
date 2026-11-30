#!/bin/bash
# O119: walkthrough inputs for the quiet4 defaults (replay / fallback / chart runs of 24-25 Nov)
set -x
cd /mnt/kesha/orca
PY=.venv/bin/python
R=analysis/mrs/dev-modes-speed-quiet4-replay.json
F=analysis/mrs/dev-modes-speed-quiet4-fallback.json
C=analysis/mrs/dev-modes-speed-quiet4-chart.json
ACE=analysis/mrs/dev-ace-o119-as-eval.json
P=data/profiles-2025/dev
export HF_HUB_OFFLINE=1
( $PY scripts/check_properties.py $R $P analysis/mrs/dev-quiet4-replay-properties.json
  $PY scripts/check_icons.py $R $P analysis/mrs/dev-quiet4-replay-icons.json
  $PY scripts/replay_rate.py $R analysis/replay-rate/dev-quiet4.json ) > logs/o119-props.log 2>&1 &
$PY scripts/repair_bench.py run --cache data/bench/dev-debertav3large-tags.pkl --gold-mrs $P \
    --cands-out analysis/ace-fallback/dev-cands-quiet4.jsonl --out analysis/ace-fallback/bench-quiet4.json > logs/o119-bench.log 2>&1
$PY scripts/ace_fallback.py route --cands analysis/ace-fallback/dev-cands-quiet4.jsonl --run $R \
    --time analysis/ace-fallback/time-noanalysis.json --sent-out analysis/ace-fallback/route-quiet4-sent.json \
    --out analysis/ace-fallback/route-quiet4.json > logs/o119-route.log 2>&1
$PY - <<'P' > logs/o119-hybrid.log 2>&1
import json
R = json.load(open('analysis/mrs/dev-modes-speed-quiet4-replay.json'))['records']
R = list(R.values()) if isinstance(R, dict) else R
A = json.load(open('analysis/mrs/dev-ace-o119-as-eval.json'))['records']
A = {r['id']: r for r in (A.values() if isinstance(A, dict) else A)}
sent = json.load(open('analysis/ace-fallback/route-quiet4-sent.json'))
none = sum(1 for r in R if not r.get('mrs'))
keys = sorted(sent, key=int)
for name, want in (('none', none), ('half', 938)):
    k = min(keys, key=lambda x: abs(int(x) - want))
    ids = set(sent[k])
    recs = [dict(from_='ace', id=r['id'], mrs=A[r['id']].get('mrs'), **{'same MRS': A[r['id']].get('same MRS')}) if r['id'] in ids
            else {'from_': 'orca', 'id': r['id'], 'mrs': r.get('mrs'), 'same MRS': r.get('same MRS')} for r in R]
    for x in recs:
        x['from'] = x.pop('from_')
    json.dump({'system': f'Orca, then full ACE for {k} sentences ({name})', 'records': recs},
              open(f'analysis/ace-fallback/dev-quiet4-hybrid-{name}.json', 'w'))
    print(name, k, sum(1 for x in recs if x['same MRS']))
P
$PY scripts/edm.py --profiles $P --system orca=$R --system chart=$C --system fallback=$F --system ace=$ACE \
    --system ace-none=analysis/ace-fallback/dev-quiet4-hybrid-none.json --system ace-half=analysis/ace-fallback/dev-quiet4-hybrid-half.json \
    --out analysis/edm/dev-quiet4.json > logs/o119-edm.log 2>&1 &
$PY scripts/orca_ace_current.py --system replay=$R --system chart=$C --system fallback=$F --out analysis/orca-ace/dev-quiet4.json > logs/o119-orcaace.log 2>&1 &
$PY scripts/relaxed.py --cache data/bench/dev-debertav3large-tags.pkl --run $R --profiles $P --out analysis/relaxed/dev-quiet4.json --threads 2 > logs/o119-relaxed.log 2>&1 &
( $PY scripts/readings_eval.py extract --cache data/bench/dev-debertav3large-tags.pkl --cands analysis/ace-fallback/dev-cands-quiet4.jsonl --out analysis/readings/dev-readings-quiet4.jsonl
  $PY scripts/readings_eval.py report --readings analysis/readings/dev-readings-quiet4.jsonl --out analysis/readings/dev-summary-quiet4.json ) > logs/o119-readings.log 2>&1
wait
echo O119 ALL DONE

"""Totals of the seed reruns (logs/o121-seed-rerun.sh), run from ~/orca-o121 on mortimer; prints JSON."""
import json

out = {}
for s in ('2', '3'):
    for m in ('off', 'retry'):
        recs = [r for k in range(3) for r in json.load(open(f'runs/seed{s}fix/dev-{m}-{k}.json'))['records']]
        out[f'dev seed{s} {m}'] = {'sentences': len(recs), 'same MRS': sum(r['same MRS'] for r in recs),
                                   'any analysis': sum(r['outcome'].startswith('accepted') for r in recs),
                                   'accepted at first try': sum(r['outcome'] == 'accepted at first try' for r in recs)}
        n = json.load(open(f'analysis/corpus-modes-unseen/run-replay-o121s{s}fix-{m}.json'))['records']
        out[f'news seed{s} {m}'] = {'sentences': len(n), 'same MRS': sum(bool(r['same as ACE']) for r in n),
                                    'any analysis': sum(bool(r['analysis']) for r in n),
                                    'accepted at first try': sum(r.get('outcome') == 'accepted at first try' for r in n)}
print(json.dumps(out, indent=1))

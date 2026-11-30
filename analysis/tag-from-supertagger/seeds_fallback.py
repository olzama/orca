"""The walkthrough's seed table on the local ERG (logs/o121-seeds-fallback.sh): per seed and word fallback on/off,
same MRS, any analysis and gold among accepted; the fallback's gain per seed. Run from ~/orca-o121; prints JSON.
"""
import json

out = {'what': 'Redwoods dev (2,062), replay, headline tagger seeds 1-3 (kesha copies), local ERG, current code '
               'with ordered spellings; mortimer; word fallback on (default) and off',
       'runs': {}, 'fallback gain': {}}
for s in (1, 2, 3):
    for fb in ('on', 'off'):
        recs = [r for k in range(3) for r in json.load(open(f'runs/seeds-fallback/dev-seed{s}-fb{fb}-{k}.json'))['records']]
        out['runs'][f'seed {s}, fallback {fb}'] = {
            'sentences': len(recs), 'same MRS': sum(bool(r['same MRS']) for r in recs),
            'any analysis': sum(r['outcome'].startswith('accepted') for r in recs),
            'gold among accepted': sum(bool(r.get('gold among accepted')) for r in recs)}
    on, off = out['runs'][f'seed {s}, fallback on'], out['runs'][f'seed {s}, fallback off']
    out['fallback gain'][f'seed {s}'] = {k: on[k] - off[k] for k in ('same MRS', 'any analysis', 'gold among accepted')}
vals = [out['runs'][f'seed {s}, fallback on']['same MRS'] for s in (1, 2, 3)]
out['seed spread (same MRS, fallback on)'] = max(vals) - min(vals)
print(json.dumps(out, indent=1))

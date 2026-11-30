"""Tables for O121 part 1 (retry on more seeds and the generated sets) and step 2 (POS tags from the supertagger).
Reads the run outputs on mortimer (~/orca-o121/runs, analysis/corpus-modes-unseen) and writes summary2.json.

    compare2.py RUNS_DIR NEWS_DIR OUT.json

An eval run is the three shards `<name>-{0,1,2}.json` (orca_parse.py --eval); a news run is
`run-replay-<suffix>.json` (corpus_modes.py run). Per run: sentences, same MRS (dev, generated: as gold;
news: as ACE's first parse), any analysis, accepted at first try; per pair (run against its reference): sentences
that gained or lost each."""
import glob
import json
import os
import sys

runs_dir, news_dir, out_path = sys.argv[1:4]


def eval_run(prefix):
    fs = sorted(glob.glob(prefix + '-[012].json'))
    if len(fs) != 3:
        return None
    recs = [r for f in fs for r in json.load(open(f))['records']]
    return {r['id']: {'same': bool(r['same MRS']), 'any': r.get('outcome', '').startswith('accepted'),
                      'first': r.get('outcome') == 'accepted at first try', 'retagged': r.get('retagged', False),
                      'pos': r.get('pos changed', 0)} for r in recs}


def news_run(suffix):
    f = os.path.join(news_dir, f'run-replay{suffix}.json')
    if not os.path.exists(f):
        return None
    return {r['id']: {'same': bool(r['same as ACE']), 'any': bool(r['analysis']),
                      'first': r.get('outcome') == 'accepted at first try', 'retagged': r.get('retagged', False),
                      'pos': r.get('pos changed', 0)} for r in json.load(open(f))['records']}


def totals(run):
    return {'sentences': len(run), 'same MRS': sum(v['same'] for v in run.values()),
            'any analysis': sum(v['any'] for v in run.values()),
            'accepted at first try': sum(v['first'] for v in run.values()),
            'retry used': sum(v['retagged'] for v in run.values()),
            'sentences with tags changed': sum(bool(v['pos']) for v in run.values())}


def paired(run, ref):
    ids = set(run) & set(ref)
    out = {}
    for k, name in (('same', 'same MRS'), ('any', 'analysis'), ('first', 'first try')):
        out[f'{name} gained'] = sum(run[i][k] and not ref[i][k] for i in ids)
        out[f'{name} lost'] = sum(ref[i][k] and not run[i][k] for i in ids)
    return out


H = '2025bothsurf-debertav3large'
table = {}
pairs = []
for t in (H, H + '-seed2', H + '-seed3'):
    for m in ('off', 'retry'):
        table[f'dev {t} {m}'] = eval_run(os.path.join(runs_dir, 'part1', f'dev-{t}-{m}'))
    pairs.append((f'dev {t} retry', f'dev {t} off'))
for g in ('pilot1', 'round2', 'round3'):
    for m in ('off', 'retry'):
        table[f'gen {g} {m}'] = eval_run(os.path.join(runs_dir, 'part1', f'gen-{g}-{m}'))
    pairs.append((f'gen {g} retry', f'gen {g} off'))
for t in (H, H + '-seed2'):
    for m in ('off', 'retry'):
        table[f'news {t} {m}'] = news_run(f'-o121p1-{t}-{m}')
    pairs.append((f'news {t} retry', f'news {t} off'))
for m in ('consistent', 'consistent-retry', 'full'):
    table[f'dev {H} pos-{m}'] = eval_run(os.path.join(runs_dir, 'part2', f'dev-{m}'))
    table[f'news {H} pos-{m}'] = news_run(f'-o121p2-{m}')
    for s in ('dev', 'news'):
        pairs.append((f'{s} {H} pos-{m}', f'{s} {H} off'))
    if m == 'consistent-retry':
        for s in ('dev', 'news'):
            pairs.append((f'{s} {H} pos-{m}', f'{s} {H} retry'))
summary = {'runs': {k: totals(v) for k, v in table.items() if v},
           'pairs': {f'{a} vs {b}': paired(table[a], table[b]) for a, b in pairs if table.get(a) and table.get(b)}}
json.dump(summary, open(out_path, 'w'), indent=1)
for k, v in summary['runs'].items():
    print(k, v)
for k, v in summary['pairs'].items():
    print(k, v)

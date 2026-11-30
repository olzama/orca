"""Tables for O121: with and without --tag-from-supertagger.

Usage: compare.py RUN_DIR CORPUS_MODES_DIR
RUN_DIR holds m1-{off,on,nonnp,retry}.jsonl (run_m1.py) and dev-{...}-{0,1,2}.json (orca_parse.py --eval
--shard k/3); CORPUS_MODES_DIR holds run-replay-o121-{...}.json (corpus_modes.py run). off: without the
option; on: --tag-from-supertagger always; nonnp: the same with --retag-exclude NNP,NNPS; retry: --tag-from-supertagger retry.
Prints markdown tables and writes summary.json and m1-sample.jsonl (20 sentences gained with the option, for
reading) next to this script."""
import collections
import glob
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
run, cm = sys.argv[1], sys.argv[2]
CONDS = ('off', 'on', 'nonnp', 'retry')
NAME = {'off': 'without', 'on': 'always', 'nonnp': 'always, no NNP/NNPS', 'retry': 'retry'}
summary = {}

# (a) M1
m1 = {c: [json.loads(l) for l in open(os.path.join(run, f'm1-{c}.jsonl'))] for c in CONDS}
print('## M1\n\n| set | sentences | ' + ' | '.join(f'analysis {NAME[c]}' for c in CONDS) + ' |\n|---|---:|' + '---:|' * len(CONDS))
for st in ('generated', 'news'):
    n = sum(r['set'] == st for r in m1['off'])
    a = {c: sum(r['analysis'] for r in m1[c] if r['set'] == st) for c in CONDS}
    summary[f'm1 {st}'] = {'sentences': n, **a}
    print(f'| {st} | {n} | ' + ' | '.join(str(a[c]) for c in CONDS) + ' |')
off = {(r['set'], r['id']): r for r in m1['off']}
gained = [r for r in m1['on'] if r['analysis'] and not off[(r['set'], r['id'])]['analysis']]
# by the type the tagger proposed for the M1 word and TnT's tag (as recorded by O118), M1 sentences and those gained
alltt = collections.Counter((r['type'], r['tag']) for r in m1['off'])
gaintt = collections.Counter((r['type'], r['tag']) for r in gained)
print('\n| proposed type | TnT tag | M1 sentences | analysis with the option |\n|---|---|---:|---:|')
other = [0, 0]
for (t, g), k in alltt.most_common():
    if k >= 4:
        print(f'| {t} | {g} | {k} | {gaintt[(t, g)]} |')
    else:
        other[0] += k
        other[1] += gaintt[(t, g)]
print(f'| other combinations | | {other[0]} | {other[1]} |')
with open(os.path.join(HERE, 'm1-sample.jsonl'), 'w') as f:
    for r in random.Random(121).sample(gained, min(20, len(gained))):
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

# (b) Redwoods dev
print('\n## Redwoods dev, replay mode\n\n| run | sentences | same MRS as gold | any analysis |\n|---|---:|---:|---:|')
recs = {}
for c in CONDS:
    rs, cnt = [], collections.Counter()
    for fn in sorted(glob.glob(os.path.join(run, f'dev-{c}-*.json'))):
        d = json.load(open(fn))
        rs += d['records']
        cnt.update(d['counts'])
    recs[c] = {r['id']: r for r in rs}
    summary[f'dev {c}'] = {k: cnt[k] for k in ('sentences', 'same MRS', 'with MRS')}
    print(f"| {NAME[c]} | {cnt['sentences']} | {cnt['same MRS']} | {cnt['with MRS']} |")
for c in CONDS[1:]:
    ids = recs['off'].keys() & recs[c].keys()
    for k, test in (('same MRS', lambda r: r['same MRS']), ('analysis', lambda r: (r['outcome'] or '').startswith('accepted'))):
        g = sorted(i for i in ids if test(recs[c][i]) and not test(recs['off'][i]))
        l = sorted(i for i in ids if test(recs['off'][i]) and not test(recs[c][i]))
        summary[f'dev {c} {k} gained'], summary[f'dev {c} {k} lost'] = g, l
        print(f'{c} {k}: gained {len(g)}, lost {len(l)}')

# (c) unseen news sample
print('\n## Unseen news sample, replay mode\n')
runs = {c: {r['id']: r for r in json.load(open(os.path.join(cm, f'run-replay-o121-{c}.json')))['records']} for c in CONDS}
print('| run | sentences | ACE parsed | any analysis | same MRS as ACE |\n|---|---:|---:|---:|---:|')
for c in CONDS:
    rs = list(runs[c].values())
    row = {'sentences': len(rs), 'ACE parsed': sum(r['ACE parsed'] for r in rs),
           'analysis': sum(r['analysis'] for r in rs), 'same as ACE': sum(bool(r['same as ACE']) for r in rs)}
    summary[f'corpus {c}'] = row
    print(f"| {NAME[c]} | {row['sentences']} | {row['ACE parsed']} | {row['analysis']} | {row['same as ACE']} |")
for c in CONDS[1:]:
    ids = runs['off'].keys() & runs[c].keys()
    for k in ('analysis', 'same as ACE'):
        g = sorted(i for i in ids if runs[c][i][k] and not runs['off'][i][k])
        l = sorted(i for i in ids if runs['off'][i][k] and not runs[c][i][k])
        summary[f'corpus {c} {k} gained'], summary[f'corpus {c} {k} lost'] = g, l
        print(f'{c} {k}: gained {len(g)}, lost {len(l)}')
json.dump(summary, open(os.path.join(HERE, 'summary.json'), 'w'), indent=1)

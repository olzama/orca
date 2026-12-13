#!/usr/bin/env python3
"""Report of a grammar regression test (scripts/grammar_regression.sh; roadmap O23, with O91 step 6).

Reads the outputs in DIR and writes DIR/report.json and DIR/report.md: gold replay under both grammars, ACE's first
readings, ambiguity and cost, and Orca under both grammars (meaning, coverage, time, memory), with the sentences
whose outcome changed. Parts whose outputs are missing are left out.

    grammar_regression_report.py analysis/grammar-regression/NAME
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))

SEED_SPREAD = 26   # same MRS as gold, Redwoods dev, headline tagger across seeds


def load(d, name):
    p = os.path.join(d, name)
    return json.load(open(p)) if os.path.exists(p) else None


def truth(x):
    return x is True or x == 'True'


def fmt(x):
    return f'{x:,}' if isinstance(x, int) else str(x)


def orca_part(d, rep, md):
    old, new = load(d, 'orca-old.json'), load(d, 'orca-new.json')
    if not (old and new):
        return
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    from compare_mrs import normalized
    ro, rn = old['records'], new['records']
    ids = sorted(set(ro) & set(rn))
    gold_lost = [i for i in ids if truth(ro[i].get('exact')) and not truth(rn[i].get('exact'))]
    gold_gained = [i for i in ids if truth(rn[i].get('exact')) and not truth(ro[i].get('exact'))]
    cov_lost = [i for i in ids if ro[i].get('mrs') and not rn[i].get('mrs')]
    cov_gained = [i for i in ids if rn[i].get('mrs') and not ro[i].get('mrs')]
    both = changed = 0
    for i in ids:
        a, b = ro[i].get('mrs'), rn[i].get('mrs')
        if a and b:
            both += 1
            try:
                changed += not M.is_isomorphic(normalized(simplemrs.decode(a)), normalized(simplemrs.decode(b)), properties=False)
            except Exception:
                changed += a != b
    rows = []
    for g, r in (('old', old), ('new', new)):
        t = load(d, f'orca-{g}.time') or {}
        rows.append({'grammar': g, 'sentences': r['sentences'], 'same MRS as gold': r.get('exact'),
                     'gold among accepted': r.get('gold among accepted'), 'any analysis': r['any analysis'],
                     'replays per sentence': round(r['replays'] / r['sentences'], 1),
                     'repair seconds': round(r.get('repair seconds') or 0), 'wall seconds': t.get('wall seconds'),
                     'peak memory GB': round(t['max RSS KB'] / 1e6, 1) if t.get('max RSS KB') else None})
    loss = (old.get('exact') or 0) - (new.get('exact') or 0)
    if loss > SEED_SPREAD:
        verdict = ('Orca loses more same-MRS-as-gold sentences than the seed spread: a one-epoch update of the tagger on '
                   'its training data replayed under the new grammar (O91 step 5) is worth running.')
    elif -loss > SEED_SPREAD:
        verdict = 'Orca gains more same-MRS-as-gold sentences than the seed spread under the new grammar: no tagger update needed.'
    else:
        verdict = 'The change in same-MRS-as-gold sentences is within the seed spread: no tagger update needed.'
    rep['orca'] = {'runs': rows, 'loss in same MRS as gold': loss, 'seed spread': SEED_SPREAD, 'verdict': verdict,
                   'both analyzed': both, 'MRS changed where both analyzed': changed,
                   'gold lost': gold_lost, 'gold gained': gold_gained, 'analysis lost': cov_lost, 'analysis gained': cov_gained}
    cmp_ = load(d, 'orca-compare.json')
    if cmp_:
        rep['orca']['why analyzed under old but not new'] = cmp_.get('A analyzed, B not: why')
    md.append('## Orca (Redwoods dev, replay mode, raw text)\n')
    cols = list(rows[0])
    md.append('| ' + ' | '.join(cols) + ' |\n|' + '---|' * len(cols))
    md += ['| ' + ' | '.join(fmt(r[c]) for c in cols) + ' |' for r in rows]
    md.append(f'\nSentences with the gold MRS lost: {len(gold_lost)}; gained: {len(gold_gained)}. Analysis lost: '
              f'{len(cov_lost)}; gained: {len(cov_gained)}. Where both have an analysis ({both}), the MRS differs in {changed}.')
    if cmp_:
        md.append(f"Why sentences analyzed under the old grammar fail under the new: {cmp_.get('A analyzed, B not: why')}.")
    md.append(f'\n**Verdict:** {verdict}\n')


def gold_part(d, rep, md):
    go, gn = load(d, 'gold-replay-old.json'), load(d, 'gold-replay-new.json')
    if not (go and gn):
        return
    keys = ['sentences', 'replay or extraction failed', 'treebank MRS unreadable', 'same without properties',
            'same with properties', 'same with properties and ICONS']
    rep['gold replay'] = {'old': go['counts'], 'new': gn['counts']}
    md.append('## Gold derivations replayed with Orca (no label map)\n')
    md.append('| | old | new |\n|---|---|---|')
    md += [f"| {k} | {fmt(go['counts'].get(k, 0))} | {fmt(gn['counts'].get(k, 0))} |" for k in keys]
    md.append('')


def ace_part(d, rep, md):
    a = load(d, 'ace-report.json')
    if not a:
        return
    rep['ace'] = a
    n = lambda k: len(a[k])
    g = a['first: changed items with gold, base = gold, new = gold']
    rows = [('items', a['items']),
            ('first reading: parsed old / new', ' / '.join(map(fmt, a['first: parsed base / new']))),
            ('first reading: lost / gained', f"{n('first: lost')} / {n('first: gained')}"),
            ('first reading: MRS changed', n('first: MRS changed')),
            ('changed items with gold: old = gold / new = gold', f'{g[1]} / {g[2]} (of {g[0]})'),
            ('first reading: resource failures old / new', ' / '.join(map(fmt, a['first: resource failures base / new']))),
            ('first reading: CPU s old / new', ' / '.join(map(fmt, a['first: CPU s base / new']))),
            ('readings counted old / new', ' / '.join(map(fmt, a['count: counted base / new / both'][:2]))),
            ('count failed only under old / only under new', ' / '.join(str(len(x)) for x in a['count: failure only base / only new'])),
            ('readings grow / shrink / same', ' / '.join(map(fmt, a['count: readings grow / shrink / same']))),
            ('growth ratio (<=1.1, <=1.5, <=2, <=10, >10)', ', '.join(map(str, a['count: growth ratio buckets (<=1.1, <=1.5, <=2, <=10, >10)']))),
            ('items crossing 100 readings', n('count: crossing 100')),
            ('max readings old / new', ' / '.join(map(fmt, a['count: max readings base / new']))),
            ('total readings old / new', ' / '.join(map(fmt, a['count: total readings base / new']))),
            ('passive edges old / new', ' / '.join(map(fmt, a['edges: total passive base / new']))),
            ('count: CPU s old / new', ' / '.join(map(fmt, a['count: CPU s base / new (both counted)']))),
            ('count: memory GB old / new', ' / '.join(map(fmt, a['count: memory GB base / new (both counted)'])))]
    md.append('## ACE (Redwoods dev): first readings, ambiguity, cost\n')
    md.append('| | |\n|---|---|')
    md += [f'| {k} | {fmt(v)} |' for k, v in rows]
    md.append('')


def main():
    d = sys.argv[1]
    setup = load(d, 'setup.json') or {}
    rep, md = {'setup': setup}, [f"# Grammar regression test: {os.path.basename(d.rstrip('/'))}\n",
                                  f"Old: `{setup.get('old')}` ({setup.get('old commit') or 'no git history'})  ",
                                  f"New: `{setup.get('new')}` ({setup.get('new commit') or 'no git history'})  ",
                                  f"Tagger: `{setup.get('tagger')}`, trained for `{setup.get('tagger grammar')}`\n"]
    gold_part(d, rep, md)
    ace_part(d, rep, md)
    orca_part(d, rep, md)
    json.dump(rep, open(os.path.join(d, 'report.json'), 'w'), indent=1, ensure_ascii=False)
    open(os.path.join(d, 'report.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()

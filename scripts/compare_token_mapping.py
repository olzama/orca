"""Compare Orca's token mapping (orca/tokenmap.py) with ACE's on Redwoods profiles.

Roadmap task O101, phase 2. For every item, the final token chart (after the
grammar's token-mapping rules) is computed twice:

- by ACE 0.9.34 (`orca.tokens.token_chart`, ACE -vv with the 2025 image);
- by orca.preprocess (REPP, tagger) and orca.tokenmap.TokenMapper.

Both charts are lists of (start vertex, end vertex, cfrom, cto, token FS) in
ACE's edge order. Token structures are compared in canonical form (built in
Orca's engine, fully expanded, features sorted). A sentence is identical
when the two lists are equal, order included; "same set" counts sentences
whose charts differ only in order.

ACE's charts are cached (--ace-cache) so that reruns only redo Orca's side.
Writes a JSON report (--out) and prints a summary.

    .venv/bin/python scripts/compare_token_mapping.py [--limit N]
        [--profiles 'data/profiles-2025/train/*/' --out analysis/native-preprocessing/tokenmap-train.json]
"""
import argparse
import collections
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.setrecursionlimit(20000)

ROOT = '/mnt/kesha/orca'
ACE = os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace')
GRAMMAR_DAT = os.environ.get('ORCA_ACE_DAT', f'{ROOT}/data/ace/erg-2025.dat')
ERG = os.environ.get('ORCA_ERG', f'{ROOT}/data/erg/2025')
PROFILES = f'{ROOT}/data/profiles-2025/dev'


def ace_charts(its, cache_path):
    from orca.tokens import token_chart
    cache = {}
    if cache_path and os.path.exists(cache_path):
        with open(cache_path) as f:
            for line in f:
                r = json.loads(line)
                cache[r['text']] = r['chart']
    todo = [it for it in its if it['text'] not in cache]
    if todo:
        out = open(cache_path, 'a') if cache_path else None
        for it in todo:
            chart = [list(x) for x in token_chart(it['text'], ACE, GRAMMAR_DAT)]
            cache[it['text']] = chart
            if out:
                out.write(json.dumps({'text': it['text'], 'chart': chart}, ensure_ascii=False) + '\n')
        if out:
            out.close()
    return [cache[it['text']] for it in its]


def category(ace, orca):
    """A short name for how two charts differ."""
    if len(ace) != len(orca):
        return 'different number of tokens'
    if sorted(map(tuple, ace)) == sorted(map(tuple, orca)):
        return 'same tokens, different order'
    for a, o in zip(ace, orca):
        if tuple(a) != tuple(o):
            if a[4] != o[4] and a[:4] == o[:4]:
                return 'different token structure'
            if a[2:4] != o[2:4]:
                return 'different character span'
            if a[:2] != o[:2]:
                return 'different vertices'
            return 'different token structure'
    return 'other'


def form_of(t):
    from orca.tokens import _form
    return _form(t)


def first_diff(fa, fo):
    """The first feature-level difference between two canonical texts."""
    a, o = fa.split(), fo.split()
    for i, (x, y) in enumerate(zip(a, o)):
        if x != y:
            return ' '.join(a[max(0, i - 8):i + 4]) + '  |  ' + ' '.join(o[max(0, i - 8):i + 4])
    return f'length {len(a)} vs {len(o)}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int)
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--profiles', default=f'{PROFILES}/*/')
    ap.add_argument('--texts', help='a file with one sentence per line, instead of profiles')
    ap.add_argument('--ace-cache', default='/tmp/claude-1001/ace-token-charts.jsonl')
    ap.add_argument('--out', default='analysis/native-preprocessing/tokenmap-dev.json')
    ap.add_argument('--show', type=int, default=0, help='print this many differing items in full')
    args = ap.parse_args()

    from compare_preprocessing import items
    from orca.preprocess import Preprocessor
    from orca.tfs.fast import FastGrammar
    from orca.tfs.grammar import Grammar
    from orca.tokenmap import TokenMapper, build, canonical

    if args.texts:
        its = [{'id': f'line {i + 1}', 'text': line.rstrip('\n')}
               for i, line in enumerate(open(args.texts, encoding='utf-8'))]
    else:
        its = items(args.profiles)
    its = its[args.start:]
    its = its[:args.limit]

    t0 = time.time()
    ace = ace_charts(its, args.ace_cache)
    t_ace = time.time() - t0
    t0 = time.time()
    g = Grammar(f'{ERG}/english.tdl')
    fg = FastGrammar(g)
    pp = Preprocessor(f'{ERG}/ace/config.tdl')
    tm = TokenMapper(fg)
    t_load = time.time() - t0

    counts, examples = collections.Counter(), {}
    t_orca = 0.0
    shown = 0
    for it, achart in zip(its, ace):
        t1 = time.time()
        try:
            lat = pp.lattice(it['text'])
            chart = tm.map([(t.form, t.cfrom, t.cto, t.tdl(i)) for i, t in enumerate(lat)])
            err = None
        except Exception as e:                  # report, do not stop
            chart, err = None, f'{type(e).__name__}: {e}'
        t_orca += time.time() - t1
        counts['sentences'] += 1
        if not achart:
            counts['no ACE chart'] += 1
            continue
        if err:
            cat = 'Orca error: ' + err.split(':')[0]
        else:
            a = [(s, e, cf, ct, canonical(fg, build(fg, t))) for s, e, cf, ct, t in achart]
            o = [tuple(x) for x in chart]
            if a == o:
                counts['identical'] += 1
                continue
            cat = category(a, o)
        counts['different'] += 1
        ex = examples.setdefault(cat, [])
        ex.append(None)
        if len(ex) <= 5:
            rec = {'id': it['id'], 'text': it['text']}
            if err:
                rec['error'] = err
            else:
                rec['ace'] = [f'{s}-{e} <{cf}:{ct}> {form_of(t)}' for s, e, cf, ct, t in a]
                rec['orca'] = [f'{s}-{e} <{cf}:{ct}> {form_of(t)}' for s, e, cf, ct, t in o]
                for x, y in zip(a, o):
                    if x != y:
                        rec['first_difference'] = first_diff(x[4], y[4]) if x[4] != y[4] else f'{x[:4]} vs {y[:4]}'
                        break
            ex[-1] = rec
        if shown < args.show:
            shown += 1
            print('---', it['id'], cat, it['text'])
            print(json.dumps(ex[-1] if ex[-1] else {}, ensure_ascii=False, indent=1)[:3000])

    n = counts['sentences'] - counts['no ACE chart']
    cats = [{'category': c, 'sentences': len(v), 'examples': [e for e in v if e]}
            for c, v in sorted(examples.items(), key=lambda kv: -len(kv[1]))]
    result = {'profiles': args.texts or args.profiles, 'items': len(its), 'compared': n,
              'identical': counts['identical'], 'counts': dict(counts),
              'seconds': {'ace_or_cache': round(t_ace, 1), 'orca_load': round(t_load, 1),
                          'orca_preprocess_and_mapping': round(t_orca, 1)},
              'differences': cats}
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'w') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f'{len(its)} items, {n} with an ACE chart: identical {counts["identical"]} '
          f'({100 * counts["identical"] / max(n, 1):.2f}%)')
    print(f'Orca: {t_orca:.1f} s ({1000 * t_orca / max(len(its), 1):.1f} ms/item), loading {t_load:.1f} s')
    for c in cats[:12]:
        print(f'  {c["sentences"]:5d}  {c["category"]}')
    print(f'wrote {args.out}')


if __name__ == '__main__':
    main()

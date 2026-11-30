"""Compare Orca's own preprocessing (orca/preprocess.py) with ACE's on Redwoods dev.

Roadmap task O101, phase 1. For every dev item, the lattice before token
mapping is computed twice:

- by ACE 0.9.34 with the 2025 grammar image, run once over all items with
  --tsdb-stdout, which prints the initial lattice as `:p-input` (the chart
  is limited to 1 MB, so ACE stops right after token mapping);
- by orca.preprocess.Preprocessor from data/erg/2025/ace/config.tdl.

A sentence counts as having identical tokens when the forms and the
character spans (+FROM/+TO) of all tokens are equal, and identical tags when
in addition every token has the same tag list with the same probabilities.
The profiles' own `p-input` (recorded when the treebank was made) is
compared as well, as a second reference.

Writes analysis/native-preprocessing/phase1.json and prints a summary.

    .venv/bin/python scripts/compare_preprocessing.py [--limit N]
        [--profiles 'data/profiles-2025/train/*/' --out analysis/native-preprocessing/train.json]
        [--texts analysis/native-preprocessing/stress.txt --out analysis/native-preprocessing/stress.json]
"""
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from orca.preprocess import Preprocessor  # noqa: E402

ROOT = '/mnt/kesha/orca'
ACE = '/home/olga/delphin/tools/ACE/ace-0.9.34/ace'
GRAMMAR = f'{ROOT}/data/ace/erg-2025.dat'
CONFIG = f'{ROOT}/data/erg/2025/ace/config.tdl'
PROFILES = f'{ROOT}/data/profiles-2025/dev'
OUT = 'analysis/native-preprocessing/phase1.json'
SENTINEL = 'Zqxsentinel'

YY = re.compile(r'\((\d+), (\d+), (\d+), <(-?\d+):(-?\d+)>, 1, "((?:\\.|[^"\\])*)", 0, "null"'
                r'((?:, "(?:\\.|[^"\\])*" [^ ,)]+)*)\)')
TAG = re.compile(r'"((?:\\.|[^"\\])*)" ([^ ,)]+)')


def unescape(s):
    return re.sub(r'\\(.)', r'\1', s)


def parse_yy(s):
    """[(form, cfrom, cto, ((tag, prob), ...))] from a YY token string."""
    out = []
    for m in YY.finditer(s):
        tags = tuple((unescape(t), p) for t, p in TAG.findall(m.group(7)))
        out.append((unescape(m.group(6)), int(m.group(4)), int(m.group(5)), tags))
    return out


def items(pattern):
    from delphin import itsdb
    out = []
    for p in sorted(glob.glob(pattern)):
        name = p.rstrip('/').split('/')[-1]
        ts = itsdb.TestSuite(p)
        parse = {r['i-id']: r for r in ts['parse']}
        for r in ts['item']:
            pr = parse.get(r['i-id'])
            out.append({'id': f"{name}/{r['i-id']}", 'text': r['i-input'],
                        'gold': bool(pr and pr['readings']),
                        'profile': parse_yy(pr['p-input']) if pr and pr['p-input'] else None})
    return out


def ace_lattices(texts):
    """ACE's :p-input for each text, run in one process (one core)."""
    # Items do not always print one blank-line-separated record each, so a one-word
    # sentinel item follows every text and the output is cut at the sentinels' lattices.
    inp = ''.join(t.replace('\n', ' ') + '\n' + SENTINEL + '\n' for t in texts)
    p = subprocess.run([ACE, '-g', GRAMMAR, '--tsdb-stdout', '--max-chart-megabytes=1'],
                       input=inp, capture_output=True, text=True)
    cut = re.compile(r'\(:p-input \. "[^"]*?\\"' + SENTINEL + r'\\"[^\n]*')
    records = cut.split(p.stdout)[:-1]
    assert len(records) == len(texts), (len(records), len(texts))
    out = []
    for r in records:
        m = re.search(r'\(:p-input \. "((?:\\.|[^"\\])*)"\)', r)
        out.append(parse_yy(unescape(m.group(1))) if m else None)
    return out


def chars(s):
    return ''.join(sorted({c for c in s if not c.isalnum() and c != ' '}))


def token_category(a, b):
    """A short name for how two token sequences differ."""
    fa, fb = [t[0] for t in a], [t[0] for t in b]
    if fa == fb:
        return 'same forms, different character spans'
    if ''.join(fa) == ''.join(fb):
        return f'different split ({chars("".join(fa))})' if chars(''.join(fa)) else 'different split'
    if len(fa) == len(fb):
        diff = [(x, y) for x, y in zip(fa, fb) if x != y]
        return 'different form: ' + ', '.join(sorted({f'{x}→{y}' for x, y in diff}))[:80]
    return 'different forms and split'


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x[:3] != y[:3]:
            return i
    return min(len(a), len(b))


def show(lat, i=None):
    return ' '.join(f'{f}<{cf}:{ct}>' + (f'/{tg[0][0]}' if tg else '') for f, cf, ct, tg in lat)


def compare(ref, ours, examples, counts, label, item):
    """Count one sentence: identical tokens? identical tags? why not?"""
    if ref is None:
        counts[f'{label}: no reference lattice'] += 1
        return None
    tok_same = [t[:3] for t in ref] == [t[:3] for t in ours]
    counts[f'{label}: sentences'] += 1
    if tok_same:
        counts[f'{label}: tokens identical'] += 1
        tag_same = [t[3] for t in ref] == [t[3] for t in ours]
        counts[f'{label}: tokens and tags identical'] += 1 if tag_same else 0
        for x, y in zip(ref, ours):
            counts[f'{label}: tokens compared for tags'] += 1
            if x[3] == y[3]:
                counts[f'{label}: token tags identical'] += 1
            else:
                cat = f'tag {x[3][0][0] if x[3] else "-"} (ref) vs {y[3][0][0] if y[3] else "-"} (Orca)'
                ex = examples.setdefault(label + ' tags', {}).setdefault(cat, [])
                ex.append(None)
                if len(ex) <= 5:
                    ex[-1] = {'id': item['id'], 'token': x[0], 'text': item['text']}
        return tag_same
    cat = token_category(ref, ours)
    ex = examples.setdefault(label + ' tokens', {}).setdefault(cat, [])
    ex.append(None)
    if len(ex) <= 5:
        i = first_diff(ref, ours)
        ex[-1] = {'id': item['id'], 'text': item['text'],
                  'ref': show(ref[max(0, i - 2):i + 3]), 'orca': show(ours[max(0, i - 2):i + 3])}
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int)
    ap.add_argument('--profiles', default=f'{PROFILES}/*/', help='glob of profile directories (default: dev)')
    ap.add_argument('--texts', help='a file with one sentence per line, instead of profiles')
    ap.add_argument('--out', default=OUT)
    args = ap.parse_args()
    if args.texts:
        its = [{'id': f'line {i + 1}', 'text': line.rstrip('\n'), 'gold': False, 'profile': None}
               for i, line in enumerate(open(args.texts, encoding='utf-8'))]
    else:
        its = items(args.profiles)
    its = its[:args.limit]
    t0 = time.time()
    ace = ace_lattices([it['text'] for it in its])
    t_ace = time.time() - t0
    t0 = time.time()
    pp = Preprocessor(CONFIG)
    t_load = time.time() - t0
    t0 = time.time()
    ours = []
    for it in its:
        ours.append([(t.form, t.cfrom, t.cto, t.tags) for t in pp.lattice(it['text'])])
    t_ours = time.time() - t0

    counts, examples = collections.Counter(), {}
    for it, a, o in zip(its, ace, ours):
        compare(a, o, examples, counts, 'ACE', it)
        if it['gold']:
            compare(a, o, examples, counts, 'ACE, items with a gold tree', it)
        compare(it['profile'], o, examples, counts, 'profile p-input', it)
        compare(it['profile'], a, examples, counts, 'profile p-input vs ACE', it)

    cats = {}
    for key, d in examples.items():
        cats[key] = [{'category': c, 'sentences_or_tokens': len(v), 'examples': [e for e in v if e]}
                     for c, v in sorted(d.items(), key=lambda kv: -len(kv[1]))]
    result = {
        'profiles': args.texts or args.profiles,
        'items': len(its),
        'ace': ACE, 'grammar': GRAMMAR, 'config': CONFIG,
        'seconds': {'ace_all_items': round(t_ace, 1), 'orca_load': round(t_load, 2),
                    'orca_all_items': round(t_ours, 1)},
        'counts': dict(sorted(counts.items())),
        'differences': cats,
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'w') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    print(f'{len(its)} items; ACE {t_ace:.1f} s, Orca {t_ours:.1f} s (+{t_load:.1f} s loading)')
    for label in ('ACE', 'ACE, items with a gold tree', 'profile p-input', 'profile p-input vs ACE'):
        n = counts[f'{label}: sentences']
        if not n:
            continue
        print(f'\n{label}: {n} sentences')
        print(f'  tokens identical         {counts[f"{label}: tokens identical"]:5d}  '
              f'({100 * counts[f"{label}: tokens identical"] / n:.2f}%)')
        print(f'  tokens and tags identical {counts[f"{label}: tokens and tags identical"]:4d}  '
              f'({100 * counts[f"{label}: tokens and tags identical"] / n:.2f}%)')
        tt = counts[f'{label}: tokens compared for tags']
        if tt:
            print(f'  token tags identical     {counts[f"{label}: token tags identical"]:5d} / {tt}')
        for kind in ('tokens', 'tags'):
            for c in cats.get(f'{label} {kind}', [])[:6]:
                print(f'    {kind}: {c["sentences_or_tokens"]:4d}  {c["category"]}')
    print(f'\nwrote {args.out}')


if __name__ == '__main__':
    main()

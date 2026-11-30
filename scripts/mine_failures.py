#!/usr/bin/env python3
"""Mine unification failures: which constraints does the grammar keep rejecting?

For each sentence Orca cannot analyze, the tagger's best derivation is replayed
(with the other entries of the words under a failing node tried, as in the
parser) and the furthest failure is recorded as a signature: the rule or
lexical entry at the failing node, the feature path, and the two values that
do not unify. Signatures are then compared across sets of sentences:

  control    Redwoods dev sentences Orca rejects although the treebank has a
             gold analysis: the grammar licenses them, so their failures come
             from tagging errors.
  generated  generated sentences ACE does not parse.
  news       news sentences (<= 40 words) on which ACE finished its chart
             without a parse and without a resource error.

A signature much more frequent in the generated and news sets than in the
control is a candidate for a constraint that is too strict (or a construction
the grammar lacks); one as frequent in the control is more likely a tagging
error.

Usage:
  mine_failures.py collect --set control|generated|news --out DIR [--limit N] [--seed 1] [--device cuda]
  mine_failures.py summarize --out DIR
"""
import argparse
import collections
import glob
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
sys.setrecursionlimit(20000)

TAGGER = 'data/models/tagger-2025bothsurf-debertav3large'
NEWS = '/mnt/kesha/llm-syntax-data/tsdb/2025-tiered/results/news-short-16g'
CAUSE = re.compile(r'^(?P<path>[A-Z0-9+*_.\-]+): (?P<a>.+?) & (?P<b>.+)$')


def sentences(which, limit, seed):
    from delphin import itsdb
    out = []
    if which == 'control':
        for p in sorted(glob.glob('data/profiles-2025/dev/*/')):
            ts = itsdb.TestSuite(p)
            gold = {r['i-id'] for r in ts['parse'] if r['readings'] and r['readings'] > 0}
            name = p.rstrip('/').split('/')[-1]
            out += [(f'{name}/{r["i-id"]}', r['i-input']) for r in ts['item'] if r['i-id'] in gold]
    elif which == 'generated':
        for rnd in ('pilot1', 'round2', 'round3'):
            for p in sorted(glob.glob(f'data/generated/{rnd}/profiles/*/')):
                ts = itsdb.TestSuite(p)
                items = {r['i-id']: r['i-input'] for r in ts['item']}
                out += [(f'gen-{rnd}/{r["i-id"]}', items[r['i-id']]) for r in ts['parse'] if r['readings'] == 0]
    elif which == 'news':
        for p in sorted(glob.glob(NEWS + '/*/*/')):
            if not os.path.exists(os.path.join(p, 'relations')):
                continue
            try:
                ts = itsdb.TestSuite(p)
                items = {r['i-id']: r['i-input'] for r in ts['item']}
                rows = list(ts['parse'])
            except Exception:
                continue
            src = p.rstrip('/').split('/')[-2]
            out += [(f'{src}/{r["i-id"]}', items[r['i-id']]) for r in rows
                    if r['readings'] == 0 and not (r['error'] or '').strip()
                    and len(items[r['i-id']].split()) <= 40]
    random.Random(seed).shuffle(out)
    return out[:limit] if limit else out


def signature(where, cause, tree):
    """(kind, node label, path, value a, value b) of a failure."""
    from diagnose_rejections import node_at
    from orca.encoding import Leaf
    parts = where.split(maxsplit=1)
    label = parts[1] if len(parts) > 1 else ''
    if cause.startswith('missing lexical entry'):
        return {'kind': 'missing entry', 'label': label, 'path': '', 'a': '', 'b': ''}
    m = CAUSE.match(cause)
    if not m:
        return {'kind': 'other', 'label': label, 'path': '', 'a': cause[:80], 'b': ''}
    path, a, b = m.group('path'), m.group('a'), m.group('b')
    if path.startswith('TOKENS.') and '+TNT' in path:
        return {'kind': 'POS tag', 'label': label, 'path': path, 'a': a, 'b': '(no token tag fits)'}
    # which daughter: ARGS.FIRST = 0, ARGS.REST.FIRST = 1, ...
    sig = {'kind': 'unification', 'label': label, 'path': path, 'a': a, 'b': b}
    dm = re.match(r'ARGS((?:\.REST)*)\.FIRST\.', path)
    if dm:
        i = dm.group(1).count('.REST')
        node = node_at(tree, parts[0])
        if not isinstance(node, Leaf) and i < len(node.children):
            d = node.children[i]
            sig['daughter'] = d.entry if isinstance(d, Leaf) else d.label
            sig['path'] = path[dm.end():]
            sig['arg'] = i
    return sig


def collect(a):
    from eval_trees import to_leaves
    from orca.encoding import decode
    from orca.tfs.grammar import ReplayFailure
    from orca.tfs.lexicon import _leaf_range, replay_with_entries
    from orca.tokens import lattice_path, token_chart
    from orca_parse import Parser
    os.makedirs(a.out, exist_ok=True)
    path_out = os.path.join(a.out, f'{a.set}.jsonl')
    done = set()
    if os.path.exists(path_out):
        done = {json.loads(l)['id'] for l in open(path_out)}
    P = Parser(tagger=TAGGER, device=a.device)
    stats = collections.Counter()
    with open(path_out, 'a') as f:
        for sid, text in sentences(a.set, a.limit, a.seed):
            if sid in done:
                continue
            rec = {'set': a.set, 'id': sid, 'sentence': text}
            try:
                out = P.parse(text, sid)
            except Exception as e:
                out = {'error': str(e)}
            if out.get('accepted derivations'):
                rec['outcome'] = 'orca parses'
            else:
                try:
                    path = lattice_path(token_chart(text, P.ace, P.dat), P.known)
                    forms = [text[x:y] for _, _, (x, y) in path] if P.surface else [p[0] for p in path]
                    top = P.tag(forms)
                    leaf = [top['leaf'][j][0][0] for j in range(len(forms))]
                    tree = [top['tree'][j][0][0] for j in range(len(forms))]
                    t = decode(to_leaves(forms, leaf, tree))
                    P.fg.reset()
                    replay_with_entries(P.fg, P.lx, t, [p[1] for p in path])
                    rec['outcome'] = 'best guess replays'      # rejected only at the root or by repair limits
                except ReplayFailure as e:
                    rec['outcome'] = 'failure'
                    rec['where'], rec['cause'] = e.where, str(e.cause)
                    rec['signature'] = signature(e.where, str(e.cause), t)
                    try:
                        rg = _leaf_range(t, e.where.split()[0])
                        rec['words'] = forms[rg.start:rg.stop]
                    except Exception:
                        pass
                except Exception as e:
                    rec['outcome'] = 'error'
                    rec['cause'] = f'{type(e).__name__}: {e}'[:300]
            stats[rec['outcome']] += 1
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            f.flush()
            print(sid, rec['outcome'], rec.get('where', '')[:40], '|', rec.get('cause', '')[:80], flush=True)
    print(dict(stats))


def key(s, coarse=False):
    if s['kind'] != 'unification':
        return (s['kind'], s['label'] if s['kind'] != 'POS tag' else '')
    if coarse:
        return ('unification', s['label'], s['path'], s['a'], s['b'])
    return ('unification', s['label'], s.get('arg', ''), s.get('daughter', ''), s['path'], s['a'], s['b'])


def summarize(a):
    recs = collections.defaultdict(list)
    for p in glob.glob(os.path.join(a.out, '*.jsonl')):
        for l in open(p):
            r = json.loads(l)
            recs[r['set']].append(r)
    res = {'outcomes': {k: dict(collections.Counter(r['outcome'] for r in v)) for k, v in recs.items()}}
    for coarse in (True, False):
        counts = {k: collections.Counter(key(r['signature'], coarse) for r in v if r.get('signature'))
                  for k, v in recs.items()}
        ex = collections.defaultdict(list)
        for k, v in recs.items():
            for r in v:
                if r.get('signature') and len(ex[key(r['signature'], coarse)]) < 4:
                    ex[key(r['signature'], coarse)].append({'id': r['id'], 'words': r.get('words', [])[:6],
                                                            'sentence': r['sentence'][:160]})
        nfail = {k: sum(c.values()) or 1 for k, c in counts.items()}
        allk = set().union(*[set(c) for c in counts.values()]) if counts else set()
        rows = []
        for k in allk:
            row = {'signature': list(k)}
            for s in counts:
                row[s] = counts[s][k]
                row[s + ' share'] = round(counts[s][k] / nfail[s], 4)
            gap = sum(counts[s][k] for s in counts if s != 'control')
            gshare = gap / max(1, sum(nfail[s] for s in counts if s != 'control'))
            row['gap sets'] = gap
            row['ratio to control'] = round((gshare + 1e-3) / (counts.get('control', {}).get(k, 0) / nfail.get('control', 1) + 1e-3), 2)
            row['examples'] = ex[k]
            rows.append(row)
        rows.sort(key=lambda r: (-r['gap sets'], -r['ratio to control']))
        res['coarse' if coarse else 'fine'] = rows
    json.dump(res, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(res['outcomes'], indent=1))
    for r in res['coarse'][:40]:
        print(r['gap sets'], {s: r.get(s, 0) for s in recs}, r['ratio to control'], ' | '.join(map(str, r['signature']))[:150])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('collect', 'summarize'))
    ap.add_argument('--set', choices=('control', 'generated', 'news'))
    ap.add_argument('--out', default='analysis/unify-failures')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--device', default='cuda')
    a = ap.parse_args()
    {'collect': collect, 'summarize': summarize}[a.cmd](a)


if __name__ == '__main__':
    main()

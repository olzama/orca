#!/usr/bin/env python3
"""Grammar rejections on raw text, where there is no gold (roadmap O113, option b).

On a treebank sentence a label the grammar rejects is also a non-gold label, so
cross-entropy already pushes it down (O89/O112: no gain). On raw text there is no
gold, and a confirmed rejection is new information. For each raw sentence this:

  1. tags it with the headline tagger (first guess F = the top label everywhere);
  2. replays F once; if the grammar accepts it, there is nothing to learn;
  3. runs repair as the parser does, stopping at the first accepted derivation A
     (best-first, so A is the accepted label sequence closest to F under the tagger);
  4. for each label where F and A differ (leaf, or tree before the last word):
       - 'in A':  A with F's label put back.  Fails -> F's label is rejected in
                  A's context ('single'); accepted -> 'licensed'; the labels do not
                  decode to a tree -> 'ill-formed'.  (O89's swap-one test, culprits.py,
                  with A in place of gold.)
       - 'in F':  F with A's label put in.  Accepted -> this one swap fixes F
                  ('fixes'), which is Olga's definition of a confirmed rejection: L at
                  w, in the context of the rest of F, makes replay fail, and swapping
                  L for another label makes it succeed.
     If no single label is rejected in A's context, pairs of them are tried (as in
     culprits.py).

    rawtext_rejections.py collect --source wikipedia [--pick repaired|fresh] [--limit N]
                                  [--out FILE] [--threads 2] [--device cpu|cuda] [--shard K --shards S]
    rawtext_rejections.py summary FILE [FILE ...] [--json OUT]
    rawtext_rejections.py negatives FILE [FILE ...] --out NEG.jsonl [--strict]

--pick repaired: sentences the earlier raw-text parse (rawtext.py parse) repaired, so their
first guess failed then (the pilot); fresh: sample sentences that rawtext.py never parsed
(not in the raw1 silver training data). Output (resumable) is one line per sentence: id,
forms (as the tagger sees them), status, and for 'done': first, accepted (leaf/tree label
lists), span (failing tokens of F), diff [{kind, pos, first, accepted, p first, p accepted,
in A, in F}], pairs, larger.

`negatives` writes the training file for train_tagger.py --raw-rejections: per sentence
id, forms, rejected [[kind, pos, label]], replace [[kind, pos, label]] (A's label there).
By default a label is a negative when it is rejected in A's context; --strict also
requires that it fixes F alone.
"""
import argparse
import collections
import copy
import glob
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
sys.setrecursionlimit(20000)
RAW = os.path.join(ROOT, 'data', 'rawtext')
OUT = os.path.join(ROOT, 'data', 'rejections', 'rawtext')
MAX_PAIRS = 45


class Collector:
    def __init__(self, tagger, device):
        import repair
        from orca_parse import DEFAULTS, Parser
        self.p = Parser(tagger=tagger or DEFAULTS['tagger'], mode='replay', kbest=1, device=device)
        self.repair = repair
        self.once = copy.copy(self.p.args)          # one replay, no repair
        self.once.kbest, self.once.budget = 1, 1
        self.spans = []
        orig = repair.failing_tokens

        def record(*a, **k):                         # the failing node's tokens, as repair computes them
            out = orig(*a, **k)
            self.spans.append(out)
            return out
        repair.failing_tokens = record

    def _search(self, sid, rforms, toks, top, args):
        r = self.repair
        st = {'id': sid, 'forms': rforms, 'leaf': [None] * len(rforms), 'tree': [None] * len(rforms)}
        r._WORK = (self.p.fg, [st], [top], {sid: toks}, args, self.p.lx)
        r.GOLD_MRS.clear()
        self.spans.clear()
        return r.search(0)

    def accepts(self, sid, rforms, toks, labels):
        """True if the grammar accepts the label sequence as it is, 'ill-formed' if it does not
        decode to a tree, else False."""
        n = len(rforms)
        top = {k: [[(labels[k][j], 0.0, 1.0)] for j in range(n)] for k in ('leaf', 'tree')}
        outcome = self._search(sid, rforms, toks, top, self.once)[0]
        if outcome.startswith('accepted'):
            return True
        return False if self.spans else 'ill-formed'

    def examine(self, sid, text):
        from orca.tokens import lattice_path, token_chart
        p = self.p
        t0 = time.perf_counter()
        path = lattice_path(token_chart(text, p.ace, p.dat), p.known)
        forms = [text[a:b] for _, _, (a, b) in path] if p.surface else [q[0] for q in path]
        rforms = [q[0] for q in path] if p.normalized_lookup else forms
        toks = [q[1] for q in path]
        n = len(forms)
        rec = {'forms': forms, 'n': n}
        if not n:
            rec['status'] = 'no tokens'
            return rec
        top = p.tag(forms)
        t1 = time.perf_counter()
        F = {k: [top[k][j][0][0] for j in range(n)] for k in ('leaf', 'tree')}
        rec['first'] = F
        a = self.accepts(sid, rforms, toks, F)
        rec['span'] = sorted(self.spans[0]) if self.spans and self.spans[0] else None
        if a is True:
            rec.update(status='first accepted', seconds={'tokens+tag': t1 - t0, 'grammar': time.perf_counter() - t1})
            return rec
        outcome, leaf, tree, n_replays = self._search(sid, rforms, toks, top, p.args)[:4]
        rec['replays'] = n_replays
        if not outcome.startswith('accepted'):
            rec.update(status='no repair found', seconds={'tokens+tag': t1 - t0, 'grammar': time.perf_counter() - t1})
            return rec
        A = {'leaf': list(leaf), 'tree': list(tree)}
        rec['accepted'] = A
        prob = {k: [{lab: q for lab, _, q in top[k][j]} for j in range(n)] for k in ('leaf', 'tree')}
        diff = [(k, j) for k in ('leaf', 'tree') for j in range(n)
                if not (k == 'tree' and j == n - 1) and F[k][j] != A[k][j]]

        def put(base, k, j, lab):
            out = {x: list(base[x]) for x in ('leaf', 'tree')}
            out[k][j] = lab
            return out

        ds, ok = [], []
        for i, (k, j) in enumerate(diff):
            inA = self.accepts(sid, rforms, toks, put(A, k, j, F[k][j]))
            inF = self.accepts(sid, rforms, toks, put(F, k, j, A[k][j]))
            ds.append({'kind': k, 'pos': j, 'first': F[k][j], 'accepted': A[k][j],
                       'p first': round(prob[k][j].get(F[k][j], 0.0), 4),
                       'p accepted': round(prob[k][j].get(A[k][j], 0.0), 4),
                       'in A': 'licensed' if inA is True else ('ill-formed' if inA == 'ill-formed' else 'single'),
                       'in F': 'fixes' if inF is True else 'no'})
            if inA is True:
                ok.append(i)
        pairs, larger = [], False
        if diff and len(ok) == len(diff):
            import itertools
            cand = list(itertools.combinations(ok, 2))
            if len(cand) <= MAX_PAIRS:
                for i, i2 in cand:
                    lab = put(A, *diff[i], F[diff[i][0]][diff[i][1]])
                    k2, j2 = diff[i2]
                    lab[k2][j2] = F[k2][j2]
                    if self.accepts(sid, rforms, toks, lab) is not True:
                        pairs.append([i, i2])
            larger = not pairs
        fix_pairs = []                                # no single swap fixes F: which two swaps together do
        if len(diff) > 2 and not any(d['in F'] == 'fixes' for d in ds):
            import itertools
            cand = list(itertools.combinations(range(len(diff)), 2))
            if len(cand) <= MAX_PAIRS:
                for i, i2 in cand:
                    lab = put(F, *diff[i], A[diff[i][0]][diff[i][1]])
                    k2, j2 = diff[i2]
                    lab[k2][j2] = A[k2][j2]
                    if self.accepts(sid, rforms, toks, lab) is True:
                        fix_pairs.append([i, i2])
        rec.update(status='done', diff=ds, pairs=pairs, larger=larger, fix_pairs=fix_pairs,
                   seconds={'tokens+tag': t1 - t0, 'grammar': time.perf_counter() - t1})
        return rec


def pick(source, how):
    sample = [json.loads(l) for l in open(os.path.join(RAW, source, 'sample.jsonl'), encoding='utf-8')]
    parsed = {}
    for f in sorted(glob.glob(os.path.join(RAW, source, 'parse-*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            r = json.loads(l)
            parsed[r['id']] = r['outcome']
    if how == 'repaired':
        return [x for x in sample if parsed.get(x['id']) == 'accepted after repair']
    return [x for x in sample if x['id'] not in parsed]


def collect(a):
    import torch
    torch.set_num_threads(a.threads)
    items = pick(a.source, a.pick)[a.shard::a.shards]
    out_path = a.out or os.path.join(OUT, f'{a.source}-{a.pick}' + (f'-{a.shard}' if a.shards > 1 else '') + '.jsonl')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path, encoding='utf-8'):
            try:
                done.add(json.loads(line)['id'])
            except Exception:
                pass
    t = time.time()
    c = Collector(a.tagger, a.device)
    print(f'loaded in {time.time() - t:.0f} s; {len(items)} candidates, {len(done)} already done', flush=True)
    out = open(out_path, 'a', encoding='utf-8')
    t0, k = time.time(), 0
    for x in items:
        if x['id'] in done:
            continue
        if a.limit and k >= a.limit:
            break
        rec = {'id': x['id'], 'text': x['text']}
        try:
            rec.update(c.examine(x['id'], x['text']))
        except Exception as e:
            rec['status'] = f'error: {type(e).__name__}: {str(e)[:120]}'
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        out.flush()
        k += 1
        if k % 20 == 0:
            print(f'{k} done, {(time.time() - t0) / k:.2f} s/sentence', flush=True)
    out.close()
    print(f'finished: {k} sentences, {(time.time() - t0) / max(k, 1):.2f} s/sentence -> {out_path}', flush=True)


def kind_of(d):
    """Which part of the label the culprit changes: lexical type, lexical rules, unary rules,
    or for tree labels the attachment (delta) or the node label."""
    if d['kind'] == 'leaf':
        f, g = d['first'].split('|'), d['accepted'].split('|')
        parts = [n for n, x, y in zip(('lextype', 'lexrules', 'unaries'), f, g) if x != y]
        return 'leaf: ' + '+'.join(parts)
    f, g = d['first'].split('|', 1), d['accepted'].split('|', 1)
    if len(f) < 2 or len(g) < 2:
        return 'tree: <none>'
    parts = [n for n, x, y in zip(('attachment', 'node'), f, g) if x != y]
    return 'tree: ' + '+'.join(parts)


def load(files):
    for f in files:
        for line in open(f, encoding='utf-8'):
            yield json.loads(line)


def summary(a):
    st, lab, kinds, sec = collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(list)
    ndiff = collections.Counter()
    for r in load(a.files):
        s = r['status'] if not r['status'].startswith('error') else 'error'
        st[s] += 1
        if 'seconds' in r:
            for k, v in r['seconds'].items():
                sec[k].append(v)
        if s != 'done':
            continue
        ds = r['diff']
        ndiff[len(ds) if len(ds) < 4 else '4+'] += 1
        single = [d for d in ds if d['in A'] != 'licensed']
        confirmed = [d for d in single if d['in F'] == 'fixes']
        if confirmed:
            st['done: confirmed (rejected in A, fixes F alone)'] += 1
        if len(ds) == 1:
            st['smallest fix of F: the one differing label'] += 1
        elif any(d['in F'] == 'fixes' for d in ds):
            st['smallest fix of F: one of several differing labels'] += 1
        elif r.get('fix_pairs'):
            st['smallest fix of F: two labels'] += 1
        elif len(ds) == 2:
            st['smallest fix of F: both differing labels (two)'] += 1
        else:
            st['smallest fix of F: three or more labels'] += 1
        if len(single) == 1:
            st['done: exactly one culprit'] += 1
        elif len(single) > 1:
            st['done: two or more culprits'] += 1
        elif r['pairs']:
            st['done: only pair culprits'] += 1
        elif r['larger']:
            st['done: needs three or more labels'] += 1
        for d in ds:
            lab[(d['kind'], d['in A'], d['in F'])] += 1
            if d['in A'] != 'licensed':
                kinds[kind_of(d)] += 1
    out = {'sentences': dict(st), 'labels differing between F and A, per sentence': {str(k): v for k, v in ndiff.items()},
           'labels (kind, in A, in F)': {' '.join(k): v for k, v in sorted(lab.items())},
           'culprit kinds': dict(kinds.most_common()),
           'mean seconds': {k: round(sum(v) / len(v), 3) for k, v in sec.items()}}
    print(json.dumps(out, indent=1))
    if a.json:
        json.dump(out, open(a.json, 'w'), indent=1)


def negatives(a):
    n_s, n_l = 0, 0
    with open(a.out, 'w', encoding='utf-8') as o:
        for r in load(a.files):
            if r['status'] != 'done':
                continue
            rej, rep = [], []
            for d in r['diff']:
                if d['in A'] == 'licensed' or (a.strict and d['in F'] != 'fixes'):
                    continue
                rej.append([d['kind'], d['pos'], d['first']])
                rep.append([d['kind'], d['pos'], d['accepted']])
            if rej:
                o.write(json.dumps({'id': r['id'], 'forms': r['forms'], 'rejected': rej, 'replace': rep},
                                   ensure_ascii=False) + '\n')
                n_s += 1
                n_l += len(rej)
    print(f'{n_l} negative labels on {n_s} sentences -> {a.out}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('collect')
    c.add_argument('--source', required=True, choices=('wikipedia', 'gutenberg'))
    c.add_argument('--pick', default='repaired', choices=('repaired', 'fresh'))
    c.add_argument('--limit', type=int, default=0)
    c.add_argument('--out')
    c.add_argument('--tagger')
    c.add_argument('--device')
    c.add_argument('--threads', type=int, default=2)
    c.add_argument('--shard', type=int, default=0)
    c.add_argument('--shards', type=int, default=1)
    s = sub.add_parser('summary')
    s.add_argument('files', nargs='+')
    s.add_argument('--json')
    n = sub.add_parser('negatives')
    n.add_argument('files', nargs='+')
    n.add_argument('--out', required=True)
    n.add_argument('--strict', action='store_true')
    a = ap.parse_args()
    {'collect': collect, 'summary': summary, 'negatives': negatives}[a.cmd](a)

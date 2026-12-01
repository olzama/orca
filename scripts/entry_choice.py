#!/usr/bin/env python3
"""Choosing among lexical entries of the same type that fit the same word (roadmap O122).

When several entries of the predicted type replay at a position (mate_v1 / mat_v1 for "mating"), Orca keeps
the first in its fixed lookup order. The ERG's ranking model (redwoods.mem) cannot choose: its features name
lexical types and words, never entries, so such analyses get the same score. This script

  counts   counts the entries used in the gold derivations of the Redwoods training profiles
           (analysis/entry-choice/train-entry-counts.json)
  run      parses Redwoods dev or the unseen news sample in replay mode, CPU tagger, with the fixed order or the
           treebank-frequency order (--policy), and for each accepted analysis lists the other analyses that
           differ only in such an entry (orca.tfs.lexicon.entry_variants): their MRS, whether it matches the
           reference (gold on dev, ACE's first reading on news) and their ranking-model score

    entry_choice.py counts
    entry_choice.py run --set dev|news --policy fixed|freq [--limit N] [--shard K/N] --out OUT.json
    entry_choice.py summary          (analysis/entry-choice/summary.json)
"""
import argparse
import collections
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
sys.setrecursionlimit(20000)
OUT = os.path.join(ROOT, 'analysis/entry-choice')
COUNTS = os.path.join(OUT, 'train-entry-counts.json')
LEX = re.compile(r'\(\d+ (\S+) -?[\d.]+(?:e-?\d+)? \d+ \d+ \("')


def cmd_counts(a):
    from delphin import tsdb
    c = collections.Counter()
    n = 0
    for prof in sorted(glob.glob(os.path.join(ROOT, 'data/profiles-2025/train/*'))):
        if not os.path.exists(os.path.join(prof, 'relations')):
            continue
        names = [f.name for f in tsdb.read_schema(prof)['result']]
        with tsdb.open(prof, 'result') as rows:
            for line in rows:
                d = tsdb.split(line)[names.index('derivation')]
                if d:
                    n += 1
                    c.update(LEX.findall(d))
    os.makedirs(OUT, exist_ok=True)
    json.dump({'derivations': n, 'counts': dict(c.most_common())}, open(COUNTS, 'w'), indent=0)
    print(n, 'derivations,', len(c), 'entries')


def leaves_of(t):
    from orca.encoding import Leaf
    out = []

    def walk(x):
        if isinstance(x, Leaf):
            out.append(x)
        else:
            for k in x.children:
                walk(k)
    walk(t)
    return out


def cmd_run(a):
    from compare_mrs import normalized, to_pydelphin
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    from eval_trees import to_leaves
    from orca.encoding import decode
    from orca.tfs.fast import extract
    from orca.tfs.lexicon import entry_variants
    from orca_parse import Parser
    if a.set == 'dev':
        from check_raw_tokens import raw_inputs
        from delphin import tsdb
        from llm_label import read
        split = os.path.join(ROOT, 'data/profiles-2025/dev')
        raw, refs = raw_inputs(split), {}
        for prof in sorted(glob.glob(os.path.join(split, '*'))):
            if not os.path.exists(os.path.join(prof, 'relations')):
                continue
            names = [f.name for f in tsdb.read_schema(prof)['result']]
            with tsdb.open(prof, 'result') as rows:
                for line in rows:
                    rec = tsdb.split(line)
                    if rec[names.index('derivation')]:
                        refs[f"{os.path.basename(prof)}/{rec[names.index('parse-id')]}"] = rec[names.index('mrs')]
        items = [(s['id'], raw[s['id']]) for s in read(os.path.join(ROOT, 'data/encoded-2025-bothall-surface/dev.jsonl'))]
    else:
        from corpus_modes import load_sample
        s, texts = load_sample(os.path.join(ROOT, 'analysis/corpus-modes-unseen'))
        items = [(x['id'], texts[x['id']][0]) for x in s]
        refs = {x['id']: texts[x['id']][1] for x in s if texts[x['id']][1]}
    items = items[:a.limit]
    if a.shard:
        k, n = map(int, a.shard.split('/'))
        items = items[k::n]
    p = Parser(device='cpu', entry_order='treebank' if a.policy == 'freq' else 'fixed')
    me_type, gen = p.lx.type_of.get, p.generic
    last = {}
    real_replay = p.fg.replay_tree

    depth = [0]

    def spy(tree, tokens, *args, **kw):          # the chosen analysis is the last whole tree parse() replays
        if depth[0] == 0:                        # (replay_tree calls itself on subtrees: keep the outermost call)
            last['tree'], last['tokens'] = tree, tokens
        depth[0] += 1
        try:
            return real_replay(tree, tokens, *args, **kw)
        finally:
            depth[0] -= 1
    p.fg.replay_tree = spy
    p.parse('The dog barked.')

    def same(m, ref):
        try:
            return bool(M.is_isomorphic(normalized(m), ref, properties=False))
        except Exception:
            return False

    recs, c = [], collections.Counter()
    t_parse = t_var = 0.0
    for sid, text in items:
        t0 = time.perf_counter()
        r = p.parse(text, sid)
        t_parse += time.perf_counter() - t0
        m = r.pop('_mrs_obj', None)
        ref = normalized(simplemrs.decode(refs[sid])) if sid in refs else None
        rec = {'id': sid, 'analysis': m is not None, 'reference': ref is not None}
        c['sentences'] += 1
        c['with analysis'] += m is not None
        if m is None:
            recs.append(rec)
            continue
        resolved, tokens = last['tree'], last['tokens']
        rec['same as reference'] = ref is not None and same(m, ref)
        c['same as reference'] += rec['same as reference']
        t0 = time.perf_counter()
        lab = r['labels']
        rforms = [f for lf in leaves_of(resolved) for f in lf.forms]
        try:
            typed = decode(to_leaves(rforms, lab['leaf'], lab['tree']))
            alts = entry_variants(p.fg, p.lx, typed, tokens, resolved)
        except Exception as e:
            rec['variant error'] = f'{type(e).__name__}: {e}'[:200]
            alts = []
        chosen = [lf.entry for lf in leaves_of(resolved)]
        base_score = p.me.score(resolved, me_type, gen)
        vs = []
        for alt in alts:
            ents = [lf.entry for lf in leaves_of(alt)]
            i = next(j for j, (x, y) in enumerate(zip(chosen, ents)) if x != y)
            p.fg.reset()
            fs, _ = real_replay(alt, tokens)
            m2 = to_pydelphin(extract(p.fg, fs))
            vs.append({'position': i, 'chosen': chosen[i][6:], 'other': ents[i][6:],
                       'score difference': p.me.score(alt, me_type, gen) - base_score,
                       'same MRS as chosen': same(m2, normalized(m)),
                       'same as reference': ref is not None and same(m2, ref)})
        t_var += time.perf_counter() - t0
        if vs:
            rec['variants'] = vs
            c['with same-type alternatives'] += 1
            c['... whose MRS differs'] += any(not v['same MRS as chosen'] for v in vs)
            c['... reference only among the alternatives'] += (not rec['same as reference']) and any(v['same as reference'] for v in vs)
            c['... alternative scored differently by the ranking model'] += any(abs(v['score difference']) > 1e-9 for v in vs)
        recs.append(rec)
    res = {'set': a.set, 'policy': a.policy, 'shard': a.shard, 'counts': dict(c),
           'parse seconds': t_parse, 'variant seconds': t_var, 'records': recs}
    json.dump(res, open(a.out, 'w'), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != 'records'}, indent=1))


def cmd_summary(a):
    """Per set: fixed order against treebank frequency (same as reference, analyses), how often same-type
    alternatives occur and change the MRS, whether the ranking model ever separates them, and time."""
    from orca.tfs.grammar import Grammar
    from orca.tfs.lexicon import Lexicon
    erg = os.path.join(ROOT, 'data/erg/2025')
    type_of = Lexicon(Grammar(os.path.join(erg, 'english.tdl')), erg).type_of
    counts = json.load(open(COUNTS))['counts']
    out = {}
    for st in ('dev', 'news'):
        runs = {}
        for pol in ('fixed', 'freq'):
            f = os.path.join(OUT, f'{st}-{pol}.json')
            if os.path.exists(f):
                runs[pol] = json.load(open(f))
        if len(runs) < 2:
            continue
        fx, fq = ({r['id']: r for r in runs[k]['records']} for k in ('fixed', 'freq'))
        changed = [i for i in fx if fx[i].get('same as reference') != fq[i].get('same as reference')
                   or fx[i]['analysis'] != fq[i]['analysis']]
        vs = [v for r in fx.values() for v in r.get('variants', [])]
        for v in vs:
            v['same type'] = type_of.get(v['chosen']) == type_of.get(v['other'])
        same_t = [r for r in fx.values() if any(v['same type'] for v in r.get('variants', []))]
        other_t = [r for r in fx.values() if any(not v['same type'] for v in r.get('variants', []))]

        def rank_choice(r):            # the ranking model choosing among the chosen analysis and its alternatives
            best = max(r.get('variants', []), key=lambda v: v['score difference'], default=None)
            if best is None or best['score difference'] <= 1e-9:
                return r.get('same as reference')
            return best['same as reference']
        rank = sum(bool(rank_choice(r)) for r in fx.values() if r['analysis'])
        pairs = collections.Counter((v['chosen'], v['other']) for v in vs if not v['same MRS as chosen'])
        out[st] = {
            'sentences': len(fx),
            'fixed order': {k: runs['fixed']['counts'].get(k, 0) for k in ('with analysis', 'same as reference')},
            'treebank frequency': {k: runs['freq']['counts'].get(k, 0) for k in ('with analysis', 'same as reference')},
            'sentences whose outcome differs': len(changed),
            'differing': [{'id': i, 'fixed': fx[i].get('same as reference'), 'freq': fq[i].get('same as reference'),
                           'fixed analysis': fx[i]['analysis'], 'freq analysis': fq[i]['analysis']} for i in changed],
            'ranking model choosing among the alternatives (fixed run)': {'same as reference': rank},
            'sentences with alternatives of the same type': len(same_t),
            '... same type, MRS differs': sum(any(v['same type'] and not v['same MRS as chosen'] for v in r['variants']) for r in same_t),
            '... same type, ranking-model score differs': sum(any(v['same type'] and abs(v['score difference']) > 1e-9 for v in r['variants']) for r in same_t),
            '... same type, reference only among the alternatives': sum((not r.get('same as reference')) and any(v['same type'] and v['same as reference'] for v in r['variants']) for r in same_t),
            'same-type alternatives': [[r['id'], v['chosen'], v['other'], counts.get(v['chosen'], 0), counts.get(v['other'], 0), r.get('same as reference'), v['same as reference'], v['score difference']] for r in same_t for v in r['variants'] if v['same type']],
            'sentences with alternatives of another type (word fallback, generic entries)': len(other_t),
            '... other type, reference only among the alternatives': sum((not r.get('same as reference')) and any((not v['same type']) and v['same as reference'] for v in r['variants']) for r in other_t),
            'alternative positions': len(vs),
            'alternative positions with a different MRS': sum(not v['same MRS as chosen'] for v in vs),
            'largest ranking-model score difference': max((abs(v['score difference']) for v in vs), default=0.0),
            'entry pairs with a different MRS (chosen, other: positions)': [[a_, b_, n] for (a_, b_), n in pairs.most_common()],
            'parse seconds per sentence': {k: runs[k]['parse seconds'] / len(fx) for k in runs},
        }
    json.dump(out, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('differing',)} for k, v in out.items()}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('counts', 'run', 'summary'))
    ap.add_argument('--set', choices=('dev', 'news'), default='dev')
    ap.add_argument('--policy', choices=('fixed', 'freq'), default='fixed')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--shard')
    ap.add_argument('--out')
    a = ap.parse_args()
    {'counts': cmd_counts, 'run': cmd_run, 'summary': cmd_summary}[a.cmd](a)


if __name__ == '__main__':
    main()

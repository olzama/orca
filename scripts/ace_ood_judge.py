#!/usr/bin/env python3
"""Roadmap O90 step 2: is ACE's first reading better than its second out of domain?

For each sentence with ACE's n best readings (scripts/ace_nbest.py output), readings are grouped by meaning
(the multiset of DMRS predicates and links, llm_rank.facts on the normalized MRS). "Second" is the
highest-ranked reading whose meaning differs from the first one. The two are shown to the pairwise judge of
scripts/adjudicate.py (variant v2: facts plus neutral paraphrases) in random order, by the facts the other
reading lacks; the judge does not know which reading is ACE's first.

    ace_ood_judge.py survey  --nbest N.jsonl --out DIR [--workers 2] [--profiles DEV_DIR]
        -> DIR/survey.jsonl: per sentence, readings, distinct meanings, rank of the second meaning,
           differing facts and their category (with --profiles: which meaning gold has)
    ace_ood_judge.py prepare --out DIR [--per-domain 100] [--seed 90] [--limit K] [--paraphrase]
        -> DIR/items.jsonl (as adjudicate.py; "first" says where ACE's first reading is), paraphrases.jsonl
    ace_ood_judge.py run     --out DIR [--paraphrase]        (adjudicate.py run: calls.jsonl)
    ace_ood_judge.py score   --out DIR                        -> DIR/score.json
    ace_ood_judge.py stats   --out DIR[,DIR2] [--save S.json]  survey summary per domain
    ace_ood_judge.py dev-input --profiles DEV_DIR --out S.jsonl [--n 100] [--seed 90]
        -> dev sentences (raw input) for ace_nbest.py
"""
import argparse
import collections
import json
import multiprocessing
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
sys.setrecursionlimit(20000)

# Grammar-internal predicates that build structure (not words).
STRUCTURAL = {'compound', 'appos', 'implicit_conj', 'subord', 'parenthetical', 'poss', 'part_of', 'loc_nonsp',
              'nominalization', 'unknown', 'with_p', 'measure', 'colon_p_namely', 'colon_v_id', 'generic_entity',
              'eventuality', 'elliptical_n', 'ellipsis_ref', 'relative_mod', 'focus_d', 'parg_d', 'temp_loc_x'}
CATEGORIES = ('word sense', 'word choice', 'structural predicate', 'modifier attachment', 'argument structure',
              'scope or label only', 'quantifier only')


def facts_of(mrs_text):
    from delphin.codecs import simplemrs
    from compare_mrs import normalized
    from llm_rank import facts
    return facts(normalized(simplemrs.decode(mrs_text)))


def node_pred(f):
    return f[5:] if f.startswith('node ') else None


def lemma(p):
    p = re.sub(r'\(".*"\)$', '', p)
    parts = p.split('_')
    if p in STRUCTURAL or p.endswith('_q') and len(parts) == 2 or len(parts) < 2:
        return None
    if parts[1] not in ('n', 'v', 'a', 'p', 'c', 'x', 'q', 'u', 'd') and not (len(parts) > 2 and parts[-2] in ('n', 'v', 'a', 'p', 'c', 'x', 'q', 'u')):
        return None
    return parts[0]


def link_parts(f):
    m = re.match(r'^(\S+) -(\S+?)(/\S+)?-> (\S+)$', f)
    return (m.group(1), m.group(2), m.group(3) or '', m.group(4)) if m else None


def categorize(only1, only2):
    """Simple categories from the facts in only one of the two readings; first match wins for 'primary'."""
    n1 = [node_pred(f) for f in only1 if node_pred(f)]
    n2 = [node_pred(f) for f in only2 if node_pred(f)]
    l1 = [link_parts(f) for f in only1 if not node_pred(f)]
    l2 = [link_parts(f) for f in only2 if not node_pred(f)]
    l1, l2 = [x for x in l1 if x], [x for x in l2 if x]
    tags = []
    lem1 = {lemma(p) for p in n1} - {None}
    lem2 = {lemma(p) for p in n2} - {None}
    if lem1 & lem2:
        tags.append('word sense')
    if (lem1 ^ lem2):
        tags.append('word choice')
    if any(p in STRUCTURAL or p.split('(')[0] in STRUCTURAL or re.match(r'^(and|or|but)_c', p) for p in n1 + n2):
        tags.append('structural predicate')
    if not n1 and not n2 or all(p.endswith('_q') for p in n1 + n2):
        k1 = {(h, r, d) for h, r, _, d in l1}
        k2 = {(h, r, d) for h, r, _, d in l2}
        if l1 and l2 and k1 == k2:
            tags.append('scope or label only')
        elif l1 or l2:
            # a modifier (preposition, adverb, adjective, grammar-internal relation) whose ARG1 points elsewhere
            moved = {(h, r) for h, r, _, d in l1} & {(h, r) for h, r, _, d in l2}
            if any(r == 'ARG1' and (h in STRUCTURAL or re.search(r'_(p|a|x)(_|$)', h)) for h, r in moved):
                tags.append('modifier attachment')
            else:
                tags.append('argument structure')
        elif n1 or n2:
            tags.append('quantifier only')
    if not tags:
        tags.append('word choice' if (n1 or n2) else 'argument structure')
    primary = next(c for c in CATEGORIES if c in tags)
    return primary, tags


def survey_line(line, gold=None):
    r = json.loads(line)
    out = {k: r.get(k) for k in ('domain', 'id', 'sentence', 'error')}
    rs = r.get('readings') or []
    out['readings'] = len(rs)
    meanings, rank_of = [], []
    for x in rs:
        try:
            f = facts_of(x['mrs'])
        except Exception:
            f = None
        rank_of.append(f)
        if f is not None and f not in meanings:
            meanings.append(f)
    out['meanings'] = len(meanings)
    out['meaning sizes'] = [sum(1 for f in rank_of if f == m) for m in meanings]
    if gold is not None:
        try:
            gf = facts_of(gold)
            out['gold meaning'] = next((i + 1 for i, m in enumerate(meanings) if m == gf), 0)  # 0: not in the n best
        except Exception:
            out['gold meaning'] = None
    if len(meanings) >= 2 and rank_of[0] is not None:
        first, second = meanings[0], meanings[1]
        out['second rank'] = next(i + 1 for i, f in enumerate(rank_of) if f == second)
        o, a = sorted((first - second).elements()), sorted((second - first).elements())
        out['only first'], out['only second'] = o, a
        out['category'], out['tags'] = categorize(o, a)
    return out


def _survey_worker(args):
    line, gold = args
    return survey_line(line, gold)


def gold_mrs(profiles):
    from delphin import tsdb
    import glob
    ref = {}
    for prof in sorted(glob.glob(os.path.join(profiles, '*'))):
        if not os.path.exists(os.path.join(prof, 'relations')):
            continue
        names = [f.name for f in tsdb.read_schema(prof)['result']]
        with tsdb.open(prof, 'result') as rows:
            for line in rows:
                x = tsdb.split(line)
                if x[names.index('mrs')]:
                    ref[f"{os.path.basename(prof)}/{x[names.index('parse-id')]}"] = x[names.index('mrs')]
    return ref


def survey(a):
    os.makedirs(a.out, exist_ok=True)
    gold = gold_mrs(a.profiles) if a.profiles else None

    def lines():
        with open(a.nbest) as f:          # streamed: the file is large
            for line in f:
                yield line, (gold.get(json.loads(line)['id']) if gold else None)

    with multiprocessing.Pool(a.workers) as pool, open(os.path.join(a.out, 'survey.jsonl'), 'w') as out:
        for n, rec in enumerate(pool.imap(_survey_worker, lines(), chunksize=4), 1):
            out.write(json.dumps(rec, ensure_ascii=False) + '\n')
            if n % 100 == 0:
                print(n, flush=True)


def prepare(a):
    import adjudicate
    recs = [json.loads(l) for l in open(os.path.join(a.out, 'survey.jsonl'))]
    rng = random.Random(a.seed)
    by_dom = collections.defaultdict(list)
    for r in recs:
        if r.get('meanings', 0) >= 2 and 'only first' in r:
            by_dom[r['domain'] or 'dev'].append(r)
    chosen = []
    for d in sorted(by_dom):
        pool = sorted(by_dom[d], key=lambda r: r['id'])
        chosen += rng.sample(pool, min(a.per_domain, len(pool)))
    rng.shuffle(chosen)              # domains mixed in the judge's batches
    items = []
    for r in chosen:
        first_a = rng.random() < 0.5
        items.append({'id': r['id'], 'domain': r['domain'] or 'dev', 'sentence': r['sentence'],
                      'A': r['only first'] if first_a else r['only second'],
                      'B': r['only second'] if first_a else r['only first'],
                      'first': 'A' if first_a else 'B', 'second rank': r['second rank'], 'category': r['category'],
                      **({'gold meaning': r['gold meaning']} if 'gold meaning' in r else {})})
    if a.limit:
        items = items[:a.limit]
    if a.paraphrase:
        n = adjudicate.add_paraphrases(a, items)
        print('paraphrased', n, 'of', len(items))
    with open(os.path.join(a.out, 'items.jsonl'), 'w') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + '\n')
    st = {'candidates per domain': {d: len(v) for d, v in by_dom.items()}, 'items': len(items),
          'per domain': dict(collections.Counter(it['domain'] for it in items)), 'seed': a.seed}
    json.dump(st, open(os.path.join(a.out, 'prepare.json'), 'w'), indent=1)
    print(json.dumps(st, indent=1))


def run(a):
    import adjudicate
    adjudicate.run(a)


def cost(out):
    c = 0.0
    for name in ('paraphrases.jsonl', 'calls.jsonl'):
        p = os.path.join(out, name)
        if os.path.exists(p):
            c += sum(json.loads(l).get('cost_usd') or 0 for l in open(p))
    return c


def score(a):
    items = [json.loads(l) for l in open(os.path.join(a.out, 'items.jsonl'))]
    ans = {}
    for l in open(os.path.join(a.out, 'calls.jsonl')):
        ans.update(json.loads(l)['answers'])
    by_dom, by_cat, by_id = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), {}
    gold_vs_judge = collections.Counter()
    for it in items:
        x = ans.get(it['id'])
        v = 'unanswered' if x is None else x.lower() if x in ('BOTH', 'NEITHER') else 'first' if x == it['first'] else 'second'
        by_id[it['id']] = v
        by_dom[it['domain']][v] += 1
        by_cat[it['category']][v] += 1
        if 'gold meaning' in it:
            g = {1: 'gold = first', 2: 'gold = second'}.get(it['gold meaning'], 'gold = neither of the two')
            gold_vs_judge[f'{g} | judge: {v}'] += 1
    res = {'by domain': {d: dict(c) for d, c in by_dom.items()}, 'by category': {k: dict(c) for k, c in by_cat.items()},
           'cost_usd': round(cost(a.out), 2), 'by_id': by_id}
    if gold_vs_judge:
        res['dev: gold vs judge'] = dict(sorted(gold_vs_judge.items()))
    json.dump(res, open(os.path.join(a.out, 'score.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != 'by_id'}, indent=1))


def stats(a):
    """Survey summary per domain, over all sentences (--out: one or more survey dirs, comma-separated)."""
    import statistics
    recs = [json.loads(l) for d in a.out.split(',') for l in open(os.path.join(d, 'survey.jsonl'))]
    by = collections.defaultdict(list)
    for r in recs:
        by[r['domain'] or 'dev'].append(r)
    res = {}
    for d, rs in by.items():
        p = [r for r in rs if r['readings']]
        m2 = [r for r in p if r['meanings'] >= 2]
        res[d] = {'sentences': len(rs), 'with readings': len(p), 'readings = 30': sum(r['readings'] == 30 for r in p),
                  'median meanings in n best': statistics.median(r['meanings'] for r in p),
                  'mean meanings in n best': round(statistics.mean(r['meanings'] for r in p), 1),
                  'readings sharing the first meaning (median)': statistics.median(r['meaning sizes'][0] for r in p if r['meaning sizes']),
                  '>= 2 meanings': len(m2),
                  'second meaning at rank': dict(sorted(collections.Counter(min(r['second rank'], 4) for r in m2 if 'second rank' in r).items())),
                  'category': dict(collections.Counter(r['category'] for r in m2 if 'category' in r).most_common()),
                  'tags (any)': dict(collections.Counter(t for r in m2 for t in r.get('tags', [])).most_common())}
        if any('gold meaning' in r for r in rs):
            res[d]['gold meaning'] = dict(sorted(collections.Counter(r.get('gold meaning') for r in p).items(), key=lambda kv: (kv[0] is None, kv[0])))
    print(json.dumps(res, indent=1))
    if a.save:
        json.dump(res, open(a.save, 'w'), indent=1)


def dev_input(a):
    from check_raw_tokens import raw_inputs
    gold = gold_mrs(a.profiles)
    raw = raw_inputs(a.profiles)
    ids = sorted(i for i in raw if i in gold)
    pick = sorted(random.Random(a.seed).sample(ids, a.n))
    clean = lambda t: re.sub(r'\s+', ' ', re.sub(r'[⌊⌋•]', '', t)).strip()
    with open(a.out, 'w') as f:
        for i in pick:
            f.write(json.dumps({'domain': 'dev', 'id': i, 'sentence': clean(raw[i])}, ensure_ascii=False) + '\n')
    print(len(pick), 'of', len(ids))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('survey', 'prepare', 'run', 'score', 'dev-input', 'stats'))
    ap.add_argument('--nbest')
    ap.add_argument('--profiles')
    ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--per-domain', type=int, default=100)
    ap.add_argument('--seed', type=int, default=90)
    ap.add_argument('--n', type=int, default=100)
    ap.add_argument('--limit', type=int)
    ap.add_argument('--batch', type=int, default=5)
    ap.add_argument('--parallel', type=int, default=4)
    ap.add_argument('--model', default='claude-opus-5-5')
    ap.add_argument('--paraphrase', action='store_true')
    ap.add_argument('--save', help='stats: write the summary here')
    a = ap.parse_args()
    {'survey': survey, 'prepare': prepare, 'run': run, 'score': score, 'dev-input': dev_input, 'stats': stats}[a.cmd](a)


if __name__ == '__main__':
    main()

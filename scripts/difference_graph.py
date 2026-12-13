#!/usr/bin/env python3
"""Kind of difference between two analyses, by comparing their meaning graphs (O116; the graph-based alternative to
scripts/difference_kind.py, which matches words by their character spans).

Both MRSs are converted to EDS graphs and compared by isomorphism: node for node and argument for argument, with no
reference to words or character positions. Before the comparison both graphs are put into a normal form by an
explicit list of equivalences:

  E1 sense and part of speech  a surface predicate counts by its lemma only (_cost_v_1 = _cost_v_2,
                               _superior_a_1 = _superior_n_1)
  E2 name or common noun       named("Board") = _board_n_*; the abstract quantifiers that come with the choice
                               (udef_q, proper_q, number_q, pronoun_q) count as one
  E3 compound or adjective     a noun-noun compound, compound(head, dep) with an abstract quantifier on dep, is
                               written as dep -ARG1-> head, the way an adjective modifying head is

Graphs equal under E1-E3: "same graph". If not, two argument-or-modifier rewrites are tried:

  A1 selected preposition      a preposition p with ARG1 h and ARG2 y in one reading, missing in the other, is
                               replaced by a direct link h -> y (any role): equal now means the other reading
                               selects the PP as an argument ("know about", "cluster of", "switch from ... to")
  A2 predicative complement    v -> p and p -ARG1-> n, where v -> n too (p a preposition, n a noun), is rewritten as
                               p -ARG1-> v ("have X in stock" with "in stock" said of X, as a modifier of having)

and the reading that needed the rewrite (A1: the one without p; A2: the one rewritten) is the argument reading.
Anything else is a meaning difference.

    difference_graph.py --review analysis/review-groups/dev/kelp-review.jsonl \
        [--verdicts analysis/review-groups/dev/kelp-review.verdicts.jsonl] [--compare WORDS.json] --out OUT.json
"""
import argparse
import collections
import json
import re
import warnings

warnings.filterwarnings('ignore')
ABSTRACT_Q = {'udef_q', 'proper_q', 'number_q', 'pronoun_q'}
PREP = re.compile(r'_p(_|$)')


def mrs_of(s):
    from delphin.codecs import simplemrs
    return simplemrs.decode(re.sub(r'CARG: ([^\s"\]]+)', r'CARG: "\1"', s))


def label(pred, carg):
    p = str(pred)
    if p == 'named':
        return carg.lower()                                      # E2
    if p in ABSTRACT_Q:
        return 'q'                                               # E2
    m = re.match(r'^_(.+?)_([a-z]+)(?:_(.+))?$', p)
    if m:                                                        # E1: _lemma_pos_sense -> lemma
        lemma = m[1].split('/')[0].lower()
        return lemma + '_' + m[2] if m[2] in ('q', 'c') else lemma   # quantifiers and conjunctions keep their kind
    return p + (f'({carg})' if carg is not None else '')


def graph(mrs_string):
    """networkx DiGraph in normal form E1-E3; node attribute 'label', 'pred'; edge attribute 'role'."""
    import networkx as nx
    from delphin import eds
    e = eds.from_mrs(mrs_of(mrs_string))
    g = nx.DiGraph()
    for n in e.nodes:
        g.add_node(n.id, label=label(n.predicate, n.carg), pred=str(n.predicate))
    for n in e.nodes:
        for r, t in (n.edges or {}).items():
            if t in g:
                g.add_edge(n.id, t, role=r)
    # E3: compound(head, dep) -> dep -ARG1-> head; dep's abstract quantifier goes
    for c in [n for n, d in g.nodes(data=True) if d['pred'] == 'compound']:
        out = {d['role']: t for _, t, d in g.out_edges(c, data=True)}
        if 'ARG1' in out and 'ARG2' in out and g.in_degree(c) == 0:
            head, dep = out['ARG1'], out['ARG2']
            for q in [s for s, _, d in g.in_edges(dep, data=True) if d['role'] == 'BV' and g.nodes[s]['label'] == 'q']:
                g.remove_node(q)
            g.remove_node(c)
            g.add_edge(dep, head, role='ARG1')
    return g


def iso(a, b):
    import networkx as nx
    return nx.is_isomorphic(a, b, node_match=lambda x, y: x['label'] == y['label'],
                            edge_match=lambda x, y: x['role'] == y['role'] or '*' in (x['role'], y['role']))


def drop_prepositions(g, other):
    """A1 on g: the prepositions g has more of than `other` (by lemma) replaced by a direct link (any role)."""
    have = collections.Counter(d['label'] for _, d in other.nodes(data=True) if PREP.search(d['pred']))
    mine = collections.Counter(d['label'] for _, d in g.nodes(data=True) if PREP.search(d['pred']))
    extra = mine - have
    if not extra:
        return None
    g = g.copy()
    for p in [n for n, d in g.nodes(data=True) if PREP.search(d['pred']) and d['label'] in extra]:
        if extra[g.nodes[p]['label']] <= 0:
            continue
        out = {d['role']: t for _, t, d in g.out_edges(p, data=True)}
        if 'ARG1' not in out or 'ARG2' not in out or g.in_degree(p) or len(out) != 2:
            continue
        extra[g.nodes[p]['label']] -= 1
        g.remove_node(p)
        g.add_edge(out['ARG1'], out['ARG2'], role='*')
    return g if sum(extra.values()) == 0 else None


def predicative(g):
    """A2 on g: (rewritten graph, number of rewrites)."""
    g, n = g.copy(), 0
    for p in [x for x, d in g.nodes(data=True) if PREP.search(d['pred'])]:
        out = {d['role']: t for _, t, d in g.out_edges(p, data=True)}
        noun = out.get('ARG1')
        if noun is None or not re.search(r'_n(_|$)|^named$|^pron$', g.nodes[noun]['pred']):
            continue
        for v, _, d in list(g.in_edges(p, data=True)):
            if g.has_edge(v, noun):
                g.remove_edge(v, p)
                g.remove_edge(p, noun)
                g.add_edge(p, v, role='ARG1')
                n += 1
                break
    return g, n


def kind(a_mrs, b_mrs):
    a, b = graph(a_mrs), graph(b_mrs)
    if iso(a, b):
        return 'same graph', None
    for m, other, side in ((a, b, 'b'), (b, a, 'a')):        # m has the extra preposition: the other is the argument
        d = drop_prepositions(m, other)
        if d is not None and iso(d, other):
            return 'argument or modifier', side
    (pa, na), (pb, nb) = predicative(a), predicative(b)
    if na != nb and iso(pa, pb):
        return 'argument or modifier', 'a' if na > nb else 'b'
    return 'meaning', None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--review', required=True)
    ap.add_argument('--verdicts')
    ap.add_argument('--compare', help='difference_kind.py output, to cross-tabulate the two methods')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    items = [json.loads(l) for l in open(a.review)]
    verdict = {}
    if a.verdicts:
        for l in open(a.verdicts):
            r = json.loads(l)
            if r.get('author', 'olga') == 'olga':
                verdict[r['id']] = r['verdict']
    rows, count = [], collections.Counter()
    for it in items:
        try:
            k, winner = kind(it['a']['mrs'], it['b']['mrs'])
        except Exception:
            k, winner = 'unreadable', None
        rows.append({'id': it['id'], 'sentence': it['sentence'], 'kind': k, 'argument side': winner,
                     'verdict': verdict.get(it['id'])})
        count[k] += 1
    table = collections.defaultdict(collections.Counter)
    for r in rows:
        if r['verdict']:
            table[r['kind']][r['verdict']] += 1
    out = {'items': len(rows), 'by kind': dict(count),
           'judged items by kind and verdict (a = gold, b = Orca)': {k: dict(v) for k, v in table.items()},
           'argument or modifier: verdict = argument side': sum(
               1 for r in rows if r['verdict'] and r['kind'] == 'argument or modifier' and r['verdict'] == r['argument side'])}
    if a.compare:
        words = {r['id']: r['kind'] for r in json.load(open(a.compare))['rows']}
        out['graph method x word method'] = {f'{k} / {w}': n for (k, w), n in sorted(collections.Counter(
            (r['kind'], words.get(r['id'])) for r in rows).items())}
    out['rows'] = rows
    json.dump(out, open(a.out, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Kelp review order by kind of difference (O116, 2 Dec): each item's gold and Orca MRSs compared as DMRS nodes;
kind 1 structure (same words, other attachment, scope or grouping), 2 word sense (same lemmas, other senses), 5 other,
3 argument or modifier (a preposition in one reading only), 4 names or part of speech. Groups ordered by their best
member's kind (1, 2, 5, 3, 4), groups with unjudged members first; labels get the kind as a prefix.
On the 60 items judged by 1 Dec, 18 of 23 clear meaning differences fall in kinds 1-2 and 16 of 21 names or analysis-only
items in kind 4.    review_order.py FILE.jsonl  (rewrites it; restart kelp.review afterwards)"""
import collections,re
import collections,re
from delphin.codecs import simplemrs
from delphin import dmrs
GLUE={'udef_q','proper_q','number_q','def_explicit_q','pronoun_q','_a_q','compound','appos','implicit_conj','subord',
      'parenthetical','nominalization','generic_entity','loc_nonsp','time_n','unknown','fw_seq','quoted','interval',
      'interval_p_start','interval_p_end','comp_equal','more_comp'}
def parts(m):
    d=dmrs.from_mrs(simplemrs.decode(m))
    nodes={n.id:(n.predicate,n.cfrom,n.cto) for n in d.nodes}
    return collections.Counter(nodes.values()), {(nodes[l.start],l.role,nodes[l.end]) for l in d.links}
def lemma(p):
    m=re.match(r'_(.+?)_([a-z])(?:_|$)',p); return (m.group(1),m.group(2)) if m else None
def kind(ma,mb):
    """1 structure (attachment, scope, grouping), 2 word sense, 3 argument or modifier, 4 names or part of speech, 5 other"""
    na,la=parts(ma); nb,lb=parts(mb)
    da=[p for p,_,_ in (na-nb)]; db=[p for p,_,_ in (nb-na)]
    if 'named' in da+db or 'named_n' in da+db: return 4
    ca=[p for p in da if p not in GLUE]; cb=[p for p in db if p not in GLUE]
    if not ca and not cb: return 1
    la_,lb_=collections.Counter(map(lemma,ca)),collections.Counter(map(lemma,cb))
    if la_==lb_ and None not in la_: return 2                       # same words, other senses
    pa=[p for p in ca if not p.endswith('_p')]; pb=[p for p in cb if not p.endswith('_p')]
    if len(pa)+len(pb) < len(ca)+len(cb):
        lp=collections.Counter(lemma(p)[0] for p in pa+pb if lemma(p))
        if all(v%2==0 for v in lp.values()): return 3               # a preposition in one reading only; heads keep their lemma
    if {l[0] for l in la_ if l}=={l[0] for l in lb_ if l}: return 4  # same lemmas, other part of speech
    return 5


if __name__ == '__main__':
    import json, sys
    F = sys.argv[1]
    rows = [json.loads(l) for l in open(F)]
    NAME = {1: 'meaning: structure', 2: 'meaning: word sense', 5: 'other', 3: 'argument or modifier', 4: 'names or part of speech'}
    RANK = {1: 0, 2: 1, 5: 2, 3: 3, 4: 4}
    K = {}
    for r in rows:
        try:
            K[r['id']] = kind(r['a']['mrs'], r['b']['mrs'])
        except Exception:
            K[r['id']] = 5
    vf = F[:-len('.jsonl')] + '.verdicts.jsonl'
    import os
    judged = {json.loads(l)['id'] for l in open(vf) if l.strip()} if os.path.exists(vf) else set()
    groups = collections.OrderedDict()
    for r in rows:
        groups.setdefault(r['group'], []).append(r)
    order = sorted(enumerate(groups.items()),
                   key=lambda x: (min(RANK[K[m['id']]] for m in x[1][1]), all(m['id'] in judged for m in x[1][1]), x[0]))
    out = []
    for _, (g, ms) in order:
        best = min((K[m['id']] for m in ms), key=RANK.get)
        for m in ms:
            m['group_label'] = f'[{NAME[best]}] ' + re.sub(r'^\[[^]]*\] ', '', m['group_label'])
            m['difference kind'] = NAME[K[m['id']]]
            out.append(m)
    open(F, 'w').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out))
    print(collections.Counter(K.values()))

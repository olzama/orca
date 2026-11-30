"""The M1 sentences of O118 (analysis/unify-failures/FINDINGS.md): failures whose furthest failure is a missing
lexical entry on a generic type, where no generic entry of the proposed type unifies with the token ('no edge').
generic-status.tsv is the per-entry check made for O118 (set, id, word, type, entry, status, TnT tag), copied
from that session's scratch output. Writes m1.jsonl: {set, id, sentence, word, type, tag}."""
import collections
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'unify-failures')
rank = {'kept': 3, 'filtered': 2, 'no edge': 1, 'not found': 0, 'error': 0}
best, info = {}, {}
for l in open(os.path.join(HERE, 'generic-status.tsv')):
    st, rid, w, lab, e, status, tag = l.rstrip('\n').split('\t')
    if (st, rid) not in best or rank[status] > rank[best[(st, rid)]]:
        best[(st, rid)] = status
    info[(st, rid)] = (w, lab, tag)
n = collections.Counter()
with open(os.path.join(HERE, 'm1.jsonl'), 'w') as out:
    for s in ('generated', 'news'):
        seen = set()
        for l in open(os.path.join(D, s + '.jsonl')):
            r = json.loads(l)
            if r['outcome'] != 'failure' or r['sentence'] in seen:
                continue
            seen.add(r['sentence'])
            g = r['signature']
            if g['kind'] != 'missing entry' or g['label'] in ('n_-_c-pl-def_le', 'n_-_m-def_le'):
                continue
            w = re.search(r'for "(.*)"', r['cause']).group(1)
            if g['label'].startswith('pt_') or not re.search(r'\w', w) or '⌊' in w or '⌋' in w or ' ' in w:
                continue
            if best.get((s, r['id'])) != 'no edge':
                continue
            word, lab, tag = info[(s, r['id'])]
            out.write(json.dumps({'set': s, 'id': r['id'], 'sentence': r['sentence'], 'word': word, 'type': lab,
                                  'tag': tag}, ensure_ascii=False) + '\n')
            n[s] += 1
print(dict(n))

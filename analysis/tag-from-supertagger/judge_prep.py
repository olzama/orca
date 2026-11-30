"""Judge items for O121 step 2: news sentences whose first reading changes when the POS tags come from the
supertagger (consistent mode), for ACE (YY input) and for Orca (replay). Same item format and A/B shuffling as
scripts/adjudicate.py prepare; the "orca" side is the reading with the derived tags, the reference the reading
with TnT's tags. Then: adjudicate.py run --out DIR; adjudicate.py score --out DIR.

    judge_prep.py ace  TNT.jsonl DERIVED.jsonl OUT_DIR       (pos_from_supertagger.py ace outputs)
    judge_prep.py orca TNT.json  DERIVED.json  OUT_DIR       (corpus_modes.py run outputs)
"""
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ROOT)
sys.setrecursionlimit(20000)
from delphin.codecs import simplemrs  # noqa: E402
from compare_mrs import normalized  # noqa: E402
from corpus_modes import load_sample  # noqa: E402
from llm_rank import facts  # noqa: E402

kind, tnt_path, der_path, out = sys.argv[1:5]


def read(path):
    if kind == 'ace':
        res = {}
        for l in open(path):
            r = json.loads(l)
            if r['id'] not in res or r.get('mrs'):
                res[r['id']] = r.get('mrs')
        return res
    return {r['id']: r.get('mrs') for r in json.load(open(path))['records']}


tnt, der = read(tnt_path), read(der_path)
_, texts = load_sample(os.path.join(ROOT, 'analysis/corpus-modes-unseen'))
rng = random.Random(7)
items, st = [], collections.Counter()
for sid in sorted(der):          # ACE: only the sentences whose tags changed were parsed again
    a, b = der[sid], tnt.get(sid)
    if a == b:
        continue
    if not a or not b:
        st['analysis only with derived tags' if a else 'analysis only with TnT tags'] += 1
        continue
    try:
        fo, fr = facts(normalized(simplemrs.decode(a))), facts(normalized(simplemrs.decode(b)))
    except Exception:
        st['unreadable MRS'] += 1
        continue
    o, r = sorted((fo - fr).elements()), sorted((fr - fo).elements())
    if not o and not r:
        st['differ only in scope or properties'] += 1
        continue
    first = rng.random() < 0.5
    items.append({'id': sid, 'sentence': texts[sid][0], 'A': o if first else r, 'B': r if first else o,
                  'orca': 'A' if first else 'B'})
    st['to judge'] += 1
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, 'items.jsonl'), 'w') as f:
    for it in items:
        f.write(json.dumps(it, ensure_ascii=False) + '\n')
json.dump(dict(st, **{'orca side': 'reading with POS tags derived from the supertagger (consistent)',
                      'reference side': "reading with TnT's tags"}), open(os.path.join(out, 'prepare.json'), 'w'), indent=1)
print(json.dumps(dict(st)))

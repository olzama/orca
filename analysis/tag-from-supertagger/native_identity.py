"""Check (O121 step 2): Orca's own token mapping (orca/tokenmap.py), printing in ACE's feature order and given
TnT's own tags, gives ACE's token chart as the same text, and replay on it the same outcome.

    native_identity.py dev|news [N]      text identity on the first N sentences (default all), replay on 20
"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ROOT)
import orca.tokens as T  # noqa: E402
from orca.tokenmap import native_token_chart  # noqa: E402
from orca_parse import Parser  # noqa: E402
from pos_from_supertagger import items_of  # noqa: E402

p = Parser(mode='replay', fragments=False, pos_tags='consistent')
ace_chart = T.token_chart


def native(text, ace=None, dat=None):
    p.pos_fixed.tags = [t.tags[0][0] for t in p.pos_tnt.lattice(text)]
    c = native_token_chart(text, p.fg, p.pos_mapper, p.pos_pre)
    p.fg.reset()
    return c


sents = [s for _, s, _ in items_of(sys.argv[1])]
if len(sys.argv) > 2:
    sents = sents[:int(sys.argv[2])]
same, diff = 0, []
for s in sents:
    a, b = ace_chart(s, p.ace, p.dat), native(s)
    if a == b:
        same += 1
    else:
        diff.append(s)
print(json.dumps({'sentences': len(sents), 'same chart text': same, 'first differences': diff[:5]}))
if diff:
    a, b = ace_chart(diff[0], p.ace, p.dat), native(diff[0])
    for x, y in zip(a, b):
        if x != y:
            print(' ACE   ', x[:4], x[4][:2000])
            print(' native', y[:4], y[4][:2000])
            break
p.pos_tags = None
agree = 0
for s in sents[:20]:
    r1 = p.parse(s)
    T.token_chart = native
    r2 = p.parse(s)
    T.token_chart = ace_chart
    agree += (r1.get('outcome'), r1.get('mrs')) == (r2.get('outcome'), r2.get('mrs'))
print(json.dumps({'replayed': min(20, len(sents)), 'same outcome and MRS': agree}))

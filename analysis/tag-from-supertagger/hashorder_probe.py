"""Parse a few sentences (the O119 differences) and print a short digest of each MRS, so runs under several
PYTHONHASHSEED values, with and without the ordered-spellings fix, can be compared.

    [PROBE_ALL_MRS=1] hashorder_probe.py IDS...   (dev ids as profile/parse-id, news ids as in the sample)
"""
import hashlib
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ROOT)
from orca_parse import Parser  # noqa: E402
from pos_from_supertagger import items_of  # noqa: E402

want = set(sys.argv[1:])
text = {}
for s in ('dev', 'news'):
    for sid, sent, _ in items_of(s):
        if sid in want:
            text[sid] = sent
p = Parser(mode='replay', fragments=False, all_mrs=bool(os.environ.get('PROBE_ALL_MRS')))
for sid in sys.argv[1:]:
    r = p.parse(text[sid], sid)
    m = r.get('mrs') or ''
    print(sid, r.get('outcome'), hashlib.md5(m.encode()).hexdigest()[:8])

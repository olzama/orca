#!/usr/bin/env python3
"""Rerun of the items check.py found different, without ACE's --timeout (roadmap O106).

ACE's --timeout uses alarm(), i.e. wall-clock time; on a loaded machine a sentence near the limit
can be cut off in one run and not in the other, so a difference under load may come from the
timer, not from the patch. This script
  (a) parses the 300 sentences with -n 20 in one process per build (stock and patched, run side by
      side, 2 cores), with the memory limits but without --timeout, and compares item by item;
  (b) reruns the items given on the command line through the with-flag comparison of check.py
      (stock with -L per sentence vs patched with #DISABLE), first-best and 20-best, without --timeout.
Usage: python3 check_notimeout.py OUT.json [ITEM_ID ...]
"""
import concurrent.futures as cf
import json
import os
import pickle
import random
import sys

import check as C

NOLIM = ['--max-chart-megabytes=6000', '--max-unpack-megabytes=7000']


def main():
    import supertag_ace as S
    S._init(None)
    items = pickle.load(open(os.path.join(C.ROOT, 'data/bench/dev-debertav3large-tags.pkl'), 'rb'))['items']
    ids = sorted(i for i in items if items[i].get('top'))
    random.Random(20261124).shuffle(ids)
    ids = ids[:300]
    sents = [' '.join(items[i]['text'].split()) for i in ids]
    res = {}
    text = '\n'.join(sents) + '\n'
    with cf.ThreadPoolExecutor(2) as ex:
        so, po = ex.map(lambda b: C.run(b, ['-n', '20'] + NOLIM, text), [C.STOCK, C.PATCHED])
    si, pi = C.items_of(so, 300), C.items_of(po, 300)
    diff = [ids[k] for k in range(300) if k >= len(si) or k >= len(pi) or si[k] != pi[k]]
    res['(a) n-best (20), no timeout'] = {'identical output': so == po, 'stock items': len(si),
                                         'patched items': len(pi), 'differ': diff}
    b = {}
    for sid in sys.argv[2:]:
        k = ids.index(sid)
        d = ' '.join(sorted(S.allowed_and_disabled(items[sid], 5, 0.001)[1]))
        row = {}
        for m, args in C.MODES.items():
            st = C.run(C.STOCK, args + NOLIM + (['-L', d] if d else []), sents[k] + '\n').strip()
            pat, ok = C.split_acks(C.items_of(C.run(C.PATCHED, args + NOLIM + ['--per-item-disable'],
                                                    f'#DISABLE {d}\n{sents[k]}\n'), 2), 1)
            row[m] = {'identical': ok and pat == [st]}
        b[sid] = row
    res['(b) with the flag, rerun without timeout'] = b
    json.dump(res, open(sys.argv[1], 'w'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()

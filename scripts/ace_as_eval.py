#!/usr/bin/env python3
"""ACE's first-ranked dev analyses (run_ace.py passes: first pass, then memory retries) as an eval file like
orca_parse.py writes ({'system', 'records': [{id, same MRS, mrs}]}), compared with the gold MRS of the profiles
the same way (normalized, isomorphic without variable properties).

    ace_as_eval.py --passes P1.jsonl [P2.jsonl ...] --profiles data/profiles-2025/dev --out analysis/mrs/dev-ace-X-as-eval.json
"""
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))


def main():
    from delphin import mrs as M, tsdb
    from delphin.codecs import simplemrs
    from compare_mrs import normalized
    ap = argparse.ArgumentParser()
    ap.add_argument('--passes', nargs='+', required=True, help='later passes override earlier ones where they have an MRS')
    ap.add_argument('--profiles', default='data/profiles-2025/dev')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    ace = {}
    for p in a.passes:
        for l in open(p):
            r = json.loads(l)
            if r['id'] not in ace or r.get('mrs'):
                ace[r['id']] = r
    gold = {}
    for prof in sorted(glob.glob(os.path.join(a.profiles, '*'))):
        names = [f.name for f in tsdb.read_schema(prof)['result']]
        for line in tsdb.open(prof, 'result'):
            rec = tsdb.split(line)
            if rec[names.index('derivation')]:
                gold[f"{os.path.basename(prof)}/{rec[names.index('parse-id')]}"] = rec[names.index('mrs')]
    recs = []
    for sid in gold:
        m = (ace.get(sid) or {}).get('mrs')
        same = False
        if m:
            try:
                same = bool(M.is_isomorphic(normalized(simplemrs.decode(m)), normalized(simplemrs.decode(gold[sid])), properties=False))
            except Exception:
                same = False
        recs.append({'id': sid, 'same MRS': same, 'mrs': m})
    json.dump({'system': 'ACE first-ranked', 'records': recs}, open(a.out, 'w'))
    print(len(recs), 'items;', sum(r['same MRS'] for r in recs), 'same MRS;', sum(bool(r['mrs']) for r in recs), 'with an analysis')


if __name__ == '__main__':
    main()

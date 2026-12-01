#!/usr/bin/env python3
"""Compare two orca_parse.py --eval runs item by item (roadmap O101: ACE's token chart against Orca's own).

Counts, for each run, sentences with an MRS and with the gold MRS, and lists the items whose outcome, chosen
MRS or labels differ, with the labels that differ token by token. Writes a summary JSON.

    compare_preprocess_runs.py ACE_RUN.json NATIVE_RUN.json [MORE_NATIVE_RUNS.json ...] --out SUMMARY.json
"""
import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('others', nargs='+')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    runs = {p: json.load(open(p)) for p in [a.base] + a.others}
    base = runs[a.base]
    brec = {r['id']: r for r in base['records']}
    out = {'base': a.base, 'runs': {}}
    for p, run in runs.items():
        entry = {'preprocess': run.get('preprocess', 'ace'), 'ace_compatible': run.get('ace_compatible', True),
                 'counts': run['counts'], 'sentences per second': round(run['sentences per second'], 2),
                 'token chart ms per sentence': round(1000 * run['seconds by step']['tokens'] / run['counts']['sentences'], 2),
                 'seconds by step': {k: round(v, 1) for k, v in run['seconds by step'].items()}}
        if p != a.base:
            diffs = []
            for r in run['records']:
                b = brec[r['id']]
                if (r['outcome'], r['same MRS'], r.get('mrs'), r.get('labels')) != \
                        (b['outcome'], b['same MRS'], b.get('mrs'), b.get('labels')):
                    d = {'id': r['id'], 'outcome': [b['outcome'], r['outcome']], 'same MRS': [b['same MRS'], r['same MRS']],
                         'mrs differs': b.get('mrs') != r.get('mrs')}
                    bl, rl = b.get('labels') or [], r.get('labels') or []
                    d['labels'] = [[i, x, y] for i, (x, y) in enumerate(zip(bl, rl)) if x != y]
                    if len(bl) != len(rl):
                        d['labels lengths'] = [len(bl), len(rl)]
                    diffs.append(d)
            entry['items differing from base'] = len(diffs)
            entry['differences'] = diffs
        out['runs'][p] = entry
    json.dump(out, open(a.out, 'w'), indent=1)
    for p, e in out['runs'].items():
        print(p, e['counts'].get('same MRS'), e['counts'].get('with MRS'), e['sentences per second'],
              e['token chart ms per sentence'], e.get('items differing from base', '-'))


if __name__ == '__main__':
    main()

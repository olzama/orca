#!/usr/bin/env python3
"""Seed a new adjudicate.py run with an earlier run's verdicts where the judged pair is unchanged (same facts on
the Orca side and on the reference side), so `adjudicate.py run` calls the judge only for new or changed pairs.
Writes NEW/calls.jsonl records {"ids": [id], "answers": {id: A|B|BOTH|NEITHER}, "cost_usd": 0, "reused_from": OLD},
with A/B mapped to the new item's order. Run after `prepare`, before `run`.

    judge_reuse.py OLD_DIR NEW_DIR
"""
import json
import os
import sys


def pairs(d):
    out = {}
    for l in open(os.path.join(d, 'items.jsonl')):
        x = json.loads(l)
        o, r = (x['A'], x['B']) if x['orca'] == 'A' else (x['B'], x['A'])
        out[x['id']] = (tuple(sorted(o)), tuple(sorted(r)), x)
    return out


def main():
    old, new = sys.argv[1:3]
    po, pn = pairs(old), pairs(new)
    verdict = json.load(open(os.path.join(old, 'score.json')))['by_id']
    log = os.path.join(new, 'calls.jsonl')
    have = set()
    if os.path.exists(log):
        for l in open(log):
            have.update(json.loads(l).get('answers', {}))
    n = 0
    with open(log, 'a') as f:
        for sid, (o, r, it) in pn.items():
            if sid in have or sid not in po or po[sid][:2] != (o, r):
                continue
            v = verdict.get(sid)
            if v not in ('orca', 'reference', 'both', 'neither'):
                continue
            a = v.upper() if v in ('both', 'neither') else it['orca'] if v == 'orca' else ('B' if it['orca'] == 'A' else 'A')
            f.write(json.dumps({'ids': [sid], 'answers': {sid: a}, 'raw': '', 'cost_usd': 0, 'error': None, 'reused_from': old}) + '\n')
            n += 1
    print(f'{new}: {len(pn)} items, {n} verdicts reused from {old}, {len(pn) - n - len(have)} to judge')


if __name__ == '__main__':
    main()

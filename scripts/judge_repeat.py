#!/usr/bin/env python3
"""How often the LLM judge gives the same verdict twice (roadmap O119 follow-up): two adjudicate.py runs, the
sentences where both runs judged the same pair of readings (same facts on the Orca side and on the reference
side; the A/B order may differ), and how often the verdict (orca / reference / both / neither) agrees.

    judge_repeat.py OLD_DIR NEW_DIR [OLD_DIR NEW_DIR ...]
"""
import collections
import json
import os
import sys


def load(d):
    sc = json.load(open(os.path.join(d, 'score.json')))['by_id']
    items = {}
    for l in open(os.path.join(d, 'items.jsonl')):
        x = json.loads(l)
        o, r = (x['A'], x['B']) if x['orca'] == 'A' else (x['B'], x['A'])
        items[x['id']] = (tuple(sorted(o)), tuple(sorted(r)))
    return items, sc


def main():
    a = sys.argv[1:]
    tot = collections.Counter()
    for old, new in zip(a[::2], a[1::2]):
        io, so = load(old)
        inew, sn = load(new)
        c = collections.Counter()
        flips = collections.Counter()
        for k in io.keys() & inew.keys():
            if io[k] != inew[k] or k not in so or k not in sn:
                continue
            c['same pair'] += 1
            same = so[k] == sn[k]
            c['same verdict'] += same
            if not same:
                flips[f'{so[k]} -> {sn[k]}'] += 1
        print(json.dumps({'old': old, 'new': new, **c, 'changes': dict(flips.most_common())}, indent=1))
        tot.update(c)
    print('all', dict(tot))


if __name__ == '__main__':
    main()

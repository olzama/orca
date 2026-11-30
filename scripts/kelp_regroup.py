#!/usr/bin/env python3
"""Regroup an existing Kelp review set after review_groups.py changed its grouping, without parsing again.

Keeps each item's a/b sides; sets group, group_label, group_size and example from the new groups.json. An item
that already has a verdict becomes its group's example (the earliest judged), so a verdict given on an example
still stands for its group; otherwise the example of groups.json. Writes the set in group order, examples first.

    kelp_regroup.py [--set analysis/review-groups/dev/kelp-review.jsonl] [--groups analysis/review-groups/dev/groups.json]
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kelp_export import LABELS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', default='analysis/review-groups/dev/kelp-review.jsonl')
    ap.add_argument('--groups', default='analysis/review-groups/dev/groups.json')
    a = ap.parse_args()
    recs = {r['id']: r for r in map(json.loads, open(a.set))}
    vpath = a.set[:-len('.jsonl')] + '.verdicts.jsonl'
    judged = []
    if os.path.exists(vpath):
        for v in map(json.loads, open(vpath)):
            if v['id'] not in judged:
                judged.append(v['id'])
    G = json.load(open(a.groups))
    shutil.copy(a.set, a.set + '.before-regroup')
    out, seen = [], set()
    for k, g in enumerate(G['groups']):
        members = [i for i in g['items'] if i in recs]
        if not members:
            continue
        ex = next((i for i in judged if i in members), g['example'] if g['example'] in members else members[0])
        for sid in [ex] + [i for i in members if i != ex]:
            r = dict(recs[sid])
            r.update(group=f'g{k:03d}', group_label=LABELS.get(g['key'][0], str)(g['key']), group_size=len(members),
                     example=sid == ex)
            out.append(r)
            seen.add(sid)
    missing = [i for i in recs if i not in seen]
    with open(a.set, 'w') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('written', len(out), 'items in', len({r['group'] for r in out}), 'groups; not in any group:', len(missing), missing[:5])
    if os.path.exists(vpath):          # the group a verdict was given in, as it is now
        vs = [dict(v, group=next(r['group'] for r in out if r['id'] == v['id'])) for v in map(json.loads, open(vpath)) if v['id'] in seen]
        shutil.copy(vpath, vpath + '.before-regroup')
        with open(vpath, 'w') as f:
            for v in vs:
                f.write(json.dumps(v, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()

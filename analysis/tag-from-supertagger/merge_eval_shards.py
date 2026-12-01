#!/usr/bin/env python3
"""Merge orca_parse.py --eval runs made with --shard K/N into one eval file (records in the gold file's order,
counts summed; the speed fields are dropped, as shards ran side by side on a shared machine).

    merge_eval_shards.py GOLD.jsonl OUT.json SHARD.json ...
"""
import collections
import json
import sys


def main():
    gold, out, shards = sys.argv[1], sys.argv[2], sys.argv[3:]
    order = {json.loads(l)['id']: i for i, l in enumerate(open(gold))}
    runs = [json.load(open(p)) for p in shards]
    recs = sorted((r for x in runs for r in x['records']), key=lambda r: order[r['id']])
    assert len({r['id'] for r in recs}) == len(recs), 'a sentence in two shards'
    c = collections.Counter()
    for x in runs:
        c.update(x['counts'])
    res = {k: v for k, v in runs[0].items() if k not in ('records', 'counts', 'shard', 'wall seconds', 'sentences per second', 'seconds by step')}
    res.update({'shards': shards, 'counts': dict(c), 'records': recs,
                'speed': 'not measured: shards ran side by side on a shared machine'})
    json.dump(res, open(out, 'w'), indent=1)
    print(out, dict(c))


if __name__ == '__main__':
    main()

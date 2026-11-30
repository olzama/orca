"""Merge the shard reports of scripts/compare_token_mapping.py into one.

Roadmap task O101. Counts are summed, difference categories joined (up to 5
examples each), times summed.

    .venv/bin/python scripts/merge_tokenmap_shards.py OUT.json SHARD.json ...
"""
import collections
import json
import sys


def main():
    out, shards = sys.argv[1], sys.argv[2:]
    counts, cats, secs = collections.Counter(), {}, collections.Counter()
    items = compared = identical = 0
    profiles = None
    for p in shards:
        d = json.load(open(p))
        profiles = d.get('profiles')
        items += d['items']
        compared += d['compared']
        identical += d['identical']
        counts.update(d['counts'])
        secs.update(d.get('seconds', {}))
        for c in d['differences']:
            x = cats.setdefault(c['category'], {'category': c['category'], 'sentences': 0, 'examples': []})
            x['sentences'] += c['sentences']
            x['examples'] = (x['examples'] + c['examples'])[:5]
    result = {'profiles': profiles, 'shards': len(shards), 'items': items, 'compared': compared,
              'identical': identical, 'counts': dict(counts),
              'seconds_summed_over_shards': {k: round(v, 1) for k, v in secs.items()},
              'differences': sorted(cats.values(), key=lambda c: -c['sentences'])}
    with open(out, 'w') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f'{items} items, {compared} with an ACE chart: identical {identical} '
          f'({100 * identical / max(compared, 1):.2f}%)')
    for c in result['differences']:
        print(f'  {c["sentences"]:5d}  {c["category"]}')


if __name__ == '__main__':
    main()

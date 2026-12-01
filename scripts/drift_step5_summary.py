#!/usr/bin/env python3
"""Summary of O91 step 5 (logs/o91-step5/eval.sh): Redwoods dev under ERG 2020 for the untouched headline tagger,
the tagger updated by one epoch on its replayed training data, and a tagger retrained on that data.

    drift_step5_summary.py analysis/grammar-drift/step5      -> step5/summary.json (and a table on stdout)
"""
import json
import os
import sys

ROWS = [('headline', '2025', 'Headline tagger, ERG 2025 (reference)'),
        ('headline', '2020-plain', 'Headline tagger, ERG 2020, no map, no word fallback'),
        ('headline', '2020-map-fallback', 'Headline tagger, ERG 2020, type map + word fallback (step 3)'),
        ('update1', '2020-plain', 'Updated (1 epoch on replayed data), no map, no word fallback'),
        ('update1', '2020-map-fallback', 'Updated, type map + word fallback'),
        ('retrain', '2020-plain', 'Retrained on replayed data (headline recipe), no map, no word fallback'),
        ('retrain', '2020-map-fallback', 'Retrained, type map + word fallback')]


def main():
    d = sys.argv[1]
    out = []
    for tagger, arm, name in ROWS:
        p = os.path.join(d, f'dev-{tagger}-{arm}.json')
        if not os.path.exists(p):
            continue
        r = json.load(open(p))
        out.append({'run': name, 'tagger': tagger, 'arm': arm, 'file': p, 'sentences': r['sentences'],
                    'same MRS as gold': r.get('exact'), 'gold among accepted': r.get('gold among accepted'),
                    'any analysis': r['any analysis'], 'replays per sentence': round(r['replays'] / r['sentences'], 1)})
    data = {}
    for s in ('train', 'dev', 'test'):
        p = os.path.join('data/encoded-erg2020-update', f'stats-{s}.json')
        if os.path.exists(p):
            st = json.load(open(p))
            data[s] = {'sentences': st['sentences'], 'replayed under ERG 2020': st['replayed'], 'failed': st['failed'],
                       'relabeled leaves': sum(st['relabeled'].values()), 'relabelings': len(st['relabeled'])}
    with open(os.path.join(d, 'summary.json'), 'w') as f:
        json.dump({'runs': out, 'data': data}, f, indent=1)
    for r in out:
        print(f"{r['run']:<75} {r['same MRS as gold']!s:>6} {r['any analysis']:>6}")
    print(json.dumps(data, indent=1))


if __name__ == '__main__':
    main()

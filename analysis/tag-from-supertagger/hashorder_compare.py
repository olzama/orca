"""O121 follow-up: do runs under different PYTHONHASHSEED values give the same output, and how many items change
against the O119 runs? Compares the MRS text, the outcome and same-MRS per item.

    hashorder_compare.py RUNS_DIR NEWS_DIR O119_DEV.json O119_NEWS.json [seeds 11 22 33]
"""
import json
import os
import sys

runs, news_dir, o119_dev, o119_news = sys.argv[1:5]
seeds = sys.argv[5:] or ['11', '22', '33']


def dev(h):
    recs = [r for k in range(3) for r in json.load(open(os.path.join(runs, f'dev-h{h}-{k}.json')))['records']]
    return {r['id']: (r.get('mrs'), r.get('outcome'), bool(r['same MRS'])) for r in recs}


def news(path):
    return {r['id']: (r.get('mrs'), r.get('outcome'), bool(r['same as ACE'])) for r in json.load(open(path))['records']}


def o119(path):
    d = json.load(open(path))
    key = 'same MRS' if 'same MRS' in d['records'][0] else 'same as ACE'
    return {r['id']: (r.get('mrs'), r.get('outcome'), bool(r[key])) for r in d['records']}


out = {}
for name, runs_by_seed, ref in (
        ('dev', {h: dev(h) for h in seeds}, o119(o119_dev)),
        ('news', {h: news(os.path.join(news_dir, f'run-replay-hashorder-h{h}.json')) for h in seeds}, o119(o119_news))):
    first = runs_by_seed[seeds[0]]
    ids = sorted(first)
    differ = [i for i in ids if len({runs_by_seed[h][i] for h in seeds}) > 1]
    changed = [i for i in ids if i in ref and first[i][0] != ref[i][0]]
    out[name] = {
        'items': len(ids),
        'same MRS (or as ACE) per hash seed': {h: sum(v[2] for v in runs_by_seed[h].values()) for h in seeds},
        'items that differ between hash seeds': len(differ), 'examples': differ[:5],
        'O119': sum(v[2] for v in ref.values()),
        'items whose MRS differs from O119': len(changed),
        'of those, same-MRS gained / lost': [sum(first[i][2] and not ref[i][2] for i in changed),
                                            sum(ref[i][2] and not first[i][2] for i in changed)],
        'changed examples': changed[:8],
    }
print(json.dumps(out, indent=1))

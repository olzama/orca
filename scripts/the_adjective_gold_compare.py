# O118: run on mortimer from ~/o118-variants; args: parses.json report.json split out.json (gold = preferred result in data/profiles-2025)
"""For regression items whose first reading changed (or that were gained/lost): does base / new match the gold MRS?"""
import json, sys, os, glob
from delphin import itsdb, mrs as M
from delphin.codecs import simplemrs

parses = json.load(open(sys.argv[1]))
report = json.load(open(sys.argv[2]))['summary']
split = sys.argv[3]
ids = set(report['first MRS changed (both parsed)']) | set(report['gained (parsed by new only)']) | set(report['lost (parsed by base only)'])
gold = {}
for prof in sorted(glob.glob(f'data/profiles-2025/{split}/*')):
    name = os.path.basename(prof)
    ts = itsdb.TestSuite(prof)
    parse2item = {r['parse-id']: r['i-id'] for r in ts['parse']}
    pref = {(r['parse-id'], r['result-id']) for r in ts['preference']}
    for r in ts['result']:
        if (r['parse-id'], r['result-id']) in pref:
            iid = f"{name}/{parse2item[r['parse-id']]}"
            if iid in ids:
                gold[iid] = r['mrs']


def same(x, y):
    if not x or not y:
        return False
    try:
        return M.is_isomorphic(simplemrs.decode(x), simplemrs.decode(y), properties=False)
    except Exception:
        return False


out = {'items': len(ids), 'with gold': 0, 'base = gold': 0, 'new = gold': 0, 'rows': []}
for k, r in parses.items():
    if r['kind'] != 'dev' or r['id'] not in ids:
        continue
    g = gold.get(r['id'])
    if g:
        out['with gold'] += 1
    b, n = same(r['base']['mrs'], g), same(r['new']['mrs'], g)
    out['base = gold'] += b
    out['new = gold'] += n
    out['rows'].append({'id': r['id'], 'gold': bool(g), 'base = gold': b, 'new = gold': n, 'sentence': r['sentence']})
print(json.dumps({k: v for k, v in out.items() if k != 'rows'}))
json.dump(out, open(sys.argv[4], 'w'), indent=1, ensure_ascii=False)

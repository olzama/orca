"""Compare two regress.py outputs: coverage, identical first-ranked MRS, time, use of the new rule."""
import json, sys
from delphin.codecs import simplemrs
from delphin import mrs as M
a = {json.loads(l)['id']: json.loads(l) for l in open(sys.argv[1])}
b = {json.loads(l)['id']: json.loads(l) for l in open(sys.argv[2])}
rule = sys.argv[3] if len(sys.argv) > 3 else None
ids = [i for i in a if i in b]
cov_a = sum(1 for i in ids if a[i]['mrs'])
cov_b = sum(1 for i in ids if b[i]['mrs'])
same = diff = 0
diffs = []
for i in ids:
    if a[i]['mrs'] and b[i]['mrs']:
        ma, mb = simplemrs.decode(a[i]['mrs']), simplemrs.decode(b[i]['mrs'])
        if M.is_isomorphic(ma, mb):
            same += 1
        else:
            diff += 1
            diffs.append(i)
uses = [i for i in ids if rule and b[i]['derivation'] and rule in b[i]['derivation']]
ta = sum(a[i]['time'] for i in ids); tb = sum(b[i]['time'] for i in ids)
ra = sum(a[i]['readings'] or 0 for i in ids); rb = sum(b[i]['readings'] or 0 for i in ids)
print(json.dumps({'items': len(ids), 'parsed A': cov_a, 'parsed B': cov_b, 'same first MRS': same,
                  'different first MRS': diff, 'B best uses rule': len(uses), 'time A s': round(ta, 1),
                  'time B s': round(tb, 1), 'readings A': ra, 'readings B': rb}, indent=1))
print('different:', diffs)
print('rule in best:', uses)
print('lost:', [i for i in ids if a[i]['mrs'] and not b[i]['mrs']])
print('gained:', [i for i in ids if b[i]['mrs'] and not a[i]['mrs']])

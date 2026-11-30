"""Which tags the derived tagger changes (O121 step 2): tag pairs and a random sample of words.
    pos_changes.py PRED.jsonl YY.jsonl"""
import collections
import json
import random
import sys

pred = {}
for l in open(sys.argv[1]):
    r = json.loads(l)
    pred[r['id']] = r
c, ex = collections.Counter(), []
for l in open(sys.argv[2]):
    r = json.loads(l)
    p = pred[r['id']]
    for (f, a, b, t), n in zip(p['repp'], r['tags']):
        if n != t:
            c[(t, n)] += 1
            ex.append((f, t, n, r['id']))
print(c.most_common(30))
random.seed(1)
for x in random.sample(ex, min(40, len(ex))):
    print(*x)

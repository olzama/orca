"""Parse id<TAB>sentence lines with one ACE image (first-ranked reading); write JSON lines."""
import json, sys, time
from delphin import ace
dat, tsv, out = sys.argv[1:4]
args = ['-1', '--timeout=60', '--max-chart-megabytes=4000', '--max-unpack-megabytes=5000']
with ace.ACEParser(dat, executable='/home/olga/delphin/tools/ACE/ace-0.9.34/ace', cmdargs=args, stderr=open('/dev/null', 'w')) as p, open(out, 'w') as f:
    for line in open(tsv):
        iid, text = line.rstrip('\n').split('\t')[:2]
        t = time.time()
        r = p.interact(text)
        res = r.results()
        rec = {'id': iid, 'readings': r.get('readings', len(res)), 'time': round(time.time() - t, 2),
               'mrs': res[0]['mrs'] if res else None, 'derivation': res[0]['derivation'] if res else None,
               'error': r.get('error', '')}
        f.write(json.dumps(rec) + '\n'); f.flush()

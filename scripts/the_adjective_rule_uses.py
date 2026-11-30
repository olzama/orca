# O118: run on mortimer from ~/o118-variants after test_erg_proposals.py report; args: parses.json report.json out.json
"""List regression items whose new best reading uses a new rule: id, sentence, the words under the rule."""
import json, sys, re
from delphin import derivation
NEW = {'aj_prt-det-pos_c', 'n_aj-hum_c', 'n_aj-abs_c', 'n_pas-hum_c', 'n_pas-abs_c'}
parses = json.load(open(sys.argv[1]))
rep = json.load(open(sys.argv[2]))['summary']
ids = set(rep['new rule in best reading'])
out = []
for k, r in parses.items():
    if r['kind'] != 'dev' or r['id'] not in ids:
        continue
    d = derivation.from_string(r['new']['derivation'])
    spans = []

    def w(n):
        if isinstance(n, derivation.UDFNode):
            if n.entity in NEW:
                spans.append(n.entity + ':' + ' '.join(t.form for t in n.terminals()))
            for x in n.daughters:
                w(x)
    w(d)
    status = 'gained' if not r['base']['mrs'] else 'changed'
    out.append({'id': r['id'], 'status': status, 'rule spans': spans, 'sentence': r['sentence']})
    print(f"{r['id']:22} {status:8} {'; '.join(spans)[:60]:60} | {r['sentence'][:110]}")
if len(sys.argv) > 3:
    json.dump(out, open(sys.argv[3], 'w'), indent=1, ensure_ascii=False)

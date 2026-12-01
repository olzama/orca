#!/usr/bin/env python3
"""Two small summaries the walkthrough reads, for a run suffix (e.g. -o121):

  gen      analysis/mrs/gen-properties-summary<SUFFIX>.json: per system, the generated rounds' sentences, the same MRS
           as ACE's parse without and with variable properties (check_properties.py) and with ICONS (check_icons.py)
  attract  analysis/agreement-attractors/attractor-significance<SUFFIX>.json: experiment 1, grammatical items with a
           clause before the subject, whose noun has the subject's number or the other: first guess accepted, any
           analysis, same MRS as ACE; Fisher's exact test and a two-proportion z-test

    o121_summaries.py gen|attract SUFFIX
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))


def gen(suffix):
    out = {'what': f'generated rounds 1-3, runs {suffix}: agreement with ACE first parse, with properties (check_properties.py) and with ICONS (check_icons.py), separately',
           'by system': {}}
    for key in ('debertav3large', 'bert', 'debertav3large-chart'):
        c = {'sentences': 0, 'same without properties': 0, 'same with properties': 0, 'same with ICONS': 0}
        for r in ('pilot1', 'round2', 'round3'):
            base = os.path.join(ROOT, f'analysis/mrs/gen-{r}-bothsurf-{key}{suffix}')
            p, i = json.load(open(base + '-properties.json')), json.load(open(base + '-icons.json'))
            c['sentences'] += p['sentences']
            c['same without properties'] += p['same without properties']
            c['same with properties'] += p['same with properties']
            c['same with ICONS'] += i['same with ICONS']
        out['by system'][f'{key}{suffix}'] = c
    path = os.path.join(ROOT, f'analysis/mrs/gen-properties-summary{suffix}.json')
    json.dump(out, open(path, 'w'), indent=1)
    print(json.dumps(out, indent=1))


def fisher(a, n1, b, n2):
    from scipy.stats import fisher_exact
    return fisher_exact([[a, n1 - a], [b, n2 - b]])[1]


def ztest(a, n1, b, n2):
    p = (a + b) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (a / n1 - b / n2) / se if se else 0.0
    return z, math.erfc(abs(z) / math.sqrt(2))


def attract(suffix):
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    from compare_mrs import normalized
    res = {}
    for name, d in (('BERT-base replay', 'bert'), ('DeBERTa replay', 'debertav3large-replay'), ('DeBERTa chart', 'debertav3large-chart')):
        D = os.path.join(ROOT, f'analysis/agreement-attractors-{d}{suffix}')
        if not os.path.exists(os.path.join(D, 'orca.jsonl')):
            continue
        items = [json.loads(l) for l in open(os.path.join(D, 'items.jsonl'))]
        orc = {json.loads(l)['id']: json.loads(l) for l in open(os.path.join(D, 'orca.jsonl'))}
        ace = {json.loads(l)['id']: json.loads(l) for l in open(os.path.join(D, 'ace.jsonl'))}

        def same(o, a):
            if not (o and a):
                return False
            try:
                return bool(M.is_isomorphic(normalized(simplemrs.decode(o)), normalized(simplemrs.decode(a)), properties=False))
            except Exception:
                return False
        cnt = {k: {c: [0, 0] for c in ('attractor matches', 'attractor mismatches')} for k in ('first guess accepted', 'Orca finds an analysis', 'same MRS as ACE')}
        for it in items:
            if it['exp'] != 1 or not it['grammatical'] or it['level'] == 0:
                continue
            cond = {'attractor matches': 'attractor matches', 'attractor mismatches': 'attractor mismatches'}.get(it['condition'])
            if cond is None:
                continue
            o = orc[it['id']]
            for k, v in (('first guess accepted', o.get('outcome') == 'accepted at first try'), ('Orca finds an analysis', bool(o.get('mrs'))),
                         ('same MRS as ACE', same(o.get('mrs'), (ace.get(it['id']) or {}).get('mrs')))):
                cnt[k][cond][0] += v
                cnt[k][cond][1] += 1
        r = {}
        for k, c in cnt.items():
            (a, n1), (b, n2) = c['attractor matches'], c['attractor mismatches']
            if not n1 or not n2:
                continue
            z, zp = ztest(a, n1, b, n2)
            r[k] = {'attractor matches': [a, n1], 'attractor mismatches': [b, n2], 'difference (points)': round(100 * (b / n2 - a / n1), 1),
                    'fisher p (two-sided)': fisher(a, n1, b, n2), 'z': round(z, 2), 'z-test p': zp}
        res[name] = r
    path = os.path.join(ROOT, f'analysis/agreement-attractors/attractor-significance{suffix}.json')
    json.dump(res, open(path, 'w'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    {'gen': gen, 'attract': attract}[sys.argv[1]](sys.argv[2])

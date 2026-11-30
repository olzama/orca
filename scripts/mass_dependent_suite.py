#!/usr/bin/env python3
"""O118: parse the dependent-licensed mass-noun suite with several grammar images and report, per item and image,
the number of readings, whether any reading uses one of the new count entries, and whether the first reading does.

    mass_dependent_suite.py --suite SUITE --entries V1.tdl [--entries V2.tdl] --image NAME=DAT ... --out JSON

New entries are recognized by name (from the --entries files). ACE 0.9.34, up to 100 readings, 60 s, 3 GB.
"""
import argparse
import json
import os
import re

from delphin import ace

ACE = os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--suite', required=True)
    ap.add_argument('--entries', action='append', default=[])
    ap.add_argument('--image', action='append', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    new = set()
    for f in a.entries:
        new |= set(re.findall(r'^(\S+) :=', open(f).read(), re.M))
    items = [l.rstrip('\n').split('\t') for l in open(a.suite) if l.strip() and not l.startswith('#')]
    res = {}
    for spec in a.image:
        name, dat = spec.split('=', 1)
        args = ['-n', '100', '--timeout=60', '--max-chart-megabytes=3000', '--max-unpack-megabytes=3000']
        rows = []
        with ace.ACEParser(dat, executable=ACE, cmdargs=args) as p:
            for mark, sent in items:
                r = p.interact(sent)
                ds = [x.get('derivation') or '' for x in r.results()]
                uses = [any(re.search(r'\b' + re.escape(e) + r'\b', d) for e in new) for d in ds]
                rows.append({'mark': mark, 'sentence': sent, 'readings': len(ds), 'any new entry': any(uses),
                             'first uses new entry': bool(uses and uses[0])})
        res[name] = rows
    json.dump(res, open(a.out, 'w'), indent=1, ensure_ascii=False)
    names = list(res)
    print('\t'.join(['mark'] + names + ['sentence']))
    for i, (mark, sent) in enumerate(items):
        cells = []
        for n in names:
            r = res[n][i]
            cells.append(f"{r['readings']}{'*' if r['any new entry'] else ''}")
        print('\t'.join([mark] + cells + [sent]))


if __name__ == '__main__':
    main()

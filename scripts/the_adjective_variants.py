#!/usr/bin/env python3
"""O118: build and test the "the + adjective" rule variants on copies of the local ERG.

Variants (TDL in data/erg-proposals/the-adjective/):
  a   status quo (data/ace/erg-2025.dat)
  c1  partitive family widened to positive adjectives (c1.tdl, c1-rules.tdl)
  c2  Arnold & Spencer style rules from predicative phrases (c2.tdl, c2-rules.tdl)
Both c1 and c2 also load flags.tdl and flag the adjective entries that have
a listed n_-_c-pl-def_le / n_-_m-def_le entry.

Commands:
  build VARIANT --dir DIR     copy data/erg/2025 to DIR/VARIANT (no treebanks), add the
                              variant's files, flag the lexicon, compile DIR/VARIANT.dat
  suite DAT --out JSON        parse the suite (all readings up to --n), find the intended
                              reading and its rank
  t3 DAT --out JSON           parse the 68 family-A sentences, best reading only
  summarize                   collect suite, t3 and regression results into results.json

The ERG itself (data/erg/2025) is never modified.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ORCA = os.path.normpath(os.path.join(HERE, '..'))
ERG = os.path.join(os.environ.get('ORCA_DATA_ROOT', '/mnt/kesha/orca'), 'data/erg/2025')
ACE = os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace')
PROP = os.path.join(ORCA, 'data/erg-proposals/the-adjective')
SUITE = os.path.join(ORCA, 'data/erg-proposals/the-adjective-suite.txt')
T3 = os.path.join(ORCA, 'analysis/unify-failures/o118-test/t3-set.tsv')
LISTED = ('n_-_c-pl-def_le', 'n_-_m-def_le')

# rule names of the construction per variant (listed entries count too)
ERG_PARTITIVE = {'aj_prt-det-nc_c', 'aj_prt-det-ncp_c'}   # the ERG's own comparative/superlative rules
CONSTRUCTION_RULES = {
    'a': ERG_PARTITIVE,
    'c1': ERG_PARTITIVE | {'aj_prt-det-pos_c'},
    'c2': ERG_PARTITIVE | {'n_aj-hum_c', 'n_aj-abs_c', 'n_pas-hum_c', 'n_pas-abs_c'},
}
NEW_RULES = {'aj_prt-det-pos_c', 'n_aj-hum_c', 'n_aj-abs_c', 'n_pas-hum_c', 'n_pas-abs_c'}


# ---------------------------------------------------------------- build

def entries(text):
    """(name, type, orth tuple, start, end) of every lexicon entry."""
    for m in re.finditer(r'^(\S+) := (\S+) &\s*\[ ORTH < ([^>]*) >.*?\][ \t]*\.[ \t]*(?:;[^\n]*)?$', text, re.M | re.S):
        orth = tuple(x.strip().strip('"') for x in m.group(3).split(','))
        yield m.group(1), m.group(2), orth, m.start(), m.end()


def flag_lexicon(src):
    lexfiles = [os.path.join(src, f) for f in ('lexicon.tdl', 'lexicon-orca.tdl')]
    texts = {f: open(f, encoding='utf-8').read() for f in lexfiles}
    listed = {}
    for f, t in texts.items():
        for name, typ, orth, s, e in entries(t):
            if typ in LISTED:
                listed.setdefault(orth, set()).add(typ)
    flagged = []
    for f, t in texts.items():
        out, last = [], 0
        for name, typ, orth, s, e in entries(t):
            if typ.startswith('aj_') and orth in listed:
                feats = []
                if 'n_-_c-pl-def_le' in listed[orth]:
                    feats.append('--NOMJ-H hasmod')
                if 'n_-_m-def_le' in listed[orth]:
                    feats.append('--NOMJ-A hasmod')
                block = t[s:e]
                assert block.rstrip().endswith('.'), name
                block = (block.rstrip()[:-1] + ' &\n [ SYNSEM [ LOCAL.CAT.HEAD [ ' + ', '.join(feats) +
                         ' ],\n            MODIFD notmod ] ].   ; O118 flag')
                out.append(t[last:s])
                out.append(block)
                last = e
                flagged.append((name, ' '.join(orth), feats))
        out.append(t[last:])
        open(f, 'w', encoding='utf-8').write(''.join(out))
    return listed, flagged


def build(a):
    v = a.variant
    src = os.path.join(a.dir, v)
    if not os.path.exists(os.path.join(src, 'english.tdl')):
        subprocess.run(['rsync', '-a', '--exclude', 'tsdb', '--exclude', '*.dat', '--exclude', '/.gi[t]',
                        ERG + '/', src + '/'], check=True)
    eng = os.path.join(src, 'english.tdl')
    text = open(eng, encoding='utf-8').read()
    if v != 'a':
        for f in ('flags.tdl', f'{v}.tdl', f'{v}-rules.tdl'):
            subprocess.run(['cp', os.path.join(PROP, f), os.path.join(src, f'the-adjective-{f}')], check=True)
    if v != 'a' and 'O118' not in text:
        anchor = ':include "letypes-orca".      ; local types for Orca, see README-orca.md'
        assert anchor in text
        text = text.replace(anchor, anchor + f'\n:include "the-adjective-flags".      ; O118\n'
                            f':include "the-adjective-{v}".      ; O118', 1)
        text = text.replace(':include "constructions".',
                            f':include "constructions".\n:include "the-adjective-{v}-rules".      ; O118', 1)
        open(eng, 'w', encoding='utf-8').write(text)
        listed, flagged = flag_lexicon(src)
        json.dump({'listed orths': len(listed), 'flagged adjective entries': flagged},
                  open(os.path.join(a.dir, f'{v}-flags.json'), 'w'), indent=1)
        print(len(listed), 'listed orths;', len(flagged), 'adjective entries flagged')
    dat = os.path.join(a.dir, f'{v}.dat')
    t = time.time()
    r = subprocess.run(['nice', '-n', '19', ACE, '-g', os.path.join(src, 'ace/config.tdl'), '-G', dat],
                       capture_output=True, text=True)
    open(os.path.join(a.dir, f'{v}-compile.log'), 'w').write(r.stdout + r.stderr)
    ok = r.returncode == 0 and os.path.exists(dat)
    print('compiled' if ok else 'COMPILE FAILED', dat, f'{time.time() - t:.0f}s')
    if not ok:
        print('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'rror' in l or 'ERR' in l)[:3000])


# ---------------------------------------------------------------- parsing

def ace_parse(dat, sent, n, timeout=60):
    """All readings up to n (n=1: best only). Returns dict with readings, derivations, mrs, time, error."""
    from delphin import ace
    args = ['-n', str(n), f'--timeout={timeout}', '--max-chart-megabytes=4000', '--max-unpack-megabytes=5000']
    t = time.time()
    try:
        with ace.ACEParser(dat, executable=ACE, cmdargs=args, stderr=subprocess.DEVNULL) as p:
            res = p.interact(sent)
            rs = res.results()
            return {'readings': res.get('readings'), 'time': round(time.time() - t, 2),
                    'derivations': [r.get('derivation') for r in rs], 'mrs': [r.get('mrs') for r in rs],
                    'error': res.get('error') or None}
    except Exception as e:
        return {'readings': None, 'time': round(time.time() - t, 2), 'derivations': [], 'mrs': [],
                'error': f'{type(e).__name__}: {e}'[:200]}


def lexicon_types(src):
    types = {}
    for f in ('lexicon.tdl', 'lexicon-orca.tdl'):
        for name, typ, orth, s, e in entries(open(os.path.join(src, f), encoding='utf-8').read()):
            types[name] = typ
    return types


def norm(s):
    return re.sub(r'[^a-z0-9\' ]', '', s.lower().replace('-', ' ')).split()


def construction_nodes(deriv, rules, lextypes):
    """(kind, yield words) for each node that builds the construction: a new rule, or a listed entry."""
    from delphin import derivation
    d = derivation.from_string(deriv)
    found = []

    def walk(node):
        ent = node.entity
        words = [t.form for t in node.terminals()]
        if ent in rules:
            found.append((ent, norm(' '.join(words))))
        elif lextypes.get(ent) in LISTED:
            found.append((lextypes[ent], norm(' '.join(words))))
        for dt in getattr(node, 'daughters', []) or []:
            if isinstance(dt, derivation.UDFNode):
                walk(dt)
    walk(d)
    return found, d.entity


def read_suite(path):
    items = []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        f = line.split('\t')
        # judgment, sentence, target span, reading (H human plural, A abstract, N no construction), group, note
        items.append({'id': len(items) + 1, 'judgment': f[0], 'sentence': f[1], 'span': f[2], 'reading': f[3],
                      'group': f[4], 'note': f[5] if len(f) > 5 else ''})
    return items


def intended(item, nodes, variant):
    """Does a reading contain the intended analysis?
    ok + H/A: a construction node whose yield ends with the span (with or without the determiner);
    for c2 the node must have the right number (hum for H, abs for A).
    ok + N / *: no construction node over the span (the target is NOT a construction)."""
    span = norm(item['span'])
    hits = []
    for kind, words in nodes:
        # a rule node must cover exactly the span; a listed noun may be its last part (|very poor| over poor_n1)
        if words == span or (kind in LISTED and words and len(words) < len(span) and span[-len(words):] == words):
            hits.append(kind)
    if item['reading'] in ('H', 'A') and item['judgment'] == 'ok':
        good = []
        for k in hits:
            if k in NEW_RULES and k.startswith('n_'):   # c2: human or abstract rule
                if ('hum' in k) != (item['reading'] == 'H'):
                    continue
            if k in LISTED and (k == 'n_-_c-pl-def_le') != (item['reading'] == 'H'):
                continue
            good.append(k)
        return bool(good), hits
    return not hits, hits


def suite(a):
    items = read_suite(a.suite)
    lextypes = lexicon_types(a.src)
    rules = CONSTRUCTION_RULES[a.variant]
    out = []
    for it in items:
        r = ace_parse(a.dat, it['sentence'], a.n)
        ranks, roots, hitlist = [], [], []
        for i, d in enumerate(r['derivations']):
            nodes, root = construction_nodes(d, rules, lextypes)
            ok, hits = intended(it, nodes, a.variant)
            roots.append(root)
            hitlist.append(hits)
            if ok:
                ranks.append(i + 1)
        res = dict(it)
        res.update({'readings': r['readings'], 'parsed': bool(r['derivations']), 'error': r['error'],
                    'time': r['time'],
                    'best root': roots[0] if roots else None,
                    'best construction nodes': hitlist[0] if hitlist else [],
                    'intended rank': ranks[0] if ranks else None,
                    'readings with construction on span': sum(1 for h in hitlist if h),
                    'best derivation': r['derivations'][0] if r['derivations'] else None,
                    'best mrs': r['mrs'][0] if r['mrs'] else None})
        out.append(res)
        print(f"{it['id']:3} {it['judgment']:2} {str(r['readings']):>5} rank={str(res['intended rank']):>4} "
              f"{','.join(res['best construction nodes']):30} {it['sentence'][:70]}", flush=True)
    json.dump(out, open(a.out, 'w'), indent=1, ensure_ascii=False)


def t3(a):
    rules = CONSTRUCTION_RULES[a.variant]
    lextypes = lexicon_types(a.src)
    out = []
    for line in open(T3, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        sent = f[4]
        r = ace_parse(a.dat, sent, 1)
        d = r['derivations'][0] if r['derivations'] else None
        nodes, root = construction_nodes(d, rules, lextypes) if d else ([], None)
        out.append({'source': f[0], 'id': f[1], 'signature': f[2], 'target': f[3], 'sentence': sent,
                    'readings': r['readings'], 'time': r['time'], 'error': r['error'], 'root': root,
                    'construction nodes': nodes, 'derivation': d})
        print(f"{f[1]:28} {str(r['readings']):>6} {root or '-':18} {[k for k, w in nodes]}", flush=True)
    json.dump(out, open(a.out, 'w'), indent=1, ensure_ascii=False)


# ---------------------------------------------------------------- summary

def suite_correct(it):
    """ok + H/A: the intended reading is the best one; * and N: the best reading has no such nominal."""
    if it['judgment'] == 'ok' and it['reading'] in 'HA':
        return it['intended rank'] == 1
    return not it['best construction nodes']


def summarize(a):
    res = {'variants': ['a', 'c1', 'c2'], 'suite': {}, 'suite items': [], 't3': {}, 't3 items': [], 'regression': {}}
    suites = {v: json.load(open(os.path.join(a.results, f'suite-{v}.json'))) for v in res['variants']}
    groups = []
    for it in suites['a']:
        if it['group'] not in groups:
            groups.append(it['group'])
    for v, items in suites.items():
        pos = [i for i in items if i['judgment'] == 'ok' and i['reading'] in 'HA']
        neg = [i for i in items if i['judgment'] == '*']
        ctl = [i for i in items if i['judgment'] == 'ok' and i['reading'] == 'N']
        res['suite'][v] = {
            'items': len(items),
            'parsed': sum(1 for i in items if i['parsed']),
            'ok nominal items': len(pos),
            'ok nominal: intended reading among readings': sum(1 for i in pos if i['intended rank']),
            'ok nominal: intended reading first': sum(1 for i in pos if i['intended rank'] == 1),
            'starred items': len(neg),
            'starred: no nominal in best reading': sum(1 for i in neg if not i['best construction nodes']),
            'starred: nominal in some reading': sum(1 for i in neg if i['readings with construction on span']),
            'attributive/other controls': len(ctl),
            'controls: no nominal in best reading': sum(1 for i in ctl if not i['best construction nodes']),
            'correct (all items)': sum(1 for i in items if suite_correct(i)),
            'mean readings (parsed items)': round(sum(i['readings'] or 0 for i in items if i['parsed']) /
                                                  max(1, sum(1 for i in items if i['parsed'])), 1),
            'total parse time s': round(sum(i['time'] for i in items), 1),
            'correct by group': {g: [sum(1 for i in items if i['group'] == g and suite_correct(i)),
                                     sum(1 for i in items if i['group'] == g)] for g in groups},
        }
    for k in range(len(suites['a'])):
        row = {f: suites['a'][k][f] for f in ('id', 'judgment', 'sentence', 'span', 'reading', 'group', 'note')}
        for v in res['variants']:
            it = suites[v][k]
            row[v] = {'parsed': it['parsed'], 'readings': it['readings'], 'intended rank': it['intended rank'],
                      'best reading nominal': it['best construction nodes'],
                      'readings with nominal on span': it['readings with construction on span'],
                      'correct': suite_correct(it), 'best top rule': it['best root']}
        res['suite items'].append(row)
    for v in res['variants']:
        f = os.path.join(a.results, f't3-{v}.json')
        if not os.path.exists(f):
            continue
        items = json.load(open(f))
        res['t3'][v] = {
            'items': len(items),
            'parsed': sum(1 for i in items if i['derivation']),
            # the top rule of a fragment analysis is one of the *frg* rules (np_frg_c, r_cl-frg_c, ...)
            'parsed, best reading not a fragment': sum(1 for i in items if i['root'] and 'frg' not in i['root']),
            'best reading has a the+adjective nominal': sum(1 for i in items if i['construction nodes']),
            'best reading uses a new rule': sum(1 for i in items if any(k in NEW_RULES for k, w in i['construction nodes'])),
            'time s': round(sum(i['time'] for i in items), 1),
        }
        for i in items:
            res['t3 items'].append({'variant': v, 'id': i['id'], 'target': i['target'], 'readings': i['readings'],
                                    'root': i['root'], 'nominals in best': [k for k, w in i['construction nodes']]})
    for f in a.regression or []:
        r = json.load(open(f))
        res['regression'][os.path.basename(f)] = r['summary']
    json.dump(res, open(a.out, 'w'), indent=1, ensure_ascii=False)
    for v in res['variants']:
        print(v, json.dumps({k: x for k, x in res['suite'][v].items() if k != 'correct by group'}))
        print('  ', res['suite'][v]['correct by group'])
        print('  t3', res['t3'].get(v))
    for k, s in res['regression'].items():
        print(k, json.dumps({x: (len(y) if isinstance(y, list) else y) for x, y in s.items()}))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    b = sp.add_parser('build')
    b.add_argument('variant', choices=('a', 'c1', 'c2'))
    b.add_argument('--dir', default='/mnt/kesha/grammars/o118-the-adjective')
    for name in ('suite', 't3'):
        p = sp.add_parser(name)
        p.add_argument('variant', choices=('a', 'c1', 'c2'))
        p.add_argument('dat')
        p.add_argument('--src', required=True, help='grammar source directory (for lexical types)')
        p.add_argument('--out', required=True)
        p.add_argument('--n', type=int, default=500)
        p.add_argument('--suite', default=SUITE)
    s = sp.add_parser('summarize')
    s.add_argument('--results', default='/mnt/kesha/grammars/o118-the-adjective/results')
    s.add_argument('--regression', nargs='*', help='report JSON files of test_erg_proposals.py')
    s.add_argument('--out', default=os.path.join(PROP, 'results.json'))
    a = ap.parse_args()
    {'build': build, 'suite': suite, 't3': t3, 'summarize': summarize}[a.cmd](a)


if __name__ == '__main__':
    main()

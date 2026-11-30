#!/usr/bin/env python3
"""Test the second-round ERG drafts (data/erg-proposals/round2.tdl, irregs-round2.tab) on copies of
the local ERG (data/erg/2025, branch orca-local). The grammar itself is never modified.

  build VARIANT   copy the grammar to BUILD/VARIANT/src, apply the drafts of VARIANT, compile
                  BUILD/VARIANT/erg.dat. Variants: consider (draft 1), bust (2), rbst (3), all (1-3),
                  tmr (the spelling-rule alternative to draft 3a).
  parse IMAGE     parse every item of the dev profiles (first-ranked reading) with IMAGE ('base' =
                  data/ace/erg-2025.dat, or a variant name); writes BUILD/parses-IMAGE.json.
  report VARIANT  compare parses-VARIANT.json with parses-base.json: items whose number of readings
                  or first-ranked MRS changed, with the drafted entries/rules in the new derivation.

Usage: test_erg_round2.py build|parse|report NAME [--build DIR] [--workers 2]
"""
import argparse
import concurrent.futures
import glob
import json
import os
import re
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ORCA = os.environ.get('ORCA', '/mnt/kesha/orca')
ACE = '/home/olga/delphin/tools/ACE/ace-0.9.34/ace'
ERG = os.path.join(ORCA, 'data/erg/2025')
BASE_DAT = os.path.join(ORCA, 'data/ace/erg-2025.dat')
PROP = os.path.join(HERE, '..', 'data/erg-proposals')
DRAFTS = {'consider': {1}, 'bust': {2}, 'rbst': {3}, 'all': {1, 2, 3}, 'tmr': {4}}
# which draft each lexicon entry / lexical rule of round2.tdl belongs to
ENTRY_DRAFT = {'consider_v9': 1, 'advertize_v1_rbst': 3, 'top_of_line_a1_rbst': 3, 'top_of_line_a2_rbst': 3,
               'v_psp_olr_rbst': 2, 'v_pas_odlr_rbst': 2, 'v_it-prd_lexent': 1, 'v_it-prd_le': 1,
               'sc_advertize_tmr': 4}
NEW = re.compile(r'consider_v9|advertize_v1_rbst|top_of_line_a\d_rbst|v_psp_olr_rbst|v_pas_odlr_rbst')


def sections():
    text = open(os.path.join(PROP, 'round2.tdl'), encoding='utf-8').read()
    parts = re.split(r'^;;; == section: (\w+)\n', text, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


def blocks(sec, drafts):
    """The definitions of a section that belong to the given drafts, with their comments."""
    out = []
    for b in re.split(r'\n\s*\n', sec):
        m = re.search(r'^([^\s;]+) :=', b, flags=re.M)
        if m and ENTRY_DRAFT[m.group(1)] in drafts:
            out.append(b.strip())
    return '\n\n'.join(out) + '\n'


def build(a):
    drafts = DRAFTS[a.name]
    d = os.path.join(a.build, a.name)
    src = os.path.join(d, 'src')
    if os.path.exists(src):
        shutil.rmtree(src)
    shutil.copytree(ERG, src, symlinks=True, ignore=shutil.ignore_patterns('tsdb', '*.dat', '.git', '*.grm'))
    sec = sections()
    eng = open(os.path.join(src, 'english.tdl'), encoding='utf-8').read()
    if 1 in drafts:
        open(os.path.join(src, 'letypes-round2.tdl'), 'w').write(blocks(sec['types'], drafts))
        eng, n = re.subn(r'^:include "letypes"\.\n', ':include "letypes".\n:include "letypes-round2".\n', eng, flags=re.M)
        assert n == 1
    lex = os.path.join(src, 'lexicon-orca.tdl')
    text = open(lex, encoding='utf-8').read()
    if 1 in drafts:  # remove the current consider_v9 (with its comment line); round2.tdl has the new one
        text, n = re.subn(r'^;; "consider it likely.*\nconsider_v9 := v_np-prd_sor_le &\n(?:.*\S.*\n)*', '', text, flags=re.M)
        assert n == 1
    text += '\n' + blocks(sec['lexicon'], drafts)
    open(lex, 'w', encoding='utf-8').write(text)
    nogen = [e for e in ('advertize_v1_rbst', 'top_of_line_a1_rbst', 'top_of_line_a2_rbst') if 3 in drafts]
    if nogen:
        with open(os.path.join(src, 'lkb/nogen-lex.set'), 'a') as f:
            f.write('\n' + '\n'.join(nogen) + '\n')
    if 2 in drafts:
        open(os.path.join(src, 'inflr-round2.tdl'), 'w').write(blocks(sec['lexrules'], drafts))
        eng, n = re.subn(r'^:include "lexrinst-tok"\.\n', ':include "lexrinst-tok".\n:include "inflr-round2".\n', eng, flags=re.M)
        assert n == 1
        shutil.copy(os.path.join(PROP, 'irregs-round2.tab'), src)
        cfg = os.path.join(src, 'ace/config.tdl')
        c = open(cfg).read()
        c, n = re.subn(r'^(irregular-forms\s*:= \.\./irregs\.tab)\.', r'\1 ../irregs-round2.tab.', c, flags=re.M)
        assert n == 1
        open(cfg, 'w').write(c)
        with open(os.path.join(src, 'lkb/nogen-rules.set'), 'a') as f:
            f.write('\nv_psp_olr_rbst\nv_pas_odlr_rbst\n')
    if 4 in drafts:
        with open(os.path.join(src, 'tmr/spelling.tdl'), 'a', encoding='utf-8') as f:
            f.write('\n' + blocks(sec['spelling'], drafts))
    open(os.path.join(src, 'english.tdl'), 'w', encoding='utf-8').write(eng)
    dat = os.path.join(d, 'erg.dat')
    r = subprocess.run([ACE, '-g', os.path.join(src, 'ace/config.tdl'), '-G', dat], capture_output=True, text=True)
    open(os.path.join(d, 'compile.log'), 'w').write(r.stdout + r.stderr)
    print('compiled' if r.returncode == 0 and os.path.exists(dat) else 'COMPILE FAILED', dat)


def dev_items():
    from delphin import itsdb
    items = []
    for prof in sorted(glob.glob(os.path.join(ORCA, 'data/profiles-2025/dev/*'))):
        if os.path.exists(os.path.join(prof, 'relations')):
            items += [(f"{os.path.basename(prof)}/{r['i-id']}", r['i-input']) for r in itsdb.TestSuite(prof)['item']]
    return items


def parse_chunk(args):
    dat, items = args
    from delphin import ace
    out = {}
    with ace.ACEParser(dat, executable=ACE, cmdargs=['-1', '--timeout=60', '--max-chart-megabytes=4000',
                                                     '--max-unpack-megabytes=5000'], stderr=subprocess.DEVNULL) as p:
        for i, s in items:
            try:
                res = p.interact(s)
                rs = res.results()
                out[i] = {'readings': res.get('readings'), 'mrs': rs[0].get('mrs') if rs else None,
                          'derivation': rs[0].get('derivation') if rs else None, 'error': res.get('error') or None}
            except Exception as e:
                out[i] = {'readings': None, 'mrs': None, 'derivation': None, 'error': f'{type(e).__name__}: {e}'[:200]}
    return out


def parse(a):
    dat = BASE_DAT if a.name == 'base' else os.path.join(a.build, a.name, 'erg.dat')
    items = dev_items()
    chunks = [items[k::a.workers * 8] for k in range(a.workers * 8)]
    out = {}
    with concurrent.futures.ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(parse_chunk, [(dat, c) for c in chunks]):
            out.update(r)
    sents = dict(items)
    for i in out:
        out[i]['sentence'] = sents[i]
    json.dump(out, open(os.path.join(a.build, f'parses-{a.name}.json'), 'w'), indent=1, ensure_ascii=False)
    print('parsed', len(out), 'with', dat)


def gold_mrs():
    """The treebanked (gold) MRS of each dev item: the profiles keep one result per parsed item."""
    from delphin import itsdb
    gold = {}
    for prof in sorted(glob.glob(os.path.join(ORCA, 'data/profiles-2025/dev/*'))):
        if os.path.exists(os.path.join(prof, 'relations')):
            ts = itsdb.TestSuite(prof)
            pid = {r['parse-id']: r['i-id'] for r in ts['parse']}
            for r in ts['result']:
                if r['mrs']:
                    gold.setdefault(f"{os.path.basename(prof)}/{pid[r['parse-id']]}", r['mrs'])
    return gold


def report(a):
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    base = json.load(open(os.path.join(a.build, 'parses-base.json')))
    new = json.load(open(os.path.join(a.build, f'parses-{a.name}.json')))

    def same(x, y):
        if not x or not y:
            return x == y
        try:
            return M.is_isomorphic(simplemrs.decode(x), simplemrs.decode(y), properties=True)
        except Exception:
            return x == y
    gold = gold_mrs()
    changed = []
    n_same = 0
    for i, b in base.items():
        n = new[i]
        if b['readings'] == n['readings'] and same(b['mrs'], n['mrs']):
            n_same += 1
            continue
        g = gold.get(i)
        changed.append({'id': i, 'sentence': b['sentence'], 'readings': [b['readings'], n['readings']],
                        'first MRS same': same(b['mrs'], n['mrs']),
                        'first MRS = gold': [same(b['mrs'], g) if g else None, same(n['mrs'], g) if g else None],
                        'drafts in new first derivation': sorted(set(NEW.findall(n['derivation'] or ''))),
                        'errors': [b['error'], n['error']]})
    res = {'variant': a.name, 'items': len(base), 'same readings and first MRS': n_same, 'changed': changed}
    json.dump(res, open(os.path.join(a.build, f'report-{a.name}.json'), 'w'), indent=1, ensure_ascii=False)
    print(a.name, 'items', len(base), 'unchanged', n_same, 'changed', len(changed),
          'first MRS changed', sum(not c['first MRS same'] for c in changed))
    for c in changed:
        print(' ', c['id'], c['readings'], 'MRS same' if c['first MRS same'] else 'MRS CHANGED',
              'gold before/after', c['first MRS = gold'],
              c['drafts in new first derivation'], c['errors'] if any(c['errors']) else '', c['sentence'][:80])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('build', 'parse', 'report'))
    ap.add_argument('name')
    ap.add_argument('--build', default='/tmp/claude-1001/o20-grammar')
    ap.add_argument('--workers', type=int, default=2)
    a = ap.parse_args()
    os.makedirs(a.build, exist_ok=True)
    {'build': build, 'parse': parse, 'report': report}[a.cmd](a)


if __name__ == '__main__':
    main()

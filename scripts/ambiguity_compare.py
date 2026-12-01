#!/usr/bin/env python3
"""Ambiguity and cost of two ACE grammar images, item by item (O118, the V2 noun type on the local ERG).

For every item of the Redwoods 2025 profiles of a split, and for each image (base, new), two ACE runs:
  first:  the first-ranked reading (-1, as scripts/test_erg_proposals.py), with its MRS and derivation;
  count:  exhaustive unpacking with no output (-R), which gives the total number of readings in the packed
          forest (ACE unpacks to count; an item that exceeds the memory or time limit has no count),
          plus passive and active edges, CPU time and memory (ACE's :others, bytes).
Output: BUILD/ambiguity-SPLIT.jsonl, one line per item (resumable: ids already there are skipped).

    ambiguity_compare.py run --base B.dat --new N.dat --split dev --build DIR [--workers 24]
    ambiguity_compare.py redo --base B.dat --new N.dat --split dev --build DIR [--timeout 300] [--workers 8]
    ambiguity_compare.py report --build DIR --split dev [--mark REGEX] --out R.json
"""
import argparse
import concurrent.futures
import glob
import json
import os
import re
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
ACE = os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace')
LIMITS = ['--timeout=60', '--max-chart-megabytes=4000', '--max-unpack-megabytes=6000']


def set_timeout(sec):
    LIMITS[0] = f'--timeout={sec}'
FIELD = re.compile(r'\(:([a-z-]+) \. ("(?:[^"\\]|\\.)*"|[^()]*?)\)')


def items(split, prof_dir):
    from delphin import itsdb
    out = []
    for prof in sorted(glob.glob(os.path.join(prof_dir, split, '*'))):
        if os.path.exists(os.path.join(prof, 'relations')):
            ts = itsdb.TestSuite(prof)
            out += [(f"{os.path.basename(prof)}/{r['i-id']}", r['i-input']) for r in ts['item']]
    return out


def count_run(dat, sent):
    """Exhaustive unpacking without output: readings, edges, time, memory."""
    t0 = time.time()
    try:
        p = subprocess.run([ACE, '-g', dat, '-R', '--tsdb-stdout'] + LIMITS, input=sent + '\n', capture_output=True,
                           text=True, timeout=int(LIMITS[0].split('=')[1]) * 3 + 60)
        f = {}
        for k, v in FIELD.findall(p.stdout):
            f.setdefault(k, v.strip('"'))
        err = f.get('error') or ''
        if not err and 'readings' not in f:
            err = (p.stderr.strip().splitlines() or ['no output'])[-1][:200]
        num = lambda k: int(float(f[k])) if f.get(k) not in (None, '') else None
        return {'readings': num('readings'), 'pedges': num('pedges'), 'aedges': num('aedges'), 'tcpu': num('tcpu'),
                'memory': num('others'), 'error': err or None, 'wall': round(time.time() - t0, 2)}
    except subprocess.TimeoutExpired:
        return {'readings': None, 'pedges': None, 'aedges': None, 'tcpu': None, 'memory': None,
                'error': 'wall-clock timeout 400 s', 'wall': round(time.time() - t0, 2)}


def first_run(dat, sent):
    from delphin import ace
    try:
        with ace.ACEParser(dat, executable=ACE, cmdargs=['-1'] + LIMITS, stderr=subprocess.DEVNULL) as p:
            res = p.interact(sent)
            rs = res.results()
            return {'mrs': rs[0].get('mrs') if rs else None, 'derivation': rs[0].get('derivation') if rs else None,
                    'error': res.get('error') or None, 'tcpu': res.get('tcpu'), 'memory': res.get('others')}
    except Exception as e:
        return {'mrs': None, 'derivation': None, 'error': f'{type(e).__name__}: {e}'[:200], 'tcpu': None, 'memory': None}


def one(job):
    iid, sent, base, new = job[:4]
    if len(job) > 4:
        set_timeout(job[4])
    return {'id': iid, 'sentence': sent,
            'base': {'first': first_run(base, sent), 'count': count_run(base, sent)},
            'new': {'first': first_run(new, sent), 'count': count_run(new, sent)}}


def run(a):
    out = os.path.join(a.build, f'ambiguity-{a.split}.jsonl')
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)['id'] for l in open(out)}
    todo = [(i, s, a.base, a.new) for i, s in items(a.split, a.profiles) if i not in done]
    print(len(todo), 'items to run', flush=True)
    with open(out, 'a', encoding='utf-8') as f, concurrent.futures.ProcessPoolExecutor(a.workers) as ex:
        for n, r in enumerate(ex.map(one, todo, chunksize=2), 1):
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
            f.flush()
            if n % 200 == 0:
                print(n, 'done', time.strftime('%H:%M'), flush=True)
    print('finished', flush=True)


def redo(a):
    """Rerun, with a longer time limit and fewer processes, the items where exactly one image hit a limit (in
    either run): under load ACE's wall-clock time-out is not reproducible, so those differences are noise until
    rerun. Items where both images hit a limit stay as they are (both beyond the limits)."""
    path = os.path.join(a.build, f'ambiguity-{a.split}.jsonl')
    rows = [json.loads(l) for l in open(path)]
    err = lambda r, g, k: bool(r[g][k]['error'])
    todo = [r for r in rows if any(err(r, 'base', k) != err(r, 'new', k) for k in ('first', 'count'))]
    print(len(todo), 'items to rerun with --timeout', a.timeout, flush=True)
    with concurrent.futures.ProcessPoolExecutor(a.workers) as ex:
        new = {r['id']: r for r in ex.map(one, [(r['id'], r['sentence'], a.base, a.new, a.timeout) for r in todo])}
    for r in new.values():
        r['rerun timeout'] = a.timeout
    open(path, 'w', encoding='utf-8').write(''.join(json.dumps(new.get(r['id'], r), ensure_ascii=False) + '\n' for r in rows))
    print('rerun', len(new), flush=True)


def report(a):
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    rows = [json.loads(l) for l in open(os.path.join(a.build, f'ambiguity-{a.split}.jsonl'))]

    def same(x, y):
        if not x or not y:
            return x == y
        try:
            return M.is_isomorphic(simplemrs.decode(x), simplemrs.decode(y), properties=True)
        except Exception:
            return x == y

    def resource(e):
        e = (e or '').lower()
        return any(k in e for k in ('memory', 'megabytes', 'timeout', 'timed out', 'out of'))

    s = {'items': len(rows)}
    fb = [r for r in rows if r['base']['first']['mrs']]
    fn = [r for r in rows if r['new']['first']['mrs']]
    s['first: parsed base / new'] = [len(fb), len(fn)]
    s['first: lost'] = sorted(r['id'] for r in rows if r['base']['first']['mrs'] and not r['new']['first']['mrs'])
    s['first: gained'] = sorted(r['id'] for r in rows if not r['base']['first']['mrs'] and r['new']['first']['mrs'])
    s['first: MRS changed'] = sorted(r['id'] for r in rows if r['base']['first']['mrs'] and r['new']['first']['mrs']
                                     and not same(r['base']['first']['mrs'], r['new']['first']['mrs']))
    # gold (the treebank's preferred reading) for the items whose first reading changed, or that were gained or lost
    from delphin import itsdb
    ids = set(s['first: lost']) | set(s['first: gained']) | set(s['first: MRS changed'])
    gold = {}
    for prof in sorted(glob.glob(os.path.join(a.profiles, a.split, '*'))):
        if not ids or not os.path.exists(os.path.join(prof, 'relations')):
            continue
        ts = itsdb.TestSuite(prof)
        p2i = {r['parse-id']: r['i-id'] for r in ts['parse']}
        pref = {(r['parse-id'], r['result-id']) for r in ts['preference']}
        for r in ts['result']:
            iid = f"{os.path.basename(prof)}/{p2i[r['parse-id']]}"
            if (r['parse-id'], r['result-id']) in pref and iid in ids:
                gold[iid] = r['mrs']

    def is_gold(x, g):
        if not x or not g:
            return False
        try:
            return M.is_isomorphic(simplemrs.decode(x), simplemrs.decode(g), properties=False)
        except Exception:
            return False
    byid = {r['id']: r for r in rows}
    s['first: changed items with gold, base = gold, new = gold'] = [
        sum(i in gold for i in ids), sum(is_gold(byid[i]['base']['first']['mrs'], gold.get(i)) for i in ids),
        sum(is_gold(byid[i]['new']['first']['mrs'], gold.get(i)) for i in ids)]
    s['first: changed items'] = [{'id': i, 'sentence': byid[i]['sentence'], 'gold': i in gold,
                                  'base = gold': is_gold(byid[i]['base']['first']['mrs'], gold.get(i)),
                                  'new = gold': is_gold(byid[i]['new']['first']['mrs'], gold.get(i))} for i in sorted(ids)]
    s['first: resource failures base / new'] = [sum(resource(r[g]['first']['error']) for r in rows) for g in ('base', 'new')]
    s['first: CPU s base / new'] = [round(sum((r[g]['first']['tcpu'] or 0) for r in rows) / 1000, 1) for g in ('base', 'new')]
    cb = lambda r, g: r[g]['count']
    ok = lambda r, g: cb(r, g)['readings'] is not None and not cb(r, g)['error']
    both = [r for r in rows if ok(r, 'base') and ok(r, 'new')]
    s['count: counted base / new / both'] = [sum(ok(r, g) for r in rows) for g in ('base', 'new')] + [len(both)]
    s['count: resource failures base / new'] = [sum(resource(cb(r, g)['error']) for r in rows) for g in ('base', 'new')]
    s['count: failure only base / only new'] = [
        sorted(r['id'] for r in rows if not ok(r, 'base') and ok(r, 'new')),
        sorted(r['id'] for r in rows if not ok(r, 'new') and ok(r, 'base'))]
    grow = [r for r in both if cb(r, 'new')['readings'] > cb(r, 'base')['readings']]
    shrink = [r for r in both if cb(r, 'new')['readings'] < cb(r, 'base')['readings']]
    s['count: readings grow / shrink / same'] = [len(grow), len(shrink), len(both) - len(grow) - len(shrink)]
    s['count: growth'] = sorted(([r['id'], cb(r, 'base')['readings'], cb(r, 'new')['readings']] for r in grow),
                                key=lambda x: -(x[2] / max(x[1], 1)))
    s['count: shrink'] = [[r['id'], cb(r, 'base')['readings'], cb(r, 'new')['readings']] for r in shrink]
    ratio = [cb(r, 'new')['readings'] / max(cb(r, 'base')['readings'], 1) for r in grow]
    s['count: growth ratio buckets (<=1.1, <=1.5, <=2, <=10, >10)'] = [
        sum(lo < x <= hi for x in ratio) for lo, hi in ((1, 1.1), (1.1, 1.5), (1.5, 2), (2, 10), (10, float('inf')))]
    if a.mark:
        pat = re.compile(a.mark)
        s['new entries in the first derivation (new image)'] = sorted(
            r['id'] for r in rows if r['new']['first']['derivation'] and pat.search(r['new']['first']['derivation']))
    s['count: crossing 100'] = sorted(r['id'] for r in both if cb(r, 'base')['readings'] <= 100 < cb(r, 'new')['readings'])
    s['count: total readings base / new'] = [sum(cb(r, g)['readings'] for r in both) for g in ('base', 'new')]
    s['count: max readings base / new'] = [max((cb(r, g)['readings'] for r in both), default=0) for g in ('base', 'new')]
    pe = both          # edges only where both images finished: a time-out cuts the chart short
    s['edges: passive edges differ'] = sorted([r['id'], cb(r, 'base')['pedges'], cb(r, 'new')['pedges']] for r in pe
                                              if cb(r, 'base')['pedges'] != cb(r, 'new')['pedges'])
    s['edges: total passive base / new'] = [sum(cb(r, g)['pedges'] for r in pe) for g in ('base', 'new')]
    s['edges: total active base / new'] = [sum(cb(r, g)['aedges'] or 0 for r in pe) for g in ('base', 'new')]
    s['count: CPU s base / new (both counted)'] = [round(sum(cb(r, g)['tcpu'] or 0 for r in both) / 1000, 1) for g in ('base', 'new')]
    s['count: memory GB base / new (both counted)'] = [round(sum(cb(r, g)['memory'] or 0 for r in both) / 1e9, 2) for g in ('base', 'new')]
    json.dump(s, open(a.out, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: (len(v) if isinstance(v, list) and v and isinstance(v[0], (list, str)) else v) for k, v in s.items()}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('run', 'redo', 'report'))
    ap.add_argument('--timeout', type=int, default=300, help='redo: ACE time limit in seconds')
    ap.add_argument('--base')
    ap.add_argument('--new')
    ap.add_argument('--split', default='dev')
    ap.add_argument('--build', required=True)
    ap.add_argument('--profiles', default=os.path.join(ROOT, 'data/profiles-2025'))
    ap.add_argument('--workers', type=int, default=24)
    ap.add_argument('--out')
    ap.add_argument('--mark', help='report: regex for entry names whose use in the new first derivation is listed')
    a = ap.parse_args()
    {'run': run, 'redo': redo, 'report': report}[a.cmd](a)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Ambiguity and cost of grammar variants on whole profiles, from ACE's packed forest (O118).

For every item of the Redwoods profiles, ACE parses with each grammar image once, returning its packed
parse forest (--itsdb-forest, as for FFTB) and the first-ranked reading (-1). From the forest the number of
trees is counted without unpacking: an edge's trees are the product of its daughters' trees, plus the trees of
the edges packed into it; the item's count is the sum over its root edges. This is an upper bound on the
readings ACE would unpack (unpacking can still fail a packed alternative on unification), and it is the count
FFTB shows. Also kept per item: ACE's passive and active edge counts, its own parse time (:total, ms), the
memory it reports (:others, bytes), the error, the first MRS and derivation.

    ace_forest.py parse --grammar NAME=IMAGE ... --split dev --out DIR [--workers 24] [--limit N]
        writes DIR/NAME-SPLIT.jsonl (resumable: items already there are skipped); every item is parsed with
        all grammars in turn by the same worker, so the grammars share the machine's load
    ace_forest.py report --base NAME --variants NAME ... --split dev --dir DIR --out JSON [--rule REGEX]
        compares each variant with the base item by item; gold = the preferred result in the profile

Profiles: data/profiles-2025/SPLIT/* (relative to the working directory or ORCA root).
"""
import argparse
import concurrent.futures
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ACE = os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace')
LIMITS = ['--timeout=60', '--max-chart-megabytes=4000', '--max-unpack-megabytes=5000']


def profiles(split):
    for root in ('.', os.path.join(HERE, '..')):
        ps = sorted(glob.glob(os.path.join(root, f'data/profiles-2025/{split}/*')))
        if ps:
            return ps
    raise SystemExit(f'no profiles for {split}')


def items(split):
    from delphin import itsdb
    out = []
    for prof in profiles(split):
        if os.path.exists(os.path.join(prof, 'relations')):
            ts = itsdb.TestSuite(prof)
            out += [(f"{os.path.basename(prof)}/{r['i-id']}", r['i-input']) for r in ts['item']]
    return out


EDGE = re.compile(r'\(\(:e-id \. (\d+)\)')
ETYPE = re.compile(r'\(:e-type \. (\d+)\)')
EDTRS = re.compile(r'\(:e-daughters \. \(([\d ]*)\)\)')
EALTS = re.compile(r'\(:e-alternates \. \(([\d ]*)\)\)')


def forest_count(chart):
    """Number of trees in ACE's packed forest (string of the :chart value)."""
    starts = [m for m in EDGE.finditer(chart)]
    edges = {}
    for k, m in enumerate(starts):
        body = chart[m.end(): starts[k + 1].start() if k + 1 < len(starts) else len(chart)]
        t = ETYPE.search(body)
        d = EDTRS.search(body)
        al = EALTS.search(body)
        edges[int(m.group(1))] = (int(t.group(1)) if t else None,
                                  [int(x) for x in d.group(1).split()] if d else [],
                                  [int(x) for x in al.group(1).split()] if al else [])
    memo = {}

    def count(e):
        # iterative post-order to avoid deep recursion
        stack = [(e, False)]
        while stack:
            x, done = stack.pop()
            if x in memo:
                continue
            _, dtrs, alts = edges.get(x, (None, [], []))
            kids = [y for y in dtrs + alts if y in edges]
            if not done:
                stack.append((x, True))
                stack.extend((y, False) for y in kids if y not in memo)
                continue
            own = 1
            for y in dtrs:
                own *= memo.get(y, 1)
            memo[x] = own + sum(memo.get(y, 0) for y in alts)
        return memo[e]
    roots = [e for e, (t, _, _) in edges.items() if t == 4]
    return sum(count(r) for r in roots), len(edges)


class Ace:
    def __init__(self, image):
        self.image = image
        self.p = None

    def start(self):
        self.p = subprocess.Popen([ACE, '-g', self.image, '-1', '--tsdb-stdout', '--itsdb-forest', '--report-labels'] + LIMITS,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, encoding='utf-8', bufsize=1)

    def parse(self, sent):
        if self.p is None or self.p.poll() is not None:
            self.start()
        t0 = time.time()
        self.p.stdin.write(sent.replace('\n', ' ') + '\n')
        self.p.stdin.flush()
        lines, blanks = [], 0
        while blanks < 2:
            s = self.p.stdout.readline()
            if s == '' and self.p.poll() is not None:
                self.p = None
                return None, time.time() - t0
            s = s.rstrip('\n')
            if s == '':
                if lines:
                    blanks += 1
                continue
            if s.startswith('NOTE: tsdb run:'):
                continue
            lines.append(s)
        return '\n'.join(lines), time.time() - t0


def analyze(line):
    from delphin import ace as A
    from delphin import interface
    res = {'trees': None, 'forest edges': None}
    i = line.find('(:chart . ')
    if i >= 0:
        j = line.find('(:tedges', i)
        j = j if j >= 0 else len(line)
        res['trees'], res['forest edges'] = forest_count(line[i:j])
        line = line[:i] + line[j:]
    r = A._tsdb_response(interface.Response({'NOTES': [], 'WARNINGS': [], 'ERRORS': [], 'results': []}), line)
    rs = r.results()
    for k in ('readings', 'pedges', 'aedges', 'total', 'others', 'error'):
        res[k] = r.get(k)
    res['mrs'] = rs[0].get('mrs') if rs else None
    res['derivation'] = rs[0].get('derivation') if rs else None
    if res['trees'] is None:
        res['trees'] = 0
    return res


def parse(a):
    """Each worker thread keeps one ACE process per grammar and parses an item with every grammar in turn
    (interleaved), so that the grammars see the same machine load; output per grammar, resumable."""
    todo_all = items(a.split)
    if a.ids:
        keep = set(open(a.ids).read().split())
        todo_all = [x for x in todo_all if x[0] in keep]
    if a.limit:
        todo_all = todo_all[:a.limit]
    os.makedirs(a.out, exist_ok=True)
    specs = [g.split('=', 1) for g in a.grammar]
    paths = {name: os.path.join(a.out, f'{name}-{a.split}{"-" + a.tag if a.tag else ""}.jsonl') for name, _ in specs}
    done = {name: ({json.loads(l)['id'] for l in open(p)} if os.path.exists(p) else set()) for name, p in paths.items()}
    todo = [x for x in todo_all if any(x[0] not in done[n] for n in paths)]
    print(len(todo), 'items to parse with', ', '.join(paths), flush=True)
    local = threading.local()
    lock = threading.Lock()
    files = {name: open(p, 'a', encoding='utf-8') for name, p in paths.items()}

    def one(item):
        iid, sent = item
        if not hasattr(local, 'aces'):
            local.aces = {name: Ace(image) for name, image in specs}
        out = {}
        for name, _ in specs:
            if iid in done[name]:
                continue
            line, wall = local.aces[name].parse(sent)
            if line is None:
                r = {'trees': None, 'error': 'ACE exited'}
            else:
                try:
                    r = analyze(line)
                except Exception as e:
                    r = {'trees': None, 'error': f'analyze: {type(e).__name__}: {e}'[:200]}
            out[name] = dict({'id': iid, 'sentence': sent, 'wall': round(wall, 3)}, **r)
        return out

    with concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        for n, out in enumerate(ex.map(one, todo), 1):
            with lock:
                for name, r in out.items():
                    files[name].write(json.dumps(r, ensure_ascii=False) + '\n')
                    files[name].flush()
            if n % 250 == 0:
                print(n, 'items done', flush=True)
    print('finished', flush=True)


def load(path, recheck=None):
    """Records by id; with a recheck tag, records of NAME-SPLIT-TAG.jsonl (items rerun with fewer parallel
    processes, because ACE's time limit is wall-clock time and a loaded machine makes it fail spuriously)
    replace the first run's."""
    out = {r['id']: r for r in map(json.loads, open(path, encoding='utf-8'))}
    if recheck:
        rp = path[:-len('.jsonl')] + f'-{recheck}.jsonl'
        if os.path.exists(rp):
            for r in map(json.loads, open(rp, encoding='utf-8')):
                r['rechecked'] = True
                out[r['id']] = r
    return out


def gold_mrs(split):
    from delphin import itsdb
    gold = {}
    for prof in profiles(split):
        name = os.path.basename(prof)
        ts = itsdb.TestSuite(prof)
        parse2item = {r['parse-id']: r['i-id'] for r in ts['parse']}
        pref = {(r['parse-id'], r['result-id']) for r in ts['preference']}
        for r in ts['result']:
            if (r['parse-id'], r['result-id']) in pref:
                gold[f"{name}/{parse2item[r['parse-id']]}"] = r['mrs']
    return gold


def resource(r):
    e = (r.get('error') or '').lower()
    return bool(e) and any(k in e for k in ('memory', 'megabytes', 'timeout', 'timed out', 'out of', 'exited'))


def report(a):
    from delphin import mrs as M
    from delphin.codecs import simplemrs

    def iso(x, y, props):
        if not x or not y:
            return False
        try:
            return M.is_isomorphic(simplemrs.decode(x), simplemrs.decode(y), properties=props)
        except Exception:
            return x == y
    base = load(os.path.join(a.dir, f'{a.base}-{a.split}.jsonl'), a.recheck)
    gold = gold_mrs(a.split)
    rule_re = re.compile(a.rule) if a.rule else None
    out = {'split': a.split, 'base': a.base, 'items': len(base), 'variants': {}}
    for v in a.variants:
        new = load(os.path.join(a.dir, f'{v}-{a.split}.jsonl'), a.recheck)
        ids = [i for i in base if i in new]
        ratios, grown, rows = [], [], []
        s = {'items compared': len(ids)}
        parsed = lambda r: bool(r.get('mrs'))
        s['parsed base'] = sum(parsed(base[i]) for i in ids)
        s['parsed variant'] = sum(parsed(new[i]) for i in ids)
        lost = [i for i in ids if parsed(base[i]) and not parsed(new[i])]
        gained = [i for i in ids if not parsed(base[i]) and parsed(new[i])]
        changed = [i for i in ids if parsed(base[i]) and parsed(new[i]) and not iso(base[i]['mrs'], new[i]['mrs'], True)]
        s['lost'] = len(lost)
        s['lost by memory or time-out'] = sum(resource(new[i]) for i in lost)
        s['gained'] = len(gained)
        s['first MRS changed'] = len(changed)
        g = [i for i in changed + gained if i in gold]
        s['changed or gained, with gold'] = len(g)
        s['... base first MRS = gold'] = sum(iso(base[i]['mrs'], gold[i], False) for i in g)
        s['... variant first MRS = gold'] = sum(iso(new[i]['mrs'], gold[i], False) for i in g)
        s['new rule in first reading'] = sum(1 for i in ids if rule_re and new[i].get('derivation')
                                             and rule_re.search(new[i]['derivation']))
        s['memory or time-out failures base'] = sum(resource(base[i]) for i in ids)
        s['memory or time-out failures variant'] = sum(resource(new[i]) for i in ids)
        both = [i for i in ids if base[i].get('trees') and new[i].get('trees')]
        for i in both:
            r = new[i]['trees'] / base[i]['trees']
            ratios.append(r)
            if r > 1:
                grown.append(i)
        s['items with trees in both'] = len(both)
        s['trees grew'] = len(grown)
        s['trees shrank'] = sum(1 for r in ratios if r < 1)
        hist = {'x1-1.5': 0, 'x1.5-2': 0, 'x2-5': 0, 'x5-10': 0, 'x10+': 0}
        for r in ratios:
            if r <= 1:
                continue
            k = 'x1-1.5' if r <= 1.5 else 'x1.5-2' if r <= 2 else 'x2-5' if r <= 5 else 'x5-10' if r <= 10 else 'x10+'
            hist[k] += 1
        s['growth distribution'] = hist
        s['max ratio'] = round(max(ratios), 2) if ratios else None
        s['median trees base / variant'] = [median([base[i]['trees'] for i in both]), median([new[i]['trees'] for i in both])]
        s['crossed 100 trees'] = sum(1 for i in both if base[i]['trees'] <= 100 < new[i]['trees'])
        s['crossed 1,000 trees'] = sum(1 for i in both if base[i]['trees'] <= 1000 < new[i]['trees'])
        s['crossed 1,000,000 trees'] = sum(1 for i in both if base[i]['trees'] <= 10 ** 6 < new[i]['trees'])
        s['items over 100 trees base / variant'] = [sum(1 for i in ids if (base[i].get('trees') or 0) > 100),
                                                     sum(1 for i in ids if (new[i].get('trees') or 0) > 100)]
        s['items over 1,000,000 trees base / variant'] = [sum(1 for i in ids if (base[i].get('trees') or 0) > 10 ** 6),
                                                           sum(1 for i in ids if (new[i].get('trees') or 0) > 10 ** 6)]
        s['passive edges total base / variant'] = [sum(base[i].get('pedges') or 0 for i in ids),
                                                   sum(new[i].get('pedges') or 0 for i in ids)]
        tb = [base[i].get('total') or 0 for i in ids]
        tn = [new[i].get('total') or 0 for i in ids]
        s['ACE parse time total s base / variant'] = [round(sum(tb) / 1000, 1), round(sum(tn) / 1000, 1)]
        tr = sorted(((tn[k] - tb[k]) for k in range(len(ids))))
        s['per-item time change ms: median, 99th percentile, max'] = [tr[len(tr) // 2], tr[int(len(tr) * .99)], tr[-1]] if tr else None
        mb = [(base[i].get('others') or 0) for i in ids]
        mn = [(new[i].get('others') or 0) for i in ids]
        s['memory MB total base / variant'] = [round(sum(mb) / 2 ** 20), round(sum(mn) / 2 ** 20)]
        s['memory MB max base / variant'] = [round(max(mb) / 2 ** 20), round(max(mn) / 2 ** 20)] if ids else None
        top = sorted(both, key=lambda i: -new[i]['trees'] / base[i]['trees'])[:15]
        out['variants'][v] = {
            'summary': s,
            'top growth': [{'id': i, 'trees': [base[i]['trees'], new[i]['trees']], 'sentence': base[i]['sentence']} for i in top],
            'lost': [{'id': i, 'error': new[i].get('error'), 'sentence': base[i]['sentence']} for i in lost],
            'gained': [{'id': i, 'sentence': base[i]['sentence']} for i in gained],
            'changed': [{'id': i, 'gold': i in gold, 'base = gold': i in gold and iso(base[i]['mrs'], gold[i], False),
                         'variant = gold': i in gold and iso(new[i]['mrs'], gold[i], False),
                         'sentence': base[i]['sentence']} for i in changed],
        }
        print(v, json.dumps(s, indent=1))
    json.dump(out, open(a.out, 'w'), indent=1, ensure_ascii=False)


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('parse')
    p.add_argument('--grammar', nargs='+', required=True, help='NAME=IMAGE')
    p.add_argument('--split', default='dev')
    p.add_argument('--out', required=True)
    p.add_argument('--workers', type=int, default=24)
    p.add_argument('--limit', type=int)
    p.add_argument('--ids', help='file with item ids to parse (others skipped)')
    p.add_argument('--tag', help='output NAME-SPLIT-TAG.jsonl')
    r = sp.add_parser('report')
    r.add_argument('--base', required=True)
    r.add_argument('--variants', nargs='+', required=True)
    r.add_argument('--split', default='dev')
    r.add_argument('--dir', required=True)
    r.add_argument('--out', required=True)
    r.add_argument('--rule')
    r.add_argument('--recheck', help='tag of rerun records that replace the first run (see load)')
    a = ap.parse_args()
    {'parse': parse, 'report': report}[a.cmd](a)


if __name__ == '__main__':
    main()

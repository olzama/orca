#!/usr/bin/env python3
"""LKB-FOS baseline on Redwoods dev through [incr tsdb()] (roadmap O104): first-ranked analysis by
selective unpacking with the ERG's MaxEnt model (redwoods.mem), MRS against gold, time per sentence
on one core. Replaces the do-parse-tty route of lkb_baseline.py (which races in the parse-summary
thread, see third_party/lkb-report/REPORT.md).

    lkb_tsdb.py make  --dir D [--every N] [--limit K] [--chunk C]   -> D/c000/, D/c001/, ... profiles (item only) + D/ids.tsv
    lkb_tsdb.py run   --dir D [--edges E] [--timeout S] [--core K]  -> processes every chunk not yet done (D/cNNN/DONE);
                                                                        a chunk whose LKB process dies is redone item by item
    lkb_tsdb.py score --dir D --out OUT.json [--ace data/ace/dev-ace-1best.jsonl]

Settings (written into D/settings.json by run): [incr tsdb()] non-exhaustive with one analysis
(tsdb::*tsdb-exhaustive-p* nil, *tsdb-maximal-number-of-analyses* 1, *tsdb-maximal-number-of-results* 1),
which makes LKB's parse-item bind lkb::*first-only-p* to 1, i.e. selective unpacking of the best
reading under lkb::*unpacking-scoring-hook* = tsdb::mem-score-configuration (set by the ERG's lkb/script
after tsdb::read-model of redwoods.mem). Limits: an edge limit (lkb::*maximum-number-of-edges* and
tsdb::*tsdb-maximal-number-of-edges*) and a wall-clock limit per item (sb-ext:with-timeout around
tsdb::parse-item). LKB is pinned to one core with taskset.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
ORCA = os.path.abspath(os.path.join(HERE, '..'))
DATA = ORCA if os.path.isdir(os.path.join(ORCA, 'data/profiles-2025')) else '/mnt/kesha/orca'   # data/ is absent from work trees
sys.path.append(os.path.join(DATA, 'scripts'))      # compare_mrs when this file runs from a frozen copy (logs/o104/py)
LKBDIR = os.path.join(DATA, 'data/lkb-fos-latest/x/lkb_fos')
LKB = os.path.join(LKBDIR, 'lkb.linux_x86_64')
GRAMMAR = os.path.join(DATA, 'data/erg/2025-release')
DEV = os.path.join(DATA, 'data/profiles-2025/dev')
RELATIONS = os.path.join(LKBDIR, 'src/tsdb/skeletons/english/Relations')

LISP = r'''
(lkb::read-script-file-aux "%(grammar)s/lkb/script")
(setf lkb::*show-parse-p* nil)
(setf tsdb::*tsdb-exhaustive-p* nil
      tsdb::*tsdb-maximal-number-of-analyses* %(nbest)s
      tsdb::*tsdb-maximal-number-of-results* %(nbest)s
      tsdb::*tsdb-maximal-number-of-edges* %(edges)s
      lkb::*maximum-number-of-edges* %(edges)s
      tsdb::*tsdb-write-mrs-p* t)
(defvar cl-user::*o104-log* (open "%(timelog)s" :direction :output :if-exists :append :if-does-not-exist :create))
(format cl-user::*o104-log* "#settings exhaustive=~s nanalyses=~s nresults=~s edges=~s/~s first-only=~s scoring-hook=~s model=~s~%%"
        tsdb::*tsdb-exhaustive-p* tsdb::*tsdb-maximal-number-of-analyses* tsdb::*tsdb-maximal-number-of-results*
        tsdb::*tsdb-maximal-number-of-edges* lkb::*maximum-number-of-edges* lkb::*first-only-p* lkb::*unpacking-scoring-hook*
        (and (boundp 'tsdb::%%model%%) (not (null tsdb::%%model%%))))
(finish-output cl-user::*o104-log*)
;; wall-clock limit and timing per item, around the function [incr tsdb()] calls for each item
(sb-int:encapsulate 'tsdb::parse-item 'o104
  (lambda (f string &rest args)
    (let ((t0 (get-internal-real-time)) (c0 (get-internal-run-time)) (status "ok") (result nil))
      (setf result
            (handler-case (sb-ext:with-timeout %(timeout)s (apply f string args))
              (sb-ext:timeout () (setf status "timeout")
                (list (cons :readings -1) (cons :error (format nil "timeout (~a s)" %(timeout)s))))))
      (format cl-user::*o104-log* "~a	~,4f	~,4f	~a	~a	~a	~a~%%" string
              (/ (- (get-internal-real-time) t0) internal-time-units-per-second)
              (/ (- (get-internal-run-time) c0) internal-time-units-per-second) status
              lkb::*first-only-p* (cdr (assoc :readings result))
              (substitute #\Space #\Newline (substitute #\Space #\Tab (format nil "~a" (or (cdr (assoc :error result)) "")))))
      (finish-output cl-user::*o104-log*)
      result)))
;; [incr tsdb()] bug: after an item that conses several GB, restoring the GC strategy at the end of a run
;; computes a negative bytes-consed-between-gcs, and the type error quits LKB before the run is completed
(sb-int:encapsulate 'tsdb::restore-gc-strategy 'o104
  (lambda (f &rest args)
    (handler-case (apply f args)
      (error (e) (format t "~%%=== O104 restore-gc-strategy failed, ignored: ~a~%%" e)
        (setf (sb-ext:bytes-consed-between-gcs) 524288000)))))
;; O104 tagged input (run --tags): ACE's POS tags for each item, computed by Orca's copy of ACE's preprocessing
;; (orca/preprocess.py, identical to ACE's token chart on dev) and written to tags.lisp by `lkb_tsdb.py tags`; LKB-FOS has no
;; tagger, and its token-mapping code takes the tags of a token as the optional POS argument of create-token-edge-dag,
;; a flat list (tag probability), which tsdb::parse-item leaves empty. A token is matched by position, else by form.
%(tagcode)s
(tsdb:tsdb :home "%(home)s/")
(dolist (p '(%(profiles)s))
  (format t "~%%=== O104 PROCESS ~a~%%" p)
  (tsdb:tsdb :process p)
  (with-open-file (o (format nil "%(home)s/~a/DONE" p) :direction :output :if-exists :supersede) (format o "done~%%"))
  (format t "~%%=== O104 DONE ~a~%%" p) (finish-output))
'''

TAGCODE = r'''
(load "%(tagfile)s")
(defvar cl-user::*o104-cur* nil)
(defvar cl-user::*o104-tagstats* (open "%(tagstats)s" :direction :output :if-exists :append :if-does-not-exist :create))
(sb-int:encapsulate 'tsdb::parse-item 'o104-tags
  (lambda (f string &rest args)
    (let ((cl-user::*o104-cur* (gethash string cl-user::*o104-tags* :missing)))
      (when (eq cl-user::*o104-cur* :missing)
        (format cl-user::*o104-tagstats* "nosentence\t~a~%%" string) (finish-output cl-user::*o104-tagstats*)
        (setf cl-user::*o104-cur* nil))
      (apply f string args))))
(sb-int:encapsulate 'lkb::create-token-edge-dag 'o104-tags
  (lambda (f e &optional id pos)
    (let* ((form (lkb::edge-string e))
           (at (and (integerp id) (nth id cl-user::*o104-cur*)))
           (hit (cond ((and at (equal (first at) form)) at)
                      (t (find form cl-user::*o104-cur* :key #'first :test #'equal)))))
      (unless (and at (equal (first at) form))
        (format cl-user::*o104-tagstats* "~a\t~a\t~a~%%" (if hit "byform" "untagged") form (and at (first at)))
        (finish-output cl-user::*o104-tagstats*))
      (funcall f e id (if hit (list (second hit) "1.0") pos)))))
'''

EMPTY = ['analysis', 'daughter', 'decision', 'edge', 'fold', 'item-phenomenon', 'item-set', 'output', 'parameter', 'parse',
         'phenomenon', 'preference', 'result', 'rule', 'run', 'score', 'set', 'tree', 'update']


def dev_items():
    """Dev items with a gold derivation (the 2,062 sentences every dev table uses), with their gold MRS."""
    from delphin import tsdb
    out = []
    for prof in sorted(glob.glob(os.path.join(DEV, '*'))):
        name = os.path.basename(prof)
        rn = [f.name for f in tsdb.read_schema(prof)['result']]
        gold = {}
        for line in tsdb.open(prof, 'result'):
            r = tsdb.split(line)
            if r[rn.index('derivation')]:
                gold[r[rn.index('parse-id')]] = r[rn.index('mrs')]
        inn = [f.name for f in tsdb.read_schema(prof)['item']]
        for line in tsdb.open(prof, 'item'):
            r = tsdb.split(line)
            if r[inn.index('i-id')] in gold:
                out.append((f"{name}/{r[inn.index('i-id')]}", r[inn.index('i-input')], gold[r[inn.index('i-id')]]))
    return out


def write_profile(path, rows):
    """rows: (new i-id, input). An [incr tsdb()] profile with only the item relation filled."""
    from delphin import tsdb
    os.makedirs(path, exist_ok=True)
    shutil.copy(RELATIONS, os.path.join(path, 'relations'))
    with open(os.path.join(path, 'item'), 'w', encoding='utf-8') as f:
        for iid, s in rows:
            s = ' '.join(s.split())
            f.write(tsdb.join([iid, '', '', '', 1, '', s, '', '', '', 1, len(s.split()), '', '', '']) + '\n')
    for name in EMPTY:
        open(os.path.join(path, name), 'w').close()


def make(a):
    its = dev_items()[::a.every][:a.limit] if a.limit else dev_items()[::a.every]
    os.makedirs(a.dir, exist_ok=True)
    with open(os.path.join(a.dir, 'ids.tsv'), 'w', encoding='utf-8') as f:
        for k, (sid, s, _) in enumerate(its):
            f.write(f'{k + 1}\t{sid}\tc{k // a.chunk:03d}\n')
    for c in range(0, len(its), a.chunk):
        write_profile(os.path.join(a.dir, f'c{c // a.chunk:03d}'), [(k + 1, its[k][1]) for k in range(c, min(c + a.chunk, len(its)))])
    print(len(its), 'items in', (len(its) + a.chunk - 1) // a.chunk, 'chunks under', a.dir)


def lisp_str(x):
    return '"' + x.replace('\\', '\\\\').replace('"', '\\"') + '"'


def tags(a):
    """tags.lisp for `run --tags`: for every item input in the chunks under D, ACE's tokens and POS tags
    (one tag per token, as ACE's built-in tagger gives them), from orca.preprocess with the release grammar's ACE
    configuration. Keys are the item strings as LKB receives them."""
    sys.path.insert(0, os.path.join(HERE, '..'))
    from delphin import tsdb
    from orca.preprocess import Preprocessor
    pp = Preprocessor(os.path.join(GRAMMAR, 'ace/config.tdl'))
    n = 0
    with open(os.path.join(a.dir, 'tags.lisp'), 'w', encoding='utf-8') as f:
        f.write('(defvar cl-user::*o104-tags* (make-hash-table :test #\'equal))\n')
        for item in sorted(glob.glob(os.path.join(a.dir, 'c[0-9][0-9][0-9]', 'item'))):
            for line in open(item, encoding='utf-8'):
                s = tsdb.split(line)[6]
                toks = pp.lattice(s)
                body = ' '.join(f'({lisp_str(t.form)} {lisp_str(t.tags[0][0] if t.tags else "")})' for t in toks)
                f.write(f'(setf (gethash {lisp_str(s)} cl-user::*o104-tags*) \'({body}))\n')
                n += 1
    print(n, 'items tagged in', os.path.join(a.dir, 'tags.lisp'))


def lkb_run(a, home, profiles, tag):
    text = LISP.replace('%(tagcode)s', TAGCODE if getattr(a, 'tags', False) else '')
    for k, v in {'tagfile': os.path.join(a.dir, 'tags.lisp'), 'tagstats': os.path.join(a.dir, 'tag-mismatches.tsv'), 'grammar': GRAMMAR, 'edges': a.edges, 'nbest': a.nbest, 'timeout': a.timeout, 'home': home,
                 'timelog': os.path.join(a.dir, 'times.tsv'), 'profiles': ' '.join(f'"{p}"' for p in profiles)}.items():
        text = text.replace('%%(%s)s' % k, str(v))
    text = text.replace('%%', '%')
    lisp = os.path.join(a.dir, f'run-{tag}.lisp')
    open(lisp, 'w').write(text)
    env = dict(os.environ, LD_LIBRARY_PATH=os.path.join(LKBDIR, 'lib/linux.x86.64'))
    env.pop('DISPLAY', None)      # with a display LKB starts its GUI, and loading a grammar can then crash in CLIM (O104 n-best run, 30 Nov)
    with open(os.path.join(a.dir, 'lkb.log'), 'a') as log:
        log.write(f'\n##### {time.ctime()} {tag}: {" ".join(profiles)}\n')
        log.flush()
        return subprocess.run(['taskset', '-c', str(a.core), LKB, '--non-interactive', '--load', lisp],
                              stdout=log, stderr=subprocess.STDOUT, cwd=a.dir, env=env).returncode


def run(a):
    a.dir = os.path.abspath(a.dir)
    json.dump({'lkb': LKB, 'grammar': GRAMMAR, 'edges': a.edges, 'timeout seconds': a.timeout, 'core': a.core,
               'tsdb': {'exhaustive': False, 'nanalyses': a.nbest, 'nresults': a.nbest},
               'tagged input': bool(a.tags)},
              open(os.path.join(a.dir, 'settings.json'), 'w'), indent=1)
    t0 = time.time()
    for attempt in range(1000):
        todo = sorted(os.path.basename(p) for p in glob.glob(os.path.join(a.dir, 'c[0-9][0-9][0-9]'))
                      if not os.path.exists(os.path.join(p, 'DONE')))
        if not todo:
            break
        lkb_run(a, a.dir, todo, f'a{attempt}')
        left = [p for p in todo if not os.path.exists(os.path.join(a.dir, p, 'DONE'))]
        if left:          # LKB died in left[0]: redo that chunk item by item, each in a fresh profile
            bad = left[0]
            print(time.ctime(), 'LKB died in', bad, '- redoing it item by item', flush=True)
            single(a, bad)
    json.dump({'wall seconds (whole run, includes grammar loading)': time.time() - t0}, open(os.path.join(a.dir, 'run.json'), 'w'))


def single(a, chunk):
    """Splits a chunk into one-item profiles under D/chunk-items/ and processes them, one LKB process per
    remaining run; an item whose process dies is recorded in D/crashes.tsv. Then marks the chunk DONE."""
    from delphin import tsdb
    src = os.path.join(a.dir, chunk)
    home = os.path.join(a.dir, f'{chunk}-items')
    rows = [tsdb.split(l) for l in open(os.path.join(src, 'item'), encoding='utf-8')]
    for r in rows:
        write_profile(os.path.join(home, f'i{r[0]}'), [(r[0], r[6])]) if not os.path.exists(os.path.join(home, f'i{r[0]}')) else None
    for attempt in range(len(rows) + 1):
        todo = [f'i{r[0]}' for r in rows if not os.path.exists(os.path.join(home, f'i{r[0]}', 'DONE'))]
        if not todo:
            break
        lkb_run(a, home, todo, f'{chunk}-items-a{attempt}')
        left = [p for p in todo if not os.path.exists(os.path.join(home, p, 'DONE'))]
        if left:
            with open(os.path.join(a.dir, 'crashes.tsv'), 'a') as f:
                f.write(f'{left[0][1:]}\t{chunk}\n')
            open(os.path.join(home, left[0], 'DONE'), 'w').write('crashed\n')
    open(os.path.join(src, 'DONE'), 'w').write('done item by item\n')


def read_results(prof):
    """i-id -> {readings, mrs (result 0, LKB's first), results [(derivation, mrs)] in result-id order, error}."""
    from delphin import tsdb
    out = {}
    if not os.path.exists(os.path.join(prof, 'parse')):
        return out
    pn = [f.name for f in tsdb.read_schema(prof)['parse']]
    rn = [f.name for f in tsdb.read_schema(prof)['result']]
    pid2 = {}
    for l in tsdb.open(prof, 'parse'):
        r = tsdb.split(l)
        pid2[r[pn.index('parse-id')]] = r[pn.index('i-id')]
        out[r[pn.index('i-id')]] = {'readings': int(r[pn.index('readings')] or -1), 'mrs': None, 'results': [],
                                    'error': r[pn.index('error')] if 'error' in pn else ''}
    for l in tsdb.open(prof, 'result'):
        r = tsdb.split(l)
        iid = pid2.get(r[rn.index('parse-id')])
        if iid and r[rn.index('mrs')]:
            out[iid]['results'].append((int(r[rn.index('result-id')]), r[rn.index('derivation')], r[rn.index('mrs')]))
            if r[rn.index('result-id')] == '0':
                out[iid]['mrs'] = r[rn.index('mrs')]
    for v in out.values():
        v['results'] = [(d, m) for _, d, m in sorted(v['results'])]
    return out


def score(a):
    import collections
    import mem_score
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    from compare_mrs import normalized
    gold = {sid: g for sid, _, g in dev_items()}
    ids = [l.rstrip('\n').split('\t') for l in open(os.path.join(a.dir, 'ids.tsv'), encoding='utf-8')]
    res = {}
    for prof in glob.glob(os.path.join(a.dir, 'c[0-9][0-9][0-9]')) + glob.glob(os.path.join(a.dir, 'c*-items', 'i*')):
        res.update(read_results(prof))
    from delphin import tsdb
    inputs = {}                       # i-id -> input string; times.tsv is keyed by the input (parse-item gets no id)
    for prof in glob.glob(os.path.join(a.dir, 'c[0-9][0-9][0-9]')):
        for l in open(os.path.join(prof, 'item'), encoding='utf-8'):
            r = tsdb.split(l)
            inputs[r[0]] = r[6]
    times = {}
    for l in open(os.path.join(a.dir, 'times.tsv'), encoding='utf-8'):
        if not l.startswith('#'):
            f = l.rstrip('\n').split('\t')
            times[f[0]] = {'seconds': float(f[1]), 'cpu seconds': float(f[2]), 'status': f[3], 'first-only': f[4],
                           'error': f[6] if len(f) > 6 else ''}
    crashes = {l.split('\t')[0] for l in open(os.path.join(a.dir, 'crashes.tsv'))} if os.path.exists(os.path.join(a.dir, 'crashes.tsv')) else set()
    ace = {}
    if a.ace:
        for l in open(a.ace):
            r = json.loads(l)
            ace[r['id']] = r.get('mrs')

    def iso(m1, m2):
        try:
            return bool(M.is_isomorphic(normalized(simplemrs.decode(m1)), normalized(simplemrs.decode(m2)), properties=False))
        except Exception:
            return False

    recs, st = [], collections.Counter()
    for iid, sid, _ in ids:
        r, t = res.get(iid, {}), times.get(inputs.get(iid), {})
        m = r.get('mrs')
        status = 'crash' if iid in crashes else t.get('status', 'missing')
        if status == 'ok':
            err = (t.get('error') or r.get('error') or '')
            status = 'analysis' if m else ('edge limit' if 'edge' in err.lower() else ('error' if err else 'no analysis'))
        st[status] += 1
        rec = {'id': sid, 'same MRS': bool(m) and iso(m, gold[sid]), 'mrs': m, 'seconds': t.get('seconds'), 'cpu seconds': t.get('cpu seconds'), 'status': status,
               'error': (t.get('error') or r.get('error') or '')[:300]}
        if a.ace:
            rec['same as ACE first'] = bool(m and ace.get(sid)) and iso(m, ace[sid])
            rec['ACE same MRS'] = bool(ace.get(sid)) and iso(ace[sid], gold[sid])
        if a.rerank:
            rs = r.get('results') or []
            rec['readings unpacked'] = len(rs)
            if rs:
                k = max(range(len(rs)), key=lambda i: (mem_score.score(rs[i][0]), -i))
                rec['rerank position'] = k
                rec['mrs (full-model rerank)'] = rs[k][1]
                rec['same MRS (full-model rerank)'] = iso(rs[k][1], gold[sid])
                rec['gold among unpacked'] = any(iso(x[1], gold[sid]) for x in rs)
                if a.ace:
                    rec['same as ACE first (full-model rerank)'] = bool(ace.get(sid)) and iso(rs[k][1], ace[sid])
            else:
                rec['mrs (full-model rerank)'], rec['same MRS (full-model rerank)'], rec['gold among unpacked'] = None, False, False
                if a.ace:
                    rec['same as ACE first (full-model rerank)'] = False
        recs.append(rec)
    n = len(recs)
    secs = [r['seconds'] for r in recs if r['seconds'] is not None]
    summary = {'sentences': n, 'with MRS': sum(1 for r in recs if r['mrs']), 'same MRS': sum(r['same MRS'] for r in recs),
               'status': dict(st), 'seconds per sentence (one core, wall, parse-item)': sum(secs) / max(1, len(secs)),
               'CPU seconds per sentence': sum(r['cpu seconds'] for r in recs if r['cpu seconds'] is not None) / max(1, len(secs)),
               'timed sentences': len(secs)}
    if a.ace:
        both = [r for r in recs if r['mrs'] and ace.get(r['id'])]
        summary['ACE with MRS'] = sum(1 for r in recs if ace.get(r['id']))
        summary['ACE same MRS'] = sum(r['ACE same MRS'] for r in recs)
        summary['both with MRS'] = len(both)
        summary['LKB first = ACE first (of both with MRS)'] = sum(r['same as ACE first'] for r in both)
    if a.rerank:
        summary['same MRS (full-model rerank of the unpacked readings)'] = sum(r['same MRS (full-model rerank)'] for r in recs)
        summary['gold among the unpacked readings'] = sum(r['gold among unpacked'] for r in recs)
        if a.ace:
            summary['rerank = ACE first (of both with MRS)'] = sum(r['same as ACE first (full-model rerank)'] for r in both)
    settings = json.load(open(os.path.join(a.dir, 'settings.json')))
    system = 'LKB-FOS 5.6 (24 Jul 2026 build) via [incr tsdb()], ERG 2025 release, first-ranked by selective unpacking with redwoods.mem, raw text'
    if a.rerank:      # the eval fields ('mrs', 'same MRS') become the reranked choice; LKB's own first stays beside them
        system = (f'LKB-FOS 5.6 via [incr tsdb()], ERG 2025 release, {settings["tsdb"]["nanalyses"]}-best by selective unpacking, '
                  'reranked with the full redwoods.mem (grandparenting 3, mem_score.py), raw text')
        for r in recs:
            r['mrs (LKB first)'], r['same MRS (LKB first)'] = r['mrs'], r['same MRS']
            r['mrs'], r['same MRS'] = r.pop('mrs (full-model rerank)'), r.pop('same MRS (full-model rerank)')
    out = {'system': system,
           'settings': settings, 'summary': summary, 'records': recs}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, 'w'), indent=None)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('make')
    p.add_argument('--dir', required=True)
    p.add_argument('--every', type=int, default=1)
    p.add_argument('--limit', type=int, default=0)
    p.add_argument('--chunk', type=int, default=100)
    r = sub.add_parser('run')
    r.add_argument('--dir', required=True)
    r.add_argument('--edges', type=int, default=100000)
    r.add_argument('--timeout', type=int, default=60)
    r.add_argument('--core', type=int, default=7)
    r.add_argument('--nbest', type=int, default=1,
                   help='readings unpacked per item (selective unpacking, in LKB ranking order); >1 to rerank with the full model')
    r.add_argument('--tags', action='store_true', help='tagged input: ACE\'s POS tags from D/tags.lisp (made by the tags command)')
    t = sub.add_parser('tags')
    t.add_argument('--dir', required=True)
    s = sub.add_parser('score')
    s.add_argument('--dir', required=True)
    s.add_argument('--out', required=True)
    s.add_argument('--ace', default='')
    s.add_argument('--rerank', action='store_true', help='also pick among the unpacked readings by the full redwoods.mem score (mem_score.py)')
    a = ap.parse_args()
    {'make': make, 'run': run, 'tags': tags, 'score': score}[a.cmd](a)

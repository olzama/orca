#!/usr/bin/env python3
"""POS tags from Orca's supertagger, measured with ACE (roadmap O121, step 2; orca/postag.py).

    table    --profiles data/profiles-2025/train --out T.json
             TnT's tag per token under each gold lexical type + inflectional rules (from the gold derivations' tokens)
    predict  --set dev|news|gen:ROUND|CORPUS_MODES_DIR|ITEMS.jsonl --out P.jsonl [--tagger DIR]
             per sentence: REPP tokens with TnT's tags, the chart tokens' spans and the supertagger's first leaf labels
             (also the gold leaf labels for dev, for the oracle)
    yy       --pred P.jsonl --table T.json --mode tnt|consistent|full|oracle-consistent|oracle-full --out Y.jsonl
             ACE's YY input with those tags
    ace      --yy Y.jsonl --out A.jsonl [--workers 16]          ACE -y, first reading
    swap     --profiles DIR --ace A.jsonl --out DIR   profiles whose first parse is ACE's from A.jsonl where it has one
    score    --ace A.jsonl [--set dev|news] [--against B.jsonl]  same MRS as gold (dev) or as another run, coverage;
             also with unknown-word predicates compared without their tag (`_x/nn_u_unknown` = `_x/jj_u_unknown`)
"""
import argparse
import collections
import concurrent.futures
import glob
import json
import os
import re
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
ERG = os.path.join(ROOT, 'data/erg/2025')
TAG = re.compile(r'\+MAIN tnt_main \[ \+TAG \\?"([^"\\]+)\\?"')
SPAN = re.compile(r'\+FROM \\?"(\d+)\\?" \+TO \\?"(\d+)\\?"')
UNK = re.compile(r'(_[^\s<"]*?)/[a-z$]+(_u_unknown)')


def gold_items(profiles):
    """(id, sentence, derivation, mrs) for every profile item with a gold derivation."""
    from delphin import tsdb
    for prof in sorted(glob.glob(os.path.join(profiles, '*'))):
        if not os.path.exists(os.path.join(prof, 'relations')):
            continue
        txt = {}
        names = [f.name for f in tsdb.read_schema(prof)['item']]
        with tsdb.open(prof, 'item') as rows:
            for l in rows:
                r = tsdb.split(l)
                txt[r[names.index('i-id')]] = r[names.index('i-input')]
        p2i = {}
        names = [f.name for f in tsdb.read_schema(prof)['parse']]
        with tsdb.open(prof, 'parse') as rows:
            for l in rows:
                r = tsdb.split(l)
                p2i[r[names.index('parse-id')]] = r[names.index('i-id')]
        names = [f.name for f in tsdb.read_schema(prof)['result']]
        with tsdb.open(prof, 'result') as rows:
            for l in rows:
                r = tsdb.split(l)
                if r[names.index('derivation')]:
                    pid = r[names.index('parse-id')]
                    yield (f'{os.path.basename(prof)}/{pid}', txt[p2i[pid]], r[names.index('derivation')],
                           r[names.index('mrs')])


def leaf_rows(der, e2t):
    """Rows (lextype, lexrules, (tag of the chart token after token mapping, (cfrom, cto))) for each chart token
    of a gold derivation, in order; the second and later tokens of a multiword entry get lextype '<cont>'."""
    from delphin import derivation
    from encode_treebank import to_tree, token_rows
    from orca.encoding import encode
    d = derivation.from_string(der)
    tags = []

    def walk(n):
        kids = n.daughters
        if kids and all(isinstance(k, derivation.UDFTerminal) for k in kids):
            ts = [(TAG.search(t.tfs or ''), SPAN.search(t.tfs or '')) for t in (kids[0].tokens or [])]
            tags.append([(m.group(1) if m else None, (int(sp.group(1)), int(sp.group(2))) if sp else None)
                         for m, sp in ts] or [(None, None)])
            return
        for k in kids:
            walk(k)
    walk(d)
    rows = token_rows(encode(to_tree(d)), e2t)
    flat = [t for ts in tags for t in ts]
    if len(flat) != len(rows):
        return None
    return [(r['lextype'], r['lexrules'], t) for r, t in zip(rows, flat)]


def cmd_table(a):
    from encode_treebank import entry_types
    from orca.postag import key_of
    e2t = entry_types(ERG)
    counts, by_type = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    from orca.postag import align
    from orca.preprocess import Preprocessor
    pre = Preprocessor(os.path.join(ERG, 'ace/config.tdl'))
    n = bad = 0
    for sid, sent, der, _ in gold_items(a.profiles):
        rows = leaf_rows(der, e2t)
        if rows is None or any(sp is None for _, _, (_, sp) in rows):
            bad += 1
            continue
        n += 1
        # TnT's tag on the REPP tokens (before token mapping, which rewrites some tags), each counted under the gold
        # chart token it is aligned with (orca.postag.align, as when tags are derived)
        repp = [(t.form, t.cfrom, t.cto, t.tags[0][0] if t.tags else None) for t in pre.lattice(sent)]
        for r, j in zip(repp, align(repp, [sp for _, _, (_, sp) in rows])):
            if j is None or not r[3]:
                continue
            lt, lr, _ = rows[j]
            if lt != '<cont>':
                counts[key_of((lt, lr))][r[3]] += 1
                by_type[lt][r[3]] += 1
    json.dump({'source': a.profiles, 'sentences': n, 'unaligned': bad, 'counts': counts, 'by_type': by_type},
              open(a.out, 'w'), indent=0)
    print(n, 'sentences,', bad, 'unaligned,', len(counts), 'keys')


def items_of(name):
    if name == 'dev':
        for sid, s, der, m in gold_items(os.path.join(ROOT, 'data/profiles-2025/dev')):
            yield sid, s, der
    elif name.startswith('gen:'):        # a generated round: the sentences of its eval (data/generated/<round>)
        from check_raw_tokens import raw_inputs
        from llm_label import read
        d = os.path.join(ROOT, 'data/generated', name[4:])
        raw = raw_inputs(os.path.join(d, 'profiles'))
        for s in read(os.path.join(d, 'train.jsonl')):
            yield s['id'], raw[s['id']], None
    elif name.endswith('.jsonl'):        # JSON lines {id, sentence} (e.g. agreement_test.py items)
        for l in open(name):
            r = json.loads(l)
            yield r['id'], r['sentence'], None
    else:                                # 'news' (the unseen news sample) or a corpus_modes.py output directory
        from corpus_modes import load_sample
        sample, texts = load_sample(os.path.join(ROOT, 'analysis/corpus-modes-unseen') if name == 'news' else name)
        for x in sample:
            yield x['id'], texts[x['id']][0], None


def cmd_predict(a):
    from orca_parse import Parser
    from orca.preprocess import Preprocessor
    from orca.tokens import lattice_path, token_chart
    from encode_treebank import entry_types
    p = Parser(mode='replay', fragments=False, **({'tagger': a.tagger} if a.tagger else {}))
    pre = Preprocessor(os.path.join(ERG, 'ace/config.tdl'))
    e2t = entry_types(ERG)
    with open(a.out, 'w') as out:
        for sid, s, der in items_of(a.set):
            toks = pre.lattice(s)
            repp = [(t.form, t.cfrom, t.cto, t.tags[0][0] if t.tags else None) for t in toks]
            path = lattice_path(token_chart(s, p.ace, p.dat), p.known)
            forms = [s[x:y] for _, _, (x, y) in path] if p.surface else [q[0] for q in path]
            leaves = [x[0][0] for x in p.tag(forms)['leaf']] if forms else []
            rec = {'id': sid, 'sentence': s, 'repp': repp, 'spans': [list(q[2]) for q in path], 'leaves': leaves}
            if der:
                rows = leaf_rows(der, e2t)
                if rows and len(rows) == len(path):
                    rec['gold leaves'] = [f'{lt}|{lr}|' for lt, lr, _ in rows]
            out.write(json.dumps(rec, ensure_ascii=False) + '\n')


def cmd_yy(a):
    from orca.postag import TagTable, derive, yy_input
    table = TagTable(a.table)
    st = collections.Counter()
    with open(a.out, 'w') as out:
        for l in open(a.pred):
            r = json.loads(l)
            leaves = r['leaves']
            mode = a.mode
            if mode.startswith('oracle-'):
                leaves, mode = r.get('gold leaves'), mode[len('oracle-'):]
            if mode == 'tnt' or leaves is None:
                tags = [(t, False) for *_, t in r['repp']]
                st['no gold leaves'] += leaves is None and a.mode != 'tnt'
            else:
                tags = derive(r['repp'], r['spans'], leaves, table, mode)
            nch = sum(ch for _, ch in tags)
            st['tokens'] += len(tags)
            st['changed tokens'] += nch
            st['sentences with a change'] += nch > 0
            st['sentences'] += 1
            out.write(json.dumps({'id': r['id'], 'sentence': r['sentence'], 'yy': yy_input(r['repp'], [t for t, _ in tags]), 'changed': nch,
                                  'tags': [t for t, _ in tags]}, ensure_ascii=False) + '\n')
    print(json.dumps(dict(st)))


def cmd_ace(a):
    from delphin import ace
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)['id'] for l in open(a.out)}
    todo = [r for r in map(json.loads, open(a.yy)) if r['id'] not in done]
    if a.only_changed:
        todo = [r for r in todo if r['changed']]
    local, lock = threading.local(), threading.Lock()
    ace_bin = os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace')

    def parser():
        if not hasattr(local, 'p'):
            args = ['-y', '-n', '1', f'--timeout={a.timeout}', f'--max-chart-megabytes={a.memory}',
                    f'--max-unpack-megabytes={a.memory}']
            local.p = ace.ACEParser(os.path.join(ROOT, 'data/ace/erg-2025.dat'), executable=ace_bin, cmdargs=args,
                                    stderr=subprocess.DEVNULL)
        return local.p

    def one(r):
        try:
            res = parser().interact(r['yy'])
            rs = res.results()
            return {'id': r['id'], 'mrs': rs[0].get('mrs') if rs else None, 'derivation': rs[0].get('derivation') if rs else None,
                    'error': res.get('error') or ''}
        except Exception as e:
            try:
                local.p.close()
            except Exception:
                pass
            if hasattr(local, 'p'):
                del local.p
            return {'id': r['id'], 'mrs': None, 'error': f'{type(e).__name__}: {e}'[:300]}

    with open(a.out, 'a') as f, concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        for out in ex.map(one, todo):
            with lock:
                f.write(json.dumps(out, ensure_ascii=False) + '\n')
                f.flush()


def untagged(m):
    return UNK.sub(r'\1\2', m)


def cmd_score(a):
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    from compare_mrs import normalized

    def same(x, y, strip):
        if not x or not y:
            return False
        if strip:
            x, y = untagged(x), untagged(y)
        try:
            return bool(M.is_isomorphic(normalized(simplemrs.decode(x)), normalized(simplemrs.decode(y)), properties=False))
        except Exception:
            return False
    runs = {}
    for l in open(a.ace):
        r = json.loads(l)
        if r['id'] not in runs or r.get('mrs'):
            runs[r['id']] = r
    if a.base:              # a run of only the changed sentences: the others come from the base run
        for l in open(a.base):
            r = json.loads(l)
            runs.setdefault(r['id'], r)
    if a.against:
        ref = {}
        for l in open(a.against):
            r = json.loads(l)
            if r['id'] not in ref or r.get('mrs'):
                ref[r['id']] = r['mrs']
    else:
        ref = {sid: m for sid, _, _, m in gold_items(os.path.join(ROOT, 'data/profiles-2025/dev'))}
    ids = sorted(ref)
    s = {'sentences': len(ids), 'with MRS': sum(bool((runs.get(i) or {}).get('mrs')) for i in ids),
         'same MRS': sum(same((runs.get(i) or {}).get('mrs'), ref[i], False) for i in ids),
         'same MRS, unknown-word tags ignored': sum(same((runs.get(i) or {}).get('mrs'), ref[i], True) for i in ids)}
    print(json.dumps(s))
    if a.out:
        json.dump({'summary': s, 'per item': {i: [bool((runs.get(i) or {}).get('mrs')), same((runs.get(i) or {}).get('mrs'), ref[i], False),
                                                  same((runs.get(i) or {}).get('mrs'), ref[i], True)] for i in ids}},
                  open(a.out, 'w'))


def cmd_swap(a):
    """A copy of PROFILES whose first results carry ACE's parse from --ace (MRS and derivation) where it has one: the
    reference for raw text with derived tags (O121), e.g. the generated rounds' ACE parses for the sentences whose
    tags change. Sentences ACE does not parse with the new tags keep their old parse; the count is printed."""
    import shutil
    from delphin import tsdb
    ace = {}
    for l in open(a.ace):
        r = json.loads(l)
        ace[r['id']] = r
    if os.path.exists(a.out):
        shutil.rmtree(a.out)
    shutil.copytree(a.profiles, a.out, symlinks=False)
    st = collections.Counter()
    for prof in sorted(glob.glob(os.path.join(a.out, '*'))):
        if not os.path.exists(os.path.join(prof, 'relations')):
            continue
        fields = tsdb.read_schema(prof)['result']
        names = [f.name for f in fields]
        rows = []
        with tsdb.open(prof, 'result') as f:
            for line in f:
                r = list(tsdb.split(line))
                sid = f"{os.path.basename(prof)}/{r[names.index('parse-id')]}"
                x = ace.get(sid)
                if x is not None and r[names.index('result-id')] == '0':
                    if x.get('mrs') and x.get('derivation'):
                        st['swapped'] += r[names.index('mrs')] != x['mrs']
                        st['same as before'] += r[names.index('mrs')] == x['mrs']
                        r[names.index('mrs')], r[names.index('derivation')] = x['mrs'], x['derivation']
                    else:
                        st['kept: no parse with the new tags'] += 1
                rows.append(tsdb.join(r))
        for ext in ('', '.gz'):
            if os.path.exists(os.path.join(prof, 'result' + ext)):
                os.remove(os.path.join(prof, 'result' + ext))
        with open(os.path.join(prof, 'result'), 'w', encoding='utf-8') as f:
            for line in rows:
                f.write(line + '\n')
    print(json.dumps(dict(st)))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('table'); s.add_argument('--profiles', required=True); s.add_argument('--out', required=True)
    s = sub.add_parser('predict'); s.add_argument('--set', required=True); s.add_argument('--out', required=True)
    s.add_argument('--tagger')
    s = sub.add_parser('yy'); s.add_argument('--pred', required=True); s.add_argument('--table', required=True)
    s.add_argument('--mode', required=True); s.add_argument('--out', required=True)
    s = sub.add_parser('ace'); s.add_argument('--yy', required=True); s.add_argument('--out', required=True)
    s.add_argument('--workers', type=int, default=16); s.add_argument('--memory', type=int, default=6000)
    s.add_argument('--timeout', type=int, default=60); s.add_argument('--only-changed', action='store_true')
    s = sub.add_parser('score'); s.add_argument('--ace', required=True); s.add_argument('--against')
    s.add_argument('--base'); s.add_argument('--out')
    s = sub.add_parser('swap'); s.add_argument('--profiles', required=True); s.add_argument('--ace', required=True)
    s.add_argument('--out', required=True)
    a = ap.parse_args()
    {'table': cmd_table, 'predict': cmd_predict, 'yy': cmd_yy, 'ace': cmd_ace, 'score': cmd_score, 'swap': cmd_swap}[a.cmd](a)


if __name__ == '__main__':
    main()

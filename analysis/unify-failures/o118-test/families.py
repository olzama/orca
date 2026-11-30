"""Failure families by set (sentences deduplicated within a set)."""
import json, collections, re, sys
D = '/mnt/kesha/orca/analysis/unify-failures/'
S = '/tmp/claude-1001/-mnt-kesha-orca/6a7d5c31-3d07-4fe8-9d15-9d50ab5e962b/scratchpad/'
gstat = {}
rank = {'kept': 3, 'filtered': 2, 'no edge': 1, 'not found': 0, 'error': 0}
for l in open(S + 'gall.out'):
    st, rid, w, lab, e, status, tag = l.rstrip('\n').split('\t')
    if (st, rid) not in gstat or rank[status] > rank[gstat[(st, rid)]]:
        gstat[(st, rid)] = status


def family(s, r):
    g = r['signature']
    k, lab, p, a, b = g['kind'], g['label'], g['path'], g['a'], g['b']
    if k == 'other':
        return 'Z other (root conditions, replay errors)'
    if k == 'missing entry':
        w = re.search(r'for "(.*)"', r['cause']).group(1)
        if lab in ('n_-_c-pl-def_le', 'n_-_m-def_le'):
            return 'A the + adjective'
        if lab.startswith('pt_') or not re.search(r'\w', w):
            return 'M3 missing entry: punctuation or quote form'
        if '⌊' in w or '⌋' in w:
            return 'M4 missing entry: wiki markup'
        if ' ' in w:
            return 'M5 missing entry: multiword or split token'
        if (s, r['id']) in gstat:
            st = gstat[(s, r['id'])]
            return {'no edge': 'M1 generic entry: POS tag does not license it',
                    'filtered': 'M2 generic entry: word has a native entry (tagger chose generic)'}.get(st, 'M6 missing entry: other')
        return 'M6 missing entry: native type, word lacks it'
    if lab == 'sp-hd_n_c' and p == 'SYNSEM.LOCAL.CAT.HEAD' and b == 'adj':
        return 'A the + adjective'
    if p.endswith('AGR.DIV') and a == '-' and b == '+':
        return 'B a + mass noun'
    if p.endswith('SPR.FIRST.OPT') and a == '-' and b == '+':
        return 'C noun phrase lacks its determiner'
    if (p == 'SYNSEM.MODIFD.RPERIPH') or (p == 'INFLECTD' and lab.startswith('n-hdn')) or \
            (lab.startswith('mrk-nh') and g.get('daughter', '').startswith('hdn_bnp')):
        return 'D rule order: modifier/coordination above a bare NP'
    if p.endswith('VAL.COMPS') and a == '*cons*' and b in ('*null*', '*nogapnull*'):
        return 'E complement for a head that takes none'
    if 'PUNCT' in p:
        return 'F punctuation features'
    if p.endswith('CAT.HEAD') or p.endswith('HEAD.MOD') or '.MOD.FIRST' in p:
        return 'G category mismatch (HEAD or MOD)'
    return 'H other unification'


rows = collections.defaultdict(collections.Counter)
n = collections.Counter()
ex = collections.defaultdict(list)
for s in ('control', 'generated', 'news'):
    seen = set()
    for l in open(D + s + '.jsonl'):
        r = json.loads(l)
        if r['outcome'] != 'failure' or r['sentence'] in seen:
            continue
        seen.add(r['sentence'])
        f = family(s, r)
        rows[f][s] += 1
        n[s] += 1
        ex[f].append((s, r['id']))
print('| Family | control | generated | news |')
print('|---|---:|---:|---:|')
for f in sorted(rows):
    print(f"| {f} | " + ' | '.join(f"{rows[f][s]} ({100 * rows[f][s] / n[s]:.0f}%)" for s in ('control', 'generated', 'news')) + ' |')
print('| total failing sentences | ' + ' | '.join(str(n[s]) for s in ('control', 'generated', 'news')) + ' |')
if len(sys.argv) > 1:
    sent = {}
    for s in ("control", "generated", "news"):
        for l in open(D + s + ".jsonl"):
            r = json.loads(l); sent[(s, r["id"])] = (r["sentence"], " ".join(r.get("words", [])))
    for f in sorted(ex):
        if f.startswith(sys.argv[1]):
            for k in ex[f]: print(f[:1], k[0], k[1], "|", sent[k][1], "|", sent[k][0], sep="\t")

#!/usr/bin/env python3
"""Scores an ERG derivation with the MaxEnt parse-ranking model redwoods.mem the way it was trained:
configurational features with grandparenting 3 (ancestor chain topped by ^), lexical types in place
of lexical entry names on preterminals, and the lowercased surface form under each preterminal.
On ACE's first-ranked dev derivations this reproduces ACE's root scores to three decimals (O104 check).

LKB-FOS's selective unpacking scores with the local features only (grandparenting 0), so its first
reading can differ from ACE's; lkb_tsdb.py score --rerank uses this to pick among LKB's n-best.

    echo "(derivation)" | mem_score.py      -> score and number of features that fired
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ORCA = os.path.abspath(os.path.join(HERE, '..'))
DATA = ORCA if os.path.isdir(os.path.join(ORCA, 'data/erg')) else '/mnt/kesha/orca'
GRAMMAR = os.path.join(DATA, 'data/erg/2025-release')
GP = 3
_W, _LT = None, None


def load(grammar=GRAMMAR):
    global _W, _LT
    _W, _LT = {}, {}
    for l in open(os.path.join(grammar, 'redwoods.mem'), encoding='utf-8'):
        m = re.match(r'\(\d+\) \[1 \((\d+)\) (.*)\] (\S+) \{', l)
        if m:
            _W[(int(m.group(1)), m.group(2))] = float(m.group(3))
    for f in glob.glob(os.path.join(grammar, '*.tdl')):
        for l in open(f, encoding='utf-8', errors='replace'):
            m = re.match(r'^([^\s:;]+)\s*:=\s*([a-z0-9_\-*+]+_le)\b', l)
            if m:
                _LT[m.group(1).lower()] = m.group(2)


def score(deriv):
    """(score, number of features found in the model) of a derivation string (ACE or LKB form)."""
    from delphin import derivation as D
    if _W is None:
        load()
    deriv = re.sub(r'#A\(\(\d+\) base-char \. ("[^"]*")\)', r'\1', deriv)     # LKB prints some strings as Lisp arrays
    t = D.from_string(deriv)
    if t.entity.startswith('root_') and len(t.daughters) == 1 and isinstance(t.daughters[0], D.UDFNode):
        t = t.daughters[0]
    tot, n = 0.0, 0

    def pre(node):
        return node.daughters and isinstance(node.daughters[0], D.UDFTerminal)

    def label(node):
        return _LT.get(node.entity.lower(), node.entity) if pre(node) else node.entity

    def walk(node, anc):
        nonlocal tot, n
        lab = label(node)
        if pre(node):
            ds = ['"%s"' % ' '.join(d.form for d in node.daughters).lower()]
        else:
            ds = [label(d) for d in node.daughters]
        chain = ['^'] + anc
        for k in range(min(GP, len(chain)) + 1):
            w = _W.get((k, ' '.join((chain[len(chain) - k:] if k else []) + [lab] + ds)))
            if w is not None:
                tot += w
                n += 1
        if not pre(node):
            for d in node.daughters:
                walk(d, anc + [lab])
    walk(t, [])
    return tot, n


if __name__ == '__main__':
    for line in sys.stdin:
        if line.strip():
            print('%.6f %d' % score(line.strip()))

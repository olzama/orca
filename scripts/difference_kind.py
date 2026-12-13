#!/usr/bin/env python3
"""Which kind of difference separates two analyses of a sentence (O116, scoring Kelp review items without a person
where the difference is not one of meaning).

Each MRS is turned into word-to-word links (via EDS): every word (a node with a surface predicate, a name or other
constant, or a pronoun) is identified by its character span, and two words are linked when one is an argument of
the other. Abstract quantifiers (udef_q, proper_q, ...) are left out, and a compound relation becomes a direct link between its two words, so
"game devices" as a noun compound and as adjective + noun give the same link. The kind of a pair:

  same links            the same words with the same links; only what kind of word each is differs (sense, part
                        of speech, name or common noun, dictionary entry). Counted as correct for both readings.
  argument or modifier  one reading has prepositions linking X and Y where the other links X and Y directly (the
                        preposition is part of a selected argument: "know about", "switch from ... to"), or the same
                        words where one reading also links the preposition to a noun (a predicative complement:
                        "have X in stock"): the argument reading counts as right (Olga, 13 Dec: arguments are the
                        less ambiguous structure).
  meaning               anything else (attachment, scope, grouping): a person decides.

    difference_kind.py --review analysis/review-groups/dev/kelp-review.jsonl \
        [--verdicts analysis/review-groups/dev/kelp-review.verdicts.jsonl] --out OUT.json
"""
import argparse
import collections
import json
import re


def mrs_of(s):
    from delphin.codecs import simplemrs
    return simplemrs.decode(re.sub(r'CARG: ([^\s"\]]+)', r'CARG: "\1"', s))


def is_word(node):
    p = str(node.predicate)
    return p.startswith('_') or node.carg is not None or p == 'pron'


def links(mrs_string):
    """(words, links): words maps a key to its predicate; links are frozensets of two keys."""
    from delphin import eds
    e = eds.from_mrs(mrs_of(mrs_string))
    nodes = {n.id: n for n in e.nodes}
    # abstract quantifiers (udef_q, proper_q ...) only reflect the kind of noun phrase; surface ones (every, the,
    # some) stay as words, so that what they combine with is compared
    quant = {n.id for n in e.nodes if 'BV' in (n.edges or {}) and not str(n.predicate).startswith('_')}

    def key(n):
        return (n.cfrom, n.cto) if is_word(n) else (str(n.predicate), n.cfrom, n.cto)
    words, out = {}, set()
    for n in e.nodes:
        if n.id in quant:
            continue
        args = {r: t for r, t in (n.edges or {}).items() if t in nodes and t not in quant}
        if str(n.predicate) == 'compound' and 'ARG1' in args and 'ARG2' in args:
            out.add(frozenset((key(nodes[args['ARG1']]), key(nodes[args['ARG2']]))))
            continue
        words[key(n)] = str(n.predicate)
        for r, t in args.items():
            if str(nodes[t].predicate) == 'compound':
                continue
            out.add(frozenset((key(n), key(nodes[t]))))
    return words, {l for l in out if len(l) == 2}


PREP = re.compile(r'_p(_|$)')
NOUN = re.compile(r'_n(_|$)')


def preposition_pattern(wm, lm, wa, la):
    """Does reading M have extra words, all prepositions, each of whose two links X-p and p-Y stands for a direct
    link X-Y in A (the preposition is part of an argument selected by X: "know about", "switch from ... to")?"""
    extra = set(wm) - set(wa)
    if not extra or set(wa) - set(wm) or not all(PREP.search(wm[p]) for p in extra):
        return False
    rest = set(lm)
    for p in extra:
        touching = {l for l in rest if p in l}
        ends = {k for l in touching for k in l if k != p}
        if len(ends) != 2:
            return False
        rest = (rest - touching) | {frozenset(ends)}
    return rest == la


def predicative_pattern(wm, lm, wa, la):
    """Same words; A has exactly one more link, from a preposition to a noun: the prepositional phrase is a
    predicative complement saying something about that noun ("have X in stock", "get X from you"), where M has it
    as a modifier of the event."""
    if set(wm) != set(wa) or not lm < la or len(la - lm) != 1:
        return False
    (link,) = la - lm
    p, x = sorted(link, key=lambda k: not PREP.search(wa[k]))
    return bool(PREP.search(wa[p])) and bool(NOUN.search(wa[x]) or wa[x] in ('named', 'pron'))


def kind(a, b):
    wa, la = links(a)
    wb, lb = links(b)
    if set(wa) == set(wb) and la == lb:
        return 'same links', None
    if preposition_pattern(wa, la, wb, lb):
        return 'argument or modifier', 'b'
    if preposition_pattern(wb, lb, wa, la):
        return 'argument or modifier', 'a'
    if predicative_pattern(wb, lb, wa, la):
        return 'argument or modifier', 'a'
    if predicative_pattern(wa, la, wb, lb):
        return 'argument or modifier', 'b'
    return 'meaning', None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--review', required=True)
    ap.add_argument('--verdicts')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    items = [json.loads(l) for l in open(a.review)]
    verdict = {}
    if a.verdicts:
        for l in open(a.verdicts):
            r = json.loads(l)
            if r.get('author', 'olga') == 'olga':
                verdict[r['id']] = r['verdict']
    rows, count = [], collections.Counter()
    for it in items:
        try:
            k, winner = kind(it['a']['mrs'], it['b']['mrs'])
        except Exception as e:
            k, winner = 'unreadable', None
        rows.append({'id': it['id'], 'sentence': it['sentence'], 'kind': k, 'argument side': winner,
                     'verdict': verdict.get(it['id'])})
        count[k] += 1
    judged = [r for r in rows if r['verdict']]
    table = collections.defaultdict(collections.Counter)
    for r in judged:
        table[r['kind']][r['verdict']] += 1
    agree = sum(1 for r in judged if r['kind'] == 'argument or modifier' and r['verdict'] == r['argument side'])
    out = {'items': len(rows), 'by kind': dict(count),
           'judged items by kind and verdict (a = gold, b = Orca)': {k: dict(v) for k, v in table.items()},
           'argument or modifier: verdict = argument side': agree, 'rows': rows}
    json.dump(out, open(a.out, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()

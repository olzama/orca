#!/usr/bin/env python3
"""How much does ACE's substring matching of disabled lexemes (-L, #DISABLE) matter for Orca?

ACE disables a lexeme if strstr(disable_list, lex->word) finds its name anywhere in the list
(morpho.c, lex_handler), so a wanted entry `dog_n1` is also disabled when the list holds a
name like `hotdog_n1`. Measured here:
  (1) the grammar: how many entry names (lex-entry and generic-lex-entry instances of ERG 2025,
      and of lexicon.tdl alone) occur as a substring of at least one other entry name;
  (2) Orca's chart mode, on 200 dev sentences (the first 200 of check.py's 300, same seed),
      with the -L lists that scripts/supertag_ace.py builds (top 5 labels, probability >= 0.001):
      (a) without Orca's guard (disable every candidate that is not proposed), how often a wanted
          (proposed) entry would be disabled because its name occurs inside a disabled name;
      (b) with the guard supertag_ace.py applies (a candidate whose name contains a wanted name is
          left enabled), how many unwanted entries stay enabled because of it.
No ACE runs. Usage: python3 substring_check.py OUT.json
"""
import json
import os
import pickle
import random
import re
import sys

ROOT = '/mnt/kesha/orca'
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ROOT)


def contained(names):
    """{name: [other names that contain it]} for every name occurring inside another name."""
    s = set(names)
    out = {}
    for b in s:
        for i in range(len(b)):
            for j in range(i + 1, len(b) + 1):
                if j - i == len(b):
                    continue
                a = b[i:j]
                if a in s:
                    out.setdefault(a, set()).add(b)
    return out


def raw_disabled(S, item, allowed):
    """supertag_ace.allowed_and_disabled's disabled set before its substring guard."""
    words = [p[0].lower() for p in item['path']]
    vocab = set(words)
    for w in words:
        for rule in S._LX.undo:
            vocab.update(S._LX.stems(w, rule))
        for (iw, rule), stems in S._LX.irregular.items():
            if iw == w:
                vocab.update(stems)
    cand = set()
    for w in vocab:
        for name, ws in S._ORTH.get(w, ()):
            if all(x in vocab for x in ws):
                cand.add(name)
    return (cand | S._ALLGEN) - allowed


def main():
    import supertag_ace as S
    S._init(None)
    res = {}
    # (1) the grammar's entry names
    tdl = open(os.path.join(ROOT, 'data/erg/2025/lexicon.tdl'), encoding='utf-8').read()
    lex_names = set(m.lower() for m in re.findall(r'^([^\s;%:][^\s:]*)\s*:=', tdl, re.M))
    sets = {'lexicon.tdl': lex_names}
    sets['all lexical and generic entries (ERG 2025 as loaded by Orca)'] = {n.lower() for n in S._LX.type_of}
    for label, names in sets.items():
        c = contained(names)
        ex = sorted(c.items(), key=lambda kv: -len(kv[1]))[:8]
        res[f'(1) {label}'] = {'entry names': len(names), 'names occurring inside another name': len(c),
                               'share': len(c) / len(names),
                               'pairs (name, containing name)': sum(len(v) for v in c.values()),
                               'most contained': {a: [len(b), sorted(b)[:5]] for a, b in ex}}
    # (2) Orca's chart-mode lists
    items = pickle.load(open(os.path.join(ROOT, 'data/bench/dev-debertav3large-tags.pkl'), 'rb'))['items']
    ids = sorted(i for i in items if items[i].get('top'))
    random.Random(20261124).shuffle(ids)
    ids = ids[:200]
    n_sent_hit = n_wanted = n_wanted_hit = n_disabled_raw = n_disabled = n_kept = n_sent_kept = 0
    examples = []
    for sid in ids:
        it = items[sid]
        allowed, disabled, _ = S.allowed_and_disabled(it, 5, 0.001)
        raw = raw_disabled(S, it, allowed)
        assert disabled <= raw
        lst = ' '.join(sorted(raw))
        hit = {a for a in allowed if a in lst}          # what strstr would do with the unguarded list
        n_wanted += len(allowed)
        n_wanted_hit += len(hit)
        n_sent_hit += bool(hit)
        n_disabled_raw += len(raw)
        n_disabled += len(disabled)
        kept = raw - disabled
        n_kept += len(kept)
        n_sent_kept += bool(kept)
        # the guarded list as sent: no wanted name may occur in it
        glst = ' '.join(sorted(disabled))
        assert not any(a in glst for a in allowed), sid
        if hit and len(examples) < 10:
            examples.append({'id': sid, 'wanted entry disabled': sorted(hit)[:4],
                             'because of': sorted(d for d in raw if any(a in d for a in hit))[:4]})
    res['(2) Orca chart mode, 200 dev sentences'] = {
        'sentences': len(ids),
        'wanted (proposed) entries': n_wanted,
        'disabled names per sentence, before the guard': n_disabled_raw / len(ids),
        'disabled names per sentence, as sent': n_disabled / len(ids),
        '(a) without the guard: sentences where some wanted entry would be disabled': n_sent_hit,
        '(a) without the guard: wanted entries that would be disabled': n_wanted_hit,
        '(b) with the guard: sentences where some unwanted entry stays enabled': n_sent_kept,
        '(b) with the guard: unwanted entries left enabled (total)': n_kept,
        'guarded lists contain no wanted name (checked)': True,
        'examples': examples,
    }
    json.dump(res, open(sys.argv[1], 'w'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()

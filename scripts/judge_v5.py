#!/usr/bin/env python3
"""Roadmap O120: judge v5. Can an LLM decide which of two ERG analyses of a sentence
is right (A, B, BOTH, NEITHER) about as well as a grammar engineer?

Differences from scripts/adjudicate.py (v1) and the O96 variants (scripts/judge_variants.py):
  - one sentence per call, and the model reasons before its final line "ANSWER: X";
  - each reading comes with Kelp's plain-English description (kelp/explain.py), next to the
    distinguishing DMRS facts and the grammar's definitions of the predicates that differ;
  - readings in a seeded random order per run, blind to which is gold, ACE or Orca;
  - three runs per item (different reading orders), majority vote.

Items:
  old   the 60 dev cases with a person's blind verdict, gold vs ACE's first parse
        (analysis/judge-check/, analysis/judge-check2/). Kelp descriptions are generated here,
        the way Kelp does it (kelp.review explain_item), and kept in analysis/judge-v5/old-explanations.json.
  kelp  Kelp review items (analysis/review-groups/dev/kelp-review.jsonl, a = gold, b = Orca) that
        have the annotator's own verdict in kelp-review.verdicts.jsonl (last line per id; read only).
        Descriptions are Kelp's own (kelp-review.explanations.json), the ones the annotator saw.

Modes:
  full   description + difference + distinguishing facts + grammar definitions (judge v5)
  plain  description + difference only (does the plain explanation suffice?)

Usage:
    judge_v5.py explain-old [--parallel 2]
    judge_v5.py run --items old|kelp [--mode full|plain] [--runs 3] [--limit N] [--parallel 2]
    judge_v5.py score
    judge_v5.py show --items old|kelp [--mode full|plain]      (print one prompt)
Runs are resumable: an (item, run) that already has an answer is not asked again, so
`run --items kelp` after more verdicts judges only the new items.
"""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ORCA = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ORCA)
sys.setrecursionlimit(20000)
DATA = os.environ.get('ORCA_DATA_ROOT', '/mnt/kesha/orca')     # data are read from the main checkout
OUT = os.path.join(ORCA, 'analysis', 'judge-v5')
ERG = os.path.join(DATA, 'data', 'erg', '2025')
SETS = (('set1', 'analysis/judge-check'), ('set2', 'analysis/judge-check2'))
KELP = os.path.join(DATA, 'analysis', 'review-groups', 'dev', 'kelp-review')

SYSTEM_FULL = """You judge two analyses of the same English sentence, both produced by the English Resource Grammar (ERG). You get:
- what the two readings disagree about, in one sentence, and a plain-English description of each reading. These were written by an assistant from the analyses; they are usually right but can be imprecise or wrong, so check them against the facts;
- the facts of each reading that the other lacks: predicates (node ...) and links (head -ROLE-> dependent). Predicate names are lemma_partofspeech_sense (n noun, v verb, a adjective or adverb, p preposition, q quantifier, c conjunction); ARG1, ARG2 ... are argument roles; /EQ and /H mark links that share a scope label or go through a scope constraint; compound, appos, implicit_conj, udef_q, generic_entity, unknown, loc_nonsp and similar are grammar-internal predicates;
- for some predicates, the grammar's own definition. A predicate defined as a subtype of the word's own predicate (such as _under_p_state_rel := _under_p_rel & state_loc_rel) is not another sense of the word; the grammar assigns it from how the phrase is used.

Judge as a careful human reader of the sentence. A reading is right if it is a correct analysis of what the sentence means (who does what to whom, what modifies what, which sense of a word). Answer A or B if exactly one reading is right; BOTH if both are acceptable readings of this sentence (a genuine ambiguity, or a difference that does not change the meaning); NEITHER if both are wrong. Do not prefer a reading for being simpler, more common or more literal; decide what this sentence, in its context, actually means.

First reason briefly (at most about 250 words) about what the sentence means and whether each reading captures it. Then end with a final line that is exactly one of:
ANSWER: A
ANSWER: B
ANSWER: BOTH
ANSWER: NEITHER"""

SYSTEM_PLAIN = """You judge two analyses of the same English sentence, both produced by the English Resource Grammar (ERG). You get what the two readings disagree about, in one sentence, and a plain-English description of each reading, written by an assistant from the analyses.

Judge as a careful human reader of the sentence. A reading is right if it is a correct analysis of what the sentence means (who does what to whom, what modifies what, which sense of a word). Answer A or B if exactly one reading is right; BOTH if both are acceptable readings of this sentence (a genuine ambiguity, or a difference that does not change the meaning); NEITHER if both are wrong. Do not prefer a reading for being simpler, more common or more literal; decide what this sentence, in its context, actually means.

First reason briefly (at most about 250 words) about what the sentence means and whether each reading captures it. Then end with a final line that is exactly one of:
ANSWER: A
ANSWER: B
ANSWER: BOTH
ANSWER: NEITHER"""

ANSWER = re.compile(r'^\s*\**\s*ANSWER\s*:\s*\**\s*(A|B|BOTH|NEITHER)\b', re.M | re.I)


def clean(s):
    """A Redwoods raw input without its wiki markup (⌊> ... >⌋, ⌊# ... #⌋, •)."""
    return re.sub(r'\s+', ' ', re.sub(r'⌊[#>]?|[#>]?⌋|•', '', s)).strip()


_LOOKUP = None


def lookup():
    global _LOOKUP
    if _LOOKUP is None:
        from kelp.docs import Lookup
        _LOOKUP = Lookup(ERG)
    return _LOOKUP


def kelp_view(sentence, a, b, raw=None):
    """The two sides as Kelp's server prepares them (kelp.review side_json, with the leaves of the
    trees named by their lexical types as with --grammar), their distinguishing facts, tree notes
    and grammar definitions, as in kelp.review Review.explain_item."""
    from kelp import explain as X
    from kelp.review import side_json, _tree_notes
    L = lookup()
    sides = [side_json(a, raw or sentence), side_json(b, raw or sentence)]
    for s in sides:         # token positions index the raw input; its markup is not shown
        s['words'] = [clean(w) or w for w in s['words']]

    def note(n):
        entry = str(n['entry'] or '').lower()
        if entry and n['labels'][-1] == n['entry'] and L.info.get(entry, {}).get('type'):
            n['labels'][-1] = L.info[entry]['type']
        for c in n['children']:
            note(c)
    for s in sides:
        if s['tree']:
            note(s['tree'])
    facts = X.distinguishing([s['dmrs'] for s in sides]) if all(s['dmrs'] for s in sides) else [[], []]
    grammar = []
    for p in X.predicates(facts[0] + facts[1]):
        for _, _, body in L.defs.get(p.lower() + '_rel', [])[:1]:
            grammar.append(' '.join(body.split())[:300])
    trees = [_tree_notes(s, sides[1 - k]) for k, s in enumerate(sides)]
    return {'facts': facts, 'trees': trees, 'grammar': grammar,
            'explain_prompt': X.prompt(sentence, [(k + 1, facts[k], trees[k]) for k in range(2)], grammar)}


# ---------------------------------------------------------------- items

def old_sources():
    """The 60 old cases with gold and ACE derivations and MRSs."""
    from delphin import tsdb
    want = {}
    for name, d in SETS:
        key = json.load(open(os.path.join(DATA, d, 'key.json')))
        cases = {c['id']: c for c in json.load(open(os.path.join(DATA, d, 'cases.json')))}
        for row in json.load(open(os.path.join(DATA, d, 'olga-verdicts.json')))['by_case']:
            cid, item, verdict = row[0], row[1], row[2]
            by = row[3] if len(row) > 4 else 'olga'
            k = key[cid]
            # the person's verdict on the item's sides: a = gold, b = ACE
            person = {'gold': 'a', 'ACE': 'b', 'both': 'both', 'neither': 'neither'}[verdict]
            want[f'{name}/{cid}'] = {'id': f'{name}/{cid}', 'item': item, 'set': name, 'by': by, 'person': person,
                                     'raw sentence': cases[cid]['sentence'], 'sentence': clean(cases[cid]['sentence']),
                                     'old A is': 'a' if k['gold'] == 'A' else 'b'}
    items = {w['item'] for w in want.values()}
    gold = {}
    dev = os.path.join(DATA, 'data', 'profiles-2025', 'dev')
    for prof in sorted(os.listdir(dev)):
        p = os.path.join(dev, prof)
        if not os.path.exists(os.path.join(p, 'result')) and not os.path.exists(os.path.join(p, 'result.gz')):
            continue
        names = [f.name for f in tsdb.read_schema(p)['result']]
        for line in tsdb.open(p, 'result'):
            r = tsdb.split(line)
            sid = f"{prof}/{r[names.index('parse-id')]}"
            if sid in items and r[names.index('mrs')]:
                gold[sid] = {'label': 'gold', 'derivation': r[names.index('derivation')], 'mrs': r[names.index('mrs')]}
    ace = {}
    for l in open(os.path.join(DATA, 'data', 'ace', 'dev-ace-final.jsonl')):
        r = json.loads(l)
        if r['id'] in items and r.get('mrs'):
            ace[r['id']] = {'label': 'ACE', 'derivation': r['derivation'], 'mrs': r['mrs']}
    for w in want.values():
        w['a'], w['b'] = gold.get(w['item']), ace.get(w['item'])
    return want


def old_items(check=True):
    path = os.path.join(OUT, 'old-items.json')
    if os.path.exists(path):
        return json.load(open(path))
    os.makedirs(OUT, exist_ok=True)
    out = []
    for w in old_sources().values():
        v = kelp_view(w['sentence'], w['a'], w['b'], w['raw sentence'])
        out.append(dict({k: x for k, x in w.items() if k not in ('a', 'b')}, **v,
                        missing=[s for s in 'ab' if not w[s]]))
    json.dump(out, open(path, 'w'), indent=1, ensure_ascii=False)
    return out


def kelp_verdicts():
    """id -> the annotator's own last verdict on a Kelp item (a = gold, b = Orca), non-empty only."""
    last = {}
    if os.path.exists(KELP + '.verdicts.jsonl'):
        for l in open(KELP + '.verdicts.jsonl', encoding='utf-8'):
            if l.strip():
                v = json.loads(l)
                last[v['id']] = v
    return {k: v for k, v in last.items() if v.get('verdict')}


def kelp_items(only_judged=True):
    verdicts = kelp_verdicts()
    expl = json.load(open(KELP + '.explanations.json', encoding='utf-8'))
    out = []
    for l in open(KELP + '.jsonl', encoding='utf-8'):
        r = json.loads(l)
        if only_judged and r['id'] not in verdicts:
            continue
        v = kelp_view(r['sentence'], r['a'], r['b'])
        e = expl.get(r['id'])
        out.append(dict({'id': 'kelp/' + r['id'], 'item': r['id'], 'set': 'kelp', 'by': 'olga', 'group': r.get('group'),
                         'person': verdicts.get(r['id'], {}).get('verdict'), 'sentence': r['sentence'],
                         'explanation': e}, **v))
    return out


def explain_old(a):
    """Kelp-style explanations of the 60 old cases (reading 1 = a = gold, as in Kelp)."""
    from llm_label import call
    from kelp import explain as X
    items = old_items()
    path = os.path.join(OUT, 'old-explanations.json')
    got = json.load(open(path)) if os.path.exists(path) else {}
    todo = [it for it in items if it['id'] not in got][:a.limit or None]

    def go(it):
        try:
            d = call(a.model, X.SYSTEM, it['explain_prompt'], OUT)
            ans = X._parse(d.get('result') or '')
            return it['id'], {'difference': ans.get('difference', ''), 'a': ans.get('1', ''), 'b': ans.get('2', ''),
                              'cost_usd': d.get('total_cost_usd')}
        except Exception as e:
            print('no explanation for', it['id'], str(e)[:200], flush=True)
            return it['id'], None

    with concurrent.futures.ThreadPoolExecutor(a.parallel) as ex:
        for i, e in ex.map(go, todo):
            if e:
                got[i] = e
                json.dump(got, open(path, 'w'), indent=1, ensure_ascii=False)
                print('explained', i, e['cost_usd'], flush=True)
    print(len(got), 'of', len(items), 'explained; cost', round(sum(e.get('cost_usd') or 0 for e in got.values()), 3))


def load_items(which):
    if which == 'old':
        items = old_items()
        expl = json.load(open(os.path.join(OUT, 'old-explanations.json')))
        for it in items:
            it['explanation'] = expl.get(it['id'])
        return items
    return kelp_items()


# ---------------------------------------------------------------- the judge

def order(item_id, run):
    """Which side is shown as reading A in this run: seeded by item and run."""
    seed = int(hashlib.sha1(f'{item_id}|{run}'.encode()).hexdigest()[:8], 16)
    return ['a', 'b'] if random.Random(seed).random() < 0.5 else ['b', 'a']


def relabel(text, shown):
    """'reading 1' / 'reading 2' (1 = side a) in Kelp's text, as the letters of this run."""
    letter = {'a': 'ABCD'[shown.index('a')], 'b': 'ABCD'[shown.index('b')]}
    num = {'1': 'a', '2': 'b', 'one': 'a', 'two': 'b'}
    return re.sub(r'\b([Rr])eading (1|2|one|two)\b', lambda m: f'{m.group(1)}eading {letter[num[m.group(2)]]}', text or '')


def prompt(it, shown, mode):
    e = it.get('explanation') or {}
    parts = [f'Sentence: {it["sentence"]}', '']
    if e.get('difference'):
        parts += [f'What the readings disagree about: {relabel(e["difference"], shown)}', '']
    for L, s in zip('AB', shown):
        k = 0 if s == 'a' else 1
        parts.append(f'Reading {L}: {relabel(e.get(s, ""), shown) or "(no description)"}')
        if mode == 'full':
            fs = it['facts'][k]
            parts.append('  Facts only this reading has: ' + ('; '.join(fs) if fs else '(none: the readings differ only in the syntax tree)'))
            if not it['facts'][0] and not it['facts'][1]:
                parts += [f'  {t}' for t in it['trees'][k]]
        parts.append('')
    if mode == 'full' and it['grammar']:
        parts.append('Grammar definitions of predicates that differ between the readings:')
        parts += [f'  {g}' for g in it['grammar']]
    return '\n'.join(parts).rstrip() + '\n'


def calls_path(which, mode):
    return os.path.join(OUT, f'calls-{which}-{mode}.jsonl')


def done_calls(which, mode):
    got = {}
    p = calls_path(which, mode)
    if os.path.exists(p):
        for l in open(p):
            r = json.loads(l)
            if r.get('answer'):
                got[(r['id'], r['run'])] = r
    return got


def run(a):
    from llm_label import call
    items = [it for it in load_items(a.items) if it.get('explanation')]
    if a.limit:
        items = items[:a.limit]
    done = done_calls(a.items, a.mode)
    jobs = [(it, r) for r in range(1, a.runs + 1) for it in items if (it['id'], r) not in done]
    print(len(jobs), 'calls to make', flush=True)
    system = SYSTEM_FULL if a.mode == 'full' else SYSTEM_PLAIN

    def go(job):
        it, r = job
        shown = order(it['id'], r)
        try:
            d = call(a.model, system, prompt(it, shown, a.mode), OUT)
            text = d.get('result') or ''
        except Exception as e:
            d, text = {'error': str(e)[:300]}, ''
        m = ANSWER.findall(text)
        letter = m[-1].upper() if m else None
        side = {'A': shown[0], 'B': shown[1], 'BOTH': 'both', 'NEITHER': 'neither'}.get(letter)
        return {'id': it['id'], 'run': r, 'shown': shown, 'letter': letter, 'answer': side, 'text': text,
                'cost_usd': d.get('total_cost_usd'), 'seconds': d.get('seconds'), 'error': d.get('error') or (None if letter else 'no ANSWER line')}

    os.makedirs(OUT, exist_ok=True)
    cost = 0.0
    with concurrent.futures.ThreadPoolExecutor(a.parallel) as ex, open(calls_path(a.items, a.mode), 'a') as f:
        for rec in ex.map(go, jobs):
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            f.flush()
            cost += rec['cost_usd'] or 0
            print(rec['id'], rec['run'], rec['letter'], rec['answer'], rec['cost_usd'], 'total', round(cost, 3), flush=True)


# ---------------------------------------------------------------- scoring

LABELS = ['a', 'b', 'both', 'neither']


def agree(j, p, lenient):
    if j is None:
        return False
    if j == p:
        return True
    return lenient and ((j == 'both' and p in 'ab') or (p == 'both' and j in 'ab'))


def majority(votes):
    """Majority of the runs' answers (ties: run 1, as O96 v4)."""
    votes = [v for v in votes if v]
    if not votes:
        return None
    top = collections.Counter(votes).most_common()
    return top[0][0] if len(top) == 1 or top[0][1] > top[1][1] else votes[0]


def evaluate(items, calls, runs):
    """Agreement of single runs and of the majority with the person, and run-to-run agreement."""
    per = {it['id']: [calls.get((it['id'], r), {}).get('answer') for r in range(1, runs + 1)] for it in items}
    res = {'items': len(items)}
    for r in range(1, runs + 1):
        res[f'run {r}'] = {'answered': sum(1 for it in items if per[it['id']][r - 1]),
                           'exact': sum(agree(per[it['id']][r - 1], it['person'], False) for it in items),
                           'lenient': sum(agree(per[it['id']][r - 1], it['person'], True) for it in items)}
    maj = {i: majority(v) for i, v in per.items()}
    res['majority'] = {'answered': sum(1 for v in maj.values() if v),
                       'exact': sum(agree(maj[it['id']], it['person'], False) for it in items),
                       'lenient': sum(agree(maj[it['id']], it['person'], True) for it in items)}
    pairs = [(x, y) for i in per for k, x in enumerate(per[i]) for y in per[i][k + 1:] if x and y]
    full = [v for v in per.values() if len(v) == runs and all(v)]
    res['run-to-run'] = {'pairs': len(pairs), 'pairs agreeing': sum(x == y for x, y in pairs),
                         'items with all runs': len(full), 'all runs agree': sum(len(set(v)) == 1 for v in full)}
    conf = {p: {j: 0 for j in LABELS + ['none']} for p in LABELS}
    for it in items:
        conf[it['person']][maj[it['id']] or 'none'] += 1
    res['confusion (rows: person, columns: judge majority)'] = conf
    return res, per, maj


def score(a):
    out = {'note': 'a = gold side; b = ACE (old cases) or Orca (Kelp items). Exact: same verdict; lenient: '
                   'BOTH counts as agreeing with A or B and the reverse (as judge_variants.py).'}
    examples = {}
    for which in ('old', 'kelp'):
        items = load_items(which)
        for mode in ('full', 'plain'):
            calls = done_calls(which, mode)
            if not calls:
                continue
            runs = max(r for _, r in calls)
            its = [it for it in items if it['person'] and any((it['id'], r) in calls for r in range(1, runs + 1))]
            res, per, maj = evaluate(its, calls, runs)
            res['cost_usd'] = round(sum(json.loads(l).get('cost_usd') or 0 for l in open(calls_path(which, mode))), 3)
            res['calls'] = sum(1 for _ in open(calls_path(which, mode)))
            if which == 'old':
                for sub, keep in (('set 1 (v1 judge had preferred ACE)', lambda it: it['set'] == 'set1'),
                                  ('set 2 (v1 judge had preferred gold)', lambda it: it['set'] == 'set2'),
                                  ('without the 3 decided by Claude', lambda it: it['by'] != 'claude')):
                    res[sub] = evaluate([it for it in its if keep(it)], calls, runs)[0]['majority']
            out[f'{which} {mode}'] = res
            examples[f'{which} {mode}'] = [{'id': it['id'], 'sentence': it['sentence'], 'person': it['person'],
                                            'runs': per[it['id']], 'majority': maj[it['id']]}
                                           for it in its if maj[it['id']] != it['person']]
    for which in ('old', 'kelp'):      # same items: does the plain explanation suffice? (majority of the runs, exact)
        if f'{which} full' not in out or f'{which} plain' not in out:
            continue
        full, plain = done_calls(which, 'full'), done_calls(which, 'plain')
        t = collections.Counter()
        for it in load_items(which):
            if not it['person'] or (it['id'], 1) not in full or (it['id'], 1) not in plain:
                continue
            f = majority([full.get((it['id'], r), {}).get('answer') for r in range(1, 4)])
            p = majority([plain.get((it['id'], r), {}).get('answer') for r in range(1, 4)])
            t[('full agrees' if f == it['person'] else 'full differs') + ', ' + ('plain agrees' if p == it['person'] else 'plain differs')] += 1
            t['same majority answer'] += f == p
            t['items'] += 1
        out[f'{which}: full vs plain (majority, exact agreement with the person)'] = dict(t)
    if 'old full' in out:              # item by item against O96 v1 (facts only, batches of 5, no reasoning)
        v1 = {}
        for l in open(os.path.join(DATA, 'analysis', 'judge-variants', 'calls-v1.jsonl')):
            v1.update(json.loads(l)['answers'])
        full = done_calls('old', 'full')
        t = collections.Counter()
        for it in load_items('old'):
            c = it['id'].split('/')[1]
            # O96 ids: c.. in set 1, d.. in set 2; its A/B are as the person saw them
            j1 ={'A': it['old A is'], 'B': 'b' if it['old A is'] == 'a' else 'a', 'BOTH': 'both', 'NEITHER': 'neither'}.get(v1.get(c))
            j5 = majority([full.get((it['id'], r), {}).get('answer') for r in range(1, 4)])
            t[('v1 agrees' if j1 == it['person'] else 'v1 differs') + ', ' + ('v5 agrees' if j5 == it['person'] else 'v5 differs')] += 1
        out['old: O96 v1 vs v5 majority, item by item (exact)'] = dict(t)
    old = json.load(open(os.path.join(OUT, 'old-explanations.json'))) if os.path.exists(os.path.join(OUT, 'old-explanations.json')) else {}
    out['cost_usd'] = {'old explanations': round(sum(e.get('cost_usd') or 0 for e in old.values()), 3),
                       **{k: v['cost_usd'] for k, v in out.items() if isinstance(v, dict) and 'cost_usd' in v}}
    out['cost_usd']['total'] = round(sum(out['cost_usd'].values()), 3)
    out['disagreements (majority vs person)'] = examples
    json.dump(out, open(os.path.join(OUT, 'score.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != 'disagreements (majority vs person)'}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('explain-old', 'run', 'score', 'show'))
    ap.add_argument('--items', choices=('old', 'kelp'), default='kelp')
    ap.add_argument('--mode', choices=('full', 'plain'), default='full')
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--limit', type=int)
    ap.add_argument('--parallel', type=int, default=2)
    ap.add_argument('--model', default='claude-opus-5-5')
    a = ap.parse_args()
    if a.cmd == 'show':
        it = next(it for it in load_items(a.items) if it.get('explanation'))
        print(SYSTEM_FULL if a.mode == 'full' else SYSTEM_PLAIN, '\n-----\n', prompt(it, order(it['id'], 1), a.mode), sep='')
        return
    {'explain-old': explain_old, 'run': run, 'score': score}[a.cmd](a)


if __name__ == '__main__':
    main()

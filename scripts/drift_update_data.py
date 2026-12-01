#!/usr/bin/env python3
"""Training data for another grammar version, made from the old data by replay (roadmap O91 step 5: update a
tagger when the grammar changes instead of retraining it from a new treebank).

Every encoded sentence is replayed under the new grammar with its old labels, entries from the new lexicon and
the profile's token feature structures. A lexical type the new grammar lacks is looked up through the label map
(scripts/label_map.py: the types its entries have in the new grammar); where replay succeeds, such a leaf is
relabeled with the type of the entry replay used, so the kept data name only the new grammar's types. Missing
rules are not mapped (the map has none): sentences that use them fail and are dropped, as are sentences whose
tree the new grammar does not license. A different MRS is not a reason to drop (as in filter_replayable.py).

The output keeps the encoding (one JSON line per sentence, same fields); the `entry` field becomes the entry
replay used.

    drift_update_data.py --grammar data/erg/2020-orca/english.tdl --label-map data/label-map/erg-2025-to-2020.json \
        --encoded IN.jsonl --profiles DIR [DIR ...] --out OUT.jsonl --stats S.json [--workers 6]
"""
import argparse
import collections
import concurrent.futures
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
sys.setrecursionlimit(20000)

G = {}


def init(grammar, label_map):
    # one grammar per process (a second Grammar in the same process breaks replay); loaded once per worker
    from orca.tfs.fast import FastGrammar
    from orca.tfs.grammar import Grammar
    from orca.tfs.lexicon import Lexicon
    g = Grammar(grammar)
    G['fg'], G['lx'] = FastGrammar(g), Lexicon(g, os.path.dirname(grammar))
    G['lx'].type_map = json.load(open(label_map))['types']
    G['lx'].word_fallback = False


def leaves_of(tree):
    from orca.encoding import Leaf
    out = []

    def walk(t):
        if isinstance(t, Leaf):
            out.append(t)
        else:
            for c in t.children:
                walk(c)
    walk(tree)
    return out


def check_profile(name, path, lines):
    from eval_trees import to_leaves
    from llm_label import labels_of
    from orca.encoding import decode
    from orca.tfs.lexicon import replay_with_entries
    from replay_predictions import gold_tokens
    fg, lx = G['fg'], G['lx']
    known = lx._types()
    with tempfile.TemporaryDirectory() as d:          # gold_tokens reads a directory of profiles
        os.symlink(os.path.realpath(path), os.path.join(d, name))
        toks = gold_tokens(d)
    ok, failed, relabeled = [], collections.Counter(), collections.Counter()
    for line in lines:
        r = json.loads(line)
        if r['id'] not in toks:
            failed['no tokens in the profile'] += 1
            continue
        forms, leaf, tree = labels_of(r['tokens'])
        fg.reset()
        try:
            _, resolved = replay_with_entries(fg, lx, decode(to_leaves(forms, leaf, tree)), toks[r['id']])
        except Exception as e:
            failed[type(e).__name__] += 1
            continue
        used = [x.entry[len('entry:'):] if x.entry.startswith('entry:') else None for x in leaves_of(resolved)]
        heads = [t for t in r['tokens'] if t['lextype'] != '<cont>']   # one leaf per word; '<cont>' tokens join the one before
        if len(used) != len(heads):
            failed['leaf count'] += 1
            continue
        for t, e in zip(heads, used):
            if e is None:
                continue
            if t['lextype'] not in known:
                new = lx.type_of.get(e)
                if new:
                    relabeled[f"{t['lextype']} -> {new}"] += 1
                    t['lextype'] = new
            t['entry'] = e
        ok.append(json.dumps(r, ensure_ascii=False) + '\n')
    return name, ok, dict(failed), dict(relabeled), len(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grammar', required=True)
    ap.add_argument('--label-map', required=True)
    ap.add_argument('--encoded', required=True)
    ap.add_argument('--profiles', nargs='+', required=True, help='directories holding the profiles (searched in order)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--stats', required=True)
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--limit-profiles', type=int)
    a = ap.parse_args()
    where = {}
    for d in a.profiles:
        for n in sorted(os.listdir(d)):
            if os.path.exists(os.path.join(d, n, 'relations')):
                where.setdefault(n, os.path.join(d, n))
    by = collections.defaultdict(list)
    with open(a.encoded, encoding='utf-8') as f:
        for line in f:
            by[line[8:line.index('/', 8)]].append(line)   # {"id": "PROFILE/...
    names = sorted(by, key=lambda n: -len(by[n]))          # big profiles first, for load balance
    if a.limit_profiles:
        names = names[:a.limit_profiles]
    missing = [n for n in names if n not in where]
    if missing:
        sys.exit(f'no profile directory for {len(missing)} profiles, e.g. {missing[:5]}')
    stats, total = {}, collections.Counter()
    with concurrent.futures.ProcessPoolExecutor(a.workers, initializer=init, initargs=(a.grammar, a.label_map)) as pool, \
            open(a.out, 'w', encoding='utf-8') as out:
        jobs = [pool.submit(check_profile, n, where[n], by[n]) for n in names]
        for job in concurrent.futures.as_completed(jobs):
            name, ok, failed, relabeled, n = job.result()
            ok.sort(key=lambda l: int(json.loads(l)['id'].split('/')[1]))
            out.writelines(ok)
            stats[name] = {'sentences': n, 'replayed': len(ok), 'failed': failed, 'relabeled': relabeled}
            total['sentences'] += n
            total['replayed'] += len(ok)
            print(name, n, len(ok), f"(total {total['replayed']}/{total['sentences']})", flush=True)
    rel = collections.Counter()
    fail = collections.Counter()
    for s in stats.values():
        rel.update(s['relabeled'])
        fail.update(s['failed'])
    with open(a.stats, 'w') as f:
        json.dump({'grammar': a.grammar, 'label map': a.label_map, 'encoded': a.encoded,
                   'sentences': total['sentences'], 'replayed': total['replayed'], 'failed': dict(fail.most_common()),
                   'relabeled': dict(rel.most_common()), 'profiles': stats}, f, indent=1, sort_keys=False)


if __name__ == '__main__':
    main()

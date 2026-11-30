"""What changes when Orca's token mapping does not reproduce ACE's leftover unifications.

Roadmap task O101. orca.tokenmap.TokenMapper reproduces, by default, a quirk
of ACE's unifier: some temporary unifications stay in force into later
checks (ace_compatible=True). With ace_compatible=False every check starts
clean. For every dev item this script maps the tokens both ways and, where
the charts differ:

- lists the tokens only one chart has (span, form, class, +INITIAL, +UW);
- replays the item's gold derivation over each chart (as
  scripts/check_raw_tokens.py does: the lattice path of the chart, then the
  gold entries and rules) and checks whether it replays and gives the gold
  MRS.

    .venv/bin/python scripts/tokenmap_clean_mode.py [--limit N]
        [--out analysis/native-preprocessing/tokenmap-clean-mode-dev.json]
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
sys.setrecursionlimit(20000)

ROOT = '/mnt/kesha/orca'
ERG = os.environ.get('ORCA_ERG', f'{ROOT}/data/erg/2025')
PROFILES = f'{ROOT}/data/profiles-2025/dev'
GOLD = f'{ROOT}/data/encoded-2025/dev.jsonl'


def value(tdl, feat):
    m = re.search(r'\+' + feat + r' (#\d+)?(=)? ?("(?:\\.|[^"\\])*"|[^\s\]]+)?', tdl)
    if m is None:
        return None
    if m.group(1) and not m.group(2):
        return re.search(m.group(1) + r'= ("(?:\\.|[^"\\])*"|[^\s\]]+)', tdl).group(1)
    return m.group(3)


def describe(tok):
    s, e, cf, ct, t = tok
    return (f'{s}-{e} <{cf}:{ct}> {value(t, "FORM")} {value(t, "CLASS")} '
            f'+INITIAL {value(t, "INITIAL")} +UW {value(t, "UW")}')


def gold_mrs():
    from delphin import tsdb
    out = {}
    for prof in sorted(glob.glob(os.path.join(PROFILES, '*'))):
        names = [f.name for f in tsdb.read_schema(prof)['result']]
        with tsdb.open(prof, 'result') as rows:
            for line in rows:
                rec = tsdb.split(line)
                if rec[names.index('derivation')]:
                    out[f"{os.path.basename(prof)}/{rec[names.index('parse-id')]}"] = rec[names.index('mrs')]
    return out


def replay(fg, lx, known, chart, sent, mrs):
    """(replays, same MRS) of the gold derivation over a chart."""
    from delphin import mrs as M
    from delphin.codecs import simplemrs
    from compare_mrs import normalized, to_pydelphin
    from eval_trees import to_leaves
    from orca.encoding import decode
    from orca.tfs.fast import extract
    from orca.tfs.lexicon import replay_with_entries
    from orca.tokens import lattice_path
    path = lattice_path(chart, known)
    if len(path) != len(sent['forms']):
        return False, False, 'different number of tokens on the path'
    fg.reset()
    try:
        fs, _ = replay_with_entries(fg, lx, decode(to_leaves(sent['forms'], sent['leaf'], sent['tree'])),
                                    [p[1] for p in path])
    except Exception as e:
        return False, False, str(e)[:200]
    m = to_pydelphin(extract(fg, fs))
    return True, bool(M.is_isomorphic(m, normalized(simplemrs.decode(mrs)), properties=False)), ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int)
    ap.add_argument('--out', default='analysis/native-preprocessing/tokenmap-clean-mode-dev.json')
    args = ap.parse_args()
    from check_raw_tokens import raw_inputs
    from llm_label import read
    from orca.preprocess import Preprocessor
    from orca.tfs.fast import FastGrammar
    from orca.tfs.grammar import Grammar
    from orca.tfs.lexicon import Lexicon
    from orca.tokenmap import TokenMapper, native_token_chart
    from orca.tokens import known_words

    g = Grammar(f'{ERG}/english.tdl')
    fg, lx = FastGrammar(g), Lexicon(g, ERG)
    known = known_words(lx)
    pp = Preprocessor(f'{ERG}/ace/config.tdl')
    ace_like, clean = TokenMapper(fg), TokenMapper(fg, ace_compatible=False)
    raw = raw_inputs(PROFILES)                      # profile/parse-id -> sentence
    sents = read(GOLD)[:args.limit]
    mrs = gold_mrs()

    counts, records = collections.Counter(), []
    tokens_only = collections.Counter()
    for sent in sents:
        text = raw[sent['id']]
        a = native_token_chart(text, fg, ace_like, pp)
        b = native_token_chart(text, fg, clean, pp)
        counts['sentences'] += 1
        if a == b:
            counts['same chart'] += 1
            continue
        counts['different chart'] += 1
        da, db = collections.Counter(map(describe, a)), collections.Counter(map(describe, b))
        rec = {'id': sent['id'], 'text': text,
               'only_ace_compatible': sorted((da - db).elements()), 'only_clean': sorted((db - da).elements())}
        if not rec['only_ace_compatible'] and not rec['only_clean']:
            rec['note'] = 'same tokens in these terms; order or other features differ'
        for x in rec['only_ace_compatible']:
            tokens_only['ace-compatible only: ' + ' '.join(x.split()[2:])] += 1
        for x in rec['only_clean']:
            tokens_only['clean only: ' + ' '.join(x.split()[2:])] += 1
        if sent['id'] in mrs:
            for name, chart in (('ace_compatible', a), ('clean', b)):
                ok, same, err = replay(fg, lx, known, chart, sent, mrs[sent['id']])
                rec[name] = {'replays': ok, 'same_mrs': same, 'error': err}
            counts['gold replays, ace-compatible chart'] += rec['ace_compatible']['replays']
            counts['gold replays, clean chart'] += rec['clean']['replays']
            counts['gold MRS, ace-compatible chart'] += rec['ace_compatible']['same_mrs']
            counts['gold MRS, clean chart'] += rec['clean']['same_mrs']
            counts['different chart, with gold'] += 1
        records.append(rec)
    result = {'counts': dict(counts), 'tokens_only_in_one_chart': dict(tokens_only.most_common()),
              'records': records}
    with open(args.out, 'w') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps(dict(counts), indent=1))
    for k, v in tokens_only.most_common(20):
        print(f'  {v:4d}  {k}')
    print(f'wrote {args.out}')


if __name__ == '__main__':
    main()

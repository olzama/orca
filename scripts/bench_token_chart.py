"""Time Orca's own token chart (orca.preprocess + orca.tokenmap) per sentence.

Roadmap task O101. Runs the first N dev items twice (the first pass warms
caches and builds the rule structures) and reports, for the second pass,
milliseconds per sentence for REPP, the tagger and token mapping. With
--ace, also times ACE's token chart (orca.tokens.token_chart, one ACE
process kept running) on the same items.

    .venv/bin/python scripts/bench_token_chart.py [--n 500] [--ace] [--clean]
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = '/mnt/kesha/orca'
ACE = os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace')
GRAMMAR_DAT = os.environ.get('ORCA_ACE_DAT', f'{ROOT}/data/ace/erg-2025.dat')
ERG = os.environ.get('ORCA_ERG', f'{ROOT}/data/erg/2025')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=500)
    ap.add_argument('--ace', action='store_true')
    ap.add_argument('--clean', action='store_true', help='TokenMapper(ace_compatible=False)')
    args = ap.parse_args()
    from compare_preprocessing import items
    from orca.preprocess import Preprocessor
    from orca.tfs.fast import FastGrammar
    from orca.tfs.grammar import Grammar
    from orca.tokenmap import TokenMapper

    its = [it['text'] for it in items(f'{ROOT}/data/profiles-2025/dev/*/')][:args.n]
    fg = FastGrammar(Grammar(f'{ERG}/english.tdl'))
    pp = Preprocessor(f'{ERG}/ace/config.tdl')
    kw = {'ace_compatible': False} if args.clean else {}
    tm = TokenMapper(fg, **kw)
    for rnd in range(2):
        t_repp = t_tag = t_map = 0.0
        for s in its:
            t0 = time.perf_counter()
            toks = pp.repp.tokenize(s)
            t1 = time.perf_counter()
            tags = pp.tagger.tag([f for f, _, _ in toks])
            t2 = time.perf_counter()
            lat = pp.lattice(s)               # (repeats REPP and tagging; not timed)
            t3 = time.perf_counter()
            tm.map([(t.form, t.cfrom, t.cto, t.tdl(i)) for i, t in enumerate(lat)])
            t4 = time.perf_counter()
            t_repp += t1 - t0
            t_tag += t2 - t1
            t_map += t4 - t3
    n = len(its)
    print(f'{n} sentences, ms/sentence: REPP {1000 * t_repp / n:.2f}  tagger {1000 * t_tag / n:.2f}  '
          f'token mapping {1000 * t_map / n:.2f}  total {1000 * (t_repp + t_tag + t_map) / n:.2f}')
    if args.ace:
        from orca.tokens import token_chart
        token_chart(its[0], ACE, GRAMMAR_DAT)
        t0 = time.perf_counter()
        for s in its:
            token_chart(s, ACE, GRAMMAR_DAT)
        print(f'ACE token_chart: {1000 * (time.perf_counter() - t0) / n:.2f} ms/sentence')


if __name__ == '__main__':
    main()

import json, os, sys, re
os.chdir('/mnt/kesha/orca')
sys.path.insert(0, 'scripts'); sys.path.insert(0, '.')
from orca.tfs.grammar import Grammar
from orca.tfs.lexicon import Lexicon
from orca.tfs.fast import FastGrammar
from orca.tfs.lexfilter import LexicalFilter
from orca.tokens import lattice_path, token_chart, known_words
ACE = '/home/olga/delphin/tools/ACE/ace-0.9.34/ace'
DAT = 'data/ace/erg-2025.dat'
g = Grammar('data/erg/2025/english.tdl')
lx = Lexicon(g, 'data/erg/2025')
fg = FastGrammar(g)
lf = LexicalFilter(fg, lx)
known = known_words(lx)
for line in open(sys.argv[1]):
    text, word, lab, st, rid = line.rstrip("\n").split("\t")
    try:
        path = lattice_path(token_chart(text, ACE, DAT), known)
    except Exception as ex:
        print(st, rid, word, lab, "-", "error", "-", sep="\t", flush=True); continue
    for i, p in enumerate(path):
        if p[0].lower() == word.lower() or word in p[0]:
            toks = [p[1]]
            for e in lx.generic.get(lab, []):
                print(st, rid, word, lab, e, lf.status(e, (), [p[0]], toks), (lambda m: m.group(1) if m else "?")(re.search(r"\+TAG \"([^\"]*)\"", str(p[1]))), sep="\t", flush=True)
            break
    else:
        print(st, rid, word, lab, "-", "not found", "-", sep="\t", flush=True)

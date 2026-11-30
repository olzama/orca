#!/usr/bin/env python3
"""O118 family A: how English adjectives are used as heads of noun phrases ("the rich are", "the unexpected is").

Candidates
  * every single-word ERG adjective entry (types aj_*; lemma = ORTH), grouped by lemma;
  * adjective-like participles: past and present participles of ERG verbs (regular forms generated from the verb
    lemma, irregular ones from irregs.tab), and un- + past participle, when the form is not an adjective lemma;
  * the listed nominal-adjective nouns (n_-_c-pl-def_le, human plural; n_-_m-def_le, abstract mass).
  Comparative and superlative forms (-er/-est) of adjectives whose ERG type is -er comparable are counted under
  their lemma, in separate columns.

What is counted (see README.md for the full list): for every specifier + (one adverb) + candidate, the category of
the next word: noun (attributive), plural or singular agreement, other finite verb, relative who / that / which,
of, preposition, punctuation, coordination, and so on. Also predicative uses (copula + candidate + no noun) and
attributive uses after any determiner, as the baseline for "attributive-only" and "predicative-only" by usage.

No POS tagger is installed (no spacy, nltk or stanza in .venv), so word classes come from the ERG lexicon.

Subcommands
  lexicon   ERG lexicon -> lex.json                                                   [kesha, light]
  texts     news items, Redwoods gold items, dev items, parquet paragraphs -> .txt(.gz) [kesha, 1 core]
  count     stream corpora, count, sample contexts (parallel, niced)                  [mortimer]
  report    merge shard counts, classify, write CSV / JSON                            [anywhere]
  overgen   sample attributive "the ADJ N" and check whether N can start a VP          [anywhere]

The parquet files are untrusted data: they are only read as text.
"""
import argparse
import collections
import csv
import glob
import gzip
import json
import os
import random
import re
import sys

TOK = re.compile(r"\w+(?:[-'’]\w+)*|[^\w\s]")
SENT_START = {'.', '!', '?', '"', '“', ':', ';', '(', '—'}

ART = {'the'}
INDEF = {'a', 'an'}
DEM = {'these', 'those'}
POSS = {'my', 'your', 'his', 'our', 'their'}       # not 'her' (also the object pronoun)
QUOTES = {'"', '“', '”', "''", '``'}
NOT_POSS = {"it's", "that's", "what's", "there's", "here's", "let's", "he's", "she's", "who's", "where's",
            "it’s", "that’s", "what’s", "there’s", "here’s", "let’s", "he’s", "she’s", "who’s", "where’s"}
PL_AUX = {'are', 'were', 'have', 'do', "'re", "'ve", "aren't", "weren't", "haven't", "don't", 'arent', 'dont'}
SG_AUX = {'is', 'was', 'has', 'does', "'s", "isn't", "wasn't", "hasn't", "doesn't"}
MODAL = {'will', 'would', 'can', 'could', 'may', 'might', 'must', 'shall', 'should', 'had', "'ll", "'d", 'cannot',
         "can't", "won't", "wouldn't", "couldn't", "shouldn't", "mustn't", "hadn't", 'did', "didn't"}
REL_WHO = {'who', 'whom', 'whose'}
REL_THAT = {'that', 'which'}
PREP_NOM = {'in', 'with', 'among', 'amongst', 'from', 'to', 'for', 'at', 'on', 'by', 'into', 'like', 'without',
            'around', 'across', 'within', 'throughout', 'under', 'beyond', 'behind', 'about', 'against', 'upon',
            'over', 'through', 'during', 'after', 'before', 'since', 'until', 'toward', 'towards', 'near', 'amid',
            'as', 'than'}
STRONG_PUNCT = {'.', '!', '?', ';', ':', ')', ']', '—', '–', '…'}
COORD = {'and', 'or', 'but', 'nor'}
DEGREE = {'very', 'so', 'too', 'truly', 'really', 'quite', 'rather', 'most', 'more', 'less', 'least', 'extremely',
          'seemingly', 'newly', 'merely', 'genuinely', 'barely', 'utterly', 'deeply', 'relatively', 'desperately',
          'severely', 'chronically', 'mentally', 'physically', 'terminally', 'recently', 'formerly', 'long',
          'incredibly', 'super', 'ultra', 'fabulously', 'obscenely', 'politically', 'socially', 'economically',
          'visually', 'differently', 'critically', 'seriously', 'gravely', 'morally', 'spiritually', 'emotionally',
          'historically', 'officially', 'perpetually', 'permanently', 'hopelessly', 'utterly', 'totally',
          'completely', 'wholly', 'entirely', 'fully', 'thoroughly', 'absolutely', 'perfectly', 'purely'}
POSTADV = {'often', 'always', 'never', 'also', 'still', 'usually', 'sometimes', 'generally', 'themselves', 'all',
           'both', 'alone', 'too', 'even', 'only', 'rarely', 'seldom', 'mostly', 'frequently', 'typically'}
COMPSUP_ADV = {'most', 'more', 'less', 'least'}
COPULA = {'is', 'was', 'were', 'are', 'am', 'be', 'been', 'being', "'s", "'re", "'m", 'remain', 'remains',
          'remained', 'seem', 'seems', 'seemed', 'become', 'became', 'becomes', 'appear', 'appears', 'appeared',
          'feel', 'feels', 'felt', 'look', 'looks', 'looked', 'stay', 'stays', 'stayed', 'grew', 'grow', 'grows',
          'got', 'get', 'gets', 'sound', 'sounds', 'sounded', 'proved', 'prove', 'proves'}
FUNC = (ART | INDEF | DEM | POSS | PL_AUX | SG_AUX | MODAL | REL_WHO | REL_THAT | PREP_NOM | COORD |
        {'of', 'not', "n't", 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'us', 'them', 'this',
         'these', 'those', 'there', 'here', 'if', 'when', 'while', 'because', 'where', 'why', 'how', 'what',
         'whether', 'so', 'then', 'also', 'just', 'even', 'only', 'yet', 'still', 'too', 'very', 'no', 'its',
         'be', 'been', 'being', 'am', 'all', 'some', 'any', 'each', 'every', 'both', 'such', 'own', 'never',
         'always', 'often', 'now', 'once', 'up', 'out', 'off', 'down', 'again', 'ever', 'much', 'many'})
VPSTART = ART | INDEF | DEM | POSS | {'them', 'him', 'her', 'us', 'me', 'it', 'this', 'that', 'its', 'some', 'all',
                                      'no', 'every', 'each', 'up', 'out', 'down', 'off', 'into', 'to', 'on', 'in',
                                      'at', 'with', 'for', 'from', 'by', 'about', 'over', 'through', 'and', 'that',
                                      'themselves', 'himself', 'herself', 'itself', 'not', '.', ',', ';', ':'}

FOLLOW = ['att', 'att_nv', 'stack', 'pl_aux', 'pl_verb', 'sg_aux', 'sg_verb', 'fin', 'who', 'that_which', 'of',
          'prep', 'to_V', 'punct', 'comma', 'coord_the', 'coord_bare', 'coord_att', 'coord_other', 'agr_obl', 'other']
NOMINAL = ['pl_aux', 'pl_verb', 'sg_aux', 'sg_verb', 'fin', 'who', 'that_which', 'of', 'prep', 'to_V', 'punct',
           'comma', 'coord_the', 'coord_bare', 'agr_obl']


def unesc(s):
    return s.replace('\\s', '@').replace('\\n', ' ').replace('\\\\', '\\')


# ---------------------------------------------------------------- lexicon

ENTRY = re.compile(r'^([^\s;]+) := ([^\s&]+)\s*&?\s*\[(.*?)\]\s*\.\s*$', re.M | re.S)
SKIP_ADJ = re.compile(r'(crd|ord|num|frct|card|rom-pl|dzn|svrl|many|much|one|wthr)')


def adj_role(t):
    """ERG typing: attributive-only, predicative-only or both (from the type name; see README)."""
    parts = t.split('_')
    tail = parts[-2] if len(parts) >= 3 else ''
    bits = set(tail.split('-'))
    if 'att' in bits:
        return 'att'
    if 'prd' in bits:
        return 'prd'
    return 'both'


def read_entries(paths):
    out = []
    for f in paths:
        txt = open(f, encoding='utf-8').read()
        for block in re.split(r'\n\s*\n', txt):
            m = re.match(r'\s*([^\s;]+) := ([^\s&]+)\s*&?\s*\[', block)
            if not m or 'ORTH' not in block:
                continue
            om = re.search(r'ORTH\s*<\s*([^>]*)>', block)
            if not om:
                continue
            orths = re.findall(r'"([^"]*)"', om.group(1))
            ck = re.search(r'--COMPKEY\s+(\S+?)[,\s\]]', block)
            out.append({'entry': m.group(1), 'type': m.group(2), 'orth': orths, 'file': os.path.basename(f),
                        'compkey': ck.group(1) if ck else ''})
    return out


def lextype_docs(paths):
    docs = {}
    for f in paths:
        txt = open(f, encoding='utf-8').read()
        for m in re.finditer(r'^(aj_[^\s]+_le) := [^\n]*\n"""\n(.*?)"""', txt, re.M | re.S):
            lines = [l.strip() for l in m.group(2).split('\n') if l.strip()]
            docs[m.group(1)] = ' / '.join(lines)
    return docs


def reg_forms(v):
    """Regular verb forms: 3sg, past/participle, present participle (over-generates; harmless for lookup)."""
    s3 = v + 'es' if re.search(r'(s|x|z|ch|sh|o)$', v) else (v[:-1] + 'ies' if re.search(r'[^aeiou]y$', v) else v + 's')
    ed, ing = set(), set()
    if v.endswith('e'):
        ed.add(v + 'd')
        ing.add(v[:-1] + 'ing')
        if v.endswith(('ee', 'ye', 'oe')):
            ing.add(v + 'ing')
    elif re.search(r'[^aeiou]y$', v):
        ed.add(v[:-1] + 'ied')
        ing.add(v + 'ing')
    else:
        ed.add(v + 'ed')
        ing.add(v + 'ing')
        if re.search(r'[^aeiou][aeiou][bdgklmnprtvz]$', v):
            ed.add(v + v[-1] + 'ed')
            ing.add(v + v[-1] + 'ing')
        if v.endswith('c'):
            ed.add(v + 'ked')
            ing.add(v + 'king')
    return s3, ed, ing


def adj_er(a):
    if a.endswith('e'):
        return {a + 'r', a + 'st'}
    if re.search(r'[^aeiou]y$', a):
        return {a[:-1] + 'ier', a[:-1] + 'iest'}
    out = {a + 'er', a + 'est'}
    if re.search(r'[^aeiou][aeiou][bdgmnpt]$', a):
        out |= {a + a[-1] + 'er', a + a[-1] + 'est'}
    return out


def cmd_lexicon(a):
    entries = read_entries(a.lexicon)
    docs = lextype_docs(a.lextypes)
    adj = collections.defaultdict(list)            # orth (case kept) -> entries
    cls = collections.defaultdict(set)
    noun_types = collections.defaultdict(set)
    verbs = set()
    listed = []
    for e in entries:
        t = e['type']
        if len(e['orth']) != 1 or ' ' in e['orth'][0]:
            if t in ('n_-_c-pl-def_le', 'n_-_m-def_le'):
                listed.append({'lemma': ' '.join(e['orth']), 'entry': e['entry'], 'type': t, 'multiword': True})
            continue
        w = e['orth'][0]
        lw = w.lower()
        if t.startswith('aj_'):
            cls['adj'].add(lw)
            if not SKIP_ADJ.search(t.split('_')[-2] if t.count('_') >= 3 else t) and re.fullmatch(r"[A-Za-z][\w'-]*", w) \
                    and lw not in FUNC:
                adj[w].append(e)
        elif t.startswith('av_'):
            cls['adv'].add(lw)
        elif t.startswith('v_'):
            verbs.add(lw)
        elif t.startswith('n_'):
            noun_types[lw].add(t)
            if t in ('n_-_c-pl-def_le', 'n_-_m-def_le'):
                listed.append({'lemma': w, 'entry': e['entry'], 'type': t, 'multiword': False})
    # verb forms
    irr = collections.defaultdict(set)
    vf = {'3sg': set(), 'past': set(), 'psp': set(), 'prp': set(), 'base': set(verbs)}
    npl = collections.defaultdict(set)
    for f in a.irregs:
        for line in open(f, encoding='utf-8'):
            p = line.split()
            if len(p) != 3 or p[0].startswith(';'):
                continue
            form, rule, stem = p[0].lower(), p[1], p[2].lower()
            if rule.startswith('N_PL'):
                npl[stem].add(form)
            elif rule.startswith('V_PST'):
                vf['past'].add(form)
                irr[stem].add('past')
            elif rule.startswith(('V_PSP', 'V_PAS')):
                vf['psp'].add(form)
                irr[stem].add('psp')
                vf.setdefault('psp_stem', {})[form] = stem
            elif rule.startswith('V_PRP'):
                vf['prp'].add(form)
                vf.setdefault('prp_stem', {})[form] = stem
            elif rule.startswith('V_3S'):
                vf['3sg'].add(form)
    psp_stem = dict(vf.pop('psp_stem', {}))
    prp_stem = dict(vf.pop('prp_stem', {}))
    for v in verbs:
        if len(v) < 3 or not v.isalpha():
            continue
        s3, ed, ing = reg_forms(v)
        vf['3sg'].add(s3)
        if 'past' not in irr[v]:
            vf['past'] |= ed
        if 'psp' not in irr[v]:
            vf['psp'] |= ed
            for x in ed:
                psp_stem.setdefault(x, v)
        vf['prp'] |= ing
        for x in ing:
            prp_stem.setdefault(x, v)
    nouns = set(noun_types)
    nplural = set()
    for n in nouns:
        if not n.isalpha():
            continue
        nplural.add(n + 'es' if re.search(r'(s|x|z|ch|sh)$', n) else (n[:-1] + 'ies' if re.search(r'[^aeiou]y$', n) else n + 's'))
        nplural |= npl.get(n, set())
    # candidates
    cands = {}
    adj_lower = {w.lower() for w in adj}
    for w, es in adj.items():
        types = sorted({e['type'] for e in es})
        roles = sorted({adj_role(t) for t in types})
        role = 'both' if 'both' in roles or len(roles) > 1 else roles[0]
        compkeys = sorted({e['compkey'] for e in es if e['compkey']})
        cands[w] = {'lemma': w, 'source': 'adj', 'entries': sorted(e['entry'] for e in es), 'types': types,
                    'erg_role': role, 'compkeys': compkeys,
                    'er': any(re.search(r'-er(_|-)|color-er', t) for t in types),
                    'sup': any(re.search(r'(-sup|_sup|-cmp_|-cmp-)', t) for t in types)}
    for form in sorted(vf['psp'] | vf['prp']):
        if not form.isalpha() or form in adj_lower or len(form) < 4:
            continue
        stem = psp_stem.get(form) or prp_stem.get(form)
        kind = 'psp' if form in vf['psp'] else 'prp'
        cands[form] = {'lemma': form, 'source': 'participle-' + kind, 'verb': stem, 'entries': [], 'types': [],
                       'erg_role': '', 'compkeys': [], 'er': False, 'sup': False}
        if kind == 'psp':
            un = 'un' + form
            if un not in adj_lower and un not in cands:
                cands[un] = {'lemma': un, 'source': 'participle-un-psp', 'verb': stem, 'entries': [], 'types': [],
                             'erg_role': '', 'compkeys': [], 'er': False, 'sup': False}
    for l in listed:
        if l['multiword']:
            continue
        w = l['lemma']
        c = cands.get(w)
        if c is None:
            cands[w] = c = {'lemma': w, 'source': 'listed-noun-only', 'entries': [], 'types': [], 'erg_role': '',
                            'compkeys': [], 'er': False, 'sup': False}
        c.setdefault('listed', []).append(f"{l['entry']}:{l['type']}")
    for w, c in cands.items():
        c['noun_types'] = sorted(noun_types.get(w.lower(), set()))
        c['listed'] = sorted(c.get('listed', []))
    # inflected comparative / superlative forms -> lemma
    # Comparative and superlative forms: the ERG lists many as their own entries (aj_pp_i-cmp_le, aj_pp_i-sup_le,
    # ...); the rest come from the -er lexical rules. Both are counted under the positive lemma.
    infl = {}
    def cmpsup_only(c):
        return c['source'] == 'adj' and c['types'] and all(re.search(r'(cmp|sup)', t) for t in c['types'])
    for w, c in list(cands.items()):
        if c['source'] != 'adj' or not w.isalpha() or not w.islower() or cmpsup_only(c):
            continue
        for f in adj_er(w):
            kind = 'er' if f.endswith('r') else 'est'
            if f in cands and cmpsup_only(cands[f]) and f not in nouns:
                c.setdefault('infl_entries', []).extend(cands[f]['entries'])
                del cands[f]
                infl[f] = [w, kind]
            elif c['er'] and f not in cands and f not in nouns and f not in verbs:
                infl[f] = [w, kind]
    out = {'cands': cands, 'infl': infl, 'adj': sorted(cls['adj']), 'adv': sorted(cls['adv']),
           'verb_base': sorted(vf['base']), 'verb_3sg': sorted(vf['3sg']), 'verb_past': sorted(vf['past']),
           'verb_psp': sorted(vf['psp']), 'verb_prp': sorted(vf['prp']), 'noun': sorted(nouns),
           'noun_pl': sorted(nplural), 'listed': listed, 'type_docs': docs}
    json.dump(out, open(a.out, 'w'), ensure_ascii=False)
    src = collections.Counter(c['source'] for c in cands.values())
    print(len(cands), 'candidates', dict(src), len(infl), 'inflected forms', len(listed), 'listed entries')


# ---------------------------------------------------------------- texts

def read_items(path):
    op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            p = line.rstrip('\n').split('@')
            if len(p) > 6:
                yield unesc(p[6])


def cmd_texts(a):
    os.makedirs(a.out, exist_ok=True)
    if a.news:
        root = a.news
        for c in sorted(os.listdir(os.path.join(root, 'short'))):
            seen = set()
            files = []
            for tier in sorted(os.listdir(root)):
                files += glob.glob(os.path.join(root, tier, c, '*', 'item')) + glob.glob(os.path.join(root, tier, c, '*', 'item.gz'))
            name = 'news-human' if 'human' in c else 'news-llm'
            with open(os.path.join(a.out, f'{name}--{c}.txt'), 'w') as o:
                for f in sorted(files):
                    for s in read_items(f):
                        if s and s not in seen:
                            seen.add(s)
                            o.write(s.replace('\n', ' ') + '\n')
            print(c, len(files), 'profiles', len(seen), 'sentences', flush=True)
    if a.redwoods:
        seen = set()
        with open(os.path.join(a.out, 'redwoods--gold.txt'), 'w') as o:
            for f in sorted(glob.glob(os.path.join(a.redwoods, '*', 'item*'))):
                if not re.search(r'/item(\.gz)?$', f):
                    continue
                for s in read_items(f):
                    if s and s not in seen:
                        seen.add(s)
                        o.write(s.replace('\n', ' ') + '\n')
        print('redwoods', len(seen), flush=True)
    for p in a.parquet or []:
        import pyarrow.parquet as pq
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from rawtext import paragraphs
        source = 'gutenberg' if 'gutenberg' in p else 'wikipedia'
        n = 0
        with gzip.open(os.path.join(a.out, f'{source}--{os.path.basename(p)}.txt.gz'), 'wt', encoding='utf-8',
                       compresslevel=3) as o:
            for batch in pq.ParquetFile(p).iter_batches(batch_size=50, columns=['text']):
                for row in batch.to_pylist():
                    for par in paragraphs(row.get('text') or '', source):
                        o.write(par + '\n')
                        n += 1
        print(source, n, 'paragraphs', flush=True)


# ---------------------------------------------------------------- counting

class Counter:
    def __init__(self, lex, seed):
        self.C = lex['cands']
        self.infl = lex['infl']
        self.lower_ok = {}
        self.adj = set(lex['adj'])
        self.adv = set(lex['adv'])
        self.vbase = set(lex['verb_base'])
        self.v3 = set(lex['verb_3sg'])
        self.vpast = set(lex['verb_past'])
        self.vpsp = set(lex['verb_psp'])
        self.vprp = set(lex['verb_prp'])
        self.noun = set(lex['noun'])
        self.npl = set(lex['noun_pl'])
        self.known = self.adj | self.adv | self.vbase | self.v3 | self.vpast | self.vpsp | self.vprp | self.noun | self.npl
        self.rng = random.Random(seed)
        self.counts = collections.defaultdict(collections.Counter)   # lemma -> Counter of keys
        self.samples = collections.defaultdict(list)
        self.seen = collections.Counter()
        self.words = 0
        self.lines = 0

    # word classes
    def is_noun(self, w):
        return w not in FUNC and (w in self.noun or w in self.npl)

    def is_verb(self, w):
        return w not in FUNC and (w in self.vbase or w in self.v3 or w in self.vpast)

    def is_adjlike(self, w):
        return w not in FUNC and (w in self.adj or w in self.vpsp or w in self.vprp or w in self.infl
                                  or (w.endswith('ly') and len(w) > 4) or w in self.adv)

    def is_adv(self, w):
        return w in DEGREE or (w in self.adv and w not in FUNC) or (w.endswith('ly') and len(w) > 4 and
                                                                   (w[:-2] in self.adj or w[:-1] + 'e' in self.adj or
                                                                    w[:-3] + 'y' in self.adj or w[:-2] + 'le' in self.adj))

    def is_deg(self, w):
        """Degree or -ly adverb that can stand between the specifier and the adjective."""
        return w in DEGREE or (w.endswith('ly') and len(w) > 4 and w not in self.adj and
                               (w[:-2] in self.adj or w[:-1] + 'e' in self.adj or w[:-3] + 'y' in self.adj
                                or w[:-2] + 'le' in self.adj or w[:-2] in self.vpsp))

    def lookup(self, tok):
        """candidate lemma and inflection for a token, or None."""
        if tok in self.C:
            return tok, ''
        if tok in self.infl:
            return self.infl[tok]
        if len(tok) >= 6 and tok.isalpha() and tok.islower() and tok not in self.known:
            if tok.endswith('ed') or (tok.startswith('un') and tok[2:] in self.adj):
                return tok, ''             # unknown to the ERG: -ed word or un- + adjective
        return None

    def follow(self, toks, low, m, depth=0):
        """Category of what follows the candidate (token m is the first token after it)."""
        if m >= len(low):
            return 'punct'
        w, lw = toks[m], low[m]
        nxt = low[m + 1] if m + 1 < len(low) else ''
        if lw in POSTADV and depth == 0:
            return self.follow(toks, low, m + 1, depth=1)     # "the rich often get", "the poor themselves are"
        if lw in PL_AUX:
            return 'pl_aux'
        if lw in SG_AUX:
            return 'sg_aux'
        if lw in MODAL:
            return 'fin'
        if lw in REL_WHO:
            return 'who'
        if lw in REL_THAT:
            return 'that_which'
        if lw == 'of':
            return 'of'
        if lw == 'to' and nxt in self.vbase and not self.is_noun(nxt) and nxt not in FUNC:
            return 'to_V'
        if lw in PREP_NOM:
            return 'prep'
        if lw in STRONG_PUNCT:
            return 'punct'
        if lw in QUOTES:
            if depth:
                return 'other'
            c2 = self.follow(toks, low, m + 1, depth=1)   # closing quote + boundary, or opening quote + noun
            return 'other' if c2 in ('att', 'att_nv', 'stack', 'other') else c2
        if lw == ',':
            return 'other' if (self.is_adjlike(nxt) and not self.is_noun(nxt)) else 'comma'
        if lw in COORD:
            if nxt == 'the':
                return 'coord_the'
            if self.is_adjlike(nxt) or nxt in self.C:
                # the X and Y + ?
                k = m + 2
                if k < len(low) and self.is_adv(low[k]) and k + 1 < len(low):
                    k += 1
                z = low[k] if k < len(low) else ''
                if not z or z in STRONG_PUNCT or z in PL_AUX or z in SG_AUX or z in MODAL or z in REL_WHO or z == 'of' or z == ',':
                    return 'coord_bare'
                if self.is_noun(z) or (toks[k][:1].isupper() if k < len(toks) else False):
                    return 'coord_att'
                return 'coord_other'
            return 'coord_other'
        if not w[:1].isalnum():
            return 'other'
        if w[:1].isupper() or w[:1].isdigit():
            return 'att'
        n, v = self.is_noun(lw), self.is_verb(lw)
        if n and v:
            return 'att_nv'
        if n:
            return 'att'
        z = low[m + 1] if m + 1 < len(low) else ''
        z_noun = bool(z) and (self.is_noun(z) or toks[m + 1][:1].isupper())
        if lw in self.adj or lw in self.infl:
            return 'stack'                 # "the soft gray dress": adjective/verb homographs are adjectives here
        if self.is_adjlike(lw) and (not v or z_noun):
            if self.is_deg(lw) and not z_noun and depth == 0:
                return self.follow(toks, low, m + 1, depth=1)     # "the rich often get", "the poor really are"
            return 'stack'
        if v:
            if lw in self.v3 and lw not in self.vbase:
                return 'sg_verb'
            if lw in self.vbase and lw not in self.vpast:
                return 'pl_verb'
            return 'fin'
        return 'other'

    def sample(self, lemma, cat, corpus, text, s, e):
        key = (lemma, cat, corpus)
        self.seen[key] += 1
        n = self.seen[key]
        ctx = (text[max(0, s - 100):s] + '[[' + text[s:e] + ']]' + text[e:e + 100]).replace('\n', ' ')
        L = self.samples[key]
        if len(L) < 4:
            L.append(ctx)
        else:
            r = self.rng.randrange(n)
            if r < 4:
                L[r] = ctx

    def process(self, text, corpus):
        spans = [(m.group(0), m.start(), m.end()) for m in TOK.finditer(text)]
        if not spans:
            return
        self.lines += 1
        toks = [x[0] for x in spans]
        low = [x.lower() for x in toks]
        self.words += sum(1 for x in toks if x[0].isalpha())
        L = len(toks)
        attpos = {}                         # lemma -> last attributive position in this paragraph
        for k in range(L):
            tok = toks[k]
            hit = self.lookup(tok)
            if hit is None:
                continue
            lemma, infl = hit
            C = self.counts[lemma]
            pfx = (infl + ':') if infl else ''
            prev = low[k - 1] if k else '<s>'
            nxt_cat = None
            # ---- predicative / attributive baseline over all occurrences
            C[pfx + 'tok'] += 1
            nx = low[k + 1] if k + 1 < L else ''
            nx_noun = self.is_noun(nx)
            j = k - 1
            if j >= 0 and self.is_deg(low[j]):
                j -= 1
            pj = low[j] if j >= 0 else ''
            if pj in COPULA and not nx_noun and nx not in ART and nx not in INDEF:
                C[pfx + 'prd'] += 1
                if not infl:
                    self.sample(lemma, 'prd', corpus, text, spans[max(j, 0)][1], spans[k][2])
            elif nx_noun:
                C[pfx + 'att_any'] += 1
            # ---- specifier + (adverb) + X
            adv = ''
            s = k - 1
            if s >= 1 and low[s] not in ART | INDEF | DEM | POSS and self.is_deg(low[s]):
                adv = low[s]
                s -= 1
            if s < 0:
                continue
            sp = low[s]
            if sp in ART:
                spec = 'the'
            elif sp in INDEF:
                spec = 'a'
            elif sp in DEM:
                spec = 'dem'
            elif sp in POSS or ((sp.endswith("'s") or sp.endswith("’s")) and toks[s][:1].isupper() and sp not in NOT_POSS):
                spec = 'poss'
            else:
                continue
            if tok[:1].isupper() and not self.C.get(lemma, {}).get('lemma', 'x')[:1].isupper():
                continue
            # "all the more careful", "in the least afraid", "none the less alive": degree idioms, not nominals
            idiom = spec == 'the' and adv in COMPSUP_ADV and s >= 1 and low[s - 1] in ('all', 'none', 'in', 'not')
            if idiom:
                continue
            advc = '' if not adv else ('cs' if adv in COMPSUP_ADV else 'deg')
            key = f'{pfx}{spec}{"_" + advc if advc else ""}'
            cat = self.follow(toks, low, k + 1)
            if cat in ('pl_aux', 'pl_verb', 'sg_aux', 'sg_verb') and s >= 1 and (low[s - 1] in PREP_NOM or low[s - 1] == 'of'):
                cat = 'agr_obl'               # "the field of the known is": the verb may agree with an earlier head
            if cat in ('att', 'att_nv'):
                attpos[lemma] = k
            elif cat in ('pl_aux', 'pl_verb', 'who', 'sg_aux', 'sg_verb') and lemma in attpos and k - attpos[lemma] <= 100:
                C[key + '|anaph_' + ('A' if cat.startswith('sg') else 'H')] += 1
            C[key + '|' + cat] += 1
            if spec == 'the' and cat in NOMINAL:
                if prev_is(low, s, ('among', 'amongst')):
                    C[pfx + 'among'] += 1
                if prev_is(low, s, ('of',)):
                    C[pfx + 'of_the'] += 1
                if adv:
                    C[pfx + 'advword|' + adv] += 1
            if cat in NOMINAL or cat in ('att_nv',):
                bucket = None
                if cat in ('pl_aux', 'pl_verb', 'who'):
                    bucket = 'H'
                elif cat in ('sg_aux', 'sg_verb'):
                    bucket = 'A'
                elif cat in NOMINAL:
                    bucket = 'N'
                elif cat == 'att_nv':
                    bucket = 'nv'
                if spec != 'the':
                    bucket = spec + ':' + (bucket or '')
                elif infl:
                    bucket = infl + ':' + bucket
                elif adv:
                    bucket = 'adv:' + bucket
                if bucket and bucket != 'nv' or (bucket == 'nv' and self.rng.random() < 0.3):
                    e = spans[min(k + 1, L - 1)][2]
                    self.sample(lemma, bucket, corpus, text, spans[s][1], e)
            # AP complement: the X P ... finite verb (within 8 tokens, no punctuation)
            if spec in ('the', 'dem', 'poss') and cat in ('prep', 'of', 'to_V') and not idiom:
                for q in range(k + 3, min(L, k + 10)):
                    w = low[q]
                    if w in STRONG_PUNCT or w == ',':
                        break
                    if w in PL_AUX or w in SG_AUX or w in MODAL or w in REL_WHO:
                        P = low[k + 1]
                        C[f'{key}|comp|{P}|{"pl" if w in PL_AUX else "sg" if w in SG_AUX else "x"}'] += 1
                        self.sample(lemma, 'comp', corpus, text, spans[s][1], spans[q][2])
                        break


def prev_is(low, s, words):
    return s >= 1 and low[s - 1] in words


def iter_text(path):
    op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt', encoding='utf-8', errors='replace') as f:
        for i, line in enumerate(f):
            yield i, line.rstrip('\n')


def run_task(args):
    lexpath, task, outdir, seed = args
    corpus, path, shard, nshards = task
    os.nice(0)
    lex = json.load(open(lexpath))
    c = Counter(lex, seed + shard)
    for i, text in iter_text(path):
        if i % nshards != shard:
            continue
        c.process(text, corpus)
    out = {'corpus': corpus, 'path': path, 'shard': shard, 'words': c.words, 'lines': c.lines,
           'counts': {k: dict(v) for k, v in c.counts.items()},
           'seen': {f'{l}|{cat}|{corp}': n for (l, cat, corp), n in c.seen.items()},
           'samples': {f'{l}|{cat}|{corp}': v for (l, cat, corp), v in c.samples.items()}}
    name = f'{corpus}--{os.path.basename(path)}--{shard}.json'
    json.dump(out, open(os.path.join(outdir, name), 'w'), ensure_ascii=False)
    return name, c.words


def cmd_count(a):
    import multiprocessing as mp
    os.makedirs(a.out, exist_ok=True)
    tasks = []
    for p in sorted(glob.glob(os.path.join(a.input, '*.txt')) + glob.glob(os.path.join(a.input, '*.txt.gz'))):
        corpus = os.path.basename(p).split('--')[0]
        n = a.shards if p.endswith('.gz') else 1
        for s in range(n):
            tasks.append((corpus, p, s, n))
    tasks.sort(key=lambda t: -os.path.getsize(t[1]) * (4 if t[1].endswith('.gz') else 1) / t[3])
    with mp.Pool(a.workers) as pool:
        for name, w in pool.imap_unordered(run_task, [(a.lex, t, a.out, a.seed) for t in tasks]):
            print(name, w, flush=True)


# ---------------------------------------------------------------- report

COMP_GROUPS = ['the', 'the_adv', 'er_est', 'dem', 'poss']
COMP_GROUP_OF = {'the': 'the', 'the_deg': 'the_adv', 'the_cs': 'the_adv', 'er:the': 'er_est', 'est:the': 'er_est',
                 'er:the_deg': 'er_est', 'est:the_deg': 'er_est', 'dem': 'dem', 'poss': 'poss'}
CORPORA = ['news-human', 'news-llm', 'gutenberg', 'wikipedia', 'redwoods']
HUMAN = ['news-human', 'gutenberg', 'wikipedia', 'redwoods']


def agg(cnt, spec='the', pfx=''):
    """Follower-category counts for one specifier (no adverb, no inflection)."""
    return {f: cnt.get(f'{pfx}{spec}|{f}', 0) for f in FOLLOW}


def summarize(cnt):
    the = agg(cnt)
    r = {f'the_{f}': the[f] for f in FOLLOW}
    r['H_ev'] = the['pl_aux'] + the['pl_verb'] + the['who']
    r['A_ev'] = the['sg_aux'] + the['sg_verb']
    r['nominal'] = sum(the[f] for f in NOMINAL)
    r['attributive'] = the['att'] + the['att_nv']
    r['among'] = cnt.get('among', 0)
    r['of_the'] = cnt.get('of_the', 0)
    for sp in ('a', 'dem', 'poss'):
        d = agg(cnt, sp)
        r[f'{sp}_nominal'] = sum(d[f] for f in NOMINAL)
        r[f'{sp}_H_ev'] = d['pl_aux'] + d['pl_verb'] + d['who']
        r[f'{sp}_A_ev'] = d['sg_aux'] + d['sg_verb']
        r[f'{sp}_attributive'] = d['att'] + d['att_nv']
    for adv, nm in (('deg', 'deg'), ('cs', 'mostmore')):
        d = agg(cnt, 'the_' + adv)
        r[f'{nm}_nominal'] = sum(d[f] for f in NOMINAL)
        r[f'{nm}_H_ev'] = d['pl_aux'] + d['pl_verb'] + d['who']
        r[f'{nm}_A_ev'] = d['sg_aux'] + d['sg_verb']
    for inf in ('er', 'est'):
        d = agg(cnt, 'the', inf + ':')
        r[f'{inf}_nominal'] = sum(d[f] for f in NOMINAL)
        r[f'{inf}_H_ev'] = d['pl_aux'] + d['pl_verb'] + d['who']
        r[f'{inf}_A_ev'] = d['sg_aux'] + d['sg_verb']
        r[f'{inf}_tok'] = cnt.get(inf + ':tok', 0)
    r['anaph_H'] = cnt.get('the|anaph_H', 0)
    r['anaph_A'] = cnt.get('the|anaph_A', 0)
    r['Hc'] = r['H_ev'] - r['anaph_H']
    r['Ac'] = r['A_ev'] - r['anaph_A']
    r['comp_by_prep'] = collections.Counter()           # plain "the X P ... finite verb"
    for g in COMP_GROUPS:
        r['comp_by_prep_' + g] = collections.Counter()
    for k, v in cnt.items():
        parts = k.split('|')
        if len(parts) == 4 and parts[1] == 'comp':
            if parts[0] == 'the':
                r['comp_by_prep'][parts[2]] += v
            g = COMP_GROUP_OF.get(parts[0])
            if g:
                r['comp_by_prep_' + g][parts[2]] += v
    r['comp_the'] = sum(v for k, v in cnt.items() if k.startswith('the|comp|'))
    r['comp_the_to'] = sum(v for k, v in cnt.items() if k.startswith('the|comp|to|'))
    r['tok'] = cnt.get('tok', 0)
    r['prd'] = cnt.get('prd', 0)
    r['att_any'] = cnt.get('att_any', 0)
    return r


def merge(dicts):
    out = {}
    for d in dicts:
        for k, v in d.items():
            if isinstance(v, dict):
                out.setdefault(k, collections.Counter()).update(v)
            else:
                out[k] = out.get(k, 0) + v
    return out


def cmd_report(a):
    lex = json.load(open(a.lex))
    C = lex['cands']
    words = collections.Counter()
    cnt = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))  # corpus -> lemma -> Counter
    seen = collections.Counter()
    samples = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(a.counts, '*.json'))):
        d = json.load(open(f))
        corp = d['corpus']
        words[corp] += d['words']
        for lemma, v in d['counts'].items():
            cnt[corp][lemma].update(v)
        for k, n in d['seen'].items():
            seen[k] += n
        for k, v in d['samples'].items():
            samples[k].extend(v)
    print('words', dict(words))
    human_words = sum(words[c] for c in HUMAN)
    rows = []
    allc = set(C)
    for corp in cnt:
        allc |= set(cnt[corp])
    for lemma in sorted(allc):
        c = C.get(lemma)
        if c is None:
            src = 'unknown-un-adj' if lemma.startswith('un') and not lemma.endswith('ed') else 'unknown-ed'
            c = {'lemma': lemma, 'source': src, 'entries': [], 'types': [], 'erg_role': '', 'compkeys': [],
                 'noun_types': [], 'listed': [], 'er': False, 'sup': False}
        per = {corp: summarize(cnt[corp].get(lemma, {})) for corp in CORPORA}
        pooled = merge([per[corp] for corp in HUMAN])
        allc = merge([per[corp] for corp in HUMAN + ['news-llm']])
        rows.append((lemma, c, per, pooled, allc))
    rng = random.Random(118)
    out_rows = []
    for lemma, c, per, P, allc in rows:
        if c['source'].startswith(('participle', 'unknown')) and P['nominal'] + P['attributive'] + P['prd'] < a.min_part:
            continue
        cl, why = classify(P, c, a)
        cl_all, _ = classify(allc, c, a)
        flags = []
        if c['noun_types']:
            other = [t for t in c['noun_types'] if t not in ('n_-_c-pl-def_le', 'n_-_m-def_le')]
            if other:
                flags.append('noun-homograph')
        if c['listed']:
            flags.append('listed')
        if c['lemma'][:1].isupper():
            flags.append('capitalized')
        if lemma.endswith('ing'):
            flags.append('ing-form')
        if c.get('sup') or (c['source'] == 'adj' and re.search(r'(est|most|er)$', lemma)
                            and any(re.search(r'(sup|cmp)', t) for t in c['types'])):
            flags.append('cmp/sup-type')        # already covered by the ERG's aj_prt-* rules
        if lemma in FUNCLIKE:
            flags.append('function-like')
        # prepositions the adjective's ERG entries select (--COMPKEY), plus "to" for VP-complement types
        sel = {re.sub(r'^_(\w+?)_p_.*$', r'\1', k) for k in c['compkeys']}
        if any(re.search(r'(^aj_vp|_vp_|pp-vp|-vp_)', t) for t in c['types']):
            sel.add('to')
        comp_sel = sum(v for p_, v in P['comp_by_prep'].items() if p_ in sel)
        comp_groups = {g: sum(v for p_, v in P['comp_by_prep_' + g].items() if p_ in sel) for g in COMP_GROUPS}
        if P['a_nominal'] >= 5 and P['a_nominal'] >= 0.1 * P['nominal']:
            flags.append('a-X-nominal')
        if any('color' in t for t in c['types']):
            flags.append('color')
        role_usage = usage_role(P, a)
        r = {'lemma': lemma, 'source': c['source'], 'verb': c.get('verb', ''), 'entries': ' '.join(c['entries']),
             'types': ' '.join(c['types']), 'erg_role': c['erg_role'], 'usage_role': role_usage,
             'compkeys': ' '.join(c['compkeys']), 'noun_types': ' '.join(c['noun_types']),
             'listed': ' '.join(c['listed']), 'class': cl, 'class_with_llm_news': cl_all, 'why': why,
             'flags': ' '.join(flags), 'comp_selected_prep': comp_sel}
        for g in COMP_GROUPS:
            r['comp_sel_' + g] = comp_groups[g]
        for k in SUMMARY_KEYS:
            r[k] = P[k]
        r['H_pm'] = round(1e6 * P['H_ev'] / human_words, 4)
        r['A_pm'] = round(1e6 * P['A_ev'] / human_words, 4)
        r['nominal_pm'] = round(1e6 * P['nominal'] / human_words, 4)
        r['attributive_pm'] = round(1e6 * P['attributive'] / human_words, 4)
        r['tok_pm'] = round(1e6 * P['tok'] / human_words, 4)
        r['nominal_share'] = round(P['nominal'] / max(1, P['nominal'] + P['attributive']), 4)
        for corp in CORPORA:
            for k in ('nominal', 'H_ev', 'A_ev', 'attributive'):
                r[f'{corp}:{k}'] = per[corp][k]
            r[f'{corp}:nominal_pm'] = round(1e6 * per[corp]['nominal'] / max(1, words[corp]), 4)
        r['_rank'] = P['nominal']
        r['_samples'] = {}
        for b in ('H', 'A', 'N', 'prd', 'comp', 'a:N', 'a:H', 'a:A', 'adv:H', 'adv:A', 'adv:N', 'dem:H', 'dem:N',
                  'poss:H', 'poss:N', 'er:H', 'er:A', 'er:N', 'nv'):
            pool = []
            for corp in CORPORA:
                pool += [(corp, x) for x in samples.get(f'{lemma}|{b}|{corp}', [])]
            rng.shuffle(pool)
            r['_samples'][b] = pool[:3]
        out_rows.append(r)
    out_rows.sort(key=lambda r: -r['_rank'])
    os.makedirs(a.out, exist_ok=True)
    head = [k for k in out_rows[0] if not k.startswith('_')] + ['examples']
    with open(os.path.join(a.out, 'the-adjective-usage.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(head)
        hac = [r for r in out_rows if r['class'] in ('H', 'A', 'HA')]
        top = set(id(r) for r in hac[:a.sample_top])
        for r in out_rows:
            ex = ''
            if id(r) in top:
                b = 'H' if r['class'] == 'H' else 'A' if r['class'] == 'A' else None
                picks = []
                if b:
                    picks = r['_samples'][b][:2] + r['_samples']['N'][:1]
                else:
                    picks = r['_samples']['H'][:2] + r['_samples']['A'][:1]
                ex = ' || '.join(f'{c}: {x}' for c, x in picks)
            w.writerow([r[k] for k in head[:-1]] + [ex])
    with open(os.path.join(a.out, 'samples.jsonl'), 'w') as f:
        for r in out_rows:
            if r['nominal'] + r['a_nominal'] + r['poss_nominal'] + r['dem_nominal'] > 0:
                f.write(json.dumps({'lemma': r['lemma'], 'class': r['class'], 'samples': r['_samples']},
                                   ensure_ascii=False) + '\n')
    summary = build_summary(out_rows, words, human_words, lex, a)
    json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(summary['classes'], indent=1))


SUMMARY_KEYS = ['tok', 'att_any', 'prd', 'attributive', 'nominal', 'H_ev', 'A_ev', 'anaph_H', 'anaph_A', 'Hc', 'Ac'] + [f'the_{f}' for f in FOLLOW] + [
    'among', 'of_the', 'a_nominal', 'a_H_ev', 'a_A_ev', 'a_attributive', 'dem_nominal', 'dem_H_ev', 'dem_A_ev',
    'poss_nominal', 'poss_H_ev', 'poss_A_ev', 'deg_nominal', 'deg_H_ev', 'deg_A_ev', 'mostmore_nominal',
    'mostmore_H_ev', 'mostmore_A_ev', 'er_tok', 'er_nominal', 'er_H_ev', 'er_A_ev', 'est_tok', 'est_nominal',
    'est_H_ev', 'est_A_ev', 'comp_the', 'comp_the_to']


FUNCLIKE = {'only', 'very', 'more', 'less', 'like', 'otherwise', 'down', 'just', 'such', 'own', 'other', 'same',
            'most', 'least', 'much', 'several', 'enough', 'else', 'further', 'former', 'latter', 'following',
            'above', 'below', 'next', 'last', 'first', 'nuts', 'up', 'out', 'off', 'over', 'well', 'better', 'best',
            'worse', 'worst', 'foregoing', 'preceding', 'aforesaid', 'aforementioned', 'said', 'whole', 'rest'}


def classify(P, c, a):
    """H / A / HA / N / none / rare from pooled human-corpus counts. Thresholds are documented in README.md."""
    H, A, N, att = P['Hc'], P['Ac'], P['nominal'], P['attributive']
    ev = H + A
    if P['tok'] < a.min_tokens:
        return 'rare', f"{P['tok']} tokens"
    h = H >= a.min_ev and H >= a.min_share * ev
    s = A >= a.min_ev and A >= a.min_share * ev
    ing = c['source'] == 'participle-prp' or c['lemma'].endswith('ing')
    if ing:
        s = False                      # singular agreement after "the X-ing" is the gerund / -ing noun
    why = f'H {H}, A {A}, nominal {N}, attributive {att}'
    if h and s:
        return 'HA', why
    if h:
        return 'H', why
    if s:
        return 'A', why
    if N >= a.min_nom and N >= a.nom_share * (N + att):
        if ing:
            return 'none', why + ' (nominal uses of -ing forms are mostly gerunds)'
        return 'N', why
    return 'none', why


def usage_role(P, a):
    att, prd = P['att_any'], P['prd']
    if att + prd < a.min_tokens:
        return 'rare'
    if prd < a.role_share * (att + prd):
        return 'att'
    if att < a.role_share * (att + prd):
        return 'prd'
    return 'both'


def build_summary(rows, words, human_words, lex, a):
    S = {'words': dict(words), 'human_words': human_words,
         'thresholds': {'min_ev': a.min_ev, 'min_share': a.min_share, 'min_tokens': a.min_tokens,
                        'min_part': a.min_part, 'role_share': a.role_share}}
    def dist(sel, key='class'):
        return dict(collections.Counter(r[key] for r in sel))
    by_src = collections.defaultdict(list)
    for r in rows:
        by_src[r['source']].append(r)
    S['classes'] = {src: dist(v) for src, v in sorted(by_src.items())}
    S['classes_with_llm_news'] = {src: dist(v, 'class_with_llm_news') for src, v in sorted(by_src.items())}
    adj = by_src['adj']
    S['adj_by_erg_role'] = {role: dist([r for r in adj if r['erg_role'] == role]) for role in ('att', 'prd', 'both')}
    S['adj_by_usage_role'] = {role: dist([r for r in adj if r['usage_role'] == role]) for role in ('att', 'prd', 'both', 'rare')}
    listed = [r for r in rows if r['listed']]
    S['listed'] = {'n': len(listed),
                   'n_-_c-pl-def_le': dist([r for r in listed if 'c-pl-def' in r['listed']]),
                   'n_-_m-def_le': dist([r for r in listed if 'm-def' in r['listed']])}
    def brief(r):
        return {'lemma': r['lemma'], 'class': r['class'], 'H': r['H_ev'], 'A': r['A_ev'], 'nominal': r['nominal'],
                'attributive': r['attributive'], 'flags': r['flags'], 'listed': r['listed'], 'source': r['source']}
    hac = [r for r in rows if r['class'] in ('H', 'A', 'HA')]
    S['top_unlisted'] = [brief(r) for r in sorted([r for r in hac if not r['listed'] and 'noun-homograph' not in r['flags']],
                                                  key=lambda r: -(r['H_ev'] + r['A_ev']))[:60]]
    S['top_unlisted_noun_homographs'] = [brief(r) for r in sorted([r for r in hac if not r['listed'] and 'noun-homograph' in r['flags']],
                                                                  key=lambda r: -(r['H_ev'] + r['A_ev']))[:30]]
    S['listed_rows'] = [brief(r) for r in sorted(listed, key=lambda r: r['lemma'])]
    S['multiword_listed'] = [l for l in lex['listed'] if l['multiword']]

    # attributive-only / predicative-only groups (Arnold & Spencer 2015 vs. empty-noun analyses)
    NOMC = ('H', 'A', 'HA', 'N')

    def clean(r):
        return not any(f in r['flags'] for f in ('noun-homograph', 'function-like', 'color', 'ing-form'))

    def group(sel):
        sel = [r for r in sel if r['class'] != 'rare']
        nom = sum(r['nominal'] for r in sel)
        att = sum(r['attributive'] for r in sel)
        hits = [r for r in sel if r['class'] in NOMC]
        return {'lemmas_not_rare': len(sel), 'with_nominal_class': len(hits),
                'share_with_nominal_class': round(len(hits) / max(1, len(sel)), 4),
                'pooled_nominal': nom, 'pooled_attributive_the': att,
                'pooled_nominal_per_100_attributive': round(100 * nom / max(1, att), 3),
                'pooled_prd': sum(r['prd'] for r in sel), 'pooled_att_any': sum(r['att_any'] for r in sel),
                'top_nominal': [f"{r['lemma']} ({r['nominal']}/{r['attributive']}, {r['class']})" for r in
                                sorted(sel, key=lambda r: -r['nominal'])[:15]]}
    adjc = [r for r in rows if r['source'] == 'adj' and clean(r)]
    S['roles'] = {'erg_role': {g: group([r for r in adjc if r['erg_role'] == g]) for g in ('att', 'prd', 'both')},
                  'usage_role': {g: group([r for r in adjc if r['usage_role'] == g]) for g in ('att', 'prd', 'both')}}
    # special contexts: degree adverb, more/most, -er/-est, possessive, demonstrative, AP complement
    special = {}
    for k in ('deg_nominal', 'mostmore_nominal', 'er_nominal', 'est_nominal', 'poss_nominal', 'dem_nominal',
              'comp_the', 'comp_selected_prep', 'a_nominal') + tuple('comp_sel_' + g for g in COMP_GROUPS):
        sel = sorted([r for r in rows if r[k] > 0 and clean(r)], key=lambda r: -r[k])
        special[k] = {'tokens_clean_lemmas': sum(r[k] for r in sel), 'lemmas_clean': len(sel),
                      'tokens_all_lemmas': sum(r[k] for r in rows),
                      'top_clean': [f"{r['lemma']} {r[k]}" for r in sel[:30]]}
    # productivity: human news vs LLM news vs books vs Wikipedia, clean lemmas with a nominal class
    prod = {}
    nomrows = [r for r in rows if r['class'] in NOMC and clean(r)]
    for corp in CORPORA:
        n = sum(r[f'{corp}:nominal'] for r in nomrows)
        att = sum(r[f'{corp}:attributive'] for r in nomrows)
        types = sum(1 for r in rows if clean(r) and r[f'{corp}:nominal'] > 0)
        prod[corp] = {'words': words[corp], 'nominal_tokens': n, 'nominal_per_million': round(1e6 * n / max(1, words[corp]), 2),
                      'nominal_per_100_attributive': round(100 * n / max(1, att), 2),
                      'lemmas_with_any_nominal_use': types}
    S['productivity'] = prod
    S['special_contexts'] = special
    return S


# ---------------------------------------------------------------- overgeneration sample

def cmd_overgen(a):
    """Sample attributive "the ADJ N" (ADJ any ERG adjective lemma, N an ERG noun) from dev gold trees and human
    news; for each, test whether N is also a finite verb form and whether the next word could continue a VP, i.e.
    whether a positive-adjective rule would make "[the ADJ] [N ...]" (subject + VP) locally possible."""
    lex = json.load(open(a.lex))
    rows = list(csv.DictReader(open(a.csv)))
    cls = {r['lemma']: r['class'] for r in rows}
    adjs = {l for l, c in lex['cands'].items() if c['source'] == 'adj'}
    vbase, v3, vpast = set(lex['verb_base']), set(lex['verb_3sg']), set(lex['verb_past'])
    noun, npl = set(lex['noun']), set(lex['noun_pl'])
    rng = random.Random(a.seed)
    dev, news = [], []
    for line in open(a.dev):
        r = json.loads(line)
        T = r['tokens']
        for i in range(len(T) - 2):
            if T[i]['form'].lower() == 'the' and T[i + 1]['form'] in adjs and T[i + 1]['lextype'].startswith('aj_') \
                    and T[i + 2]['lextype'].startswith('n_') and T[i + 2]['form'][:1].islower():
                dev.append(('dev', r['id'], [t['form'] for t in T], i))
    for p in a.news:
        for n_, line in enumerate(open(p, encoding='utf-8')):
            toks = TOK.findall(line.strip())
            for i in range(len(toks) - 2):
                if toks[i].lower() == 'the' and toks[i + 1] in adjs:
                    n = toks[i + 2]
                    if n.islower() and (n in noun or n in npl) and n not in FUNC:
                        news.append(('news', f'{os.path.basename(p)}:{n_ + 1}', toks, i))
    print('candidates: dev', len(dev), 'news', len(news))
    sel = rng.sample(dev, min(a.n // 2, len(dev)))
    sel += rng.sample(news, a.n - len(sel))
    out = []
    stats = collections.Counter()
    for src, iid, toks, i in sel:
        adj, n = toks[i + 1], toks[i + 2].lower()
        nxt = toks[i + 3].lower() if i + 3 < len(toks) else '<end>'
        c = cls.get(adj, '')
        fin = n in vbase or n in v3 or n in vpast
        vp = fin and (nxt in VPSTART or nxt in noun or nxt in npl or nxt == '<end>' or nxt in lex['adv'])
        ha = c in ('H', 'A', 'HA')
        for grp in ('all', 'HA') if ha else ('all',):
            stats[f'{src}:{grp}:n'] += 1
            stats[f'{src}:{grp}:N_is_finite_verb'] += fin
            stats[f'{src}:{grp}:then_vp_start'] += vp
        out.append({'source': src, 'id': iid, 'adj': adj, 'class': c, 'noun': n, 'next': nxt,
                    'N_is_finite_verb': int(fin), 'then_vp_start': int(vp), 'sentence': ' '.join(toks)})
    with open(a.out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    # corpus-wide rate of noun/verb-ambiguous words right after "the ADJ" is in the main counts (the_att_nv)
    json.dump(dict(sorted(stats.items())), open(a.out.replace('.csv', '.json'), 'w'), indent=1)
    print(dict(sorted(stats.items())))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd')
    p = sub.add_parser('lexicon')
    p.add_argument('--lexicon', nargs='+', required=True)
    p.add_argument('--lextypes', nargs='+', required=True)
    p.add_argument('--irregs', nargs='+', required=True)
    p.add_argument('--out', required=True)
    p = sub.add_parser('texts')
    p.add_argument('--news')
    p.add_argument('--redwoods')
    p.add_argument('--parquet', nargs='*')
    p.add_argument('--out', required=True)
    p = sub.add_parser('count')
    p.add_argument('--lex', required=True)
    p.add_argument('--input', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--workers', type=int, default=16)
    p.add_argument('--shards', type=int, default=14)
    p.add_argument('--seed', type=int, default=118)
    p = sub.add_parser('report')
    p.add_argument('--lex', required=True)
    p.add_argument('--counts', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--min-ev', type=int, default=5)
    p.add_argument('--min-share', type=float, default=0.25)
    p.add_argument('--min-tokens', type=int, default=20)
    p.add_argument('--min-nom', type=int, default=10)
    p.add_argument('--nom-share', type=float, default=0.05)
    p.add_argument('--min-part', type=int, default=5)
    p.add_argument('--role-share', type=float, default=0.05)
    p.add_argument('--sample-top', type=int, default=300)
    p = sub.add_parser('overgen')
    p.add_argument('--lex', required=True)
    p.add_argument('--csv', required=True)
    p.add_argument('--dev', required=True)
    p.add_argument('--news', nargs='+', required=True)
    p.add_argument('--n', type=int, default=200)
    p.add_argument('--seed', type=int, default=118)
    p.add_argument('--out', required=True)
    a = ap.parse_args()
    {'lexicon': cmd_lexicon, 'texts': cmd_texts, 'count': cmd_count, 'report': cmd_report,
     'overgen': cmd_overgen}[a.cmd](a)


if __name__ == '__main__':
    main()

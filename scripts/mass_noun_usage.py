#!/usr/bin/env python3
"""O118 family B: how ERG mass-only nouns are used in raw English text.

For every noun entry whose ERG type is mass-only (n_-_m_le and the other n_*_m*_le types)
and, for comparison, every mass-or-count entry (n_*_mc*_le), count in raw text:

  singular uses by determiner slot (a/an, one/each/every/another, definite, quantifier, none),
  "a/an" uses split by modification (0 or 1-3 prenominal modifiers) and by what follows the noun
  (nothing licensing, to+verb, for, of, that, in, with, about, between, other preposition),
  plural uses (regular -s/-es/-ies, plus the ERG's irregular plurals), with a nominal-context
  subcount for plurals that are also 3sg verb forms.

No POS tagger is installed (no spacy, nltk or stanza in .venv), so word classes come from the
ERG lexicon: aj_ entries are adjectives, av_ adverbs, v_ verbs, n_ nouns; -ed/-ing forms of
verbs, -er/-est forms of adjectives, -ly adverbs and hyphenated words are modifiers too.

Subcommands:
  lexicon   ERG lexicon -> lex.json (targets, word classes)                       [kesha, light]
  texts     news (2025-tiered skeleton items) and Redwoods gold items -> .txt     [kesha, light]
  count     stream corpora, count, sample contexts (parallel, niced)              [mortimer]
  report    merge shard counts, classify, write CSV / JSON                        [anywhere]

The parquet files are untrusted data: they are only read as text.
"""
import argparse
import collections
import csv
import glob
import gzip
import json
import math
import os
import random
import re
import sys

TOK = re.compile(r"\w+(?:[-'’]\w+)*|[^\w\s]")
SENT_START = {'.', '!', '?', '"', '“', ':', ';', '—'}
PREFIXES = ('un', 'non-', 'non', 'in', 'im', 'il', 'ir', 'dis', 'over', 'under', 'semi', 'anti', 'super', 'ultra',
            'hyper', 'counter', 'mis', 're', 'pre', 'post', 'self-', 'well-', 'ill-')
ADJ_SUFFIXES = ('ous', 'ful', 'ive', 'able', 'ible', 'less', 'ical', 'ic', 'al', 'ary', 'ish', 'ent', 'ant', 'esque')
WH = {'which', 'what', 'whatever', 'whichever', 'that', 'whose'}     # "the art which calms the passions"
ABBREV = {'mr', 'mrs', 'ms', 'dr', 'st', 'prof', 'gen', 'col', 'capt', 'lt', 'sen', 'rep', 'gov', 'jr', 'sr', 'no', 'vol', 'fig', 'p', 'pp', 'cf', 'vs', 'rev', 'hon', 'messrs', 'mt', 'ft'}

INDEF = {'a', 'an'}
COUNTDET = {'one', 'each', 'every', 'another', 'either', 'neither'}
DEF = {'the', 'this', 'that', 'these', 'those', 'my', 'your', 'his', 'her', 'its', 'our', 'their', 'whose',
       'which', 'what', 'whatever', 'whichever'}
QUANT = {'some', 'any', 'no', 'much', 'more', 'most', 'less', 'least', 'little', 'enough', 'all', 'such',
         'many', 'several', 'few', 'fewer', 'various', 'numerous', 'both', 'plenty', 'lots', 'two', 'three',
         'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'twelve', 'twenty', 'hundred', 'thousand',
         'hundreds', 'thousands', 'millions', 'dozens', 'other', 'same', 'certain'}
PRONOUNS = {'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'us', 'them', 'who', 'whom', 'myself',
            'yourself', 'himself', 'herself', 'itself', 'ourselves', 'themselves', 'there', 'here', 'something',
            'anything', 'nothing', 'everything', 'someone', 'anyone', 'everyone', 'nobody', 'somebody'}
AUX = {'is', 'was', 'were', 'are', 'am', 'be', 'been', 'being', 'has', 'have', 'had', 'having', 'do', 'does',
       'did', 'will', 'would', 'shall', 'should', 'can', 'could', 'may', 'might', 'must', 'not', "n't", 'to',
       "'s", "'re", "'ve", "'d", "'ll", "'m"}
COPULA = {'is', 'was', 'were', 'are', 'am', 'be', 'been', 'being', 'remain', 'remains', 'remained', 'seem',
          'seems', 'seemed', 'stay', 'stayed', 'stays', 'become', 'became', 'becomes', 'look', 'looked',
          'looks', 'appear', 'appeared', 'appears', 'feel', 'felt', 'feels', 'keep', 'kept', 'grew', 'grow',
          'how', 'so', 'too', 'as', 'very'}
VERBCTX = {'to', 'will', 'would', 'shall', 'should', 'can', 'could', 'may', 'might', 'must', 'do', 'does',
           'did', 'not', "n't", 'i', 'you', 'we', 'they', 'please', 'cannot', "can't", "won't", "don't", "didn't"}
OBJSTART = {'the', 'a', 'an', 'his', 'her', 'their', 'its', 'my', 'your', 'our', 'them', 'him', 'me', 'us', 'it',
            'this', 'these', 'those', 'down', 'herself', 'himself', 'themselves', 'myself', 'yourself', 'itself'}
PREPS = {'of', 'for', 'to', 'in', 'with', 'about', 'between', 'on', 'over', 'toward', 'towards', 'against', 'from',
         'among', 'amongst', 'at', 'into', 'within', 'across', 'behind', 'around', 'under', 'by', 'as', 'like',
         'than', 'upon', 'beyond', 'throughout', 'through', 'during', 'after', 'before', 'since', 'until',
         'despite', 'without', 'amid', 'amidst', 'onto', 'regarding', 'concerning', 'among', 'along', 'via',
         'versus', 'per', 'beneath', 'above', 'below', 'near', 'inside', 'outside', 'unto', 'till'}
COMP_KEYS = ['to-V', 'for', 'of', 'that', 'in', 'with', 'about', 'between']
FOLLOW_KEYS = ['none'] + COMP_KEYS + ['prep-other']
CONJ = {'and', 'or', 'but', 'nor', ','}
DEGREE_NONADJ = {'more', 'most', 'less', 'least'}           # modifiers only when not next to the noun
FUNC = INDEF | COUNTDET | DEF | QUANT | PRONOUNS | AUX | PREPS | CONJ | {
    'if', 'when', 'while', 'because', 'although', 'though', 'where', 'why', 'whether', 'so', 'then', 'also',
    'just', 'even', 'only', 'yet', 'still', 'too', 'not', 'nor', 'neither', 'either', 'own', 'quite', 'rather',
    'such', 'what', 'how'}
FUNC.discard('own')


def unesc(s):
    return s.replace('\\s', '@').replace('\\n', ' ').replace('\\\\', '\\')


# ---------------------------------------------------------------- lexicon

ENTRY = re.compile(r'^([^\s;]+) := ([^\s&]+)\s*&?\s*\[\s*(?:DIALECT\s+\w+\s*,\s*)?ORTH\s*<\s*([^>]*)>', re.M)


def is_mass_only(t):
    parts = t.split('_')
    return t.startswith('n_') and len(parts) >= 3 and re.match(r'm($|-)', parts[2]) is not None


def is_mass_count(t):
    parts = t.split('_')
    return t.startswith('n_') and len(parts) >= 3 and re.match(r'mc($|-)', parts[2]) is not None


def cmd_lexicon(a):
    entries = []
    for f in a.lexicon:
        txt = open(f, encoding='utf-8').read()
        for m in ENTRY.finditer(txt):
            orths = re.findall(r'"([^"]*)"', m.group(3))
            entries.append({'entry': m.group(1), 'type': m.group(2), 'orth': orths, 'file': os.path.basename(f)})
    cls = collections.defaultdict(set)
    noun_types = collections.defaultdict(set)    # one-token lowercase orth -> noun types
    for e in entries:
        if len(e['orth']) != 1:
            continue
        w = e['orth'][0]
        t = e['type']
        if ' ' in w:
            continue
        lw = w.lower()
        if t.startswith('aj_'):
            cls['adj'].add(lw)
            if re.search(r'(card|crd|ord|num)', t):
                cls['num'].add(lw)
        elif t.startswith('av_'):
            cls['adv'].add(lw)
        elif t.startswith('v_'):
            cls['verb'].add(lw)
        elif t.startswith('n_'):
            cls['noun'].add(lw)
            noun_types[lw].add(t)
    irr = collections.defaultdict(set)
    vforms = set()
    for f in a.irregs:
        for line in open(f, encoding='utf-8'):
            p = line.split()
            if len(p) != 3 or p[0].startswith(';'):
                continue
            form, rule, stem = p
            if rule.startswith('N_PL-IRREG'):
                irr[stem.lower()].add(form.lower())
            elif rule.startswith(('V_PSP', 'V_PAS', 'V_PST', 'V_PRP')):
                vforms.add(form.lower())
    targets = []
    for e in entries:
        t = e['type']
        if not (is_mass_only(t) or is_mass_count(t)) or 'meas' in t:
            continue
        orth = ' '.join(e['orth'])
        toks = [x for x in TOK.findall(orth)]
        targets.append({'entry': e['entry'], 'type': t, 'lemma': orth, 'toks': toks, 'file': e['file'],
                        'group': 'mass' if is_mass_only(t) else 'mc'})
    by_lemma = collections.defaultdict(list)
    for e in entries:
        if e['type'].startswith('n_'):
            by_lemma[' '.join(e['orth']).lower()].append(f"{e['entry']}:{e['type']}")
    for t in targets:
        t['noun_entries'] = sorted(by_lemma[t['lemma'].lower()])
        last = t['toks'][-1].lower()
        t['verb_homograph'] = last in cls['verb']
        t['adj_homograph'] = last in cls['adj']
        t['irregular_plurals'] = sorted(irr.get(last, []))
    out = {'targets': targets, 'classes': {k: sorted(v) for k, v in cls.items()}, 'verb_forms': sorted(vforms),
           'noun_types': {k: sorted(v) for k, v in noun_types.items()}}
    json.dump(out, open(a.out, 'w'), ensure_ascii=False)
    c = collections.Counter(t['type'] for t in targets)
    print(len(targets), 'targets;', c.most_common(8), {k: len(v) for k, v in cls.items()})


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
    root = a.news
    corpora = sorted(os.listdir(os.path.join(root, 'short')))
    for c in corpora:
        seen, n = set(), 0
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
                        n += 1
        print(c, len(files), 'profiles', n, 'sentences')
    seen = set()
    with open(os.path.join(a.out, 'redwoods--gold.txt'), 'w') as o:
        for f in sorted(glob.glob(os.path.join(a.redwoods, '*', 'item*'))):
            if not re.search(r'/item(\.gz)?$', f):
                continue
            for s in read_items(f):
                if s and s not in seen:
                    seen.add(s)
                    o.write(s.replace('\n', ' ') + '\n')
    print('redwoods', len(seen))


# ---------------------------------------------------------------- counting

class Counter:
    def __init__(self, lex, seed):
        self.T = lex['targets']
        C = {k: set(v) for k, v in lex['classes'].items()}
        self.adj, self.adv, self.verb, self.noun, self.num = C['adj'], C['adv'], C['verb'], C['noun'], C['num']
        self.vforms = set(lex['verb_forms'])
        self.verb_adj = self.verb | self.adj
        self.rng = random.Random(seed)
        # last token (surface key) -> list of (target index, plural?)
        self.index = collections.defaultdict(list)
        for i, t in enumerate(self.T):
            toks = t['toks']
            last = toks[-1]
            self.index[last].append((i, False))
            pls = set(t['irregular_plurals'])
            pls.add(self.plural(last))
            for p in pls:
                if p != last:
                    self.index[p].append((i, True))
        self.counts = collections.defaultdict(collections.Counter)
        self.samples = collections.defaultdict(list)     # (i, cat) -> list
        self.seen = collections.Counter()                # (i, cat) -> n for reservoir
        self.words = 0
        self.lines = 0

    @staticmethod
    def plural(w):
        lw = w
        if re.search(r'(s|x|z|ch|sh)$', lw):
            return lw + 'es'
        if re.search(r'[^aeiou]y$', lw):
            return lw[:-1] + 'ies'
        return lw + 's'

    def stem_in(self, w, S, sufs):
        for suf in sufs:
            if w.endswith(suf) and len(w) > len(suf) + 2:
                b = w[:-len(suf)]
                cands = {b, b + 'e'}
                if len(b) > 2 and b[-1] == b[-2]:
                    cands.add(b[:-1])
                if b.endswith('i'):
                    cands.add(b[:-1] + 'y')
                if cands & S:
                    return True
        return False

    def is_verb_base(self, w):
        return w in self.verb and w not in FUNC

    def unprefixed(self, w):
        """w and w minus a productive prefix ("unusual" is derived by a rule, not listed)."""
        out = [w]
        for p in PREFIXES:
            if w.startswith(p) and len(w) - len(p) >= 3:
                out.append(w[len(p):])
        return out

    def is_participle(self, w):
        if not w.endswith(('ed', 'ing', 'en', 'wn', 'ne', 'pt', 'lt')) and w not in self.vforms:
            return False
        for x in self.unprefixed(w):
            if x in self.vforms or (x.endswith(('ed', 'ing')) and self.stem_in(x, self.verb_adj, ('ed', 'ing', 'd'))):
                return True
        return False

    def is_adj(self, w):
        for x in self.unprefixed(w):
            if x in self.adj or self.stem_in(x, self.adj, ('er', 'est', 'r', 'st')):
                return True
        # not in the lexicon at all, adjectival suffix ("geopolitical", "unprecedented" are listed or derived)
        return (w not in self.noun and w not in self.verb and w not in self.adv and len(w) > 5
                and w.endswith(ADJ_SUFFIXES))

    def is_adv(self, w):
        return w in self.adv or (w.endswith('ly') and len(w) > 4 and (w[:-2] in self.adj or w[:-2] + 'le' in self.adj
                                                                      or w[:-3] + 'y' in self.adj or w[:-1] + 'e' in self.adj))

    def is_noun(self, w):
        if w in FUNC:
            return False
        if w in self.noun:
            return True
        return w.endswith('s') and (w[:-1] in self.noun or (w.endswith('es') and w[:-2] in self.noun)
                                    or (w.endswith('ies') and w[:-3] + 'y' in self.noun))

    def mod_class(self, w, adjacent, allow_noun):
        """'adj' etc. if w can be a prenominal modifier, else None."""
        if not w or not (w[0].isalnum()):
            return None
        if w in DEGREE_NONADJ:
            return None if adjacent else 'adv'
        if w in FUNC:
            return None
        if w.isdigit() or re.fullmatch(r'\d[\d.,]*%?', w) or w in self.num:
            return 'num'
        if "'" in w or '’' in w:
            return None
        if self.is_adj(w):
            return 'adj'
        if self.is_adv(w):
            return 'adv'
        if self.is_participle(w):
            return 'part'
        if '-' in w and re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)+', w):
            return 'hyph'
        if adjacent and allow_noun and self.is_noun(w):
            return 'noun'
        if w.isalpha() and len(w) > 6 and w not in self.noun and w not in self.verb:
            if w.endswith('ly'):
                return 'adv'                         # "uncharacteristically", not in the lexicon
            if w.endswith('ed'):
                return 'part'                        # "reinvigorated"
        return None

    def follow(self, low, j):
        """Category of what follows the noun at token j."""
        if j >= len(low):
            return 'end'
        w = low[j]
        if w == 'to':
            n = low[j + 1] if j + 1 < len(low) else ''
            return 'to-V' if self.is_verb_base(n) and n not in DEF and n not in INDEF else 'prep-other'
        if w in COMP_KEYS:
            return w
        if w in PREPS:
            return 'prep-other'
        if w in CONJ:
            return 'coord'
        if not w[0].isalnum():
            return 'punct'
        if self.is_noun(w) and not self.is_verb_base(w) and w not in self.adv:
            return 'prenom'
        if self.is_noun(w):
            return 'prenom?'
        if (w.isalpha() and w not in FUNC and w not in self.verb and w not in self.adj and w not in self.adv
                and w not in self.vforms and not self.is_participle(w) and not self.stem_in(w, self.verb, ('s', 'es'))):
            return 'prenom?'                       # word unknown to the ERG lexicon: most are nouns ("a garbage scow")
        if '-' in w or (self.is_adj(w) and w not in self.verb and w not in self.vforms):
            return 'prenom?'                       # "a mahogany glass-fronted bookcase", "a calm matter-of-fact style"
        if self.is_participle(w) and j + 1 < len(low) and self.is_noun(low[j + 1]):
            return 'prenom?'                       # "a mahogany dining table"
        return 'other'

    def sample(self, i, cat, corpus, text, s, e):
        key = (i, cat, corpus)
        self.seen[key] += 1
        n = self.seen[key]
        ctx = (text[max(0, s - 90):s] + '[[' + text[s:e] + ']]' + text[e:e + 90]).replace('\n', ' ')
        L = self.samples[key]
        if len(L) < 6:
            L.append(ctx)
        else:
            r = self.rng.randrange(n)
            if r < 6:
                L[r] = ctx

    def process(self, text, corpus):
        spans = [(m.group(0), m.start(), m.end()) for m in TOK.finditer(text)]
        if not spans:
            return
        self.lines += 1
        toks = [x[0] for x in spans]
        low = [x.lower() for x in toks]
        self.words += sum(1 for x in toks if x[0].isalpha())
        for k, tok in enumerate(toks):
            cands = self.index.get(tok)
            init = k == 0 or (toks[k - 1] in SENT_START and not (toks[k - 1] == '.' and k >= 2 and low[k - 2] in ABBREV))
            if tok[0].isupper() and init:
                c2 = self.index.get(tok.lower())
                if c2:
                    cands = (cands or []) + c2
            if not cands:
                continue
            for i, plural in cands:
                t = self.T[i]
                n = len(t['toks'])
                if n > 1:
                    first = k - n + 1
                    if first < 0 or [x.lower() for x in toks[first:k]] != [x.lower() for x in t['toks'][:-1]]:
                        continue
                else:
                    first = k
                self.count(i, t, plural, first, k, low, corpus, text, spans)

    def count(self, i, t, plural, first, k, low, corpus, text, spans):
        C = self.counts[(i, corpus)]
        fol = self.follow(low, k + 1)
        C['pl' if plural else 'sg'] += 1
        if fol in ('prenom', 'prenom?'):
            C[('pl' if plural else 'sg') + '_prenom'] += 1
            return
        # walk back over up to 3 modifiers
        j, mods = first - 1, []
        allow_noun = not t['verb_homograph']          # "a player might", "the company calms"
        while j >= 0 and len(mods) < 3:
            if spans[j][0][:1].isupper() and not (j == 0 or spans[j - 1][0] in SENT_START):
                break                                  # a name ("Tony menacingly refuses")
            mc = self.mod_class(low[j], adjacent=(j == first - 1), allow_noun=allow_noun)
            if not mc:
                break
            mods.append(mc)
            j -= 1
        slot = low[j] if j >= 0 else '<s>'
        if j >= 0 and spans[j][0] in ('A', 'An') and not (j == 0 or spans[j - 1][0] in SENT_START):
            slot = '<A>'                           # "FANS 1/A equipment", "an A grade"
        if slot.endswith(("'s", "’s", "s'")) and slot not in ("it's", "that's", "what's", "there's", "here's", "let's", "he's", "she's"):
            scat = 'def'
        elif slot in INDEF:
            scat = 'indef'
        elif slot in COUNTDET:
            scat = 'countdet'
        elif slot in DEF:
            scat = 'def'
        elif slot in QUANT:
            scat = 'quant'
        else:
            scat = 'none'
        s, e = spans[first][1], spans[k][2]
        if plural:
            p = low[first - 1] if first >= 1 else ''
            pure_adj = (p in self.adj and p not in self.noun and p not in self.verb and p not in self.adv
                        and p not in FUNC and not spans[first - 1][0][:1].isupper()) if p else False
            # immediately preceding word only: "the superstitious man refuses" walks back over "man" (an ERG adverb)
            p2 = low[first - 2] if first >= 2 else ''
            nominal = (((p in DEF or p in QUANT) and p not in WH) or (p in PREPS and p != 'to') or pure_adj
                       or (bool(p) and self.is_adj(p) and ((p2 in DEF or p2 in QUANT or p2 in PREPS) and p2 not in WH
                                                           and p2 != 'to'))
                       or (bool(p) and (p.isdigit() or p in self.num))
                       or (p.endswith(("'s", "’s", "s'")) and p not in ("it's", "that's", "he's", "she's", "there's")))
            C['pl_head'] += 1
            if nominal:
                C['pl_nominal'] += 1
            self.sample(i, 'plural' if nominal or not t['verb_homograph'] else 'plural?', corpus, text, s, e)
            return
        C['sg_head'] += 1
        if scat == 'indef':
            m = 'mod' if mods else 'unmod'
            fk = fol if fol in COMP_KEYS else ('prep-other' if fol == 'prep-other' else 'none')
            C[f'a_{m}_{fk}'] += 1
            if fk == 'none':
                C[f'a_{m}_none_coord' if fol == 'coord' else f'a_{m}_none_noncoord'] += 1
            if m == 'mod':
                for x in set(mods):
                    C[f'a_mod_{x}'] += 1
            cat = ('a_mod' if mods else 'a') + ('_comp' if fk in COMP_KEYS else '_coord' if fol == 'coord' else '')
            self.sample(i, cat, corpus, text, spans[j][1], e)
            return
        if scat == 'countdet':
            C['countdet'] += 1
            self.sample(i, 'countdet', corpus, text, spans[j][1], e)
            return
        # mass / bare candidates; drop verbal and adjectival uses of homographs
        nxt = low[k + 1] if k + 1 < len(low) else ''
        prev = low[first - 1] if first >= 1 else ''
        if t['verb_homograph'] and not mods and (prev in VERBCTX or nxt in OBJSTART):
            C['sg_verbal'] += 1
            return
        if t['adj_homograph'] and (slot in COPULA or prev in COPULA):
            C['sg_adjectival'] += 1
            return
        C['mass'] += 1
        C[f'mass_{scat}'] += 1


def iter_parquet(path, source, shard, nshards):
    import pyarrow.parquet as pq
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from rawtext import paragraphs
    pf = pq.ParquetFile(path)
    for b, batch in enumerate(pf.iter_batches(batch_size=20, columns=['text'])):
        if b % nshards != shard:
            continue
        for row in batch.to_pylist():
            for par in paragraphs(row.get('text') or '', source):
                yield par


def cmd_flatten(a):
    """Parquet -> one paragraph per line on stdout (pyarrow is not installed on mortimer)."""
    for text in iter_parquet(a.parquet, a.source, 0, 1):
        sys.stdout.write(text.replace('\n', ' ') + '\n')


def iter_lines(path, shard, nshards):
    op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt', encoding='utf-8', errors='replace') as f:
        for n, l in enumerate(f):
            if n % nshards == shard:
                yield l.rstrip('\n')


def run_task(args):
    lexpath, task, outdir, seed = args
    lex = json.load(open(lexpath))
    corpus, path, shard, nshards = task
    c = Counter(lex, seed + shard)
    if path.endswith('.parquet'):
        it = iter_parquet(path, corpus, shard, nshards)
    else:
        it = iter_lines(path, shard, nshards)
    for text in it:
        c.process(text, corpus)
    out = {'corpus': corpus, 'path': path, 'shard': shard, 'words': c.words, 'lines': c.lines,
           'counts': {f'{i}|{corp}': dict(v) for (i, corp), v in c.counts.items()},
           'seen': {f'{i}|{cat}|{corp}': n for (i, cat, corp), n in c.seen.items()},
           'samples': {f'{i}|{cat}|{corp}': v for (i, cat, corp), v in c.samples.items()}}
    name = f'{corpus}--{os.path.basename(path)}--{shard}.json'
    json.dump(out, open(os.path.join(outdir, name), 'w'), ensure_ascii=False)
    return name, c.words


def cmd_count(a):
    import multiprocessing as mp
    os.makedirs(a.out, exist_ok=True)
    tasks = []
    for p in sorted(glob.glob(os.path.join(a.input, '*.txt'))):
        corpus = os.path.basename(p).split('--')[0]
        tasks.append((corpus, p, 0, 1))
    for source in ('gutenberg', 'wikipedia'):
        for p in sorted(glob.glob(os.path.join(a.input, source, '*.parquet')) + glob.glob(os.path.join(a.input, source, '*.txt.gz'))):
            for s in range(a.shards):
                tasks.append((source, p, s, a.shards))
    # biggest first
    tasks.sort(key=lambda t: -os.path.getsize(t[1]) / t[3])
    with mp.Pool(a.workers) as pool:
        for name, w in pool.imap_unordered(run_task, [(a.lex, t, a.out, a.seed) for t in tasks]):
            print(name, w, flush=True)


# ---------------------------------------------------------------- report

CORPORA = ['news-human', 'news-llm', 'gutenberg', 'wikipedia', 'redwoods']
CONTROLS = ['information', 'equipment', 'furniture', 'advice', 'luggage', 'homework', 'machinery', 'jewelry',
            'clothing', 'software', 'merchandise', 'garbage', 'mud', 'rice', 'sand', 'flour', 'wheat', 'oxygen',
            'electricity', 'pollution', 'traffic', 'baggage', 'cattle', 'gasoline', 'vinegar']
MIN_TOTAL = 30


def classify(r):
    """Thresholds; see README."""
    tot = r['total_head']
    if tot < MIN_TOTAL:
        return '4'
    free = r['free']
    dep = r['dep']
    pfree = (free + 0.5) / (tot + 1)
    pdep = (dep + 0.5) / (tot + 1)
    if free >= 5 and pfree >= FREE_RATE:
        return '2'
    if dep >= 5 and pdep >= DEP_RATE:
        m, c, b = r['a_mod_only'], r['a_comp_only'], r['a_mod_comp']
        s = m + c + b
        if c / s < 0.25:
            return '3a'
        if m / s < 0.25:
            return '3b'
        return '3c'
    return '1'


FREE_RATE = 0.03
DEP_RATE = 0.015


def summarize(cnt, t):
    g = lambda k: cnt.get(k, 0)
    r = {}
    r['sg'] = g('sg')
    r['sg_prenom'] = g('sg_prenom')
    r['sg_verbal'] = g('sg_verbal')
    r['sg_adjectival'] = g('sg_adjectival')
    r['mass'] = g('mass')
    r['mass_nodet'] = g('mass_none')
    r['a_unmod'] = sum(g(f'a_unmod_{f}') for f in FOLLOW_KEYS)
    r['a_unmod_bare'] = g('a_unmod_none')
    r['a_unmod_bare_strict'] = g('a_unmod_none_noncoord')
    r['a_unmod_of'] = g('a_unmod_of')
    r['a_mod'] = sum(g(f'a_mod_{f}') for f in FOLLOW_KEYS)
    r['a_mod_bare'] = g('a_mod_none')
    for f in COMP_KEYS + ['prep-other']:
        r[f'a_unmod_{f}'] = g(f'a_unmod_{f}')
        r[f'a_mod_{f}'] = g(f'a_mod_{f}')
    r['a_comp_any'] = sum(g(f'a_unmod_{f}') + g(f'a_mod_{f}') for f in COMP_KEYS)
    r['countdet'] = g('countdet')
    r['pl'] = g('pl')
    r['pl_head'] = g('pl_head')
    r['pl_nominal'] = g('pl_nominal')
    r['pl_used'] = r['pl_nominal'] if t['verb_homograph'] else r['pl_head']
    if t['lemma'].lower().endswith('s') and not t['irregular_plurals']:
        r['pl_used'] = 0          # -ss/-ics nouns: "+es" plural is rare and noisy; see flags
    abare = r['a_unmod_bare_strict']          # "a calm and serene smile", "a mahogany and glass case": not counted
    r['free'] = abare + r['pl_used']
    r['a_mod_only'] = r['a_mod_bare']
    r['a_comp_only'] = sum(g(f'a_unmod_{f}') for f in COMP_KEYS)
    r['a_mod_comp'] = sum(g(f'a_mod_{f}') for f in COMP_KEYS)
    r['dep'] = r['a_mod_only'] + r['a_comp_only'] + r['a_mod_comp']
    r['total_head'] = r['mass'] + r['a_unmod'] + r['a_mod'] + r['countdet'] + r['pl_used']
    return r


def cmd_report(a):
    global FREE_RATE, DEP_RATE
    FREE_RATE, DEP_RATE = a.free_rate, a.dep_rate
    lex = json.load(open(a.lex))
    notes = json.load(open(a.notes)) if a.notes else {}
    T = lex['targets']
    words = collections.Counter()
    counts = collections.defaultdict(collections.Counter)     # (i, corpus)
    seen = collections.Counter()
    samples = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(a.counts, '*.json'))):
        d = json.load(open(f))
        words[d['corpus']] += d['words']
        for k, v in d['counts'].items():
            i, corp = k.split('|')
            counts[(int(i), corp)].update(v)
        for k, v in d['samples'].items():
            i, cat, corp = k.split('|')
            samples[(int(i), cat, corp)].append((d['seen'][k], v))
    rng = random.Random(1)

    def pick(i, cat, n=3):
        """n contexts, drawing across corpora in proportion to how often the pattern was seen there."""
        pool = []
        for corp in CORPORA:
            for nseen, ctxs in samples.get((i, cat, corp), []):
                for c in ctxs:
                    if c not in {x[2] for x in pool}:
                        pool.append((nseen / max(1, len(ctxs)), corp, c))
        if not pool:
            return []
        out = []
        pool = pool[:]
        for _ in range(min(n, len(pool))):
            tot = sum(w for w, _, _ in pool)
            x = rng.random() * tot
            for idx, (w, corp, c) in enumerate(pool):
                x -= w
                if x <= 0:
                    break
            out.append(f'{corp}: {c}')
            pool.pop(idx)
        return out

    rows = []
    for i, t in enumerate(T):
        per = {c: summarize(counts.get((i, c), {}), t) for c in CORPORA}
        pooled_cnt = collections.Counter()
        for c in CORPORA:
            pooled_cnt.update(counts.get((i, c), {}))
        pooled = summarize(pooled_cnt, t)
        human_cnt = collections.Counter()
        for c in CORPORA:
            if c != 'news-llm':
                human_cnt.update(counts.get((i, c), {}))
        human = summarize(human_cnt, t)
        modern_cnt = collections.Counter()
        for c in CORPORA:
            if c != 'gutenberg':
                modern_cnt.update(counts.get((i, c), {}))
        modern = summarize(modern_cnt, t)
        cls = classify(pooled)
        cls_h = classify(human)
        cls_m = classify(modern)
        flags = []
        if t['verb_homograph']:
            flags.append('verb-homograph (plural = 3sg; nominal-context plurals used)')
        if t['adj_homograph']:
            flags.append('adj-homograph')
        other = [x for x in t['noun_entries'] if not x.endswith(':' + t['type']) or x.split(':')[0] != t['entry']]
        cnt_entries = [x for x in other if not is_mass_only(x.split(':')[1]) and '_pn' not in x.split(':')[1]]
        r_count_entry = bool(cnt_entries)
        if cnt_entries:
            flags.append('count-capable entries for the same ORTH: ' + ', '.join(cnt_entries))
        if len(t['toks']) > 1:
            flags.append('multiword')
        if t['lemma'].lower().endswith('s') and not t['irregular_plurals']:
            flags.append('ends in -s: plural not counted')
        dup = [x['entry'] for x in T if x['lemma'] == t['lemma'] and x['type'] == t['type'] and x['entry'] != t['entry']]
        if dup:
            flags.append('same ORTH and type as: ' + ', '.join(dup))
        rows.append({'i': i, 't': t, 'per': per, 'pooled': pooled, 'human': human, 'class': cls, 'class_human': cls_h,
                     'class_modern': cls_m, 'flags': flags, 'count_entry': r_count_entry,
                     'first_of_dup': not any(x['lemma'] == t['lemma'] and x['type'] == t['type'] for x in T[:i])})
    # examples
    for r in rows:
        i = r['i']
        ex = {}
        if r['class'] in ('2', '3a', '3b', '3c') or r['pooled']['total_head'] >= 0:
            ex['a'] = pick(i, 'a')
            ex['a_mod'] = pick(i, 'a_mod')
            ex['a_comp'] = pick(i, 'a_comp') + pick(i, 'a_mod_comp', 1)
            ex['plural'] = pick(i, 'plural')
        r['examples'] = ex
    # CSV
    os.makedirs(a.out, exist_ok=True)
    keys = ['sg', 'sg_prenom', 'sg_verbal', 'sg_adjectival', 'mass', 'mass_nodet', 'a_unmod', 'a_unmod_bare',
            'a_unmod_bare_strict', 'a_unmod_of'] + [f'a_unmod_{f}' for f in COMP_KEYS if f != 'of'] + \
           ['a_unmod_prep-other', 'a_mod', 'a_mod_bare'] + [f'a_mod_{f}' for f in COMP_KEYS] + \
           ['a_mod_prep-other', 'countdet', 'pl', 'pl_head', 'pl_nominal', 'pl_used', 'free', 'dep', 'total_head']
    rate_keys = ['mass', 'a_unmod_bare', 'a_unmod_of', 'a_mod', 'a_comp_any', 'pl_used', 'free', 'dep', 'total_head']
    for group, fname in (('mass', 'mass-nouns.csv'), ('mc', 'mass-count-nouns.csv')):
        with open(os.path.join(a.out, fname), 'w', newline='') as o:
            w = csv.writer(o)
            head = ['lemma', 'entry', 'type', 'file', 'class', 'class_without_llm_news', 'class_without_gutenberg',
                    'count_capable_entry_elsewhere', 'free_share', 'dep_share']
            head += [f'pooled_{k}' for k in keys]
            head += [f'pooled_{k}_pmw' for k in rate_keys]
            for c in CORPORA:
                head += [f'{c}_{k}' for k in ('total_head', 'mass', 'a_unmod_bare', 'a_unmod_of', 'a_mod', 'a_comp_any', 'pl_used')]
                head += [f'{c}_{k}_pmw' for k in ('total_head', 'free', 'dep')]
            head += ['flags', 'sense_note', 'ex_a_N', 'ex_a_mod_N', 'ex_a_N_comp', 'ex_plural']
            w.writerow(head)
            sel = [r for r in rows if r['t']['group'] == group]
            sel.sort(key=lambda r: -r['pooled']['total_head'])
            P = sum(words[c] for c in CORPORA)
            for r in sel:
                p, t = r['pooled'], r['t']
                tot = p['total_head']
                row = [t['lemma'], t['entry'], t['type'], t['file'], r['class'], r['class_human'], r['class_modern'],
                       int(r['count_entry']), round((p['free'] + .5) / (tot + 1), 4), round((p['dep'] + .5) / (tot + 1), 4)]
                row += [p[k] for k in keys]
                row += [round(p[k] * 1e6 / P, 3) for k in rate_keys]
                for c in CORPORA:
                    q = r['per'][c]
                    row += [q[k] for k in ('total_head', 'mass', 'a_unmod_bare', 'a_unmod_of', 'a_mod', 'a_comp_any', 'pl_used')]
                    row += [round(q[k] * 1e6 / max(1, words[c]), 3) for k in ('total_head', 'free', 'dep')]
                ex = r['examples']
                row += ['; '.join(r['flags']), notes.get(t['lemma'], '')] + [' || '.join(ex.get(k, [])) for k in ('a', 'a_mod', 'a_comp', 'plural')]
                w.writerow(row)
    # summary
    def dist(sel, key='class'):
        return dict(sorted(collections.Counter(r[key] for r in sel).items()))
    mass = [r for r in rows if r['t']['group'] == 'mass']
    mc = [r for r in rows if r['t']['group'] == 'mc']
    m_le = [r for r in mass if r['t']['type'] == 'n_-_m_le']
    other_m = [r for r in mass if r['t']['type'] != 'n_-_m_le']
    mcle = [r for r in mc if r['t']['type'] == 'n_-_mc_le']
    rng2 = random.Random(118)
    mc_sample = rng2.sample([r for r in mcle if len(r['t']['toks']) == 1], 30)
    focus = ['calm', 'evolution', 'impossibility', 'breakage', 'abandonment', 'interference', 'self-image', 'mahogany',
             'limbo', 'vigor', 'momentum', 'optimism', 'allure', 'nostalgia', 'willingness', 'disregard']
    draft = {x: '2' for x in focus[:9]}
    draft.update({x: '3' for x in focus[9:]})

    def brief(r):
        p = r['pooled']
        return {'lemma': r['t']['lemma'], 'entry': r['t']['entry'], 'type': r['t']['type'], 'class': r['class'],
                'class_without_llm_news': r['class_human'], 'class_without_gutenberg': r['class_modern'],
                'count_capable_entry_elsewhere': r['count_entry'], 'total': p['total_head'], 'mass': p['mass'],
                'a_N': p['a_unmod_bare'], 'a_N_strict': p['a_unmod_bare_strict'], 'a_N_of': p['a_unmod_of'],
                'a_mod_N': p['a_mod'], 'a_N_comp': p['a_comp_any'], 'plural_used': p['pl_used'],
                'free': p['free'], 'dep': p['dep'], 'flags': r['flags'], 'sense_note': notes.get(r['t']['lemma'], '')}
    comp16 = []
    for x in focus:
        rr = [r for r in mass if r['t']['lemma'] == x]
        for r in rr:
            b = brief(r)
            b['draft'] = draft[x]
            comp16.append(b)
    ctrl = [brief(r) for r in mass if r['t']['lemma'] in CONTROLS]
    summary = {
        'words': dict(words), 'words_pooled': sum(words[c] for c in CORPORA),
        'thresholds': {'min_total_head': MIN_TOTAL, 'free_rate': FREE_RATE, 'dep_rate': DEP_RATE, 'free_min': 5,
                       'dep_min': 5, 'smoothing': '(x+0.5)/(total+1)', 'subclass_share': 0.25},
        'n_targets': {'mass_only_entries': len(mass), 'n_-_m_le': len(m_le), 'other_mass_only': len(other_m),
                      'mass_or_count_entries': len(mc), 'n_-_mc_le': len(mcle)},
        'erg_types_mass_or_count': dict(collections.Counter(r['t']['type'] for r in mc).most_common()),
        'erg_types_mass_only': dict(collections.Counter(r['t']['type'] for r in mass).most_common()),
        'classes_n_-_m_le': dist(m_le), 'classes_n_-_m_le_without_llm_news': dist(m_le, 'class_human'),
        'classes_n_-_m_le_without_gutenberg': dist(m_le, 'class_modern'),
        'classes_n_-_m_le_unique_single_word_no_count_entry': dist(
            [r for r in m_le if r['first_of_dup'] and len(r['t']['toks']) == 1 and not r['count_entry']]),
        'n_-_m_le_with_count_capable_entry_elsewhere': sum(r['count_entry'] for r in m_le),
        'n_-_m_le_multiword': sum(len(r['t']['toks']) > 1 for r in m_le),
        'n_-_m_le_duplicate_orth': sum(not r['first_of_dup'] for r in m_le),
        'class_crosstab_pooled_vs_without_gutenberg_n_-_m_le': {
            f'{x}->{y}': n for (x, y), n in sorted(collections.Counter((r['class'], r['class_modern']) for r in m_le).items())},
        'classes_other_mass_only': dist(other_m),
        'classes_other_mass_only_by_type': {ty: dist([r for r in other_m if r['t']['type'] == ty]) for ty in sorted({r['t']['type'] for r in other_m})},
        'classes_n_-_mc_le': dist(mcle),
        'classes_other_mass_or_count': dist([r for r in mc if r['t']['type'] != 'n_-_mc_le']),
        'mc_sample_30': [brief(r) for r in mc_sample],
        'mc_sample_30_classes': dist(mc_sample),
        'focus_16': comp16,
        'controls': ctrl,
    }
    json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in summary.items() if k.startswith(('classes', 'words', 'n_targets', 'mc_sample_30_classes'))}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('lexicon')
    p.add_argument('--lexicon', nargs='+', required=True)
    p.add_argument('--irregs', nargs='+', required=True)
    p.add_argument('--out', required=True)
    p = sub.add_parser('texts')
    p.add_argument('--news', required=True)
    p.add_argument('--redwoods', required=True)
    p.add_argument('--out', required=True)
    p = sub.add_parser('flatten')
    p.add_argument('--parquet', required=True)
    p.add_argument('--source', required=True)
    p = sub.add_parser('count')
    p.add_argument('--lex', required=True)
    p.add_argument('--input', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--workers', type=int, default=14)
    p.add_argument('--shards', type=int, default=6)
    p.add_argument('--seed', type=int, default=118)
    p = sub.add_parser('report')
    p.add_argument('--lex', required=True)
    p.add_argument('--counts', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--free-rate', type=float, default=0.03)
    p.add_argument('--dep-rate', type=float, default=0.015)
    p.add_argument('--notes', help='JSON lemma -> hand note on the sense of the count uses')
    a = ap.parse_args()
    {'lexicon': cmd_lexicon, 'texts': cmd_texts, 'flatten': cmd_flatten, 'count': cmd_count,
     'report': cmd_report}[a.cmd](a)


if __name__ == '__main__':
    main()

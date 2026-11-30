"""The grammar's preprocessing in Python: REPP tokenization and POS tagging.

ACE turns a sentence into its first token lattice in two steps, before any
token mapping rule applies:

1. REPP (the grammar's `rpp/*.rpp` files) rewrites the string with regular
   expressions and splits it into tokens, keeping for every character of the
   rewritten string the position of the input character it came from. A
   token's +FROM/+TO are the smallest and largest such position.
2. A trigram HMM tagger (`ace/english-postagger.hmm`, enabled by
   `english-pos-tagger := enabled` in the ACE config) gives every token one
   Penn Treebank tag with probability "1.0".

This module does both the way ACE 0.9.34 does them, so that Orca can build
the lattice without ACE. It follows the C code closely, quirks included,
because the aim is the same lattice, not a better one:

- REPP: librepp 0.2.2 (the library ACE links), not pydelphin's REPP, which
  aligns characters differently. See `Repp`.
- Tagger: ACE's `post/` directory (hmm.c, words.c). See `PosTagger`.

The result is the lattice ACE prints as `:p-input` in its [incr tsdb()]
output, one token per REPP token, vertices 0..n. Token mapping (phase 2 of
roadmap task O101) is not done here.
"""
import math
import os
import re
import warnings
from dataclasses import dataclass, field

import numpy as np


# --------------------------------------------------------------------------
# REPP


def _scope_inline_flags(pat):
    """Boost reads `(?i)` inside a group as "case-insensitive from here to the
    end of the group"; Python 3.11 accepts global flags only at the start of
    the pattern. Rewrite `(?i)rest)` as `(?i:rest))`."""
    out, i = [], 0
    while True:
        j = pat.find('(?i)', i)
        if j < 0 or j == 0:
            out.append(pat[i:])
            break
        out.append(pat[i:j])
        k, depth, esc, in_class = j + 4, 0, False, False
        while k < len(pat):         # the ')' that closes the enclosing group
            c = pat[k]
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif in_class:
                in_class = c != ']'
            elif c == '[':
                in_class = True
                if pat[k + 1:k + 2] == ']':
                    k += 1
            elif c == '(':
                depth += 1
            elif c == ')':
                if depth == 0:
                    break
                depth -= 1
            k += 1
        out.append('(?i:' + pat[j + 4:k] + ')')
        i = k
    return ''.join(out)


def _unescape(pat):
    """librepp's wide_unescape: \\t, \\n, \\r and \\0 become the characters,
    other escapes stay for the regex engine."""
    out, i = [], 0
    while i < len(pat):
        if pat[i] == '\\' and i + 1 < len(pat):
            c = pat[i + 1]
            out.append({'t': '\t', 'n': '\n', 'r': '\r', '0': '\0'}.get(c, '\\' + c))
            i += 2
        else:
            out.append(pat[i])
            i += 1
    s = ''.join(out)
    return s.split('\0')[0]          # a C string ends at NUL


def _compile(pat):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', FutureWarning)   # "possible nested set" for [[ etc.
        return re.compile(_scope_inline_flags(pat))


@dataclass
class _Module:
    name: str
    rules: list = field(default_factory=list)     # ('replace', regex, rep) or ('call', name)
    enabled: bool = False
    iterative: bool = False


class Repp:
    """REPP as librepp 0.2.2 runs it (ACE's preprocessor).

    What librepp does that matters for identical output:
    - A rule is applied left to right, repeatedly: after a replacement the
      search goes on right after the replaced text, and `^` matches only at
      the very start of the string (REG_NOTBOL). Python's `search(s, pos)`
      behaves the same; the ERG's rules use no lookbehind or \\b, where the
      two would differ.
    - Internal groups (`#1 ... #`) repeat until they change nothing;
      external modules (`>quotes`) run once. A call to a module that is not
      loaded (the ERG's main file calls `>ptb`, `>lkb`, `>latex` and
      `>robustness`, which ACE's config does not load) is skipped.
    - Character alignment: characters copied through a group reference
      keep their input position; a non-blank literal character of the
      replacement takes the position of a non-blank input character the
      match dropped (the first one dropped after it, or one dropped before
      it that no earlier literal took); blanks get no position.
    - Tokens are the stretches between matches of the `:` pattern; text
      after the last delimiter is not a token (the ERG pads the string with
      blanks first, so this never loses a word).
    - Lines are read as C's fgets does: the last character of every line is
      cut, which for a last line without a newline is a real character.
    """

    def __init__(self, main_file, module_files=()):
        self.modules = {}
        self.delim = None
        self._load_file(main_file, 'main')
        self.modules['main'].enabled = True
        for f in module_files:
            name = os.path.basename(f).split('.')[0]
            self._load_file(f, name)
            self.modules[name].enabled = True
        self.delim_re = _compile(self.delim)

    def _load_file(self, path, name):
        data = open(path, 'rb').read().decode('utf-8')
        lines = [l[:-1] for l in data.splitlines(keepends=True)]
        assert all(len(l.encode()) < 1023 for l in lines), path    # fgets would split them
        self._load_lines(lines, os.path.dirname(path) or '.', name)

    def _load_lines(self, lines, base, name):
        mod = self.modules.setdefault(name, _Module(name))
        n = 0
        while n < len(lines):
            line = lines[n]
            n += 1
            if not line or line[0] == ';':
                continue
            kind, pat = line[0], line[1:].split('\t')[0]
            if kind == '@':
                continue
            if kind == ':':
                self.delim = _unescape(pat)
            elif kind == '<':
                self._load_file(os.path.join(base, pat), name)
            elif kind == '>':
                mod.rules.append(('call', f'{name}/{pat}' if pat.isdigit() else pat))
            elif kind == '#':
                assert pat.isdigit(), (name, line)
                start, depth = n, 1
                while n < len(lines):
                    if lines[n][:1] == '#':
                        depth += 1 if lines[n][1:] else -1
                        if depth == 0:
                            break
                    n += 1
                if n == len(lines):
                    raise ValueError(f"internal group '{name}/{pat}' never closed")
                sub = f'{name}/{pat}'
                self._load_lines(lines[start:n], base, sub)
                self.modules[sub].enabled = self.modules[sub].iterative = True
                n += 1
            elif kind == '!':
                rest = line[1 + len(pat):]
                if not rest.startswith('\t'):
                    raise ValueError(f'format error in {name}: replace rule needs two fields: {line!r}')
                mod.rules.append(('replace', _compile(_unescape(pat)), rest.lstrip('\t')))
            # other first characters: librepp warns and ignores the line

    @staticmethod
    def _replace(s, align, m, rep):
        """librepp's replace(): the new string and its alignment."""
        out, oal = list(s[:m.start()]), align[:m.start()]
        inp = m.start()
        lost, hole = -1, None      # pending dropped input position; index of a literal waiting for one

        def drop(c, a):
            nonlocal lost, hole
            if c in ' \t':
                return
            lost = a
            if hole is not None:
                oal[hole] = lost
                hole, lost = None, -1

        r = 0
        while r < len(rep):
            if rep[r] == '\\' and r + 1 < len(rep):
                g = ord(rep[r + 1]) - ord('1') + 1
                so, eo = m.span(g) if 0 <= g <= m.re.groups else (-1, -1)
                while inp < so:
                    drop(s[inp], align[inp])
                    inp += 1
                inp += eo - so
                if so >= 0:
                    out.extend(s[so:eo])
                    oal.extend(align[so:eo])
                r += 2
            else:
                c = rep[r]
                oal.append(-1)
                if c not in ' \t':
                    if lost != -1:
                        oal[-1], lost = lost, -1
                    else:
                        hole = len(oal) - 1
                out.append(c)
                r += 1
        while inp < m.end():
            drop(s[inp], align[inp])
            inp += 1
        out.extend(s[m.end():])
        oal.extend(align[m.end():])
        return ''.join(out), oal

    def _run(self, mod, s, align):
        changes = 0
        for rule in mod.rules:
            if rule[0] == 'replace':
                _, rx, rep = rule
                redo = len(s)
                while True:
                    off = len(s) - redo
                    m = rx.search(s, off)
                    if not m:
                        break
                    redo = len(s) - m.end()
                    s, align = self._replace(s, align, m, rep)
                    changes += 1
                    if not redo:
                        break
            else:
                sub = self.modules.get(rule[1])
                if sub is None or not sub.enabled:
                    continue
                while True:
                    s, align, n = self._run(sub, s, align)
                    changes += n
                    if not (n > 0 and sub.iterative):
                        break
        return s, align, changes

    def rewrite(self, text):
        """The rewritten string and, for each of its characters, the input
        position it came from (-1 for inserted characters)."""
        s, align, _ = self._run(self.modules['main'], text, list(range(len(text))))
        return s, align

    def tokenize(self, text):
        """[(form, cfrom, cto)] for one sentence, as ACE's REPP gives them."""
        s, align = self.rewrite(text)
        toks, p = [], 0
        while True:
            m = self.delim_re.search(s, p)
            if not m:
                break
            if m.start() > p:
                pos = [a for a in align[p:m.start()] if a != -1]
                toks.append((s[p:m.start()], min(pos, default=len(text)),
                             max(pos, default=-1) + 1))
            p = m.end()
            if m.end() == m.start():       # cannot happen with the ERG's [ \t]+
                p += 1
        return toks


# --------------------------------------------------------------------------
# POS tagger

_STRIP = set(b'.?![]",\'|{}()\\/')


def _hash(word):
    """words.c hash_str on the bytes of a word, with char signed (gcc on
    x86-64), modulo the table size."""
    h = 0
    for b in word:
        c = b - 256 if b > 127 else b
        h = ((h << 5) ^ (c & 0xFFFFFFFF)) & 0xFFFFFFFF
    return h % 65535


class PosTagger:
    """ACE's built-in tagger (`post/` in the ACE sources), read from the text
    model the ACE config names (`post-model-path`).

    The model has 46 Penn tags, about 48,000 words with log P(tag|word),
    and the 2,116 (previous tag, tag) states of a trigram HMM with log
    transition probabilities. Tagging a sentence:

    - Each token is looked up with the characters . ? ! [ ] " , ' | { } ( )
      \\ / removed ("’s" keeps its curly apostrophe and is unknown; "," becomes
      the empty word, which the model has). Lookup is by exact case, except
      that a word in the same hash bucket that differs only in case also
      matches, as in words.c.
    - An unknown word gets a hand-made distribution (unknown_tprob): NN, JJ,
      RB, VB, more NNP/NNPS for capitalized words (much more when not
      sentence-initial), RB for -ly, VBN/VBD/JJ for -ed, VBG/JJ for -ing,
      NNS/VBZ for -s.
    - Viterbi over the states, starting from the state (".", "."), with the
      emission score log P(tag|word) - log P(tag). Ties go to the last
      predecessor state, the best final state is the first with the highest
      score, as in hmm.c. Scores are added in the same order as in C, so the
      floating-point results are the same.

    Every token gets exactly one tag with probability "1.0" (ACE's +TNT +TAGS
    and +PRBS are lists of one element)."""

    def __init__(self, path):
        with open(path, 'rb') as f:
            lines = f.read().split(b'\n')
        pos = 0
        ntags = int(lines[pos].split()[1]); pos += 1
        self.tags, tagprob = [], []
        for _ in range(ntags):
            _, tag, _, prob = lines[pos].split(); pos += 1
            self.tags.append(tag.decode())
            tagprob.append(float(prob))
        self.tagprob = np.array(tagprob)
        self.tag_index = {t: i for i, t in enumerate(self.tags)}
        while not lines[pos]:
            pos += 1
        nwords = int(lines[pos].split()[1]); pos += 1
        self.words, self.counts, self.tprob = [], [], np.full((nwords, ntags), -np.inf)
        self.buckets = {}
        for i in range(nwords):
            line = lines[pos]; pos += 1
            head, rest = line.split(b' ', 1)
            word, count, nl = rest.rsplit(b' ', 2)
            word = word[1:-1]
            assert int(head) == i
            self.words.append(word)
            self.counts.append(int(count))
            self.buckets.setdefault(_hash(word), []).append(i)
            for _ in range(int(nl)):
                _, t, _, p = lines[pos].split(b' '); pos += 1
                self.tprob[i, int(t)] = float(p)
        while not lines[pos]:
            pos += 1
        nstates = int(lines[pos].split()[2]); pos += 1
        assert nstates == ntags * ntags
        # pprob[s, k]: log P(state s | the state before it had previous tag k)
        self.pprob = np.full((nstates, ntags), -np.inf)
        for s in range(nstates):
            _, tag, prev, nl = lines[pos].split(); pos += 1
            assert int(prev) * ntags + int(tag) == s
            for _ in range(int(nl)):
                _, k, p = lines[pos].split(); pos += 1
                self.pprob[s, int(k)] = float(p)
        self.ntags = ntags
        # trans[t, j, k] = pprob[t*ntags + j, k]: from state (k, t) to (t, j)
        self.trans = self.pprob.reshape(ntags, ntags, ntags)
        self.stop = self.tag_index['.']
        self._tr = None

    def _lookup(self, word):
        for i in self.buckets.get(_hash(word), ()):
            if self.words[i].lower() == word.lower():      # strcasecmp: ASCII only
                return i
        return None

    def _unknown(self, word, first):
        """words.c unknown_tprob: log probabilities for a word the model lacks."""
        prob, m = [0.0] * self.ntags, 0.0

        def spike(tag, x):
            nonlocal m
            prob[self.tag_index[tag]] += x
            m += x
        spike('NN', 1.5)
        spike('JJ', 0.75)
        spike('RB', 0.25)
        spike('VB', 0.5)
        n = len(word)
        if n > 0 and 65 <= word[0] <= 90:
            if not first:
                if word[-1:] == b's':
                    spike('NNPS', 19)
                else:
                    spike('NNP', 22)
                spike('NNP', 17)
            else:
                if word[-1:] == b's':
                    spike('NNPS', 2)
                else:
                    spike('NNP', 2)
                spike('NNP', 2)
        if n > 2 and word.endswith(b'ly'):
            spike('RB', 3)
        if n > 2 and word.endswith(b'ed'):
            spike('VBN', 2); spike('VBD', 2); spike('JJ', 1.5)
        if n > 3 and word.endswith(b'ing'):
            spike('VBG', 5); spike('JJ', 2)
        if n > 1 and word.endswith(b's'):
            spike('NNS', 4); spike('VBZ', 3)
        with np.errstate(divide='ignore'):
            return np.log(np.array([p / m for p in prob]))

    def emissions(self, forms):
        """For each token: (log P(tag|word) per tag, known word?)."""
        out = []
        for i, form in enumerate(forms):
            w = bytes(b for b in form.encode('utf-8') if b not in _STRIP)
            k = self._lookup(w)
            if k is not None:
                out.append((self.tprob[k], self.counts[k] > 0))
            else:
                out.append((self._unknown(w, i == 0), False))
        return out

    def tag(self, forms):
        """One tag per token form (hmm.c viterbi_decode).

        Only states with a finite score are followed: a known word has a
        few possible tags, so a step costs tens of additions instead of
        46 x 46 x 46. This gives the same result as the full computation
        (`_tag_dense`, which hmm.c does) because a state with score -inf
        can only matter when every state has it; then the full computation
        is run. Ties are broken as in hmm.c: the last predecessor state
        (by number) reaching the maximum, and the first final state."""
        n, T = len(forms), self.ntags
        if not n:
            return []
        if self._tr is None:
            self._tr = self.trans.tolist()            # _tr[t][j][s]
        tr, inf, low = self._tr, float('inf'), -99999999.0
        rows = [(e - self.tagprob).tolist() for e, _ in self.emissions(forms)]
        row, cur = rows[0], {}
        for j in range(T):                            # from the state (".", ".")
            v = row[j] + tr[0][j][0]
            if v > -inf:
                cur[j] = v                            # state index t*T + j, here t = 0
        backs = []
        for i in range(1, n):
            preds = {}
            for k in sorted(cur):
                if cur[k] >= low:                     # hmm.c skips predecessors below -99999999
                    preds.setdefault(k % T, []).append((k // T, cur[k]))
            row = rows[i]
            js = [j for j in range(T) if row[j] > -inf]
            new, bk = {}, {}
            for t, plist in preds.items():
                trt = tr[t]
                for j in js:
                    trow, pj = trt[j], row[j]
                    best, bs = -inf, None
                    for s, sc in plist:
                        p = (pj + trow[s]) + sc
                        if p >= best:
                            best, bs = p, s
                    if best > -inf:
                        new[t * T + j] = best
                        bk[t * T + j] = bs * T + t
            if not new:
                return self._tag_dense(forms)
            cur = new
            backs.append(bk)
        best, k = -inf, None
        for x in sorted(cur):
            if cur[x] > best:
                best, k = cur[x], x
        if k is None:
            return self._tag_dense(forms)
        out = [0] * n
        for i in range(n - 1, -1, -1):
            out[i] = k % T
            if i:
                k = backs[i - 1][k]
        return [self.tags[t] for t in out]

    def _tag_dense(self, forms):
        """hmm.c viterbi_decode over all states (numpy)."""
        n, T = len(forms), self.ntags
        if not n:
            return []
        em = self.emissions(forms)
        with np.errstate(invalid='ignore'):
            pword = [e - self.tagprob for e, _ in em]
            mat = np.full((T, T), -np.inf)          # mat[prev, tag]
            mat[0, :] = pword[0] + self.pprob[self.stop * T:(self.stop + 1) * T, self.stop]
            back = []
            for i in range(1, n):
                valid = ~(mat < -99999999.0)                        # [k, t]
                # p[t, j, k] = (pword[j] + trans[t, j, k]) + mat[k, t]
                p = (pword[i][None, :, None] + self.trans) + mat.T[:, None, :]
                ok = valid.T[:, None, :] & ~np.isnan(p)
                pm = np.where(ok, p, -np.inf)
                best = pm.max(axis=2)
                hit = ok & (pm == best[:, :, None])
                any_hit = hit.any(axis=2)
                last = T - 1 - np.argmax(hit[:, :, ::-1], axis=2)  # last k reaching the max
                bk = np.where(any_hit, last * T + np.arange(T)[:, None], 0)
                mat = np.where(any_hit, best, -np.inf)              # mat[t, j]
                back.append(bk)
        flat = mat.reshape(-1)
        best, k = -np.inf, 0
        for j in range(T * T):        # first state with the highest score
            if flat[j] > best:
                best, k = flat[j], j
        out = [0] * n
        for i in range(n - 1, -1, -1):
            out[i] = k % T
            if i:
                k = int(back[i - 1].reshape(-1)[k])
        return [self.tags[t] for t in out]


# --------------------------------------------------------------------------
# The initial lattice


@dataclass
class InitialToken:
    """One token of the lattice before token mapping, as ACE builds it."""
    id: int            # ACE's edge id (1, 2, ...)
    start: int         # vertices
    end: int
    cfrom: int         # character positions in the input
    cto: int
    form: str
    tags: tuple        # ((tag, prob), ...); the tagger gives one, prob "1.0"

    def yy(self):
        """The token as ACE prints it in :p-input (YY format)."""
        esc = self.form.replace('\\', '\\\\').replace('"', '\\"')
        s = f'({self.id}, {self.start}, {self.end}, <{self.cfrom}:{self.cto}>, 1, "{esc}", 0, "null"'
        if self.tags:
            s += ',' + ''.join(f' "{t}" {p}' for t, p in self.tags)
        return s + ')'

    def tdl(self, i):
        """The token feature structure ACE builds (token.c build_token_dag),
        in the bracketed form FastGrammar reads: +FORM, +FROM, +TO, +TNT
        with +TAGS and +PRBS, and +ID, a difference list holding the token's
        position `i`. Everything else comes from the type `token`."""
        def strlist(xs):
            xs = list(xs)
            return ''.join(f'*cons* [ FIRST "{x}" REST ' for x in xs) + '*null*' + ' ]' * len(xs)
        esc = self.form.replace('\\', '\\\\').replace('"', '\\"')
        return (f'token [ +FORM "{esc}" +FROM "{self.cfrom}" +TO "{self.cto}" '
                f'+TNT tnt [ +TAGS {strlist(t for t, _ in self.tags)} '
                f'+PRBS {strlist(p for _, p in self.tags)} ] '
                f'+ID *diff-list* [ LIST *cons* [ FIRST "{i}" REST #1=*list* ] LAST #1 ] ]')


def _read_config(path):
    """The few settings of an ACE config.tdl that preprocessing needs."""
    text = open(path, encoding='utf-8').read()
    conf = {}
    for m in re.finditer(r'^\s*([\w-]+)\s*:=\s*(.*?)\.\s*(?:;.*)?$', text, re.M):
        conf.setdefault(m.group(1), m.group(2).strip())
    return conf


class Preprocessor:
    """REPP and tagger set up from an ACE config file, e.g.
    data/erg/2025/ace/config.tdl: `preprocessor`, `preprocessor-modules`,
    `post-model-path` (paths relative to the config's directory) and
    `english-pos-tagger`.

    The tagger can be replaced: `tagger` is any object whose `tag(forms)`
    returns, for each token form, either one tag (probability "1.0", as
    ACE's tagger gives) or a list of (tag, probability) pairs, best first;
    these become the token's +TNT +TAGS and +PRBS lists. Probabilities are
    written as given (strings are kept, numbers are printed with %f, as
    ACE's TnT interface does). `tagger=False` gives tokens without tags."""

    def __init__(self, config, tagger=None):
        conf = _read_config(config)
        d = os.path.dirname(config)

        def path(v):
            return os.path.normpath(os.path.join(d, v.strip('"')))
        mods = [path(m) for m in conf.get('preprocessor-modules', '').split()]
        self.repp = Repp(path(conf['preprocessor']), mods)
        if tagger is not None:
            self.tagger = tagger or None
        elif conf.get('english-pos-tagger', 'disabled') == 'enabled':
            self.tagger = PosTagger(path(conf.get('post-model-path', 'english-postagger.hmm')))
        else:
            self.tagger = None

    @staticmethod
    def _tags(t):
        if not t:
            return ()
        if isinstance(t, str):
            return ((t, '1.0'),)
        return tuple((tag, p if isinstance(p, str) else '%f' % p) for tag, p in t)

    def lattice(self, sentence):
        """[InitialToken] for one sentence: what ACE has before token mapping.
        Newlines count as blanks, as in orca.tokens; an empty sentence gives
        no tokens (ACE skips it)."""
        sentence = sentence.replace('\n', ' ')
        if not sentence:
            return []
        toks = self.repp.tokenize(sentence)
        tags = self.tagger.tag([f for f, _, _ in toks]) if self.tagger else [None] * len(toks)
        return [InitialToken(i + 1, i, i + 1, cf, ct, f, self._tags(t))
                for i, ((f, cf, ct), t) in enumerate(zip(toks, tags))]

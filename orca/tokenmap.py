"""The grammar's token mapping, in Orca's own unification engine.

ACE turns the initial token lattice (REPP tokens with POS tags, see
orca/preprocess.py) into the token chart that lexical lookup reads by
applying the grammar's token-mapping rules (status `token-mapping-rule`, the
ERG's tmr/*.tdl). This module does the same without ACE, following ACE
0.9.34's lattice-mapping.c closely, because the aim is the same chart as
`orca.tokens.token_chart` reads from ACE (same tokens, same order, same
vertices), not merely an equivalent one.

How ACE applies the rules (and so how this module does):

- Rules run one at a time in load order. A rule is applied again and again
  until it finds no match that changes the lattice; then the next rule runs.
- A match fills the rule's slots I1..In, C1..Cm in that order, depth first,
  trying the lattice's edges in the order of its edge array (initial tokens
  first; new edges are appended; removed edges are taken out). A slot is
  checked by the +POSITION constraints between slots filled so far, by the
  rule's regular expressions on that slot's strings (full match, on the
  string in the token), and by unification with the rule. The first
  assignment whose application changes something is applied.
- Applying it: each +OUTPUT element is copied separately after the
  unifications, so it carries what the rule shares with the inputs; strings
  like "${I1:+FORM:1}" are filled from the regex captures; the output's
  vertices come from the +POSITION constraints (O1@I1 takes I1's span,
  O1<O2 makes a new vertex between them). An output equal to an edge
  already on the same span is not added (and if that edge is an input, the
  input stays). The other inputs are removed.
- At the end, vertices are numbered in topological order as ACE's
  sort_lattice does.

Token feature structures are kept as text in the bracketed form that
`orca.tokens.token_chart` returns, fully expanded, with features sorted and
coreference tags numbered in order of first occurrence (`canonical`). Two
tokens are equal when their texts are equal; this stands in for ACE's
two-way subsumption check.

Feature structures live in the core's arena (orca/tfs/_fastdag.c), which is
cleared at the start of every sentence (FastGrammar.reset): structures made
before a call of `TokenMapper.map` must not be used after it.
"""
import re
import warnings
from array import array

import regex
from delphin import tdl

from .tfs import _fastdag as C
from .tfs.dag import UnificationFailure

TOKEN = re.compile(r'\[|\]|"(?:\\.|[^"\\])*"|#\d+=?|[^\s\[\]"]+')
BACKREF = re.compile(r'\$\{([^}]*)\}')


def _esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"')


def _unesc(s):
    return re.sub(r'\\(.)', r'\1', s)


# --------------------------------------------------------------------------
# feature structures as text


_RANKED = None      # (FastGrammar id, number of features, order) the core's feature ranks were last set for


def _ranks(fg):
    """Tell the core how to order features in encodings and text: by name (the default), or, when
    `fg.feature_order` is set (a list of feature names, e.g. ACE's printing order from `ace_feature_order`), in
    that order, with features not in the list after them by name. The ranks live in the core, which all
    FastGrammars in a process share, so they are set again whenever another grammar or order asks for them."""
    global _RANKED
    n = len(fg.feat_names)
    order_names = getattr(fg, 'feature_order', None)
    key = (id(fg), n, id(order_names))
    if _RANKED != key:
        pos = {f: i for i, f in enumerate(order_names or ())}
        order = sorted(range(n), key=lambda f: (pos.get(fg.feat_names[f], len(pos)), fg.feat_names[f]))
        ranks = [0] * n
        for r, f in enumerate(order):
            ranks[f] = r
        C.set_feature_ranks(ranks)
        _RANKED = key


def ace_feature_order(texts):
    """The order in which ACE prints features, from token structures ACE printed (e.g. the strings of
    orca.tokens.token_chart): every feature list inside one pair of brackets gives precedence pairs, and the
    order is a topological sort of them (ties by name)."""
    import collections
    after, feats = collections.defaultdict(set), set()
    for t in texts:
        stack = [[]]
        for tok in re.findall(r'"(?:\\.|[^"\\])*"|\[|\]|[^\s\[\]]+', t):
            if tok == '[':
                stack.append([])
            elif tok == ']':
                fs = stack.pop()
                feats.update(fs)
                for a, b in zip(fs, fs[1:]):
                    after[a].add(b)
            elif re.fullmatch(r'[+-]?[A-Z][A-Z0-9+-]*', tok):
                stack[-1].append(tok)
    indeg = collections.Counter(b for a in after for b in after[a])
    ready = sorted(f for f in feats if not indeg[f])
    out = []
    while ready:
        f = ready.pop(0)
        out.append(f)
        for b in sorted(after[f]):
            indeg[b] -= 1
            if not indeg[b]:
                ready.append(b)
        ready.sort()
    assert len(out) == len(feats), 'ACE\'s feature order has a cycle'
    return out


def encode(fg, node):
    """The core's canonical encoding of a structure (bytes; see encode in
    _fastdag.c): equal for two structures exactly when they are the same
    up to node identity. Expands the structure everywhere."""
    _ranks(fg)
    r = C.encode(node)
    if not isinstance(r, bytes):
        fg._check(r)
    return r


def text_of(fg, enc):
    """The text form of an encoded structure: `type [ F v ... ]` with
    features in alphabetical order, `#n= v` at the first occurrence of a
    shared node and `#n` after it, strings with their quotes (inner quotes
    and backslashes escaped)."""
    a = array('i')
    a.frombytes(enc)
    names, feats = fg.type_names, fg.feat_names
    refs = sorted({-x - 1 for x in a if x < 0})
    tag = {idx: k + 1 for k, idx in enumerate(refs)}
    out, pos, order = [], 0, 0

    def node():
        nonlocal pos, order
        x = a[pos]
        pos += 1
        if x < 0:
            out.append(f'#{tag[-x - 1]}')
            return
        idx, order = order, order + 1
        if idx in tag:
            out.append(f'#{tag[idx]}=')
        t = names[x]
        out.append(f'"{_esc(t[1:-1])}"' if t[0] == '"' else t)
        k = a[pos]
        pos += 1
        if k:
            out.append('[')
            for _ in range(k):
                out.append(feats[a[pos]])
                pos += 1
                node()
            out.append(']')

    node()
    return ' '.join(out)


def canonical(fg, node):
    """A structure as text, fully expanded (text_of its encoding)."""
    return text_of(fg, encode(fg, node))


def build(fg, text):
    """A structure in the core from text (canonical or ACE's debug print as
    orca.tokens.to_tdl gives it). Strings are unescaped once."""
    toks = TOKEN.findall(text)
    pos, tags = 0, {}

    def value():
        nonlocal pos
        tok, tag = toks[pos], None
        if tok.startswith('#'):
            tag = tok.rstrip('=')
            pos += 1
            if not tok.endswith('='):
                return tags[tag]
            tok = toks[pos]
        node = ['"' + _unesc(tok[1:-1]) + '"' if tok.startswith('"') else tok.lower(), [], None]
        pos += 1
        if tag:
            tags[tag] = node
        if pos < len(toks) and toks[pos] == '[':
            pos += 1
            while toks[pos] != ']':
                feat = toks[pos].upper()
                pos += 1
                node[1].append((feat, value()))
            pos += 1
        return node

    intro, h = fg.g.intro, fg.h

    def make(node, path):
        if node[2] is not None:
            return node[2]
        t = node[0]
        for f, _ in node[1]:
            g = h.glb(t, intro[f])
            if g is None:
                raise UnificationFailure(path + (f,), t, intro[f])
            t = g
        n = node[2] = C.new_node(fg.tid(t))
        for f, child in node[1]:
            C.set_arc(n, fg.fid(f), make(child, path + (f,)))
        if node[1]:
            fg._check(C.expand(n))
        return n

    return make(value(), ('token',))


def _string_at(fg, node, path):
    """The string at a path of a structure (without its quotes), or None if
    the path is missing. Like ACE, a non-string value gives its type name
    with the first and last character cut."""
    r = C.get(node, path)
    if not isinstance(r, int):
        return None
    return fg.type_names[C.type(r)][1:-1]


# --------------------------------------------------------------------------
# rules


def _regexes(term, path, out):
    """(feature path, pattern) for every regular expression in a TDL term."""
    if isinstance(term, tdl.Regex):
        out.append((tuple(path), str(term)))
    elif isinstance(term, (tdl.Conjunction, tdl.TypeDefinition)):
        for t in (term.conjunction.terms if isinstance(term, tdl.TypeDefinition) else term.terms):
            _regexes(t, path, out)
    elif isinstance(term, tdl.ConsList):
        for i, v in enumerate(term.values()):
            _regexes(v, list(path) + ['REST'] * i + ['FIRST'], out)
    elif isinstance(term, tdl.AVM):
        for f, v in term.features():
            _regexes(v, list(path) + f.upper().split('.'), out)
    return out


def _compile(pattern):
    """ACE matches `^p$` as the anchored Boost (Perl) expression ^(?:p)$.
    The `regex` module knows POSIX classes ([[:upper:]] etc.)."""
    p = pattern[1:] if pattern.startswith('^') else pattern
    p = p[:-1] if p.endswith('$') else p
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return regex.compile('^(?:' + p + ')$', regex.V0)


class Constraint:
    """One +POSITION constraint: kind '<' (lhs immediately precedes rhs),
    '<<' (precedes) or '@' (lhs covers rhs); a side is ('I'|'C'|'O', index)
    or ('^'|'$', 0)."""
    __slots__ = ('kind', 'lhs', 'rhs')

    def __init__(self, kind, lhs, rhs):
        self.kind, self.lhs, self.rhs = kind, lhs, rhs

    def __repr__(self):
        return f'{self.lhs}{self.kind}{self.rhs}'


def parse_position(s):
    """ACE's reading of a +POSITION string such as "I1<I2, O1@I1, O1@I2";
    chains (I1<I2<I3) give one constraint per link; '>' and '>>' are turned
    around."""
    out = []
    for part in s.split(','):
        part = part.strip()
        if not part:
            continue
        items = re.findall(r'[ICO]\d|[\^$]|<<|>>|<|>|@', part)
        sides, ops = items[0::2], items[1::2]

        def side(x):
            return (x, 0) if x in '^$' else (x[0], int(x[1]) - 1)
        for i, op in enumerate(ops):
            a, b = side(sides[i]), side(sides[i + 1])
            if op in ('>', '>>'):
                a, b, op = b, a, op.replace('>', '<')
            out.append(Constraint(op, a, b))
    return out


class Rule:
    def __init__(self, mapper, name):
        fg = mapper.fg
        self.name = name
        R = fg.instance(name)
        self.ninput = self._ninput = self._count(fg, R, '+INPUT')
        self.ncontext = self._count(fg, R, '+CONTEXT')
        self.noutput = self._count(fg, R, '+OUTPUT')
        self.nslots = self.ninput + self.ncontext
        pos = fg.type(fg.get(R, '+POSITION'))
        self.position = parse_position(pos[1:-1]) if pos.startswith('"') else []
        # constraints checked while matching (no output side)
        self.checks = [c for c in self.position if 'O' not in (c.lhs[0], c.rhs[0])]
        # the same, with slot indices: (kind, lhs anchor or None, lhs slot, rhs anchor or None, rhs slot)
        self.fast_checks = [(c.kind, c.lhs[0] if c.lhs[0] in '^$' else None,
                             None if c.lhs[0] in '^$' else self.index_of(c.lhs),
                             c.rhs[0] if c.rhs[0] in '^$' else None,
                             None if c.rhs[0] in '^$' else self.index_of(c.rhs)) for c in self.checks]
        self.paths = self.slot_paths(fg)
        # where each output has strings with ${...}: [(feature ids, string type)]
        self.fill_paths = [[] for _ in range(self.noutput)]
        for i in range(self.noutput):
            stack, seen = [(fg._check(C.get(R, self.paths[self.nslots + i])), [])], set()
            while stack:
                n, path = stack.pop()
                n = C.deref(n)
                t = fg.type_names[C.type(n)]
                if t[0] == '"' and '${' in t:
                    self.fill_paths[i].append((path, t))
                if n in seen:
                    continue
                seen.add(n)
                stack.extend((v, path + [f]) for f, v in C.arcs(n))
        self.backrefs = '${' in tdl.format(mapper.fg.g.instances[name])
        self.regex = [[] for _ in range(self.nslots)]      # per slot: [(feature ids, label, compiled)]
        for path, pat in mapper.rule_regexes(name):
            slot = self._slot(path)
            if slot is None:
                continue
            k, sub = slot
            self.regex[k].append(([fg.fid(f) for f in sub], '.'.join(sub), _compile(pat)))

    def _slot(self, path):
        if not path or path[0] not in ('+INPUT', '+CONTEXT'):
            return None
        k, i = 0, 1
        while i < len(path) and path[i] == 'REST':
            k, i = k + 1, i + 1
        if i >= len(path) or path[i] != 'FIRST':
            return None
        if path[0] == '+CONTEXT':
            k += self.ninput
        return k, tuple(path[i + 1:])

    @staticmethod
    def _count(fg, R, feat):
        n, lst = 0, fg.get(R, feat)
        while True:
            t = fg.type(lst)
            if t in (fg.g.NULL, fg.g.LIST):
                return n
            n += 1
            lst = fg.get(lst, 'REST')

    def slot_paths(self, fg):
        """Feature-id paths from the rule's root to each slot and output."""
        out = []
        for feat, n in (('+INPUT', self.ninput), ('+CONTEXT', self.ncontext), ('+OUTPUT', self.noutput)):
            for i in range(n):
                out.append([fg.fid(feat)] + [fg.fid('REST')] * i + [fg.fid('FIRST')])
        return out

    def index(self, side):
        """Slot index of an I or C side."""
        return side[1] + (self.ninput if side[0] == 'C' else 0)

    def index_of(self, side):
        return side[1] + (self._ninput if side[0] == 'C' else 0)


# --------------------------------------------------------------------------
# the lattice


class Vertex:
    __slots__ = ('followers', 'id', 'mark')

    def __init__(self, vid):
        self.followers, self.id, self.mark = [], vid, 0


class Edge:
    __slots__ = ('frm', 'to', 'key', 'node', 'form', 'cfrom', 'cto', 'strings')

    def __init__(self, frm, to, key, node, form, cfrom, cto):
        self.frm, self.to, self.key, self.node = frm, to, key, node
        self.form, self.cfrom, self.cto = form, cfrom, cto
        self.strings = {}


class Lattice:
    def __init__(self, n):
        self.vertices = [Vertex(i) for i in range(n + 1)]
        self.start, self.end = self.vertices[0], self.vertices[-1]
        self.edges = []
        self.next_id = 10000
        self._reach = {}                # (a, b) -> follows(a, b), until the lattice changes

    def new_vertex(self):
        v = Vertex(self.next_id)
        self.next_id += 1
        self.vertices.append(v)
        return v

    def add(self, e):
        self.edges.append(e)
        e.frm.followers.append(e)
        self._reach.clear()

    def remove(self, e):
        self._reach.clear()
        self.edges.remove(e)
        e.frm.followers.remove(e)
        self._maybe_dead(e.frm)
        self._maybe_dead(e.to)

    def _maybe_dead(self, v):
        for e in self.edges:
            if e.to is v or e.frm is v:
                return
        if v is self.start or v is self.end:
            return
        self.vertices.remove(v)

    def follows(self, a, b):
        """Whether vertex a can be reached from vertex b (a is not b)."""
        if a is b:
            return False
        key = (id(a), id(b))
        hit = self._reach.get(key)
        if hit is not None:
            return hit
        seen, stack, found = set(), [b], False
        while stack:
            v = stack.pop()
            if v is a:
                found = True
                break
            if id(v) in seen:
                continue
            seen.add(id(v))
            stack.extend(e.to for e in v.followers)
        self._reach[key] = found
        return found

    def sort(self):
        """ACE's sort_lattice: vertex numbers in topological order."""
        for v in self.vertices:
            v.mark = 0
        counter = [len(self.vertices) - 1]

        def visit(v):
            stack = [(v, 0)]
            while stack:
                u, i = stack.pop()
                if i == 0 and u.mark:
                    continue
                if i < len(u.followers):
                    stack.append((u, i + 1))
                    w = u.followers[i].to
                    if not w.mark:
                        stack.append((w, 0))
                    continue
                if not u.mark:
                    u.id = counter[0]
                    counter[0] -= 1
                    u.mark = 1
        visit(self.end)
        for v in list(self.vertices):
            if v is not self.start:
                visit(v)
        visit(self.start)


# --------------------------------------------------------------------------
# the mapper


class TokenMapper:
    """Token mapping with the rules of a loaded grammar (a FastGrammar whose
    Grammar loaded the `token-mapping-rule` instances).

    `map(tokens)` takes the initial lattice as [(form, cfrom, cto, tdl)],
    e.g. from orca.preprocess.Preprocessor.lattice (`InitialToken.tdl`), and
    returns the final token chart as [(start, end, cfrom, cto, tdl)], the
    form `orca.tokens.token_chart` returns.

    ACE's unifier works in "generations": a unification is temporary and
    stays in force, for everything unified afterwards, until the generation
    is bumped. ACE does not bump it everywhere, so a few unifications leak
    into later checks: after a rule's "possible map" is computed, the last
    check (last slot, last edge) is still in force when the search for a
    match starts, and so is the last check made for an edge a rule has just
    added. A first candidate that does not unify with that leftover is
    rejected. This changes results (e.g. which of two near-identical name
    tokens `uniq_tmr` removes), so by default (`ace_compatible=True`) the
    mapper keeps ACE's generations: a bump undoes the core's trail back to
    `self.gm`, and nothing else is undone. This is what the treebank's token
    charts were made with. With `ace_compatible=False`, every check starts
    from a clean state (nothing left over from earlier checks), which is
    what the rules mean."""

    def __init__(self, fg, ace_compatible=True):
        self.fg = fg
        self.ace_compatible = ace_compatible
        g = fg.g
        self.names = [n for n, s in g.status.items() if s == 'token-mapping-rule']
        self.rules = [Rule(self, n) for n in self.names]
        paths = {}
        for r in self.rules:
            for regs in r.regex:
                for ids, label, _ in regs:
                    paths[label] = ids
        self.string_paths = paths           # every path a rule's regex reads
        self.stats = {'applications': 0}
        self._texts = {}
        self.failed = set()          # unifications that failed with nothing in force (see _unify)
        self.trace = None           # a list: (rule, input forms, output texts) of every application

    def rule_regexes(self, name):
        """Regular expressions of a rule's definition and of the types above it."""
        g = self.fg.g
        out = _regexes(g.instances[name], [], [])
        d = g.instances[name]
        todo = [str(t).lower() for t in d.supertypes if type(t) is tdl.TypeIdentifier]
        seen = set()
        while todo:
            t = todo.pop()
            if t in seen:
                continue
            seen.add(t)
            for td in g.h.definitions.get(t, []):
                out += _regexes(td, [], [])
            todo += g.h.parents.get(t, [])
        return out

    # -- generations ---------------------------------------------------------

    def bump(self):
        C.undo(self.gm)

    def _edge(self, frm, to, key, node):
        """A new lattice edge with its structure and that structure's
        encoding; call only when no temporary unification is in force (the
        structure is made permanent)."""
        fg = self.fg
        strings = {label: _string_at(fg, node, ids) for label, ids in self.string_paths.items()}
        for f in ('+FORM', '+FROM', '+TO'):
            strings.setdefault(f, _string_at(fg, node, [fg.fid(f)]))
        self.gm = C.mark()

        def num(s):
            m = re.match(r'-?\d+', s or '')
            return int(m.group()) if m else 0
        e = Edge(frm, to, key, node, strings['+FORM'], num(strings['+FROM']), num(strings['+TO']))
        e.strings = strings
        return e

    # -- one sentence ------------------------------------------------------

    def map(self, tokens):
        fg = self.fg
        fg.reset()
        self.gm = C.mark()
        lat = Lattice(len(tokens))
        for i, (form, cfrom, cto, text) in enumerate(tokens):
            node = build(fg, text)
            lat.add(self._edge(lat.vertices[i], lat.vertices[i + 1], encode(fg, node), node))
        self.spots = {}
        for r in self.rules:
            R = fg.instance(r.name)
            self.spots[r.name] = [fg._check(C.get(R, p)) for p in r.paths]
        self.gm = C.mark()
        for r in self.rules:
            possible = None
            while True:
                if possible is None:
                    possible, ok = self._possible(lat, r)
                    if not ok:
                        break
                if not self._apply(lat, r, possible):
                    break
        lat.sort()
        texts = self._texts
        if len(texts) > 200000:
            texts.clear()
        out = []
        for e in lat.edges:
            t = texts.get(e.key)
            if t is None:
                t = texts[e.key] = text_of(fg, e.key)
            out.append((e.frm.id, e.to.id, e.cfrom, e.cto, t))
        return out

    def _regex(self, r, k, e, caps):
        found = {}
        for ids, label, rx in r.regex[k]:
            s = e.strings.get(label)
            if s is None or len(s.encode()) >= 254:
                return False
            m = rx.match(s)
            if m is None:
                return False
            found[label] = m
        caps[k] = found
        return True

    def _pure(self, lat, r, slots, frm, to, caps):
        """The checks of lattice_rule_matches that unify nothing: position
        constraints among slots frm..to-1 and their regexes."""
        for kind, la, lk, ra, rk in r.fast_checks:
            if lk is not None and (lk >= to or lk < frm):
                continue
            if rk is not None and (rk >= to or rk < frm):
                continue
            a = slots[lk] if lk is not None else None
            b = slots[rk] if rk is not None else None
            if kind == '<':
                if la == '^':
                    if lat.start is not b.frm:
                        return False
                elif ra == '$':
                    if lat.end is not a.to:
                        return False
                elif a.to is not b.frm:
                    return False
            elif kind == '<<':
                if not (a.to is b.frm or lat.follows(b.frm, a.to)):
                    return False
            else:                                   # '@': a covers b
                if not ((b.frm is a.frm or lat.follows(b.frm, a.frm))
                        and (a.to is b.to or lat.follows(a.to, b.to))):
                    return False
        for k in range(frm, to):
            if r.regex[k] and not self._regex(r, k, slots[k], caps):
                return False
            if not r.regex[k]:
                caps[k] = None
        return True

    def _unify(self, r, slots, frm, to):
        """The unification part of lattice_rule_matches: slots frm..to-1
        into the rule, temporarily; a failure bumps the generation. A
        failure that happened with no unification in force is remembered
        (by rule, slots and the edges' encodings): it will happen again."""
        if not self.ace_compatible:
            self.bump()
        clean = C.mark() == self.gm
        if clean:
            key = (r.name, frm, tuple(e.key for e in slots[frm:to]))
            if key in self.failed:
                return False
        spots = self.spots[r.name]
        for k in range(frm, to):
            if not isinstance(C.unify(spots[k], slots[k].node), int):
                self.bump()
                if clean:
                    if len(self.failed) > 500000:
                        self.failed.clear()
                    self.failed.add(key)
                return False
        return True

    def _matches(self, lat, r, slots, frm, to, caps):
        """ACE's lattice_rule_matches for slots frm..to-1: position
        constraints among them, their regexes, then (temporary) unification
        with the rule; a failed unification bumps the generation."""
        return self._pure(lat, r, slots, frm, to, caps) and self._unify(r, slots, frm, to)

    def _possible(self, lat, r):
        """ACE's possible map: which edges can fill each slot, checked one
        slot at a time; (map, False) if some slot has no candidate. None for
        rules with one slot (ACE has no map for them)."""
        if r.nslots <= 1:
            return None, True
        poss = {e: [False] * r.nslots for e in lat.edges}
        slots, caps = [None] * r.nslots, [None] * r.nslots
        for k in range(r.nslots):
            count = 0
            for e in lat.edges:
                slots[k] = e
                self.bump()
                ok = self._matches(lat, r, slots, k, k + 1, caps)
                poss[e][k] = ok
                count += ok
            if not count:
                return poss, False
        return poss, True

    def _apply(self, lat, r, possible):
        """ACE's apply_lattice_rule: the first match (depth first, slots in
        order, edges in lattice order) whose application changes the
        lattice is applied; the number of edges added and removed."""
        slots, caps = [None] * r.nslots, [None] * r.nslots
        return self._search(lat, r, possible, slots, caps, 0)

    def _search(self, lat, r, possible, slots, caps, have):
        """apply_lattice_rule1. The checks without side effects for the slot
        just filled were made by the caller; here the prefix is unified
        again, as ACE does."""
        if have > 0 and not self._unify(r, slots, 0, have):
            return 0
        if have == r.nslots:
            spots = self.spots[r.name]
            copies = [C.copy(spots[r.nslots + i]) for i in range(r.noutput)]
            self.bump()
            if r.backrefs:
                for i, c in enumerate(copies):
                    self._fill(r, caps, i, c)
            outs = [encode(self.fg, c) for c in copies]      # expanded for good: no unification in force
            self.gm = C.mark()
            return self._output(lat, r, possible, slots, caps, outs, copies)
        if have:
            self.bump()
        for e in list(lat.edges):
            if possible is not None and not possible[e][have]:
                continue
            if any(s is e for s in slots[:have]):
                continue
            slots[have] = e
            if not self._pure(lat, r, slots, 0, have + 1, caps):
                continue
            n = self._search(lat, r, possible, slots, caps, have + 1)
            if n:
                return n
        return 0

    def _backref(self, r, caps, expr):
        """The text of one ${...} reference: ${I1:+FORM:1}, ${lc(C1:+FORM:2)}."""
        lower = upper = False
        if expr.startswith('lc('):
            expr, lower = expr[3:], True
        elif expr.startswith('uc('):
            expr, upper = expr[3:], True
        parts = expr.split(':')
        src, path, group = parts[0], parts[1], int(re.match(r'\d+', parts[2]).group())
        k = int(src[1]) - 1 + (r.ninput if src[0] == 'C' else 0)
        s = caps[k][path].group(group) or ''
        if lower:
            s = ''.join(c.lower() if len(c.lower()) == 1 else c for c in s)
        if upper:
            s = ''.join(c.upper() if len(c.upper()) == 1 else c for c in s)
        return s

    def _fill(self, r, caps, i, node):
        """Fill in the ${...} strings of copied output i (ACE's
        replace_backrefs: only strings that are still the rule's own)."""
        fg = self.fg
        for path, t in r.fill_paths[i]:
            n = C.get(node, path)
            if isinstance(n, int) and fg.type_names[C.type(n)] == t:
                body = BACKREF.sub(lambda m: self._backref(r, caps, m.group(1)), t[1:-1])
                C.set_type(n, fg.tid('"' + body + '"'))

    def _output(self, lat, r, possible, slots, caps, outs, nodes):
        """ACE's lattice_mapping_rule_output (called right after a bump).
        `outs` are the encodings of the copied outputs `nodes`."""
        frm, to = [None] * r.noutput, [None] * r.noutput
        for c in r.position:
            (lw, li), (rw, ri) = c.lhs, c.rhs
            if c.kind == '<':
                if lw == 'O' and rw == 'O':
                    v = lat.new_vertex()
                    to[li], frm[ri] = v, v
                elif lw == 'O':
                    to[li] = slots[r.index(c.rhs)].frm
                elif rw == 'O':
                    frm[ri] = slots[r.index(c.lhs)].to
            elif c.kind == '@':
                if lw == 'O' and rw != 'O':
                    rhs = slots[r.index(c.rhs)]
                    if to[li] is None or lat.follows(rhs.to, to[li]):
                        to[li] = rhs.to
                    if frm[li] is None or lat.follows(frm[li], rhs.frm):
                        frm[li] = rhs.frm
                elif rw == 'O' and lw != 'O':
                    lhs = slots[r.index(c.lhs)]
                    if to[ri] is None:
                        to[ri] = lhs.to
                    if frm[ri] is None:
                        frm[ri] = lhs.frm
        added = removed = 0
        saved, new_texts = [None] * r.noutput, []
        inputs = slots[:r.ninput]
        for i, t in enumerate(outs):
            same = None
            for e in frm[i].followers:
                if e.to is not to[i]:
                    continue
                self.bump()                     # each comparison is a new generation in ACE
                if e.key == t:
                    same = e
                    break
            if same is not None:
                saved[i] = same
                continue
            self.bump()
            e = self._edge(frm[i], to[i], t, nodes[i])
            if possible is not None:
                ps, pc = [None] * r.nslots, [None] * r.nslots
                flags = []
                for k in range(r.nslots):
                    ps[k] = e
                    self.bump()
                    flags.append(self._matches(lat, r, ps, k, k + 1, pc))
                possible[e] = flags
            lat.add(e)
            new_texts.append(t)
            added += 1
        for e in inputs:
            if any(s is e for s in saved):
                continue
            if possible is not None:
                possible.pop(e, None)
            lat.remove(e)
            removed += 1
        if added or removed:
            self.stats['applications'] += 1
            if self.trace is not None:
                self.trace.append((r.name, [e.form for e in inputs], new_texts))
        return added + removed


def native_token_chart(sentence, fg, mapper=None, preprocessor=None, config=None):
    """The final token chart of one sentence without ACE, in the form
    `orca.tokens.token_chart` returns: REPP and tagger (orca.preprocess),
    then token mapping. Pass a TokenMapper and a Preprocessor to reuse them
    (a Preprocessor may carry another tagger); otherwise they are made from
    `config` (the grammar's ace/config.tdl). Clears the FastGrammar's arena
    (see TokenMapper)."""
    from .preprocess import Preprocessor
    mapper = mapper or TokenMapper(fg)
    preprocessor = preprocessor or Preprocessor(config)
    toks = preprocessor.lattice(sentence)
    return mapper.map([(t.form, t.cfrom, t.cto, t.tdl(i)) for i, t in enumerate(toks)])

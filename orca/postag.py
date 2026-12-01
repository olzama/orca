"""POS tags from Orca's supertagger (roadmap O121, step 2).

The ERG uses the PTB tag on each token for unknown words: its generic lexical entries require a tag (`gle.tdl`),
token mapping builds the unknown-word predicate from it (`_automaker/nn_u_unknown`), and the NNP tag lets a
capitalized word be a name. ACE's tagger (TnT, trained on the WSJ) chooses the tag without knowing the analysis.
Here the tag comes from the supertagger's first-ranked lexical type instead:

- A table, learned from the gold training trees, counts the tag TnT gave to each token under each lexical type
  with its inflectional rules (`n_-_c_le` + `n_pl_olr` -> NNS 98%, ...).
- `consistent`: keep TnT's tag when it is a tag that the predicted type takes (at least `MIN_SHARE` of its
  tokens in training); otherwise use the predicted type's most frequent tag.
- `full`: always use the predicted type's most frequent tag (a tagger made only from the supertagger).

Tags are given per REPP token (what TnT tags, before token mapping). The supertagger labels the tokens of the
final token chart; a REPP token takes the derived tag when it lies inside exactly one chart token that covers no
other REPP token, or, when token mapping split it, from the last chart token inside it. Everything else keeps
TnT's tag, as do the second and later tokens of a multiword entry (`<cont>`)."""
import json
import re

MIN_SHARE = 0.05
PUNCT_RULE = re.compile(r'^w_.*_plr$')


def key_of(leaf_label):
    """(lextype, inflectional rules) of a leaf label `lextype|lexrules|unaries` or of a row's two fields;
    punctuation rules (w_..._plr) are left out: they do not change the word's tag."""
    lextype, rules = leaf_label[0], leaf_label[1]
    rules = ' '.join(r for r in rules.split() if not PUNCT_RULE.match(r))
    return f'{lextype}|{rules}'


class TagTable:
    def __init__(self, path):
        d = json.load(open(path))
        self.counts = d['counts']                  # key -> {tag: n}
        self.by_type = d['by_type']                # lextype -> {tag: n}

    def dist(self, lextype, rules):
        c = self.counts.get(key_of((lextype, rules))) or self.by_type.get(lextype)
        if not c:
            return None
        n = sum(c.values())
        return {t: k / n for t, k in c.items()}

    def tag(self, lextype, rules, tnt, mode):
        """The tag for a token whose predicted type is lextype+rules and whose TnT tag is tnt; None = keep TnT's."""
        d = self.dist(lextype, rules)
        if not d:
            return None
        best = max(d, key=d.get)
        if mode == 'full':
            return best
        return None if d.get(tnt, 0.0) >= MIN_SHARE else best


def align(repp, spans):
    """For each REPP token (form, cfrom, cto, ...), the index of the chart token whose label gives its tag, or None:
    the last chart token inside it, else the one chart token around it if that covers no other REPP token."""
    out = []
    for r in repp:
        a, b = r[1], r[2]
        inside = [j for j, (x, y) in enumerate(spans) if x >= a and y <= b]
        cover = [j for j, (x, y) in enumerate(spans) if x <= a and y >= b]
        j = None
        if inside:
            j = inside[-1]
        elif len(cover) == 1:
            x, y = spans[cover[0]]
            if not [q for q in repp if q[1] >= x and q[2] <= y and (q[1], q[2]) != (a, b)]:
                j = cover[0]
        out.append(j)
    return out


def derive(repp, path_spans, leaves, table, mode):
    """Tags for the REPP tokens.

    repp: [(form, cfrom, cto, tnt_tag)]; path_spans: [(cfrom, cto)] of the chart tokens the supertagger labeled;
    leaves: their first-ranked leaf labels (`lextype|lexrules|unaries`). Returns [(tag, changed)]."""
    out = []
    for (form, a, b, tnt), j in zip(repp, align(repp, path_spans)):
        tag = None
        if j is not None:
            parts = leaves[j].split('|')
            if parts[0] not in ('<cont>', '<unk>') and len(parts) >= 2:
                tag = table.tag(parts[0], parts[1], tnt, mode)
        out.append((tag or tnt, bool(tag) and tag != tnt))
    return out


class FixedTagger:
    """A tagger for orca.preprocess.Preprocessor that returns tags set beforehand (one sentence at a time)."""
    def __init__(self):
        self.tags = None

    def tag(self, forms):
        assert self.tags is not None and len(self.tags) == len(forms), (self.tags, forms)
        return list(self.tags)


def yy_input(repp, tags):
    """ACE's YY input (`ace -y`) for REPP tokens [(form, cfrom, cto, tnt_tag)] with the given tags, one tag per
    token at probability 1. With TnT's own tags this gives exactly ACE's own parse (checked on Redwoods dev, O121)."""
    toks = []
    for i, ((f, x, y, _), t) in enumerate(zip(repp, tags)):
        esc = f.replace('\\', '\\\\').replace('"', '\\"')
        toks.append(f'({i + 1}, {i}, {i + 1}, <{x}:{y}>, 1, "{esc}", 0, "null"' + (f', "{t}" 1.0)' if t else ')'))
    return ''.join(toks)

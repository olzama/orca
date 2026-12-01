#!/usr/bin/env python3
"""Parse raw sentences with the full Orca pipeline, one sentence at a time.

Steps, each timed:
  1. tokens:  the grammar's own preprocessing (REPP, POS tags, token
              mapping): Orca's own (orca/preprocess.py, orca/tokenmap.py;
              the same chart as ACE's), or with --preprocess ace from ACE
              without parsing (orca.tokens)
  2. tag:     the tagger's k best labels per token
  3. repair:  best-first replay over the labels until up to --kbest
              derivations are accepted (scripts/repair.py)
  4. rank:    the ERG's MaxEnt model picks one of them (scripts/rerank.py)
  5. MRS:     the chosen derivation is replayed and its MRS read off

Usage:
    orca_parse.py [--tagger MODEL_DIR] "Sentence one." ["Sentence two." ...]
    orca_parse.py --eval SPLIT_DIR --gold DATA/dev.jsonl --out FILE.json   (raw-text run on a split)
"""
import argparse
import json
import math
import os
import sys
import time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
sys.setrecursionlimit(20000)

DEFAULTS = {
    'grammar': os.path.join(ROOT, 'data/erg/2025/english.tdl'),
    'tagger': os.path.join(ROOT, 'data/models/tagger-2025bothsurf-debertav3large'),   # the headline tagger (word forms as typed)
    'ace': os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace'),   # ORCA_ACE: the binary on another machine
    'dat': os.path.join(ROOT, 'data/ace/erg-2025.dat'),
    # O122: how often each lexical entry occurs in the gold derivations of the Redwoods training profiles
    # (scripts/entry_choice.py counts); orders entries of the same type that fit the same word
    'entry_counts': os.path.join(ROOT, 'analysis/entry-choice/train-entry-counts.json'),
    'feature_order': os.path.join(ROOT, 'analysis/native-preprocessing/ace-feature-order.json'),   # how ACE prints token structures
}
# O121 (decided 1 Dec): raw text is parsed with POS tags derived from the supertagger, and with the retry for
# generic entries; Parser(**RAW_TEXT). Comparisons with Redwoods gold keep TnT's tags (Parser's defaults, --eval),
# because the treebank was built with them and follows them where they are wrong.
RAW_TEXT = {'pos_tags': 'consistent', 'tag_from_supertagger': 'retry'}


def dmrs_json(m):
    """The DMRS of an MRS in the form the walkthrough's drawing code takes:
    nodes [pred, carg], links [from, to, role, post], top (node index)."""
    from delphin import dmrs
    d = dmrs.from_mrs(m)
    idx = {n.id: i for i, n in enumerate(d.nodes)}
    return {'nodes': [[n.predicate, n.carg] for n in d.nodes],
            'links': [[idx[l.start], idx[l.end], l.role, l.post] for l in d.links if l.start in idx and l.end in idx],
            'top': idx.get(d.top)}

# sentences whose token charts show every feature of the ERG's token structures (names, numbers, dates,
# punctuation, brackets, quotes, hyphens, unknown words, e-mail and URL), for ACE's printing order (O121)
POS_ORDER_SENTENCES = [
    'Kim\'s "cordless" phones (the $1,200.50 ones) cost 30% more on 3/4/2025 -- e-mail kim@example.com or see http://www.example.com/x.',
    'The automaker\'s shares tumbled 5.2 points at 10:30am, didn\'t they?',
    'Dr. O\'Neill-Smith sold IBM 3 1/2 million twenty-two-year-old Zorblaxes in 1999!',
]


class Parser:
    def __init__(self, grammar=DEFAULTS['grammar'], tagger=DEFAULTS['tagger'], ace=DEFAULTS['ace'],
                 dat=DEFAULTS['dat'], k=5, kbest=30, budget=600, fanout=8, min_prob=0.001, device=None,
                 all_mrs=False, commit=False, commit_min=0, root_focus=False, locate_missing=True,
                 normalized_lookup=True, patterns=None, pattern_weight=1.0, pattern_only_new=False,
                 fragments=False, mode='replay', chart_k=5, chart_min_prob=0.001, chart_timeout=60, label_filter=None,
                 label_map=None, word_fallback=True, readings=1, margin=None, lexical_filter=True,
                 tag_from_supertagger=False, retag_exclude=(), pos_tags=None, pos_table=None, ensemble=(),
                 entry_order='treebank', preprocess='native', ace_compatible=True):
        import torch
        from transformers import AutoTokenizer
        import repair
        from orca.maxent import MaxEnt
        from orca.tfs.fast import FastGrammar
        from orca.tfs.grammar import Grammar
        from orca.tfs.lexicon import Lexicon
        from orca.tokens import known_words
        from train_tagger import Tagger
        self.torch, self.repair = torch, repair
        self.ace, self.dat, self.k = ace, dat, k
        self.normalized_lookup = normalized_lookup     # replay with the preprocessed token forms (ACE's +FORM), tag the text as typed
        self.all_mrs = all_mrs                          # also read off the MRS of every accepted derivation
        self.fragments = fragments                      # with no full analysis, give labeled fragments (scripts/fragments.py); never counted
        self.readings, self.margin = readings, margin   # O97: up to `readings` distinct readings, those within `margin` (MaxEnt, log space) of the best
        self.patterns = None                            # learned repair patterns (scripts/repair_patterns.py)
        if patterns:
            from repair_patterns import Patterns
            self.patterns = Patterns(patterns, weight=pattern_weight, only_new=pattern_only_new)
            self.patterns_name = os.path.basename(patterns)
        self.args = SimpleNamespace(cache=True, kbest=kbest, budget=budget, fanout=fanout, min_prob=min_prob,
                                    commit=commit, commit_min=commit_min, root_focus=root_focus,
                                    label_filter=label_filter)   # scripts/label_filter.py: skip label sequences the grammar can never accept
        self.device = torch.device(device or ('cuda' if torch.cuda.is_available() else 'cpu'))
        labels = json.load(open(os.path.join(tagger, 'labels.json')))
        self.itos = {'leaf': labels['leaf'], 'tree': labels['tree']}
        self.surface = labels.get('forms') == 'surface'   # trained on the text as typed (scripts/surface_forms.py)
        self.stoi = {k: {l: i for i, l in enumerate(v)} for k, v in self.itos.items()}
        self.tok = AutoTokenizer.from_pretrained(labels['encoder'])
        self.model = Tagger(labels['encoder'], len(self.itos['leaf']), len(self.itos['tree'])).to(self.device)
        self.model.load_state_dict(torch.load(os.path.join(tagger, 'model.pt'), map_location=self.device), strict=False)
        self.model.eval()
        # Averaging taggers (O73): further models' label probabilities averaged per word with the main tagger's, as
        # scripts/ensemble_tags.py does on cached tags (each model's top 10, union renormalized, top k kept)
        self.members = []
        for d in ensemble:
            lb = json.load(open(os.path.join(d, 'labels.json')))
            assert lb.get('forms') == labels.get('forms'), f'{d}: word forms differ from the main tagger'
            it = {'leaf': lb['leaf'], 'tree': lb['tree']}
            m = Tagger(lb['encoder'], len(it['leaf']), len(it['tree']))
            m.load_state_dict(torch.load(os.path.join(d, 'model.pt'), map_location='cpu'), strict=False)
            if self.device.type == 'cuda':
                m.half()          # seven large taggers do not fit one 11 GB GPU in fp32; tagging runs under fp16 autocast anyway
            m.to(self.device).eval()
            tk = self.tok if lb['encoder'] == labels['encoder'] else AutoTokenizer.from_pretrained(lb['encoder'])
            self.members.append((tk, m, it, {k: {l: i for i, l in enumerate(v)} for k, v in it.items()}))
        gdir = os.path.dirname(grammar)
        g = Grammar(grammar)
        self.lx = Lexicon(g, gdir)
        self.lx.locate_missing = locate_missing
        self.lx.word_fallback = word_fallback      # O91: a word without an entry of the proposed type: its entries of the same part of speech
        # O122: entries of the same type that fit the same word (mate_v2 / mat_v1 for "mating") get the same ranking-model
        # score, so replay keeps the first one tried: 'treebank' tries the one the training treebank uses most often
        # first, 'fixed' keeps the lexicon's lookup order
        assert entry_order in ('treebank', 'fixed'), entry_order
        if entry_order == 'treebank':
            self.lx.entry_counts = json.load(open(DEFAULTS['entry_counts']))['counts']
        self.entry_order = entry_order
        self.known = known_words(self.lx)
        self.me = MaxEnt(os.path.join(gdir, 'redwoods.mem'))
        self.generic = lambda e: g.status.get(e) == 'generic-lex-entry'
        self.fg = FastGrammar(g)
        # O121: a generic entry the tagger chose gets its token with the POS tag the entry requires, where TnT's tag
        # does not license it (orca/tfs/fast.py, orca.tokens.retag); replay and fallback modes, not ACE's chart.
        # 'always': in every search; 'retry': only in a second search when the first (TnT's tags) found nothing
        if tag_from_supertagger is True:
            tag_from_supertagger = 'always'
        assert tag_from_supertagger in (False, None, 'always', 'retry'), tag_from_supertagger
        self.retag_mode = tag_from_supertagger or None
        self.fg.retag_exclude = frozenset(retag_exclude)
        self._set_retag(self.retag_mode == 'always')
        # O121 step 2: POS tags from the supertagger's first-ranked lexical types (orca/postag.py): 'consistent'
        # (TnT's tag unless the predicted type never takes it) or 'full'. The token chart is then rebuilt by Orca's
        # own preprocessing (orca/tokenmap.py) with those tags, where they differ from TnT's.
        assert pos_tags in (None, 'consistent', 'full'), pos_tags
        self.pos_tags = pos_tags
        self.pos_yy = None
        if pos_tags:
            from orca.postag import FixedTagger, TagTable
            from orca.preprocess import Preprocessor
            from orca.tokenmap import TokenMapper
            self.pos_table = TagTable(pos_table or os.path.join(ROOT, 'data/pos-from-supertagger/table.json'))
            self.pos_fixed = FixedTagger()
            self.pos_tnt = Preprocessor(os.path.join(gdir, 'ace/config.tdl'))
            self.pos_pre = Preprocessor(os.path.join(gdir, 'ace/config.tdl'), tagger=self.pos_fixed)
            self.pos_mapper = TokenMapper(self.fg, ace_compatible=ace_compatible)
            self._ace_feature_order()
        # O101: the token chart from Orca's own preprocessing (orca/preprocess.py: REPP and TnT's model; orca/tokenmap.py:
        # the grammar's token mapping), identical to ACE's on dev and train, so replay needs no ACE process; the default
        # since 1 Dec (replay on Redwoods dev gives the same result on all 2,062 items, token chart about 40% faster).
        # 'ace' keeps ACE's chart. ace_compatible keeps a quirk of ACE's unifier in token mapping (see orca.tokenmap.TokenMapper);
        # without it 15 dev items (mixed-case names) get a more general token
        assert preprocess in ('ace', 'native'), preprocess
        self.preprocess = preprocess
        if preprocess == 'native':
            from orca.preprocess import Preprocessor
            from orca.tokenmap import TokenMapper
            self.native_pre = Preprocessor(os.path.join(gdir, 'ace/config.tdl'))
            self.native_mapper = TokenMapper(self.fg, ace_compatible=ace_compatible)
            self._ace_feature_order()
        if lexical_filter:                          # O105: the grammar's lexical filtering of generic entries (orca/tfs/lexfilter.py)
            from orca.tfs.lexfilter import LexicalFilter
            self.lx.lexical_filter = LexicalFilter(self.fg, self.lx)
        if label_map:                               # O91: the tagger's grammar names mapped onto this grammar version (scripts/label_map.py)
            lm = json.load(open(label_map))
            self.lx.type_map, self.lx.rule_map = lm['types'], lm['rules']
            self.fg.rule_map = lm['rules']
        for name, status in g.status.items():           # rule templates, built once
            if status in ('rule', 'lex-rule'):
                self.fg.instance(name)
        self.tagger_name = os.path.basename(os.path.normpath(tagger))
        if ensemble:
            self.tagger_name += ' + ' + ', '.join(os.path.basename(os.path.normpath(d)) for d in ensemble)
        # mode: 'replay' (the tagger's labels replayed and repaired), 'chart' (ACE restricted to the
        # tagger's lexical entries, scripts/supertag_ace.py), or 'fallback' (replay; chart where replay finds nothing)
        assert mode in ('replay', 'chart', 'fallback'), mode
        self.mode, self.chart_k, self.chart_min_prob, self.chart_timeout = mode, chart_k, chart_min_prob, chart_timeout
        if mode != 'replay':
            from supertag_ace import chart_index
            self.chart_orth, self.chart_generic = chart_index(self.lx)

    def _ace_feature_order(self):
        """A chart Orca builds itself must print its structures as ACE does (orca.tokens reads them as text): ACE's
        printing order, saved from ACE's charts of POS_ORDER_SENTENCES (orca.tokenmap.ace_feature_order)."""
        self.fg.feature_order = json.load(open(DEFAULTS['feature_order']))['order']

    def token_chart(self, text):
        """The sentence's final token chart, from ACE or from Orca's own preprocessing (O101)."""
        if self.preprocess == 'native':
            from orca.tokenmap import native_token_chart
            return native_token_chart(text, self.fg, self.native_mapper, self.native_pre)
        from orca.tokens import token_chart
        return token_chart(text, self.ace, self.dat)

    def _set_retag(self, on):
        """Switch retagged tokens (O121) on or off; the lexical filter's memo depends on it, so it is cleared."""
        if self.fg.tag_from_supertagger != on:
            self.fg.tag_from_supertagger = on
            self.fg.reset()
            lf = getattr(self.lx, 'lexical_filter', None)
            if lf is not None:
                lf.memo.clear()

    def fragment_output(self, rforms, forms, path, first):
        """Partial analysis from the tagger's first guess (scripts/fragments.py), as output:
        {'result', 'pieces': [{from, to, words, root rule, mrs, mrs_view}]}; from/to are
        character offsets, words the covered tokens. Not an analysis: never counted."""
        from delphin.codecs import simplemrs
        from fragments import mrs_view, partial_analysis
        pa = partial_analysis(self.fg, self.lx, rforms, first['leaf'], first['tree'], [p[1] for p in path])
        pieces = []
        for s, e, label, m in pa['pieces']:
            pieces.append({'from': path[s][2][0], 'to': path[e - 1][2][1], 'words': ' '.join(forms[s:e]),
                           'tokens': [s, e], 'root rule': label, 'mrs': simplemrs.encode(m, indent=True),
                           'mrs_view': mrs_view(m)})
        return {'result': pa['result'], 'robust root': pa.get('root'), 'pieces': pieces}

    def retag_pos(self, text, path, forms, top, out):
        """O121 step 2: tags from the supertagger's first leaves; where any differs from TnT's, the token chart is
        rebuilt natively with them and the new path tagged again."""
        from orca.postag import derive
        from orca.tokenmap import native_token_chart
        from orca.tokens import lattice_path
        toks = self.pos_tnt.lattice(text)
        repp = [(t.form, t.cfrom, t.cto, t.tags[0][0] if t.tags else None) for t in toks]
        # the tagger's guess can change with the new chart (other tokens, other case), so the tags are derived
        # again from it until they no longer change (at most three rounds)
        current = [r[3] for r in repp]
        for _ in range(3):
            tags = [t for t, _ in derive(repp, [p[2] for p in path], [x[0][0] for x in top['leaf']],
                                         self.pos_table, self.pos_tags)]
            if tags == current:
                break
            current = tags
            self.pos_fixed.tags = tags
            path = lattice_path(native_token_chart(text, self.fg, self.pos_mapper, self.pos_pre), self.known)
            self.fg.reset()
            forms = [text[a:b] for _, _, (a, b) in path] if self.surface else [p[0] for p in path]
            if not forms:
                break
            top = self.tag(forms)
        out['pos changed'] = [(r[0], r[3], t) for r, t in zip(repp, current) if t != r[3]]
        # chart mode gives ACE the same tags, as YY input (None: TnT's tags, plain text)
        from orca.postag import yy_input
        self.pos_yy = yy_input(repp, current) if out['pos changed'] else None
        return path, forms, top

    def tag(self, forms):
        if self.members:
            return self.tag_ensemble(forms)
        from train_tagger import UNK, collate
        torch, n = self.torch, len(forms)
        s = {'forms': forms, 'leaf': [UNK] * n, 'tree': [UNK] * n}
        with torch.no_grad():
            ids, mask, first, _, _, kept = collate([s], self.tok, self.stoi['leaf'], self.stoi['tree'], self.device)
            with torch.autocast('cuda', dtype=torch.float16, enabled=self.device.type == 'cuda'):
                logits = dict(zip(('leaf', 'tree'), self.model(ids, mask, first)))
        top = {}
        for kind in ('leaf', 'tree'):
            p = logits[kind].float().softmax(-1).topk(self.k, -1)
            top[kind] = [[(self.itos[kind][i], math.log(max(q, 1e-12)), q) for q, i in zip(ps, idx)]
                         for ps, idx in zip(p.values.tolist(), p.indices.tolist())]
            top[kind] += [[(UNK, 0.0, 1.0)]] * (n - kept[0])
        return top

    def tag_ensemble(self, forms, k_each=10):
        from ensemble_tags import combine_tops
        from train_tagger import UNK, collate
        torch, n = self.torch, len(forms)
        s = {'forms': forms, 'leaf': [UNK] * n, 'tree': [UNK] * n}
        tops = []
        for tk, m, itos, stoi in [(self.tok, self.model, self.itos, self.stoi)] + self.members:
            with torch.no_grad():
                ids, mask, first, _, _, kept = collate([s], tk, stoi['leaf'], stoi['tree'], self.device)
                with torch.autocast('cuda', dtype=torch.float16, enabled=self.device.type == 'cuda'):
                    logits = dict(zip(('leaf', 'tree'), m(ids, mask, first)))
            top = {}
            for kind in ('leaf', 'tree'):
                p = logits[kind].float().softmax(-1).topk(k_each, -1)
                top[kind] = [[(itos[kind][i], q) for q, i in zip(ps, idx)] for ps, idx in zip(p.values.tolist(), p.indices.tolist())]
                top[kind] += [[(UNK, 1.0)]] * (n - kept[0])
            tops.append(top)
        return combine_tops(tops, keep=self.k)

    def parse(self, text, sid='input'):
        from compare_mrs import to_pydelphin
        from delphin.codecs import simplemrs
        from eval_trees import to_leaves
        from orca.encoding import decode
        from orca.tfs.fast import extract
        from orca.tokens import lattice_path
        from rerank import with_entries
        out, t = {'input': text, 'tagger': self.tagger_name, 'seconds': {}}, time.perf_counter()

        def lap(name):
            nonlocal t
            now = time.perf_counter()
            out['seconds'][name] = now - t
            t = now

        path = lattice_path(self.token_chart(text), self.known)
        lap('tokens')
        forms = [text[a:b] for _, _, (a, b) in path] if self.surface else [p[0] for p in path]
        out['tokens'] = [{'form': f, 'from': span[0], 'to': span[1], 'alternatives': len(alts)}
                         for f, (_, alts, span) in zip(forms, path)]
        if not forms:
            out['outcome'] = 'no tokens'
            return out
        top = self.tag(forms)
        if self.pos_tags:
            path, forms, top = self.retag_pos(text, path, forms, top, out)
        if self.patterns is not None:
            self.patterns.augment(top)
        lap('tag')
        out['first guess'] = {'leaf': [top['leaf'][j][0][0] for j in range(len(forms))],
                              'tree': [top['tree'][j][0][0] for j in range(len(forms))]}
        rforms = [p[0] for p in path] if self.normalized_lookup else forms
        if self.mode == 'chart':
            return self.chart_parse(text, path, top, rforms, forms, out, lap)
        r = self.repair
        s = {'id': sid, 'forms': rforms, 'leaf': [None] * len(forms), 'tree': [None] * len(forms)}
        r._WORK = (self.fg, [s], [top], {sid: [p[1] for p in path]}, self.args, self.lx)
        r.GOLD_MRS.clear()
        self._set_retag(self.retag_mode == 'always')
        outcome, leaf, tree, n_replays, _, _, kbest = r.search(0)
        if not kbest and self.retag_mode == 'retry':
            # O121: nothing with TnT's tags; search again with generic entries' tokens retagged (the flag stays on
            # for the rest of this sentence, as the chosen derivation is replayed again below)
            self._set_retag(True)
            r.GOLD_MRS.clear()
            outcome2, leaf2, tree2, n2, _, _, kbest2 = r.search(0)
            n_replays += n2
            if kbest2:
                outcome, leaf, tree, kbest = outcome2, leaf2, tree2, kbest2
                out['retagged'] = True
        lap('repair')
        out['outcome'] = outcome.replace(', wrong', '').replace(', right', '')
        out['replays'] = n_replays
        out['replays to first accepted'] = r.LAST['replays to first accepted']
        out['accepted derivations'] = len(kbest)
        out['candidate costs'] = sorted(c.get('cost') or 0.0 for c in kbest)   # routing signal (scripts/ace_fallback.py, rawtext.py)
        if not kbest and self.mode == 'fallback':
            return self.chart_parse(text, path, top, rforms, forms, out, lap, after_replay=True)
        if not kbest:
            if self.fragments:
                out['fragments'] = self.fragment_output(rforms, forms, path, out['first guess'])
                lap('fragments')
            return out
        scored = []
        for c in kbest:
            tr = with_entries(decode(to_leaves(rforms, c['leaf'], c['tree'])), c['entries'])
            scored.append((self.me.score(tr, self.lx.type_of.get, self.generic), tr, c))
        best = max(range(len(scored)), key=lambda i: scored[i][0])
        score, tr, c = scored[best]
        out['chosen'] = {'rank among accepted': best, 'maxent score': score, 'tagger cost': c['cost']}
        lap('rank')
        self.fg.reset()
        fs, _ = self.fg.replay_tree(tr, [p[1] for p in path])
        m = to_pydelphin(extract(self.fg, fs))
        lap('mrs')
        out['mrs'] = simplemrs.encode(m, indent=True)
        out['eps'] = [{'pred': ep.predicate, 'label': ep.label,
                       'args': {k: v for k, v in ep.args.items()}, 'carg': ep.carg} for ep in m.rels]
        out['hcons'] = [[h.hi, h.relation, h.lo] for h in m.hcons]
        out['top'], out['index'] = m.top, m.index
        out['derivation'] = self.tree_json(tr)
        out['labels'] = {'forms': forms, 'leaf': list(c['leaf']), 'tree': list(c['tree']), 'entries': list(c['entries'])}
        try:
            out['dmrs'] = dmrs_json(m)
        except Exception:
            out['dmrs'] = None
        out['_mrs_obj'] = m
        out['_fs'] = fs                    # the whole sign; valid until the next parse resets the grammar's memory
        if self.readings > 1 or self.margin is not None:
            out['readings'] = self.distinct_readings(scored, path, m)
            if len(scored) > 1:                # collecting readings replayed other derivations: rebuild the best one's sign
                self.fg.reset()
                fs, _ = self.fg.replay_tree(tr, [p[1] for p in path])
                out['_fs'] = fs
            out['_tokens'] = [p[1] for p in path]   # for replaying a further reading's derivation (the demo)
            lap('readings')
        if self.all_mrs:
            out['_all_mrs'] = []
            for _, t2, _ in scored:
                try:
                    self.fg.reset()
                    f2, _ = self.fg.replay_tree(t2, [p[1] for p in path])
                    out['_all_mrs'].append(to_pydelphin(extract(self.fg, f2)))
                except Exception:
                    out['_all_mrs'].append(None)
        return out

    def distinct_readings(self, scored, path, best_mrs):
        """O97: distinct readings among the accepted derivations, best first. A reading's score is its best
        derivation's MaxEnt score; its probability sums a softmax over all accepted derivations' scores. Derivations
        are replayed in score order and only while a new reading could still be returned (at most self.readings,
        within self.margin of the best), so the cost stays close to one MRS when the model is sure."""
        import math
        from delphin import mrs as M
        from delphin.codecs import simplemrs
        from compare_mrs import normalized, to_pydelphin
        from orca.tfs.fast import extract
        kmax = max(1, self.readings)
        order = sorted(range(len(scored)), key=lambda i: -scored[i][0])
        top_score = scored[order[0]][0]
        mx = top_score
        z = sum(math.exp(sc - mx) for sc, _, _ in scored)
        reps = []                                   # [score, normalized mrs, mrs, probability]
        for i in order:
            sc, tr, _ = scored[i]
            if self.margin is not None and top_score - sc > self.margin:
                break
            if i == order[0]:
                m = best_mrs
            else:
                try:
                    self.fg.reset()
                    f2, _ = self.fg.replay_tree(tr, [p[1] for p in path])
                    m = to_pydelphin(extract(self.fg, f2))
                except Exception:
                    continue
            nm = normalized(m)
            for r in reps:
                if M.is_isomorphic(nm, r[1], properties=False):
                    r[3] += math.exp(sc - mx) / z
                    break
            else:
                if len(reps) >= kmax:
                    continue                        # a further reading would exceed k; keep adding mass to returned ones
                reps.append([sc, nm, m, math.exp(sc - mx) / z, tr])
        # '_tree' and '_mrs_obj' are for callers that draw the reading (the demo); strip_private() drops them from saved output
        return [{'maxent score': r[0], 'probability': r[3], 'mrs': simplemrs.encode(r[2], indent=True), '_mrs_obj': r[2], '_tree': r[4]} for r in reps]

    def chart_readings(self, parses):
        """Several readings in chart mode, from ACE's n best restricted parses [(maxent score, mrs string, derivation)]:
        parses with the same MRS form one reading (scored by its best parse); probability is a softmax over the
        returned parses' MaxEnt scores, summed per reading; at most self.readings, within self.margin of the best."""
        from delphin import mrs as M
        from delphin.codecs import simplemrs
        from compare_mrs import normalized
        import readings_eval as RE
        items = []
        for sc, mrs_s, der in parses:
            try:
                m = simplemrs.decode(mrs_s)
                items.append((sc, normalized(m), (m, der)))
            except Exception:
                continue
        same = lambda x, y: bool(M.is_isomorphic(x, y, properties=False))
        rds = RE.group_readings(items, same)
        probs = RE.softmax_mass(rds)
        keep = RE.select([rd['score'] for rd in rds], k=max(1, self.readings), margin=self.margin)
        out = []
        for i in keep:
            m, der = max(rds[i]['members'], key=lambda x: x[0])[1]
            out.append({'maxent score': rds[i]['score'], 'probability': probs[i], 'mrs': simplemrs.encode(m, indent=True),
                        '_mrs_obj': m, '_ace_derivation': der})
        return out

    def chart_parse(self, text, path, top, rforms, forms, out, lap, after_replay=False):
        """ACE restricted to the tagger's lexical entries (top chart_k labels per token, probability
        >= chart_min_prob after the first): ACE's chart and the grammar's ranking model decide."""
        from delphin import derivation as D
        from delphin.codecs import simplemrs
        from encode_treebank import to_tree
        from supertag_ace import allowed_and_disabled, run_restricted, run_restricted_nbest
        allowed, disabled, unresolved = allowed_and_disabled({'path': path, 'top': top}, self.chart_k, self.chart_min_prob,
                                                             self.lx, self.chart_orth, self.chart_generic)
        several = self.readings > 1 or self.margin is not None
        if several:            # O97: ACE's n best restricted parses; several parses usually share one meaning
            parses = run_restricted_nbest(text, disabled, max(20, 4 * self.readings), self.chart_timeout, self.ace, self.dat, yy=self.pos_yy)
            mrs_s, deriv_s = (parses[0][1], parses[0][2]) if parses else (None, None)
        else:
            mrs_s, deriv_s, _ = run_restricted(text, disabled, self.chart_timeout, self.ace, self.dat, trees=True, yy=self.pos_yy)
        lap('chart')
        import supertag_ace
        out['chart'] = {'allowed entries': len(allowed), 'disabled entries': len(disabled), 'unresolved labels': unresolved,
                        'after replay': after_replay,
                        # how the chart step's time splits: the whole ACE process, and ACE's own figure for parsing
                        'ace wall seconds': supertag_ace.LAST.get('wall seconds'), 'ace parse seconds': supertag_ace.LAST.get('parse seconds'),
                        # True: one kept ACE process (patched build), so there is no start-up in the wall time
                        'ace persistent': bool(supertag_ace.LAST.get('persistent'))}
        if mrs_s is None:
            out['outcome'] = ('replay found nothing; ' if after_replay else '') + 'chart found nothing'
            out['accepted derivations'] = 0
            if self.fragments:
                out['fragments'] = self.fragment_output(rforms, forms, path, out['first guess'])
                lap('fragments')
            return out
        m = simplemrs.decode(mrs_s)
        lap('mrs')
        out['outcome'] = ('replay found nothing; ' if after_replay else '') + 'chart analysis'
        out['accepted derivations'] = 1
        out['mrs'] = simplemrs.encode(m, indent=True)
        out['eps'] = [{'pred': ep.predicate, 'label': ep.label,
                       'args': {k: v for k, v in ep.args.items()}, 'carg': ep.carg} for ep in m.rels]
        out['hcons'] = [[h.hi, h.relation, h.lo] for h in m.hcons]
        out['top'], out['index'] = m.top, m.index
        if deriv_s:
            out['_ace_derivation'] = deriv_s          # the demo rebuilds the sign from it (scripts/ace_sign.py)
            try:
                out['derivation'] = self.tree_json(to_tree(D.from_string(deriv_s)))
            except Exception:
                out['derivation'] = None
        try:
            out['dmrs'] = dmrs_json(m)
        except Exception:
            out['dmrs'] = None
        out['_mrs_obj'] = m
        if several:
            out['accepted derivations'] = len(parses)
            out['readings'] = self.chart_readings(parses)
            lap('readings')
        if self.all_mrs:
            out['_all_mrs'] = [m]
        return out

    def tree_json(self, t):
        from orca.encoding import Leaf
        if isinstance(t, Leaf):
            entry = t.entry[6:] if t.entry.startswith('entry:') else t.entry
            return {'entry': entry, 'type': self.lx.type_of.get(entry, ''), 'forms': list(t.forms)}
        return {'label': t.label, 'children': [self.tree_json(c) for c in t.children]}


def strip_private(r):
    """Drop the in-memory helpers ('_tree', '_mrs_obj', '_ace_derivation') from each reading, for saved output."""
    r.pop('_tokens', None)
    for rd in r.get('readings') or []:
        for k in [k for k in rd if k.startswith('_')]:
            rd.pop(k)
    return r


def ace_parse(text, ace=DEFAULTS['ace'], dat=DEFAULTS['dat'], timeout=30, yy=None):
    """ACE's first-ranked analysis, for comparison; yy: the sentence as YY input with the POS tags Orca derived
    (Parser.pos_yy after parsing it), so that ACE gets the same tags."""
    from delphin import ace as A
    from delphin.codecs import simplemrs
    t = time.perf_counter()
    try:
        resp = A.parse(dat, yy or text, executable=ace, cmdargs=['-1', f'--timeout={timeout}'] + (['-y'] if yy else []), stderr=open(os.devnull, 'w'))
        res = resp.results()
        secs = time.perf_counter() - t
        own = resp.get('treal')                    # ACE's own measurement of the parse, in ms: without starting up and loading the grammar
        own = own / 1000 if isinstance(own, (int, float)) else None
        if not res:
            return {'seconds': secs, 'parse seconds': own, 'mrs': None}
        m = simplemrs.decode(res[0]['mrs'])
        try:
            d = dmrs_json(m)
        except Exception:
            d = None
        return {'seconds': secs, 'parse seconds': own, 'mrs': simplemrs.encode(m, indent=True), 'dmrs': d, '_mrs_obj': m,
                '_derivation': str(res[0].get('derivation') or '') or None}   # for the demo's feature-structure view (scripts/ace_sign.py)
    except Exception as e:
        return {'seconds': time.perf_counter() - t, 'mrs': None, 'error': str(e)[:200]}


def evaluate(parser, split_dir, gold_path, out_path, limit=None, save_mrs=False, min_tokens=0, shard=None):
    """Raw-text run over a split, scored by exact MRS against the treebank."""
    import collections
    import glob
    from delphin import mrs as M, tsdb
    from delphin.codecs import simplemrs
    from check_raw_tokens import raw_inputs
    from compare_mrs import normalized
    from llm_label import read
    raw = raw_inputs(split_dir)
    gold = {}
    for prof in sorted(glob.glob(os.path.join(split_dir, '*'))):
        if not os.path.exists(os.path.join(prof, 'relations')):
            continue
        names = [f.name for f in tsdb.read_schema(prof)['result']]
        with tsdb.open(prof, 'result') as rows:
            for line in rows:
                rec = tsdb.split(line)
                if rec[names.index('derivation')]:
                    gold[f"{os.path.basename(prof)}/{rec[names.index('parse-id')]}"] = rec[names.index('mrs')]
    sents = [s for s in read(gold_path) if len(s['forms']) >= min_tokens][:limit]
    if shard:                                           # 'K/N': every Nth sentence from the Kth, for several processes at once
        k, n = map(int, shard.split('/'))
        sents = sents[k::n]
    parser.parse('The dog barked.')                     # warm up GPU and caches
    c, secs = collections.Counter(), collections.Counter()
    recs = []
    t0 = time.perf_counter()
    for s in sents:
        r = parser.parse(raw[s['id']], s['id'])
        m = r.pop('_mrs_obj', None)
        r.pop('_fs', None)
        r.pop('_ace_derivation', None)
        strip_private(r)
        g = normalized(simplemrs.decode(gold[s['id']]))

        def is_gold(x):
            try:
                return bool(M.is_isomorphic(normalized(x), g, properties=False))
            except Exception:
                return False
        same = m is not None and is_gold(m)
        if parser.all_mrs and m is not None:
            among = any(x is not None and is_gold(x) for x in r.pop('_all_mrs', []))
            c['gold MRS among accepted'] += among
        c['sentences'] += 1
        c['with MRS'] += m is not None
        c['same MRS'] += same
        c['same forms as treebank'] += [t['form'] for t in r['tokens']] == [f.replace('\\/', '/') for f in s['forms']]
        for k, v in r['seconds'].items():
            secs[k] += v
        recs.append({'id': s['id'], 'outcome': r.get('outcome'), 'same MRS': same, 'replays': r.get('replays'),
                     'replays to first accepted': r.get('replays to first accepted'),
                     'accepted': r.get('accepted derivations', 0), 'retagged': r.get('retagged', False), 'pos changed': len(r.get('pos changed') or []),
                     'gold among accepted': among if parser.all_mrs and m is not None else None,
                     'seconds': {k: round(v, 5) for k, v in r['seconds'].items()}, 'tokens': len(r['tokens']),
                     **({'mrs': r.get('mrs'), 'labels': r.get('labels')} if save_mrs else {})})
    wall = time.perf_counter() - t0
    res = {'tagger': parser.tagger_name, 'mode': parser.mode, 'chart_k': parser.chart_k, 'chart_min_prob': parser.chart_min_prob, 'k': parser.k, 'kbest': parser.args.kbest, 'budget': parser.args.budget, 'label_filter': parser.args.label_filter,
           'commit': parser.args.commit, 'commit_min': parser.args.commit_min, 'root_focus': parser.args.root_focus, 'locate_missing': parser.lx.locate_missing, 'normalized_lookup': parser.normalized_lookup, 'patterns': getattr(parser, 'patterns_name', None) if parser.patterns is not None else None, 'tag_from_supertagger': parser.retag_mode, 'retag_exclude': sorted(parser.fg.retag_exclude), 'pos_tags': parser.pos_tags, 'entry_order': parser.entry_order, 'preprocess': parser.preprocess, 'ace_compatible': getattr(parser, 'native_mapper', None) is None or parser.native_mapper.ace_compatible, 'min_tokens': min_tokens, 'shard': shard, 'counts': dict(c), 'seconds by step': dict(secs), 'wall seconds': wall,
           'sentences per second': c['sentences'] / wall, 'records': recs}
    with open(out_path, 'w') as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != 'records'}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sentences', nargs='*')
    ap.add_argument('--tagger', default=DEFAULTS['tagger'])
    ap.add_argument('--eval')
    ap.add_argument('--gold')
    ap.add_argument('--out')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--shard', help="with --eval: K/N, parse only every Nth sentence starting from the Kth (several processes at once)")
    ap.add_argument('--all-mrs', action='store_true', help='with --eval: also check whether the gold MRS is among the accepted derivations')
    ap.add_argument('--save-mrs', action='store_true', help='with --eval: keep each sentence\'s chosen MRS in the output')
    ap.add_argument('--k', type=int, default=5, help='tagger labels per word')
    ap.add_argument('--ensemble', nargs='+', default=(), metavar='MODEL_DIR',
                    help='O73: further taggers whose label probabilities are averaged with --tagger\'s per word (off by default)')
    ap.add_argument('--kbest', type=int, default=30, help='stop after this many accepted derivations')
    ap.add_argument('--budget', type=int, default=600, help='at most this many replays per sentence')
    ap.add_argument('--commit', action='store_true', help='repair: keep a fix once the failure moves to another part of the tree (scripts/repair.py)')
    ap.add_argument('--no-locate-missing', dest='locate_missing', action='store_false', help='old behavior: a word with no lexical entry for its tag fails at the root (default: at that word)')
    ap.add_argument('--no-normalized-lookup', dest='normalized_lookup', action='store_false', help='old behavior: replay and look up words as typed (default: their preprocessed form, ACE\'s +FORM; the tagger still sees the text as typed)')
    ap.add_argument('--root-focus', action='store_true', help='repair: on a failure at the root, search the top of the tree and the head path first (scripts/repair.py)')
    ap.add_argument('--commit-min', type=int, default=0, help='with --commit: only for sentences of at least this many tokens')
    ap.add_argument('--min-tokens', type=int, default=0, help='with --eval: only sentences of at least this many tokens')
    ap.add_argument('--patterns', help='repair: also try learned label substitutions (scripts/repair_patterns.py mine)')
    ap.add_argument('--pattern-weight', type=float, default=1.0, help='with --patterns: scale of their pseudo-probabilities')
    ap.add_argument('--pattern-only-new', action='store_true', help='with --patterns: only add labels the tagger did not list')
    ap.add_argument('--mode', choices=('replay', 'chart', 'fallback'), default=None,
                    help='replay: the tagger\'s labels replayed and repaired (default with --eval, the headline); chart: ACE restricted to the tagger\'s lexical entries; fallback: replay, and chart where replay finds nothing (default when parsing text)')
    ap.add_argument('--chart-k', type=int, default=5, help='chart: tagger lexical labels per token')
    ap.add_argument('--label-filter', help='label filter table (scripts/label_filter.py), or "on" to compute on demand; off by default')
    ap.add_argument('--chart-min-prob', type=float, default=0.001, help='chart: drop labels below this probability (the first is always kept)')
    ap.add_argument('--label-map', help='scripts/label_map.py output, when the grammar is another version than the tagger\'s (O91); off by default')
    ap.add_argument('--word-fallback', dest='word_fallback', action='store_true', default=True, help='a word without an entry of the proposed lexical type: try its entries of the same part of speech (O91); on by default since 24 Nov (gains on three tagger seeds)')
    ap.add_argument('--no-word-fallback', dest='word_fallback', action='store_false', help='do not try a word\'s entries of other lexical types')
    ap.add_argument('--no-lexical-filter', action='store_true', help='do not apply the grammar\'s lexical filtering to generic (unknown-word) entries (O105); on by default')
    ap.add_argument('--tag-from-supertagger', nargs='?', const='retry', choices=('always', 'retry', 'off'), default=None,
                    help='(raw text: retry by default; --eval: off by default) O121: where the tagger chose a generic (unknown-word) entry that TnT\'s POS tag does not license, give its token the tag the entry requires (replay and fallback modes; ACE\'s chart keeps its own tags). retry (the default when given): only in a second search when TnT\'s tags give no analysis; always: in every search')
    ap.add_argument('--retag-exclude', default='', help='with --tag-from-supertagger: comma-separated POS tags never given this way (e.g. NNP,NNPS)')
    ap.add_argument('--entry-order', choices=('treebank', 'fixed'), default='treebank',
                    help='O122: among entries of the same type that fit a word, try the most frequent in the training treebank first (default), or keep the lexicon order')
    ap.add_argument('--pos-tags', choices=('consistent', 'full', 'tnt'), default=None,
                    help="(raw text: consistent by default; --eval, a comparison with gold: tnt by default) O121 step 2: POS tags from the supertagger's lexical types (orca/postag.py) instead of TnT's; "
                         "'consistent' keeps TnT's tag where the predicted type takes it")
    ap.add_argument('--pos-table', help='with --pos-tags: the tag table (scripts/pos_from_supertagger.py table)')
    ap.add_argument('--readings', type=int, default=1, help='return up to this many distinct readings (O97), best first, with MaxEnt score and probability; default 1')
    ap.add_argument('--margin', type=float, help='with or without --readings: only readings whose MaxEnt score is within this of the best (log space); off by default')
    ap.add_argument('--no-fragments', dest='fragments', action='store_false', help='parsing sentences: give no fragments when there is no full analysis (never used in --eval)')
    ap.add_argument('--preprocess', choices=('ace', 'native'), default='native',
                    help="O101: the token chart from Orca's own preprocessing (default: REPP, TnT's model and token mapping in "
                         "Python and the C core; identical to ACE's on dev and train, so replay runs without ACE) or from ACE")
    ap.add_argument('--clean-token-mapping', dest='ace_compatible', action='store_false',
                    help="with --preprocess native or --pos-tags: token mapping without ACE's unifier quirk (orca.tokenmap.TokenMapper); "
                         "changes the tokens of a few mixed-case names")
    args = ap.parse_args()
    raw = {} if args.eval else RAW_TEXT       # --eval compares with gold, which follows TnT's tags
    args.pos_tags = None if args.pos_tags == 'tnt' else args.pos_tags or raw.get('pos_tags')
    args.tag_from_supertagger = None if args.tag_from_supertagger == 'off' else args.tag_from_supertagger or raw.get('tag_from_supertagger')
    p = Parser(tagger=args.tagger, ensemble=args.ensemble, all_mrs=args.all_mrs, k=args.k, kbest=args.kbest, budget=args.budget,
               commit=args.commit, commit_min=args.commit_min, root_focus=args.root_focus,
               locate_missing=args.locate_missing, normalized_lookup=args.normalized_lookup,
               patterns=args.patterns, pattern_weight=args.pattern_weight, pattern_only_new=args.pattern_only_new,
               fragments=args.fragments and not args.eval, mode=args.mode or ('replay' if args.eval else 'fallback'), chart_k=args.chart_k,
               chart_min_prob=args.chart_min_prob, label_filter=args.label_filter,
               label_map=args.label_map, word_fallback=args.word_fallback, readings=args.readings, margin=args.margin,
               lexical_filter=not args.no_lexical_filter, tag_from_supertagger=args.tag_from_supertagger,
               retag_exclude=[t for t in args.retag_exclude.split(',') if t], pos_tags=args.pos_tags, entry_order=args.entry_order,
               pos_table=args.pos_table, preprocess=args.preprocess, ace_compatible=args.ace_compatible)
    if args.eval:
        evaluate(p, args.eval, args.gold, args.out, args.limit, args.save_mrs, args.min_tokens, args.shard)
        return
    for text in args.sentences:
        r = p.parse(text)
        r.pop('_mrs_obj', None)
        r.pop('_fs', None)
        r.pop('_ace_derivation', None)
        strip_private(r)
        print(json.dumps(r, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()

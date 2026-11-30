# O121: POS tags for generic entries from the supertagger

## What was wrong

For an unknown word, the ERG's generic lexical entries (`gle.tdl`) require a POS tag of the token:
`generic_pl_noun` requires `TOKENS.+LIST.FIRST.+TNT.+TAGS.FIRST "NNS"`, and so on. The tag comes from TnT, ACE's
built-in tagger. When the supertagger proposes a generic type that TnT's tag does not license, no generic entry
unifies with the token and the sentence fails (family M1 in `analysis/unify-failures/FINDINGS.md`). Example: *The
automaker's shares tumbled.*, where TnT tags *automaker* JJ.

## The change

`--tag-from-supertagger` in `scripts/orca_parse.py` (and in `scripts/corpus_modes.py run`), off by default.

- `orca.tokens.retag(token, tag)` rewrites a token that ACE's token mapping prepared for a generic entry (`+UW +`,
  a `+TNT +TAGS` list, and a `+PRED "_word/TAG_u_unknown_rel"`): the first tag, `+MAIN +TAG` when it is not shared
  with it, and the tag inside `+PRED`. The MRS then reads as ACE's would if TnT had chosen that tag
  (`_automaker/nn_u_unknown`). `+PRBS` is left as it is. Other tokens (names, numbers, the `+UW -` token) are
  never rewritten.
- `FastGrammar` (`orca/tfs/fast.py`) reads each generic entry's required tag from its definition. When the option
  is on and a leaf uses such an entry, the leaf's token alternatives are the original tokens first, then the
  retagged ones. The grammar decides by unification as before; nothing in the grammar is changed or skipped.
  Retagged token structures are built together with the original ones (`build_masters`), outside any undo mark.
- The lexical filter (`orca/tfs/lexfilter.py`) replays the generic entry through the same code. So a generic entry
  that TnT's tag used to rule out ("no edge") is now kept, unless the grammar's filtering rules remove it (for
  example when the word has a native entry).
- A type with several generic entries now has more than one that unifies (`n_-_mc-unk_le` has entries for FW, NN
  and CC). The entries TnT's tag licenses come first; among the others, FW and CC come last
  (`FastGrammar.order_generic`, called from `orca/tfs/lexicon.py`).
- Two modes (`--tag-from-supertagger [retry|always]`):
  - **retry** (the default when the flag is given): the usual search runs first, with TnT's tags; only when it
    finds no analysis does a second search run with retagged tokens. Records of `--eval` get `retagged: true` when
    the analysis came from the second search.
  - **always**: retagged tokens are available in every search.
- `--retag-exclude NNP,NNPS` lists tags that are never given this way. It was tried because the eye check showed
  lower-case words analyzed as names; see below.

Replay and fallback modes use it. In chart mode (ACE restricted to the tagger's entries), ACE does its own lexical
instantiation with TnT's tags, so the option changes nothing there (see the last section).

## Measurements

All runs on mortimer, replay mode, headline tagger (`tagger-2025bothsurf-debertav3large`), with the same code
for every row. "always, no NNP/NNPS" is `always` with `--retag-exclude NNP,NNPS`. Tables come from
`compare.py`; per-sentence lists are in `summary.json`.

### (a) The M1 sentences

M1 is rebuilt by `m1_set.py` from the O118 failure records and the per-entry check that found them
(`generic-status.tsv`). It gives the same counts as FINDINGS.md.

| set | sentences | analysis without | analysis always | analysis always, no NNP/NNPS | analysis retry |
|---|---:|---:|---:|---:|---:|
| generated | 35 | 1 | 25 | 25 | 25 |
| news | 230 | 0 | 154 | 145 | 154 |

By the type the tagger proposed and TnT's tag (combinations with at least four sentences):

| proposed type | TnT tag | M1 sentences | analysis with the option |
|---|---|---:|---:|
| n_-_mc-unk_le | JJ | 65 | 51 |
| n_-_c-pl-unk_le | VBZ | 54 | 44 |
| n_-_pn-unk_le | JJ | 20 | 18 |
| aj_-_i-unk_le | VBZ | 14 | 11 |
| aj_-_i-unk_le | NNP | 8 | 1 |
| aj_-_i-unk_le | NN | 7 | 2 |
| n_-_mc-unk_le | VB | 7 | 4 |
| n_-_mc-unk_le | NNS | 6 | 4 |
| aj_-_i-unk_le | VB | 6 | 6 |
| aj_-_i-unk_le | RB | 5 | 4 |
| aj_-_i-unk_le | VBD | 5 | 5 |
| v_-_pas-unk_le | VBD | 4 | 4 |
| n_-_mc-unk_le | RB | 4 | 4 |
| n_-_c-pl-unk_le | JJ | 4 | 2 |
| n_-_c-pl-unk_le | NN | 4 | 3 |
| n_-_mc-unk_le | VBZ | 4 | 2 |

**Verdict: much better.** Most M1 sentences now get an analysis, where almost none did. Retry
and always give the same analyses on M1 (they cannot differ there: the first search finds nothing). Adjectives
that TnT tagged NNP mostly stay unanalyzed, because a capitalized word's token is a name token, which `retag`
does not touch. Why the remaining sentences still fail was not examined.

**Eye check of 20 gained analyses** (random sample, seed 121, `m1-sample.jsonl`):

| verdict | sentences | words |
|---|---:|---|
| sensible | 14 | kakapo, flightless, buzzword, plumes, lander, airstrikes, automakers, cyclone, accuser, firings, detainees, contrails, automaker's, lederhosen, (pro-)lifers |
| wrong word category | 6 | *fugitive*, *loyalist*, *ibis* as names; *mogul* (media mogul) and *memes'* as adjectives; *influencer* as an adverb |

The sensible ones are the case M1 describes: a plain noun, plural noun or adjective that TnT mistagged, now with
the category the tagger chose and the predicate ACE would have built for that tag. In the six wrong ones, the
supertagger's own choice was the error, and TnT's tag no longer blocks it. Three of the six are lower-case nouns
taken as names (`n_-_pn-unk_le` with retag to NNP); excluding NNP/NNPS removes some of those analyses on M1
(the third column), but it does not help on dev or on news (below), so it is not recommended.

### (b) Redwoods dev (2,062 sentences with gold), raw text

`orca_parse.py --eval data/profiles-2025/dev --gold data/encoded-2025-bothall-surface/dev.jsonl`, three shards
per run.

| run | sentences | same MRS as gold | any analysis |
|---|---:|---:|---:|
| without | 2062 | 1548 | 1935 |
| always | 2062 | 1539 | 1946 |
| always, no NNP/NNPS | 2062 | 1541 | 1946 |
| retry | 2062 | 1548 | 1946 |

Per sentence, against the run without the option:

| run | same MRS gained | same MRS lost | analysis gained | analysis lost |
|---|---:|---:|---:|---:|
| always | 0 | 9 | 11 | 0 |
| always, no NNP/NNPS | 0 | 7 | 11 | 0 |
| retry | 0 | 0 | 11 | 0 |

**Verdict: retry is better on any analysis and unchanged on same MRS; always is worse on same MRS.** All
differences are within the headline's seed spread of about 26 sentences, but the comparison is paired (same
tagger, same sentences), and every changed sentence moves in one direction, so the direction is not noise.

Why *always* loses: the gold treebank was built with ACE, so its generic entries always carry TnT's tag, down to
the predicate (`_predictor/JJ_u_unknown`, `_vaccum/JJ_u_unknown`, `_logit/JJ_u_unknown`). With *always*, the
tagger's first choice (a noun, for example) is accepted at once, where before repair moved on to the
TnT-licensed choice that matches gold. Some of the new analyses are arguably better (*vaccum cleaners*, *predictor
variables* as noun compounds), but they can never match gold; others are worse (*philologist* and
*interpolation* as names, *Erickson* as an adjective). With *retry*, a sentence changes only if the usual search
finds nothing, so no gold match can be lost. None of the 11 gained analyses matches gold, as expected: gold
has TnT's tag in the predicate.

### (c) Unseen news sample (1,000 sentences, `analysis/corpus-modes-unseen`)

`corpus_modes.py run --mode replay --suffix=-o121-<run>`; agreement is exact MRS against ACE's first parse in the
corpus profiles (unchecked silver).

| run | sentences | ACE parsed | any analysis | same MRS as ACE |
|---|---:|---:|---:|---:|
| without | 1000 | 967 | 905 | 615 |
| always | 1000 | 967 | 915 | 603 |
| always, no NNP/NNPS | 1000 | 967 | 915 | 604 |
| retry | 1000 | 967 | 915 | 615 |

| run | analysis gained | analysis lost | same as ACE gained | same as ACE lost |
|---|---:|---:|---:|---:|
| always | 10 | 0 | 0 | 12 |
| always, no NNP/NNPS | 10 | 0 | 0 | 11 |
| retry | 10 | 0 | 0 | 0 |

**Verdict: retry is better on any analysis and unchanged on agreement with ACE; always is worse on agreement.**
The pattern is the one on dev. ACE parses with TnT's tags, so where Orca's tagger disagrees with TnT and both
can build an analysis, *always* gives up ACE's reading for the tagger's. In the 12 lost sentences this is
sometimes a gain (*sequestered* as an adjective) and more often a loss (*emoji* and *guacamole* as adjectives,
*lawsuit* and *misinformation* as names, *nastiness* as a plural). Of the 10 sentences that gain an analysis,
none agrees with ACE, which cannot happen for words whose tag was changed.

### Speed

| run | dev: repair seconds per sentence | news sample: sentences per second |
|---|---:|---:|
| without | 0.071 | 4.56 |
| always | 0.089 | 3.37 |
| always, no NNP/NNPS | 0.083 | 3.31 |
| retry | 0.082 | 3.94 |

Retry costs a second search only on sentences that fail, so it should be the cheaper of the two. These runs
shared the machine with each other and with other jobs, so the figures are rough.

## Recommendation

Use `--tag-from-supertagger` (retry). It turns most M1 failures into analyses, gives more dev and news sentences
an analysis, and changes nothing else; most of the gained analyses checked by eye are sensible. It could become
the default after a check on another tagger seed and on the generated test sets. *Always* is not recommended.

## Chart mode: what it would take

In chart mode ACE builds the lexical chart itself, from its own token mapping with TnT's tags. Orca only allows
or disables lexical entries (`-L`, or `#DISABLE` lines in the patched ACE). With the option, the lexical filter
now keeps a generic entry that TnT's tag does not license, so it is allowed, but ACE still never builds its edge.
Results are unchanged. To get the effect in chart mode:

1. **Give ACE the tags.** ACE reads YY-format input (`-y`), where each token carries its POS tags and their
   probabilities. Orca already has the tokens' character spans (`lattice_path`). For words whose chosen generic
   type TnT's tag does not license, give the tag that type requires, alone or ahead of TnT's. This needs a YY
   writer that reproduces ACE's REPP tokenization (the spans are known, but the forms, and the forms for
   contractions and punctuation, have to match what token mapping expects). It also needs a check that the ERG's
   token mapping treats YY-supplied tags exactly like TnT's (the `+PRED` with the tag, the `+UW +` generic
   token). It is the least invasive option, with no ACE patch.
2. **Patch ACE** (`third_party/ace-orca`) to accept per-item tag overrides next to the `#DISABLE` line, applied
   after TnT and before token mapping. This needs more work, but it keeps REPP and works with the kept ACE
   process.
3. **Retry in chart mode, like retry here:** run the restricted ACE with TnT's tags first and, only where it finds
   nothing, again with (1) or (2), which keeps chart-mode agreement with ACE unchanged by construction.

In fallback mode, the replay step uses the option already (retry included), and the chart step after it is
unchanged.

## Retry on more taggers and the generated sets (30 November, local ERG)

On mortimer in a separate copy with the current code and grammar (`logs/o121-part1.sh`). Every pair is the same
tagger with and without `--tag-from-supertagger retry`. Dev and generated sets: same MRS as gold; news: same MRS as
ACE's first parse. Tables from `compare2.py` (`summary2.json`); seeds 2 and 3 from the reruns below
(`logs/o121-seed-rerun.sh`).

| tagger, set | same MRS without | same MRS retry | analysis without | analysis retry | same MRS lost |
|---|---:|---:|---:|---:|---:|
| headline, dev | 1548 | 1548 | 1935 | 1946 | 0 |
| seed 2, dev | 1526 | 1526 | 1922 | 1935 | 0 |
| seed 3, dev | 1552 | 1552 | 1943 | 1956 | 0 |
| headline, generated pilot | 1289 | 1289 | 1796 | 1811 | 0 |
| headline, generated round 2 | 1453 | 1453 | 2066 | 2114 | 0 |
| headline, generated round 3 | 1328 | 1328 | 1697 | 1718 | 0 |
| headline, news | 615 | 614 | 905 | 915 | 1 |
| seed 2, news | 606 | 605 | 907 | 915 | 1 |
| seed 3, news | 620 | 620 | 905 | 913 | 0 |

The first runs of seeds 2 and 3 on mortimer used wrong model copies. Mortimer's seed 2 lacked the `"forms":
"surface"` flag in `labels.json` that kesha's copy has, so Orca gave the tagger normalized forms; it reached only
1461 on dev. Mortimer's seed 3 was the unfinished training run, stopped in epoch 6 (the model is epoch 5's); kesha
has the finished model, which the roadmap's seed figures use. Six more mortimer copies lacked the flag
(`tagger-2025bothgen12surf-debertav3large`, `-bothsurf-xlmrlarge`, `-surf-bertbase`, `-surf-debertav3large`,
`-surf-robertalarge`, `-surf-xlmrlarge`). The flag is now added to all seven (the old files are kept as
`labels.json.no-forms-flag`), mortimer's seed 3 is kesha's (the unfinished one is kept as
`model.pt.unfinished-epoch5`), and both seeds were rerun. With the local ERG the three seeds give 1548, 1526 and
1552 on dev: the spread of about 26 holds.

**Verdict: better, on every tagger and set.** Retry gives more sentences an analysis on all nine runs and never
loses a gold match. The news sentence that changed (twice) is *mating*, read as *mate* in one run and *mat* in the
other; both readings were accepted at first try with the same lexical type. Without retry, two fresh processes
already give *mate* once and *mat* once, and with a fixed `PYTHONHASHSEED` the choice is always the same. So the
choice between the two entries follows Python's per-process string hashing (a set's order somewhere in entry
lookup), unrelated to retry. **Proposal: make retry the default** (decided
already for the next planned rerun).

## Step 2: POS tags from the supertagger

### The tagger

`orca/postag.py`. A table learned from the gold training trees (86,278 sentences;
`data/pos-from-supertagger/table.json`) counts the tag TnT gives a REPP token under each gold lexical type with its
inflectional rules. The tags are counted before token mapping, because token mapping rewrites some of them.
`n_-_c_le` with `n_pl_olr` is NNS in nearly all cases; *i* (`n_-_pr-i_le`) is PRP. The supertagger's first-ranked
lexical type then gives the tag:

- **consistent**: TnT's tag stays when the predicted type takes it in at least 5% of training tokens; otherwise the
  predicted type's most frequent tag replaces it.
- **full**: always the predicted type's most frequent tag.

An extra output trained on POS tags was not built. The treebank's only tags are TnT's, so such an output would learn
to imitate TnT. Deriving the tag from the lexical type gives the tag the analysis implies, with no training.

On dev, consistent changes 1,011 of 25,912 tags (in 698 sentences) and full changes 2,427. On the news sample the
figures are 839 and 2,111 of 26,982. The changes, checked by eye on a sample, are mostly real corrections: *i*
NN→PRP, brand names (*Sony*, *Kodak*, *Olympus*) JJ→NNP, *phones* VBZ→NNS, *need* NN→VB, *cordless* VB→JJ.

### Used in Orca: `--pos-tags consistent|full`

`orca_parse.py` and `corpus_modes.py run` take `--pos-tags`. The supertagger tags the usual chart (ACE, with TnT's
tags), the tags are derived, and where any differs from TnT's, Orca's own token mapping (`orca/tokenmap.py`, O101)
rebuilds the chart with them. Derivation repeats until the tags stop changing (at most three rounds), because the
tagger's guess can change with the new chart.

Orca reads token structures as text (`orca/tokens.py`), so the rebuilt chart must print features in ACE's order. That
order is learned from ACE's charts of three sentences (`tokenmap.ace_feature_order`, `fg.feature_order`). **Check:**
with TnT's own tags, the native chart is exactly ACE's text on all 2,062 dev and all 1,000 news sentences, and replay
on it gives the same outcome and MRS (`native_identity.py`, `step2/identity-*.log`).

| run (headline tagger) | dev: same MRS | dev: analysis | dev: first try | news: same as ACE | news: analysis | news: first try |
|---|---:|---:|---:|---:|---:|---:|
| TnT's tags | 1548 | 1935 | 1518 | 615 | 905 | 570 |
| TnT's tags, retry | 1548 | 1946 | 1520 | 614 | 915 | 573 |
| consistent | 1533 | 1939 | 1525 | 609 | 914 | 579 |
| consistent, retry | 1534 | 1946 | 1525 | 609 | 918 | 579 |
| full | 1533 | 1939 | 1525 | 607 | 914 | 579 |

Against TnT's tags, consistent loses 15 dev gold matches and gains none; it gains 7 first-try acceptances and 4 net
analyses. "First try" counts the search that produced the analysis, which for retry is the second one.

### Given to ACE: YY input

`scripts/pos_from_supertagger.py` writes each sentence as ACE's YY input (REPP tokens with tags; the derived tags come
from one round on the TnT chart) and parses with `ace -y`, first reading, 6 GB and 60 s as in ACE's first pass.
**Check:** with TnT's own tags, YY input gives exactly the MRS of ACE's own first pass on all 2,045 dev sentences it
parses. Oracle: the tags derived from the gold lexical types instead of the predicted ones.

| ACE, dev (2,062) | with MRS | same MRS as gold |
|---|---:|---:|
| TnT's tags | 2045 | 1765 |
| consistent | 2045 | 1746 |
| full | 2045 | 1745 |
| oracle, consistent | 2045 | 1763 |
| oracle, full | 2045 | 1761 |

On news, ACE parses 951 sentences with consistent tags (950 with TnT's). Its first reading changes in 21 sentences;
2 more get an analysis and 1 loses its analysis.

### Verdict

**Against Redwoods gold, worse; on raw text, a few more analyses.** ACE loses 19 dev gold matches with consistent
tags and gains none; Orca loses 15. All are within the headline's seed spread of about 26, but every change goes the
same way. Comparing unknown-word predicates without their tag recovers none of the losses. They are structural:
the gold tree follows TnT's tag where that tag is wrong. In the 19 ACE losses, *ibm*, *sony* and *kodak* are
adjectives in gold (TnT: JJ), and so are *predictor*, *logit*, *probit*, *heron* and *philologist*. The derived tag
(NNP, NN) is the right word class in most of them. The treebank was built from ACE's parses with TnT's tags, so a
gold comparison cannot reward a better tagger. The oracle, which uses the gold types, loses almost nothing (1763
and 1761 against 1765), because it gives back the gold tree's own word classes.

So whether the derived tags are better can only be measured without gold.

### The judge on news

The news sentences whose first reading changes with consistent tags, as pairs: the reading with the derived tags
against the reading with TnT's tags, judged by `scripts/adjudicate.py` with its defaults (facts each reading has
and the other lacks, random A/B order, the same model). The items come from `judge_prep.py`; items, calls and
scores are in `step2/judge-ace-news/` and `step2/judge-orca-news/`.

| parser | pairs | derived tags right | TnT's tags right | both | neither | not judged: analysis only with derived / only with TnT's |
|---|---:|---:|---:|---:|---:|---|
| ACE (YY input) | 21 | 12 | 4 | 3 | 2 | 2 / 1 |
| Orca (replay) | 10 | 4 | 1 | 4 | 1 | 9 / 0 |

**Verdict: better on raw text.** Where exactly one side is right, the judge picks the reading with the derived tags
16 times and the one with TnT's tags 5 times, over both parsers. Orca also gives 9 more sentences an analysis. The
counts are small. The judge repeats its own verdict on an identical pair about 87% of the time (O119's reruns), and
it agreed with a person in about two thirds of dev cases (roadmap O120). So this is evidence, not proof.

**Recommendation:** keep retry as the default. Use the derived tags for raw text: news, silver data, and chart mode
and the ACE baseline through YY input (verified above, no ACE patch). Keep TnT's tags for comparisons with Redwoods
gold, which follows TnT. `--pos-tags` stays off by default until that split is decided.

## Entry order and string hashing (1 December)

The choice between *mate* and *mat* for "mating" changed from one process to the next. `Lexicon._spellings` and
`stems` (`orca/tfs/lexicon.py`) kept the spellings in sets of strings, and `lookup` listed the entries in that order.
So the entry tried first followed Python's per-process string hashing, and when both entries replay, the first one
stays. The spellings and stems now keep a fixed order: irregular forms as the irregular-forms files list them, then
the rule's spelling patterns in grammar order.

**Check** (`logs/o121-hashorder.sh`, `hashorder_compare.py` → `hashorder.json`): with the fix, dev and news under
three `PYTHONHASHSEED` values give the same output on every item. Against the O119 runs on kesha, 2 dev items differ
(1549 → 1548 same MRS) and 4 news items (615 → 614 same as ACE). These six do not depend on the hash order. With
the old code they come out the same under five hash seeds (`hashorder_probe.py` → `hashorder-probe/`), and with
`--all-mrs` too. On kesha the same code gives O119's results (`ecpa/2288608` accepted at first try). So the
difference comes from the machine: the tagger's floating-point scores on the two GPUs differ slightly, which changes
the repair search in a few sentences. **Verdict: no change** beyond that.

The fixed order gives *mat* for "mating", as O119 happened to do; ACE's first reading has *mate*. Which of two
entries of the same type to try first is now stable but not chosen on evidence. Ordering by treebank frequency, or
letting the ranking model choose among entries that both replay, would be principled.

## Seeds and the word fallback on the local ERG

`logs/o121-seeds-fallback.sh` → `seeds-fallback.json`: the three headline seeds (kesha's model copies) on dev,
replay, with the word fallback on (the default) and off, on mortimer with the fixed entry order.

| seed | same MRS, fallback on | same MRS, off | any analysis, on | off | gold among accepted, on | off |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 1548 | 1530 | 1935 | 1907 | 1657 | 1633 |
| 2 | 1526 | 1514 | 1922 | 1899 | 1635 | 1618 |
| 3 | 1552 | 1527 | 1943 | 1907 | 1663 | 1635 |

The seed spread (same MRS, fallback on) is 26. The word fallback gains 18, 12 and 25 same-MRS sentences on the three
seeds. **Verdict: better on every seed**, with a gain about as large as the seed spread.

## Files

- `m1_set.py`, `generic-status.tsv`, `m1.jsonl`: the M1 set.
- `run_m1.py`: parses M1 (`m1-off.jsonl`, `m1-retry.jsonl`; the *always* run gave the same analyses as retry).
- `compare.py`: the tables above and `summary.json`; `m1-sample.jsonl`: the 20 sentences checked by eye.
- The dev and corpus run outputs are on mortimer in `~/orca/runs-o121/` and
  `~/orca/analysis/corpus-modes-unseen/run-replay-o121-*.json`.
- Step 2 and the retry check: `logs/o121-part1.sh`, `logs/o121-part2.sh` (mortimer, `~/orca-o121`);
  `compare2.py` → `summary2.json`; `native_identity.py` → `step2/identity-*.log`; `pos_changes.py` (which tags change);
  `scripts/pos_from_supertagger.py` (table, predict, yy, ace, score) → `step2/score-*.json`, `step2/yy-*.log`.
  `judge_prep.py` → `step2/judge-{ace,orca}-news/` (items, calls, score); `seed_reruns.py` → `seed-reruns.json`
  (`logs/o121-seed-rerun.sh`).
  Run outputs stay on mortimer in `~/orca-o121/runs/` and `~/orca-o121/analysis/corpus-modes-unseen/`.
- Entry order and seeds: `hashorder_compare.py` → `hashorder.json`, `hashorder_probe.py` → `hashorder-probe/`
  (`logs/o121-hashorder.sh`); `seeds_fallback.py` → `seeds-fallback.json` (`logs/o121-seeds-fallback.sh`).

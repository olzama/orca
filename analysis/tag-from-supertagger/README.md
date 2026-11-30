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

## Files

- `m1_set.py`, `generic-status.tsv`, `m1.jsonl`: the M1 set.
- `run_m1.py`: parses M1 (`m1-off.jsonl`, `m1-retry.jsonl`; the *always* run gave the same analyses as retry).
- `compare.py`: the tables above and `summary.json`; `m1-sample.jsonl`: the 20 sentences checked by eye.
- The dev and corpus run outputs are on mortimer in `~/orca/runs-o121/` and
  `~/orca/analysis/corpus-modes-unseen/run-replay-o121-*.json`.

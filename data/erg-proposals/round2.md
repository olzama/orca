# Local ERG additions, round 2 (roadmap task O20)

Three drafts for the local grammar (`data/erg/2025`, branch `orca-local`). None of them is in that grammar: each was
tested on a copy. The TDL is in `round2.tdl`, the one irregular-forms addition in `irregs-round2.tab`, and
`scripts/test_erg_round2.py` builds the copies, parses the dev profiles and compares them.

Test setup: ACE 0.9.34. The base is `data/ace/erg-2025.dat` (the local grammar with `lexicon-orca.tdl`). Readings are
counted with up to 2,000 analyses per sentence. The regression parses every item of the Redwoods dev profiles
(`data/profiles-2025/dev`: `ecpa` and `ws212`) and compares the number of readings and the first-ranked MRS with
the base image. "Gold" is the treebanked MRS in the profile.

## Summary

| Draft | What | Motivating sentence | Dev items changed | Recommendation |
|---|---|---|---|---|
| 1 | `consider_v9` limited to expletive *it* (new type `v_it-prd_le`) | keeps its analysis | 1, back to gold | adopt |
| 2 | robust passive/past participle *bust* (two robust lexical rules + irregs file) | now parses as intended | 1, the motivating item | adopt (or the standard-form variant below) |
| 3a | robust entry `advertize_v1_rbst` | now parses as intended | 2: the motivating item, and 1 item lost | prefer the spelling rule (3a′) |
| 3a′ | spelling rule *advertiz-* → *advertis-* | parses as intended, not marked robust | the same 2 items, both parse | adopt |
| 3b | robust entries `top_of_line_a1_rbst`, `top_of_line_a2_rbst` | now parses as intended | 1, the motivating item | adopt |

## Dev regression

All three drafts together (variant `all`), against the base image.

| Items | Unchanged (readings and first MRS) | Changed |
|---:|---:|---:|
| 2,267 | 2,262 | 5 |

| Item | Sentence | Readings before → after (first-ranked parse only) | First MRS = gold, before / after | Draft | Why |
|---|---|---|---|---|---|
| ws212/1000007600290 | In the ⌊>Chomskian>⌋ tradition in linguistics there was no mechanism for the learning of semantic relations, and the ⌊>nativist>⌋ view considered all semantic notions as inborn. | 1 → 1 | no / yes | 1 | `consider_v9` no longer applies to a referential object, so the gold `consider_v2` (object equi) ranks first again |
| ecpa/2219409 | This got bust, so I got a Panasonic model instead, but it was no good. | 0 → 1 | no gold | 2 | motivating sentence |
| ecpa/2242408 | You advertize computers on your website. | 1 → 1 | no gold | 3a | motivating sentence: a clause with *advertize* as a verb replaces a fragment with *advertize* as an unknown adjective |
| ecpa/2205908 | What is the top of line digital camera that you sell? | 0 → 1 | no gold | 3b | motivating sentence |
| ecpa/2217108 | I want a the IBM Thinkpad at the SALE price, as advertized. | 1 → 0 | no gold | 3a | lost; see draft 3a |

Each draft can only affect sentences that contain its word: *consider* (15 dev items), *bust* (1), *advertiz-* (2),
*of line* (1). So every change above is attributed to exactly one draft. The item list is in
`round2-regression.json`.

## Draft 1: *consider it ADJ that S*

**Problem.** The local entry `consider_v9 := v_np-prd_sor_le` (raising) was added for

- *Analysts now consider it likely that the two companies will merge.* (test sentence gen-round3/597)

It also licenses raising for any *consider NP PRD*, so it competes with the release's `consider_v2`
(`v_np-prd_oeq_le`, object equi) and displaced the gold analysis of ws212/1000007600290 (*… the ⌊>nativist>⌋ view
considered all semantic notions as inborn.*).

**How the ERG handles *V it ADJ that S*.** *make it clear that S* is `make_v4 := v_np-prd_sor_le`: plain raising,
with the expletive coming from the adjective (*clear* takes an expletive subject and an extraposed clause). There is
no live type for "expletive *it* object + predicative". The release has one commented out: `v_it-prd_le`
(*B made it clear that C won*), retired on 2022-12-08 because `sor_prd_verb` subsumes it and its three verbs went
back to `v_np-prd_sor_le`. The other expletive-object types (`v_it-np-vp_aeq_le`, used by `consider_v8` for
*consider it a mistake to leave*; `v_it-cp_prop_le`) restrict the object with `--SIND it-ind` and set
`LKEYS.--+ARGIND it-ind`.

**Draft.** Bring `v_it-prd_le` back, defined on the live `v_np-prd_sor_lexent` so that the semantics are exactly
those of `v_np-prd_sor_le`, with the object restricted to expletive *it* in the same way as the other
expletive-object types, and give `consider_v9` that type.

```tdl
;; types (a new file included after letypes in english.tdl)
v_it-prd_lexent := v_np-prd_sor_lexent &
  [ SYNSEM [ LOCAL.CAT.VAL.COMPS.FIRST.--SIND it-ind,
             LKEYS.--+ARGIND it-ind ] ].

v_it-prd_le := v_it-prd_lexent
"""
Cmps Expl-it,Pred-phr, s-o-raising
<ex>B considered it likely that C won.
<nex>B considered the idea likely.
"""
.

;; lexicon-orca.tdl: replaces consider_v9 := v_np-prd_sor_le
consider_v9 := v_it-prd_le &
 [ ORTH < "consider" >,
   SYNSEM [ LKEYS.KEYREL.PRED "_consider_v_1_rel",
            PHON.ONSET con ] ].
```

**Results.**

| Sentence | Grammar | Readings | First-ranked analysis | Readings with `consider_v9` |
|---|---|---:|---|---:|
| Analysts now consider it likely that the two companies will merge. (gen-round3/597) | base | 124 | `consider_v9` + expletive *it* + `likely_a3` + *that*-clause | 47 |
| | draft | 103 | the same; the first MRS is isomorphic to the base one | 26 |
| … the ⌊>nativist>⌋ view considered all semantic notions as inborn. (ws212/1000007600290) | base | 2,000+ | `consider_v9` (not gold) | 303 of the first 2,000 |
| | draft | 2,000+ | `consider_v2` (gold MRS) | 0 |

The readings that go away are the ones where *it* in *consider it likely* is referential. The first-ranked MRS of
the motivating sentence: `_consider_v_1` with ARG1 the analysts and ARG2 a handle for `_likely_a_1`, whose ARG1 is
the *merge* proposition.

Other sentences (not from a corpus), first-ranked analysis:

| Sentence | Base | Draft |
|---|---|---|
| I consider it important that we finish on time. | `consider_v9` + `important_a3` | the same |
| They considered it unlikely that prices would fall. | `consider_v9` + *unlikely* | the same |
| She considered it a mistake to leave. | `consider_v8` | the same |
| He considered it carefully. | `consider_v5` | the same |
| Kim made it clear that Sandy won. | `make_v4` | the same |
| We consider him likely to win. | `consider_v9` (raising, *likely* `likely_a2`) | `consider_v1` (*consider NP to VP*) with *likely* as an adverb |

The last row is the cost: raising over a referential object (*consider him likely to win*) is no longer covered by
`consider_v9`. That is what the release does as well, since it has no raising *consider NP PRD* entry.

**Recommendation.** Adopt. It keeps the motivating analysis, gives ws212/1000007600290 back its gold analysis,
and changes nothing else on dev. If adopted, `make_v4`, `believe_v2`, `think_v6` and the other `v_np-prd_sor_le`
verbs stay as they are; this type is only for verbs where the general raising entry would compete with an equi entry.

## Draft 2: *This got bust*

- *This got bust, so I got a Panasonic model instead, but it was no good.* (Redwoods ecpa/2219409)

*bust* here is the participle of `bust_v1` (`v_np_noger_le`, `_bust_v_cause_rel`, "break"). `irregs.tab` has no
entry for *bust*, so only *busted* is a participle.

**How the ERG marks nonstandard inflection.** The standard configuration has no robust inflectional rules. The
`mal`/`educ` configurations do: `educ/lexrinst-mal.tdl` defines `v_psp_olr_rbst`, `v_pas_odlr_rbst` and others with
`GENRE robust` and `%suffix (* nevermatch)`, so they apply only to forms listed in `educ/irregs-robust.tab`
(e.g. `abandonned V_PSP_OLR_RBST abandon`). ACE takes several irregular-forms files (`irregular-forms := a.tab b.tab`,
as in `ace/config-educ.tdl`). In the standard configuration, `root_robust` (`GENRE robust`) is one of the parsing
roots, and the generation root requires `GENRE edited`, so `GENRE robust` analyses are parsed but not generated.

**Draft.** The same two rules for the standard configuration (copied from the current standard `v_psp_olr` and
`v_pas_odlr` in `inflr.tdl`, with `GENRE robust` and no suffix), and an irregs file listing *bust* for them.

```tdl
;; inflr-round2.tdl, included after lexrinst-tok in english.tdl
v_psp_olr_rbst :=
%suffix (* nevermatch)
v_psp_inflrule &
[ GENRE robust,
  ND-AFF +,
  SYNSEM.LOCAL psp_verb,
  RNAME lvppr ].

v_pas_odlr_rbst :=
%suffix (* nevermatch)
v_pas-norm_lexrule &
  [ GENRE robust,
    ND-AFF +,
    DTR.SYNSEM trans_subst &
               [ LOCAL [ CAT.VAL.COMPS [ FIRST [ LOCAL.CONT #objcont,
                                                 --SIND #objind ],
                                         REST #comps ] ],
                 LKEYS.KEYREL #keyrel ],
    SYNSEM [ LOCAL [ CAT [ VAL [ SUBJ < [ LOCAL.CONT #objcont,
                                          --SIND #objind ] >,
                                 COMPS.REST #comps ] ],
                     CONT [ HOOK.XARG #objind ] ],
             LKEYS.KEYREL #keyrel ],
  RNAME lvpar ].
```

```
irregs-round2.tab (ace/config.tdl: irregular-forms := ../irregs.tab ../irregs-round2.tab.)
"
bust V_PSP_OLR_RBST bust
bust V_PAS_ODLR_RBST bust
"
```

The two rule names are also added to `lkb/nogen-rules.set`.

**Results.**

| Sentence | Grammar | Readings | Root | First-ranked analysis | Readings with the robust rule |
|---|---|---:|---|---|---:|
| This got bust, so I got a Panasonic model instead, but it was no good. (ecpa/2219409) | base | 0 | | | |
| | draft | 104 | `root_robust` | *got* `get_prd_va_v1` + `bust_v1` passive, as for *got busted* | all |
| The pipe has bust. | base | 0 | | | |
| | draft | 1 | `root_robust` | `has_aux` + `bust_v2` past participle | 1 |
| The window got busted. | both | 1 | `root_strict` | `bust_v1` passive (regular *busted*) | |
| The bust of Lincoln is in the hall. | both | 4 | `root_strict` | `bust_n1` | |

The first-ranked MRS of *This got bust.* is the same as that of *This got busted.*: `_get_v_state` with ARG2 a
handle for `_bust_v_cause`, whose ARG2 is *this*.

**Recommendation.** Adopt. The analysis is the intended one, marked as nonstandard, and nothing else on dev
changes. Two notes for the grammar engineer: (a) dictionaries list *bust* as a past tense and participle of *bust*
beside *busted* (mainly British), so plain standard lines in `irregs.tab` (`bust V_PSP_OLR bust`,
`bust V_PAS_ODLR bust`, perhaps `bust V_PST_OLR bust`) would also be defensible and need no new rules; (b) past
tense *it bust last week* is not covered by this draft.

## Draft 3: *advertize*, *top of line*

### 3a. *advertize*

- *You advertize computers on your website.* (Redwoods ecpa/2242408)

**Draft.** A spelling variant of `advertise_v1`, in the style of `can_can_aux_pos_rbst` in `lexicon-rbst.tdl`
(release type, `GENRE robust` on the entry):

```tdl
advertize_v1_rbst := v_np*_le &
 [ ORTH < "advertize" >,
   SYNSEM [ LKEYS.KEYREL.PRED "_advertise_v_1_rel",
            PHON.ONSET voc ],
   GENRE robust ].
```

The entry is also added to `lkb/nogen-lex.set`, as the other robust entries are.

**Results.**

| Sentence | Grammar | Readings | Root | First-ranked analysis |
|---|---|---:|---|---|
| You advertize computers on your website. (ecpa/2242408) | base | 2 | `root_inffrag` | fragment; *advertize* an unknown adjective (`generic_adj`) |
| | draft | 2 | `root_robust` | clause with `advertize_v1_rbst` (`_advertise_v_1`) |
| They advertized their products. | base | 4 | `root_strict` | unknown verb (`generic_trans_verb_past`) |
| | draft | 4 | `root_robust` | `advertize_v1_rbst` |
| I want a the IBM Thinkpad at the SALE price, as advertized. (ecpa/2217108) | base | 1 | `root_informal` | *advertized* an unknown mass noun |
| | draft | 0 | | |

**Why ecpa/2217108 is lost.** `GENRE` is shared between a phrase and its daughters, and the release's entry for
*a the* (`the_3_rbst`, type `d_-_the_le_mal`) is `GENRE informal`, not `robust`. `informal` and `robust` do not
unify, so no sentence can contain both. This holds for every `GENRE robust` entry or rule, including drafts 2 and 3b,
and for the release's own robust entries. Once *advertize* has an entry, ACE also stops treating it as an unknown
word, so the generic analysis the base found is gone. (The base analysis was wrong in any case: *as advertised* is
`as_prd` + passive *advertise*, which the base gives for the correctly spelled sentence.) Also, the entry covers
only `advertise_v1`; *advertize for*, *advertize as* and *advertizement* stay uncovered.

### 3a′. Alternative: a spelling rule

`tmr/spelling.tdl` already corrects a few high-frequency misspellings before lexical lookup (*recieve*, *lable*,
*alot*). The same for *advertize*:

```tdl
;; appended to tmr/spelling.tdl
sc_advertize_tmr := one_one_form_tmt &
[ +INPUT < [ +FORM ^([aA])dvertiz(e|ed|es|ing|ement|ements|er|ers)$] >,
  +OUTPUT < [ +FORM "${I1:+FORM:1}dvertis${I1:+FORM:2}" ] > ].
```

| Sentence | Readings | Root | First-ranked analysis |
|---|---:|---|---|
| You advertize computers on your website. (ecpa/2242408) | 2 | `root_strict` | clause with `advertise_v1` |
| I want a the IBM Thinkpad at the SALE price, as advertized. (ecpa/2217108) | 114 | `root_informal` | `as_prd` + passive `advertise_v1`, the same analysis as for the correctly spelled sentence |
| The camera was as advertized. | 7 | `root_strict` | `as_prd` + passive `advertise_v1` |

The rule can only change sentences containing a word that starts with *advertiz*; on dev these are the two items
above, both tested here (variant `tmr`; not part of the full regression run).

**Recommendation for 3a.** Prefer the spelling rule: it keeps ecpa/2217108, covers every *advertise* entry and
derived word, and the trees use `advertise_v1`, an entry Orca's parser has training data for. Its cost is that the
misspelling is not marked: the analysis is the same as for *advertise*. If marking matters more, use
`advertize_v1_rbst` and accept the lost sentence.

### 3b. *top of line*

- *What is the top of line digital camera that you sell?* (Redwoods ecpa/2205908)

**Draft.** Beside `top_of_the_line_a2` (spaced) and `top_of_the_line_a1` (hyphenated), same type and predicate,
`GENRE robust`. (The release's one-word `top_of_the_line_a3`, *top-of-the-line*, has the predicate
`_top+of+the+line_a_1_rel`; the two multiword entries have `_top-of-the-line_a_1_rel`, which the drafts follow.)

```tdl
top_of_line_a1_rbst := aj_-_i_le &
 [ ORTH < "top", "of", "line" >,
   SYNSEM [ LKEYS.KEYREL.PRED "_top-of-the-line_a_1_rel",
            PHON.ONSET con ],
   GENRE robust ].

top_of_line_a2_rbst := aj_-_i_le &
 [ ORTH < "top", "-", "of", "-", "line" >,
   SYNSEM [ LKEYS.KEYREL.PRED "_top-of-the-line_a_1_rel",
            PHON.ONSET con ],
   GENRE robust ].
```

**Results.**

| Sentence | Grammar | Readings | Root | First-ranked analysis |
|---|---|---:|---|---|
| What is the top of line digital camera that you sell? (ecpa/2205908) | base | 0 | | |
| | draft | 16 | `root_robust` | `top_of_line_a1_rbst` modifying *digital camera*, relative clause *that you sell* |
| We bought a top-of-line camera. | base | 0 | | |
| | draft | 2 | `root_robust` | `top_of_line_a2_rbst` |
| We bought a top of the line camera. | both | 6 | `root_strict` | `top_of_the_line_a2` |

**Recommendation.** Adopt. A spelling rule is not an option here: it would have to insert a word.

## Reproducing

```
.venv/bin/python scripts/test_erg_round2.py build all     # or consider, bust, rbst, tmr
.venv/bin/python scripts/test_erg_round2.py parse base    # dev, first-ranked, 2 workers
.venv/bin/python scripts/test_erg_round2.py parse all
.venv/bin/python scripts/test_erg_round2.py report all
```

Copies, images and parses are in `/tmp/claude-1001/o20-grammar` (default `--build`). Each dev parse takes about
25 minutes with 2 workers.

## Open points

- Orca's use of `root_robust`: drafts 2, 3a and 3b produce trees under `root_robust`. Whether Orca's pipeline,
  treebanking interface and training data handle that root (and the new rule and entry names, which have no
  features in `redwoods.mem`) was not checked.
- Generation was not tested. The robust entries and rules are listed in the no-generation sets and cannot reach the
  generation root (`GENRE edited`), so they should not be generated.
- No *consider it ADJ that S* item is in the dev profiles; draft 1 was checked on test sentences only.

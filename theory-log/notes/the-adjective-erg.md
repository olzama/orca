# "The + adjective" nominals in the ERG

Question (Olga, 2026-11-30): how does the ERG treat *the impoverished*, *the privileged*, *the unfamiliar*, *the seemingly mundane*, *the real and the simulated*, where an adjective serves as a noun and the head noun is understood? Does the grammar have a related concept, and has DELPH-IN discussed it?

Context: O118 failure mining (`analysis/unify-failures/FINDINGS.md`, family A) and the draft rule `analysis/unify-failures/o118-the-adjective.tdl`.

Grammar files: `data/erg/2025` (the release Orca uses). The upstream copy (`/home/olga/delphin/erg/erg-github-latest`) and `trunk` have the same rules and the same entry counts. ACE 0.9.34 with `data/ace/erg-2025-release.dat`, best reading only (`-1`).

**Verdict.** The ERG has a general rule for this construction, but only for comparative and superlative adjectives (*the oldest*, *the most beautiful*, *the most enthusiastic and innovative*). Positive adjectives are excluded on purpose (the code comment gives `*the wide arose`). A positive adjective works only if someone listed it as a noun: 94 plural "people" entries (*the poor*) and 23 mass "abstract" entries (*the inevitable*). Those entries' semantics is a plain noun predicate (`_poor_n_1`), not linked to the adjective. Orca's draft rule extends the existing partitive rule to positive adjectives. It does not add a new kind of rule.

## (a) What the ERG does now

### 1. Listed nominal adjectives (lexical types)

| Type | File:line | Docstring | Entries (2025) | Sign |
|---|---|---|---:|---|
| `n_-_c-pl-def_le` (`n_-_c-pl-def_lexent`, comment *'the few', 'the proud'*) | `lextypes.tdl:8850-8868` | "Icn, plur, definite det" `<ex>The poor are numerous.` | 94 (77 in ERG 2020) | count noun, plural (PN 3p, DIV +), the obligatory specifier must be `def_q_rel`, `MODIFD notmod & [LPERIPH -]`, so it takes no prenominal modifiers |
| `n_-_m-def_le` (`n_-_m-def_lexent`, comment *The inevitable*) | `lextypes.tdl:8160-8173` | "Mass, definite det" `<ex>The inevitable happened.` | 23 (21 in 2020) | mass noun, the obligatory specifier must be `def_q_rel` |
| sister type `n_-_m-idm_le` | `lextypes.tdl:8175-8182` | *on the cheap, on the sly* | | idiomatic, specifier `_the_q_rel` |

Each entry has its own noun predicate: `poor_n1` gives `_poor_n_1_rel`, `familiar_n1` gives `_familiar_n_1_rel`. Nothing links it to `_poor_a_1_rel`. The two types encode the two readings: plural human (*the poor are*) and singular abstract (*the inevitable is*). `real_n1` exists only as the plural "people" type, so *the real* in *the real and the simulated* has no abstract reading. Some deverbal cases use ordinary noun types: `accused_n1` and `deceased_n1` are `n_-_c-nocnh_le` (singular or plural, *the accused denies*). Multiword forms are listed too (`less_gifted_n1`, `better_off_n1`, `visually_impaired_n1`). Entries added from 2020 to 2025 include `hungry_n1`, `real_n1`, `just_n1`, `self_employed_n1`, `untrained_n1` and `immoral_n1`, so the list is still growing one entry at a time. `lexicon-orca.tdl` adds `unprepared_n1`.

### 2. The closest rule: partitives from adjectives (`aj_prt-*`)

All of these are unary rules in `syntax.tdl:8158-8440`, with instances in `constructions.tdl:1723-1777`. Each builds a nominal whose index carries a `generic_entity_rel` (`basic_partitive_num_nocomp_phrase`, `syntax.tdl:8253-8260`). The adjective (or number) is predicated of that index.

| Construction | Rule type | Docstring | Daughter |
|---|---|---|---|
| `num_prt-nc_c` | `partitive_num_nocomp_rule` | Partitive NP fr. number, no cmp `<ex>[Six] were sleeping.` | cardinal; makes a full NP (udef_q) |
| `num_prt-of_c` | `partitive_num_ppof_rule` | `<ex>[Six] of them slept.` | cardinal + *of*-PP (`part_of_rel`) |
| `num_prt-det-nc_c` | `partitive_intadj_nocomp_rule` | Partitive fr. det+number, no cmp `<ex>[These six] slept.` | `intadj` (cardinals, ordinals, *one*); N-bar that needs a determiner |
| `num_prt-det-of_c` | `partitive_intadj_ppof_rule` | `<ex>[The first of them] left.` | |
| `aj_prt-det-nc_c` | `partitive_adj_lex_nocomp_rule` | "Partitive from lexical compar/superl adj, no complement" `<ex>[The oldest] is empty.` | `compar_or_superl_adj` |
| `aj_prt-det-ncp_c` | `partitive_adj_phr_nocomp_rule` | "Partitive from phrasal adj, no complement" `<ex>[The most beautiful] is empty.` | `ALTMIN superl_rel` |
| `aj_prt-det-of_c` | `partitive_adj_ppof_rule` | `<ex>[The oldest of these] is empty.` | comparative or superlative + *of*-PP |

The positive-adjective restriction is deliberate. The comment on `partitive_adj_phr_nocomp_phrase` (`syntax.tdl:8403-8413`) reads:

```
;; |the most beautiful arose|
;; |*the wide arose|
;; |*the more beautiful arose|
;; But note wsj12:21286068 "the less gifted get ..."
```

The shared parent `partitive_intadj_phrase` requires the daughter's `ALTMIN comp_or_superl_rel` (`syntax.tdl:8344-8376`). For the *of*-PP variant, the comment says DPF considered and rejected positive adjectives (*\*the very tall of the cats*, 2022-12-29). The WSJ counterexample *the less gifted* was handled by listing `less_gifted_n1`/`n2` as `n_-_c-pl-def_le`. That is the listed-entry approach chosen over widening the rule. The rule was widened once in 2022 for coordination: "Relaxed dtr's INDEX non_conj_event to allow coordination, as in 'the most enthusiastic and innovative succeed'" (DPF 2022-12-26). A 2008 comment is about blocking a spurious analysis of *tall one* with `partitive_intadj_nocomp_rule`.

The mother's HEAD is `partn`, a partitive nominal (`fundamentals.tdl:845`), with MIN `part_nc_rel`. It is not an ordinary `noun`. Orca's draft rule uses `HEAD noun`.

### 3. Other related mechanisms

- **One-anaphora.** *the red one* = `aj-hdn_norm_c` + `num_prt-det-nc_c` over `one_adj` (`aj_-_i-one_le`, the cardinal *one*), which gives `generic_entity` + `card("1")`. Plural *ones* is a lexical noun `ones_n1 := n_-_c-pl-one_le` (`lextypes.tdl:8903`, `<ex>The ones B supported won.`), whose RELS contain `generic_entity_rel` + `card_rel`. So the ERG treats *one* as a number that has undergone the partitive rule. It has no separate empty-noun or N-bar-ellipsis rule.
- **Noun ellipsis after a determiner or number.** Only the partitive rules above cover this, so the remnant must be a number, an ordinal, a comparative or a superlative. *She bought the blue* (meaning the blue car) has no ellipsis reading.
- **Color nouns.** `hdn_color_c` (`color_noun_rule`, `syntax.tdl:7837-7846`, `constructions.tdl:939`, "noun from color adjective" `<ex>[Red] suits you.`) makes a singular count/mass noun from a color adjective. Its semantics is the adjective's own predicate with an x-type ARG0 (`_red_a_1` ARG0 x). It names the color. It is not ellipsis, but it is the only productive adjective-to-noun rule for positive adjectives, and it is restricted to `color_rel`.
- **Possessive partitive.** `np_prt-poss_c` (`partitive_np_rule`, `syntax.tdl:8579-8620`), *[The cat's] is empty*. Also uses `generic_entity_rel`.
- **`generic_entity_rel` elsewhere.** Free relatives and nominalized WH-clauses (`syntax.tdl:13053, 13244, 13358`).
- **Verbal nominalization (the analogue Olga mentioned).** Lexical rules `v_nger-intr_dlr`, `v_nger-pp_dlr` and `v_nger-tr_dlr` (`lexrinst.tdl:79-98`, *The hiring of Kim was OK*). Phrasal rules `vp_np-ger_c`, `vp_np-ger-intr_c`, `vp_np-ger-gap_c` and `hdn_bnp-vger_c` (`constructions.tdl:597, 1803-1825`). These produce a `nominalization_rel` whose ARG1 is the handle of the verb's own EP (`_hire_v_1`). The ERG has no adjective analogue (no `aj_n-...` or `j_n-...` rule other than number and time-of-day rules).
- **VP ellipsis** (`vp_ellipsis`, `lexrules.tdl:752-850`, `ellipsis_rel`) is unrelated, but it shows the naming the ERG uses for ellipsis. Grepping `ellip` finds nothing nominal.

### 4. ACE tests (ERG 2025 release, best reading)

Verified with `ace -g data/ace/erg-2025-release.dat -1`. "Fragment" means the best reading is rooted in `np_frg_c`, which is not a sentence analysis.

| Sentence | Result | Key rule or entry | Semantics of the nominal |
|---|---|---|---|
| The rich get richer. | parses | `rich_n2` (`n_-_c-pl-def_le`) | `_rich_n_1`, plural |
| The poor suffer. | parses | `poor_n1` | `_poor_n_1` |
| The impoverished need help. | fragment only | `generic_adj` + `aj-hdn_adjn_c` + compound *need help* | wrong: *impoverished need-help* |
| The privileged benefit. | fragment only | `privileged_a1` + noun *benefit* | wrong: NP *the privileged benefit* |
| The seemingly mundane matters. | fragment only | adjective + noun *matters* | wrong |
| The uncanny fascinates us. | no parse | | |
| The real and the simulated differ. | no parse | (`real_n1` exists, plural only) | |
| the rescuer and the rescued | no parse | | |
| The unexpected happened. | no parse | (no `unexpected_n1`; `expected_n1` exists) | |
| The inevitable happened. | parses | `inevitable_n1` (`n_-_m-def_le`) | `_inevitable_n_1` |
| He prefers the familiar. | parses | `familiar_n1` (`n_-_m-def_le`) | `_familiar_n_1`, sg |
| The wounded were taken away. | parses | `wounded_n1` (`n_-_c-pl-def_le`) | `_wounded_n_1` |
| The unemployed need jobs. | parses | `unemployed_n1` | `_unemployed_n_1` |
| The accused denied it. | parses | `accused_n1` (`n_-_c-nocnh_le`) | `_accused_n_1` |
| The old and the young came. | parses | `old_n2`, `young_n2` + `np-np_crd-t_c` | |
| The less gifted get help. | parses | `less_gifted_n1` (listed) | `_less+gifted_n_1` |
| The best is yet to come. | parses | `aj_prt-det-nc_c` over `best_a1` | `generic_entity` + `_good_a_at-for-of` + `superl` |
| The two oldest left. | parses | `aj_prt-det-nc_c` + `aj-hdn_norm_c` (*two*) | `generic_entity` + `_old_a_1` + `superl` + `card` |
| The most enthusiastic and innovative succeed. | parses | `aj_prt-det-ncp_c` over coordinated adjectives | `generic_entity` + `superl` + both adjectives |
| She chose the red one. | parses | `num_prt-det-nc_c` over `one_adj`, `aj-hdn_norm_c` | `generic_entity` + `card("1")` + `_red_a_1` |
| She chose the red. | parses | `hdn_color_c` | `_red_a_1` with ARG0 x (the color red, not "the red one") |
| I bought the red car and she bought the blue. | parses | `hdn_color_c` for *the blue* | the color reading only |
| I like the French. | parses | `french_n2` (`n_-_c-pl-nocnh_le`, `<ex>The Spanish are arriving.`) | `_french_n_1`, plural |
| She chose the latter. | parses | `latter_n1` (`n_-_c-nocnh_le`) | `_latter_n_1` |
| I bought the second. | parses | top reading uses `second_day` (date noun) | `dofm("2")`. The DPF 2020-03-24 comment says `num_prt-det-nc_c` should also give "the second one"; the top reading is the date |
| Two of the guests left and three stayed. | parses | `num_prt-of_c` (*two of*), `num_prt-nc_c` (*three*) | `part_of` + `card`; `generic_entity` + `card("3")` |
| The hiring of Kim was OK. | parses | `v_nger-tr_dlr` | `nominalization` + `_hire_v_1` |

Pattern: every positive-adjective case parses only if the word is listed. When it is not listed, the parser grabs the next word as the noun and returns a wrong fragment, or fails.

## (b) What is documented or was discussed

**Online (a research subagent fetched these pages; I did not re-fetch them).** The record is thin. There is no summit page, paper or mailing-list thread specifically about *the poor* or noun ellipsis. These are the relevant items:

- **Wiki, ErgSemantics_ImplicitNominals** (grammar version 1212), https://raw.githubusercontent.com/wiki/delph-in/docs/ErgSemantics_ImplicitNominals.md. It covers "anaphoric noun phrases which either don't include a pro-form at all (*Browne's*, *Three*) or have the pro-form *one*". It says this "is characterized by the appearance of generic\_entity in the MRS. This EP is meant to serve as a cue to further processing components that there is anaphora resolution to be carried out." Its open question is that "a likely future direction for the grammar is to drop card from *one*".
- **Wiki, ErgSemantics_Partitives**, https://raw.githubusercontent.com/wiki/delph-in/docs/ErgSemantics_Partitives.md. "The partitive relation `part_of' is introduced by each of a set of unary rules that accommodate the missing head noun by licensing a nominal phrase whose daughter is either a determiner or an adjective of the appropriate type". "The variants of these partitive noun phrases where the of-PP is absent do not introduce a part\_of relation …, but instead supply a generic\_entity relation." "There is a connection with one-anaphora as an overt variant, which should be elaborated on here."
- **Wiki, ErgSemantics_Ellipsis**, https://raw.githubusercontent.com/wiki/delph-in/docs/ErgSemantics_Ellipsis.md. Covers only VP ellipsis.
- **Forum, Dan Flickinger, "MINORS and VFORM", 2023-08-09**, https://delphinqa.ling.washington.edu/t/964 (post 3). The one statement by the grammar's author: MINORS is used for "specifiers selected by some classes of nouns, such as adjectivally-derived plural nouns like “rich” or “old” that require a definite article (“the rich will thrive” but not “*some rich will thrive”, and similarly for “the oldest were honored” but not “*some oldest”)". So he treats *the rich* as a noun class, explicitly in parallel with the superlative partitive.
- **Forum, "New uses of underspecified variables in the ERG 2018?", 2019**, https://delphinqa.ling.washington.edu/t/299. Woodley Packard (post 6): "in Ancient Greek you can say “the red” meaning “the red one” … One way of writing the semantics for situations like those is: exist_q(x2, RSTR: red(e1, x2))." Michael Goodman (post 7): "So this is like “The old are experienced.”, except that Dan handles (some) of these with special predications like with _old_n_1 (although it must be plural… “The old is familiar” doesn't parse)". He also notes that the developers of the Nuuchahnulth, Wambaya and Ancient Greek grammars "decided to not insert some generic_entity". So the choice between `generic_entity` and no extra EP is a known open point in the community.
- Not found: wiki pages for ErgPhenomena, superlatives or ordinals (404); forum searches for "noun ellipsis", "fused head", "nominal adjective", "headless" and "one anaphora". The summit minutes and slides were not opened one by one, and the mailing-list archives were not searchable.

**In the grammar sources (verified).** Nothing in the ERG's README, `docs/`, `etc/` or `Version.lsp` mentions the construction. The type docstrings are the only documentation (examples quoted above). The upstream git history (2,101 commits) has no commit message about nominal adjectives or noun ellipsis (searched for `ellip`, `nominal`, `generic`, `the poor`, `partitive`, `def_le`, `adjective.*noun`). The `*the wide arose` comment and the `less gifted` note entered upstream in commit `afebc864` (Dan Flickinger, 2015-02-02, "Added more possessive idiom types, and made several other updates"), which was probably a bulk sync. The pickaxe search (`git log -S`) dates `n_-_c-pl-def_le :=` to `67b4077b` (2007-07-16, "Expanded lexical coverage for new corpora..."), but the type may be older under another name. One more decision is recorded in `educ/lexicon-mal.tdl:10470`: ";; Don't want robust "They admired the rich"", which comments out a robust `riches` entry so that *the rich* keeps its nominal-adjective reading.

## (c) Is listing deliberate, and what would a rule mean?

**Deliberate (inferred from the code, not from any stated rationale).** DPF wrote a productive rule for this construction, `partitive_adj_*`. He split it by daughter type, widened it for coordination in 2022, and kept positive adjectives out with a starred example. When a corpus counterexample appeared (*the less gifted*), he listed it instead of relaxing the rule. Likely reasons, all my inference:

1. **Ambiguity.** A rule over all positive adjectives competes with N-bar adjective modification whenever a noun follows (*the privileged benefit*, *the poor people*). It also competes with predicative and compound analyses. Superlatives are much less ambiguous, since they rarely stand before a noun they do not modify. Orca's own dev test confirms this cost: 4 changed best readings, 3 items lost to memory limits, and 5% more parse time.
2. **Two readings with different number.** *The poor are* is plural and human; *the inevitable is* is singular and abstract. Which adjectives allow which reading is lexical (*\*the wide*, *\*the tall* in either reading). Listing records the number and the sort; a rule must underspecify them or produce both.
3. **Semantics.** The listed entries give lexicalized predicates (`_poor_n_1`), which suit generation and paraphrase. The partitive rule gives compositional `generic_entity` + adjective EP. A positive-adjective rule would most naturally reuse the partitive semantics (`generic_entity_rel` + `_poor_a_1`). Then *the poor* would get two analyses wherever an entry also exists, unless the entries are removed or the rule is blocked for listed words.

**How a rule relates to existing mechanisms.**

- The natural home is the partitive family (`partitive_intadj_phrase` / `partitive_adj_nocomp_phrase`): HEAD `partn`, obligatory definite determiner, `generic_entity_rel`, the adjective predicated of the index. A positive-adjective variant would be a sibling of `partitive_adj_lex_nocomp_phrase`, with `ALTMIN` not restricted to `comp_or_superl_rel`. Orca's draft `adj_nominal_def_phrase` is close to this, but it is built from scratch with HEAD `noun` and MIN `norm_nom_rel`. Subtyping `partitive_adj_nocomp_phrase` would inherit the ERG's existing constraints on the daughter (MOD unexpressed, `notmod_or_lmod`, punctuation, `--BARE -`) and the HEAD `partn` constraints that keep it out of N-N compounds and appositives.
- Its semantics matches one-anaphora (*the red one* = `generic_entity` + `_red_a_1`), so *the impoverished* would mean "the impoverished one(s)". The difference from *the poor* would be only that the listed entries have a lexicalized predicate.
- It differs from verbal nominalization: there the verb's EP is wrapped in `nominalization_rel` (an event or proposition nominal). Here the adjective's ARG1 is the entity itself. Olga's analogy holds at the level of "category change without overt morphology", but the ERG's semantic model for *the + adjective* is partitive/one-anaphora, not nominalization.
- A complement to the list, not a replacement: keep the entries (they carry number, sort and lexicalized predicates) and block the rule for words with an entry. Or keep the rule and give it a low ranking weight so that listed entries win. Positive adjectives with complements (*the hard of hearing*) stay out either way.

## (d) Open questions for Olga

1. Semantics: compositional `generic_entity` + adjective EP (as in *the oldest*, *the red one*), or a derived noun predicate like the listed entries? This decides whether *the poor* via the rule and via `poor_n1` count as duplicates.
2. Number: one rule with underspecified number (the draft), two rules (plural human, singular abstract), or a feature on adjectives saying which readings they allow?
3. Should Orca's rule subtype `partitive_adj_nocomp_phrase` (HEAD `partn`) rather than define a new `noun`-headed phrase? Is there a reason the draft departs from the partitive family?
4. Scope: only past participles and *-ed/-less/-ful* adjectives (*the impoverished*, *the rescued*, *the jobless*), which are the bulk of family A, or every intersective adjective?
5. Is it worth asking Dan Flickinger directly why positive adjectives were excluded (beyond `*the wide arose`)? The online record contains no rationale. Its closest statement is his 2023 forum remark calling these "adjectivally-derived plural nouns".
6. Packard's Ancient Greek semantics (no `generic_entity`, the adjective's ARG1 bound by the quantifier) is a third option beside the ERG's two. Should Orca prefer it, given that ERG-trained tools expect `generic_entity` for the partitive cases?

## Verified vs. inferred

- Verified: the TDL definitions, comments, line numbers and entry counts (2025, trunk, upstream, 2020); all ACE results in the table; the git history searches.
- Fetched by a subagent, not re-checked by me: the wiki and forum quotations in (b).
- Inferred: the reasons for listing in (c); that `afebc864` was a bulk sync; the suggested design of a rule.

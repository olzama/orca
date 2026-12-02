# "The + adjective" nominals: three ERG variants compared (O118)

Roadmap task O118; proposal in `theory-log/0017-adjectives-heading-noun-phrases.md`. Background: the ERG's current
treatment (`theory-log/notes/the-adjective-erg.md`), the literature (`theory-log/notes/the-adjective-literature.md`),
the usage survey (`analysis/unify-failures/the-adjective/README.md`) and family A of the failure mining
(`analysis/unify-failures/FINDINGS.md`).

**Verdict.**

1. Both new variants recover the construction that the ERG now covers only through 117 listed nouns. On the 68
   family-A news sentences they parse most sentences where the status quo parses almost none (table 4), and on the suite they find the
   intended reading for most of the productive items that the status quo misses (table 2).
2. Where the two analyses make different predictions, the suite sides with Arnold & Spencer (variant c2) on
   predicative-only adjectives, outer modification (*the worried well*), attributive-only adjectives that the ERG
   types as attributive (*mere*, *utter*), and AP complements. It does not decide the *how* test, because the ERG's
   *how* and *however* in these strings have non-WH entries that pass an empty-WH condition (table 3).
3. Neither variant knows which adjectives allow which reading. c1 leaves number open, and c2 always offers both the
   human plural and the abstract singular, so the number items are passed only by the listed entries; c2's choice
   between its two rules is arbitrary, because the parse-ranking model has no features for new rules.
4. As unconditional rules in ACE's baseline both variants cost something on Redwoods: wrong new first readings, a few
   more items out of memory, and more parse time; c2 costs more time, c1 changes more first readings (table 5).
   No changed first reading matches the gold tree.
5. **Recommendation: c2**, as the analysis to keep in Orca's copy of the grammar, used only where Orca's tagger
   predicts it, not added to the ACE baseline as is. Before it could go into a baseline it needs ranking features
   (or a lexical restriction on the human and abstract readings), a block for the non-WH *how* and *however*, and a
   decision about passive participles such as *alleged*. The listed entries stay as they are.

## The variants

All variants are built on copies of the local ERG (`data/erg/2025`, branch `orca-local`, which is never modified)
by `scripts/the_adjective_variants.py build`, and compiled with ACE 0.9.34. The TDL of each variant is in this
folder; every file says in its comments what it does, why and where it comes from.

| | (a) status quo | (c1) partitive family widened | (c2) Arnold & Spencer style |
|---|---|---|---|
| Image | `data/ace/erg-2025.dat` | copy + `flags.tdl`, `c1.tdl`, `c1-rules.tdl` | copy + `flags.tdl`, `c2.tdl`, `c2-rules.tdl` |
| New rules | none | `aj_prt-det-pos_c` | `n_aj-hum_c`, `n_aj-abs_c`, `n_pas-hum_c`, `n_pas-abs_c` |
| Daughter | — | adjective in the positive degree, as before a noun: has a MOD value, `PRD -`, `LEX +` (no complements) | predicative phrase (`PRD +`): an adjective phrase, or a passive VP (in the ERG a predicative participle is a passive verb); complements allowed; `QUE` empty (Arnold & Spencer's empty WH) |
| Mother | listed nouns, HEAD `noun` | N-bar, HEAD `partn`, as in the partitive family | N-bar, HEAD `partn`, as in the partitive family |
| Specifier | listed: definite (`def_q_rel`) | definite, overt, `LEX +` (family) | definite, overt (`def_q_rel` covers *the*, demonstratives and possessives) |
| Number | per entry: plural (94) or mass (23) | taken from the adjective's MOD target, so open | plural (human rule) or singular mass (abstract rule) |
| Semantics | own noun predicate (`_poor_n_1`) | `generic_entity` + the adjective's predicate (as *the oldest*, *the red one*) | `person` (human) or `thing` (abstract) + the daughter's predicates, ARG1 bound to the nominal |
| Listed entries | — | kept; the rule is blocked for a bare adjective with a listed entry, allowed when it is modified | the same, per reading |

Choices made for c2, and why:
- The mother is HEAD `partn` with MIN `part_nc_rel`, the values of the ERG's partitive N-bars. `partn` is the ERG's
  head type for a nominal built by rule without a noun word. It is a noun type, takes determiners, pre-head adjectives,
  relative clauses and PPs, and is kept out of noun-noun compounds and appositions. Orca's earlier draft rule
  (`analysis/unify-failures/o118-the-adjective.tdl`) used HEAD `noun` and produced spurious readings exactly there.
- `person` and `thing` are the ERG's predicates for *someone* and *something*, so the MRS reads "people who are
  obscenely rich" and "that which is unexpected", which is Arnold & Spencer's `people_gen`. `generic_entity`, used
  by the partitive family and by c1, is documented as a cue that anaphora must be resolved, which is wrong for the
  generic human reading, and it does not separate the two readings.
- The passive-VP daughter is needed because the ERG's participle adjectives (`v_j-nb-pas-tr_dlr` and its siblings)
  are `PRD -`, attributive only. Without it c2 would lose *the oppressed*, *the wounded*, *the rescued*.

Double analyses with listed entries are avoided by blocking, not by ranking. The build flags every adjective entry
whose spelling also has a listed `n_-_c-pl-def_le` entry (feature `--NOMJ-H hasmod`) or `n_-_m-def_le` entry
(`--NOMJ-A hasmod`), and sets its `MODIFD` to `notmod`. Each rule identifies its daughter's `MODIFD` with the flag
for its reading, so *The poor need help.* keeps only the listed `poor_n1`, while *The desperately poor need help.*,
which no listed entry covers, gets the rule. c1 checks both flags; c2 checks the flag of its own reading, so *the
real* (listed as human plural only) can still be abstract. 111 adjective entries are flagged. Forty listed
spellings have no adjective entry (mostly participles such as *wounded*, *injured*, *unemployed*, and multiword
forms); for the participles the duplicate remains. Ranking was not an option: the parse-ranking model has no features for the new rules.

c1 could not simply inherit `partitive_adj_nocomp_phrase`: its parent requires the daughter's SPR to be
`*anti_list*` and its SPEC to be `< anti_synsem_min >`, which exclude every bare positive adjective and every
participle. `c1.tdl` therefore inherits the family's two basic types and copies the remaining mother constraints;
the differences on the daughter are listed in the file.

## Test suite

`data/erg-proposals/the-adjective-suite.txt`: 101 items, each with a judgment, the target words, the intended
reading (human plural, abstract singular, or no such nominal) and the source of the judgment. 67 items are
acceptable with the nominal reading, 25 are starred, and 9 are controls in which the adjective must keep its
ordinary analysis. The judgments are taken from Arnold & Spencer 2015, Günther 2018, the ERG's own comments and the
usage survey; where the sources disagree (AP complements) the item says whose judgment it carries.

For each variant every item was parsed with up to 500 readings. An acceptable nominal item counts as right when the
first reading has the intended nominal over the target (a listed entry, the ERG's partitive rule or the new rule;
for c2 the human or abstract rule must match). A starred item or a control counts as right when the first reading
has no such nominal over the target.

Table 1: suite summary.

| | (a) | (c1) | (c2) |
|---|---:|---:|---:|
| items parsed (of 101) | 45 | 92 | 94 |
| acceptable nominal items (67): intended reading among the readings | 16 | 57 | 64 |
| acceptable nominal items (67): intended reading first | 15 | 57 | 51 |
| starred items (25): no nominal in the first reading | 24 | 8 | 8 |
| starred items (25): a nominal in some reading | 1 | 17 | 17 |
| controls (9): no nominal in the first reading | 9 | 8 | 8 |
| right overall (of 101) | 48 | 73 | 67 |
| mean readings per parsed item | 7.2 | 12.1 | 19.9 |
| total parse time, s | 6.1 | 7.9 | 9.6 |

The status quo is right on almost every starred item only because it parses almost nothing productive. Both new
variants find the intended reading for most acceptable items; c2 finds it more often, but often not first: the gap
between its two rows for acceptable items is the human-versus-abstract choice, which the ranking model makes
arbitrarily. Both new variants accept most starred items, so the overall scores are close and say little by themselves;
the groups below are what separates the analyses.

Table 2: items right, by group.

| Group | Items | (a) | (c1) | (c2) |
|---|---:|---:|---:|---:|
| adverb-modified | 8 | 1 | 8 | 7 |
| predicative-only adjectives | 5 | 0 | 4 | 5 |
| attributive-only adjectives (starred) | 4 | 4 | 0 | 2 |
| *how*, *however* (starred) | 2 | 2 | 0 | 0 |
| outer modification | 5 | 2 | 3 | 5 |
| specifiers | 14 | 10 | 12 | 12 |
| number agreement | 10 | 7 | 6 | 5 |
| coordination | 7 | 2 | 6 | 3 |
| participles | 7 | 1 | 6 | 4 |
| unlisted adjectives, human (survey H list) | 6 | 0 | 6 | 5 |
| unlisted adjectives, abstract (survey A list) | 8 | 0 | 8 | 4 |
| attributive controls | 6 | 6 | 6 | 6 |
| noun/verb ambiguity | 5 | 3 | 3 | 3 |
| anaphoric uses (starred, one control) | 4 | 4 | 1 | 1 |
| adjectives that cannot describe a person (starred) | 2 | 2 | 0 | 0 |
| AP complements | 3 | 1 | 1 | 1 |
| listed, lexicalized | 3 | 2 | 2 | 2 |
| comparatives and superlatives | 2 | 1 | 1 | 2 |

### What the suite shows about Arnold & Spencer versus the MOD-based analysis

Table 3: the items on which the two analyses make different predictions. "Nominal" means the first reading has the
construction over the target; for starred items that is wrong.

| Sentence | Judgment | (c1) MOD-based | (c2) predicative | Why |
|---|:---:|---|---|---|
| The well were sent home. | ok | no parse | human nominal | *well* "healthy" is typed predicative-only (`aj_-_i-prd_le`) |
| The worried well crowd the clinics. | ok | no nominal over *well* | *worried* modifies the human nominal *well* | same |
| The worriedly well crowd the clinics. | ok | no parse | human nominal | same |
| The barely awake were yawning. | ok | nominal | nominal | the ERG types *awake* as a regular adjective, so both pass |
| The genuinely sorry will be forgiven. | ok | nominal | nominal | the same for *sorry* |
| Only the glad remained. | ok | nominal | nominal | the same for *glad* |
| The half asleep were not disturbed. | ok | nominal | nominal | c1 builds *half-asleep* as a noun-adjective compound, which is attributive |
| The mere were ignored. | \* | nominal | no parse | *mere* is attributive-only (`PRD -`) in the ERG |
| The utter were shocked. | \* | nominal | no parse | the same for *utter* |
| The alleged were arrested. | \* | nominal | nominal | c2 takes *alleged* as the passive of the verb *allege* |
| The former were replaced. | \* | nominal | nominal | the ERG types *former* as a regular adjective |
| The how ambitious are happy. | \* | nominal | nominal | the ERG's *how* here is non-WH: the exclamative `how_deg_nonwh` (c1) or `how_deg_nc` (c2) |
| The however ambitious will pay. | \* | nominal | nominal | `however_deg1` is non-WH too |
| The compulsively addicted to chocolate need help. | ok (A&S) | nominal *the compulsively addicted*, with *to chocolate* as a reduced relative outside it | human nominal over the whole AP | prenominal adjectives take no complements |
| The interested in the life of the beaver met. | \* (Günther) | no nominal | abstract nominal over the whole AP | the same; the sources disagree |

The pattern is Arnold & Spencer's. Wherever the ERG's lexicon marks an adjective as predicative-only, only the
predicative-phrase rule builds the nominal, and wherever it marks an adjective as attributive-only, only the
MOD-based rule does, wrongly. The outer-modification pair works only in c2, with the two different structures
Arnold & Spencer describe. So the argument they make for a construction over an empty noun carries over to an
implemented grammar, with two limits. First, the ERG does not mark the attributive/predicative split for many of
the words in the literature (*former*, *sorry*, *glad*, *awake*), so on those items the two variants agree.
A first version of c1 also failed on *The barely awake were yawning.* and *The merely skeptical are easier to
convince.*; that came from a constraint copied from the partitive family (`MODIFD.LPERIPH na_or_+` on the
daughter), not from the analysis, since the same adverbs modify adjectives before a noun (*The barely awake child
yawned.* parses), so the constraint was removed and all c1 results here are for the corrected version. Second,
the *how* argument does not carry over: the ERG has non-WH entries for *how* and *however* that combine with
adjectives, and an empty-WH condition lets them through. Blocking them would need those entries (or the AP they
head) to be marked, which neither variant does.

The other groups do not separate the analyses as such:
- Number: neither variant records which adjectives allow which reading. c1 leaves number open and c2 offers both
  readings, so *The impoverished is struggling.* and *The unknown are frightening.* get a nominal in both. Only the
  listed entries get number right (*The rich is getting richer.* has no nominal reading in a and c1 because *rich*
  is listed and flagged; c2 still gives it the abstract reading).
- Coordination, participles and the unlisted abstract adjectives: c2 has the intended reading in almost every item
  but ranks the other reading first in about half of them (*The boundary between the real and the simulated is
  blurred.*, *The oppressed rose up against the regime.*, *They crave the unfamiliar.*). This is a ranking gap, not
  a coverage gap.
- Anaphoric uses: in *She chose the blue.* and *I bought the red car and she bought the blue.* both new rules outrank
  the ERG's color-noun rule `hdn_color_c` (which gives "the color blue"); c1's reading is exactly the one-anaphora
  semantics *the blue one*, which Günther and Borer & Roy reject without *one*. *Of the two shirts, I prefer the
  cheap.* gets a nominal in both. The status quo has no anaphoric reading.
- Adjectives that cannot describe a person: *The wide arose.* (the ERG's own starred example) and *The widespread
  were counted.* get a nominal in both variants. The rules have no access to the sort of the adjective's argument.
- Noun/verb ambiguity: the attributive controls keep their analysis in all variants. *The privileged benefit from
  the system.* gets the intended reading in both new variants, but *The complex houses married soldiers.* now
  gets the wrong nominal *the complex* (with *houses* as the verb) first. *The poor people the area.* has no parse
  anywhere: the ERG has no verb *people*.
- Lexicalized listed entries (*The faithful gathered in the square.*, *The few who came enjoyed it.*) keep their
  analysis. *The elect will be saved.* gets a nominal only in c2 (the ERG types *elect* as predicative-only), with
  the abstract reading first.

Per-item results:

| # | Judgment | Sentence | Target, reading | (a) status quo | (c1) partitive widened | (c2) predicative rules |
|---:|:---:|---|---|---|---|---|
| | | *adverb* | | | | |
| 1 | ok | The obscenely rich are getting richer. | *obscenely rich*, human pl. | wrong: no parse | **right**: new rule; intended 1st (3) | **right**: human rule; intended 1st (3) |
| 2 | ok | The seemingly mundane matters. | *seemingly mundane*, abstract sg. | wrong: none; intended absent (1) | **right**: new rule; intended 1st (2) | **right**: abstract rule; intended 1st (2) |
| 3 | ok | The desperately poor need help. | *desperately poor*, human pl. | wrong: none; intended absent (2) | **right**: new rule; intended 1st (3) | **right**: human rule; intended 1st (3) |
| 4 | ok | The criminally insane were confined. | *criminally insane*, human pl. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: human rule; intended 1st (2) |
| 5 | ok | The truly destitute were given shelter. | *truly destitute*, human pl. | wrong: no parse | **right**: new rule; intended 1st (4) | **right**: human rule; intended 1st (4) |
| 6 | ok | The merely skeptical are easier to convince. | *merely skeptical*, human pl. | wrong: no parse | **right**: new rule; intended 1st (1) | **right**: human rule; intended 1st (1) |
| 7 | ok | The almost impossible became routine. | *almost impossible*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (3) | wrong: human rule; intended #2 (9) |
| 8 | ok | The very poor suffer most. | *very poor*, human pl. | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) |
| | | *predicative-only* | | | | |
| 9 | ok | The barely awake were yawning. | *barely awake*, human pl. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: human rule; intended 1st (2) |
| 10 | ok | The genuinely sorry will be forgiven. | *genuinely sorry*, human pl. | wrong: no parse | **right**: new rule; intended 1st (1) | **right**: human rule; intended 1st (2) |
| 11 | ok | Only the glad remained. | *glad*, human pl. | wrong: no parse | **right**: new rule; intended 1st (4) | **right**: human rule; intended 1st (6) |
| 12 | ok | The half asleep were not disturbed. | *half asleep*, human pl. | wrong: no parse | **right**: new rule; intended 1st (4) | **right**: human rule; intended 1st (12) |
| 13 | ok | The well were sent home. | *well*, human pl. | wrong: no parse | wrong: no parse | **right**: human rule; intended 1st (3) |
| | | *attributive-only* | | | | |
| 14 | \* | The alleged were arrested. | *alleged*, human pl. | **right**: no parse | wrong: new rule (3) | wrong: human rule (passive) (1) |
| 15 | \* | The former were replaced. | *former*, human pl. | **right**: none (1) | wrong: new rule (2) | wrong: human rule (2) |
| 16 | \* | The mere were ignored. | *mere*, human pl. | **right**: no parse | wrong: new rule (1) | **right**: no parse |
| 17 | \* | The utter were shocked. | *utter*, human pl. | **right**: no parse | wrong: new rule (1) | **right**: no parse |
| | | *how* | | | | |
| 18 | \* | The how ambitious are happy. | *how ambitious*, human pl. | **right**: no parse | wrong: new rule (1) | wrong: human rule (2) |
| 19 | \* | The however ambitious will pay. | *however ambitious*, human pl. | **right**: no parse | wrong: new rule (2) | wrong: human rule (6) |
| | | *outer modification* | | | | |
| 20 | ok | The worried well crowd the clinics. | *well*, human pl. | wrong: none; intended absent (4) | wrong: none; intended absent (10) | **right**: human rule; intended 1st (14) |
| 21 | ok | The worriedly well crowd the clinics. | *worriedly well*, human pl. | wrong: no parse | wrong: no parse | **right**: human rule; intended 1st (1) |
| 22 | ok | The lazy rich do nothing. | *rich*, human pl. | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (3) |
| 23 | ok | The unconventionally beautiful were photographed. | *unconventionally beautiful*, human pl. | wrong: no parse | **right**: new rule; intended 1st (1) | **right**: human rule; intended 1st (1) |
| 24 | ok | The undeserving poor were blamed. | *poor*, human pl. | **right**: listed pl; intended 1st (4) | **right**: listed pl; intended 1st (5) | **right**: listed pl; intended 1st (8) |
| | | *specifier* | | | | |
| 25 | ok | Most of Asia's newly rich are investing in art. | *newly rich*, human pl. | wrong: no parse | **right**: new rule; intended 1st (35) | **right**: human rule; intended 1st (42) |
| 26 | ok | Their dead were buried at sea. | *dead*, human pl. | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) |
| 27 | ok | Those poor who were included in the surveys were interviewed. | *poor*, human pl. | **right**: listed pl; intended 1st (8) | **right**: listed pl; intended 1st (8) | **right**: listed pl; intended 1st (8) |
| 28 | ok | The country's poor need help. | *poor*, human pl. | **right**: listed pl; intended 1st (5) | **right**: listed pl; intended 1st (5) | **right**: listed pl; intended 1st (5) |
| 29 | ok | The country's destitute need help. | *destitute*, human pl. | wrong: none; intended absent (4) | **right**: new rule; intended 1st (5) | **right**: human rule; intended 1st (5) |
| 30 | ok | Those destitute who were included in the surveys were interviewed. | *destitute*, human pl. | wrong: no parse | **right**: new rule; intended 1st (8) | **right**: human rule; intended 1st (8) |
| 31 | \* | Those poor are leaving. | *poor*, human pl. | wrong: listed pl (1) | wrong: listed pl (1) | wrong: listed pl (1) |
| 32 | \* | Those destitute are leaving. | *destitute*, human pl. | **right**: no parse | wrong: new rule (4) | wrong: human rule (4) |
| 33 | \* | Some very poor were included. | *very poor*, human pl. | **right**: no parse | **right**: no parse | **right**: no parse |
| 34 | \* | Some very ambitious were included. | *very ambitious*, human pl. | **right**: no parse | **right**: no parse | **right**: no parse |
| 35 | \* | A poor arrived. | *poor*, human pl. | **right**: no parse | **right**: no parse | **right**: no parse |
| 36 | \* | A destitute arrived. | *destitute*, human pl. | **right**: no parse | **right**: no parse | **right**: no parse |
| 37 | \* | Three rich arrived. | *rich*, human pl. | **right**: none (2) | **right**: none (2) | **right**: none (2) |
| 38 | \* | Three destitute arrived. | *destitute*, human pl. | **right**: no parse | **right**: no parse | **right**: no parse |
| | | *number* | | | | |
| 39 | ok | The rich are getting richer. | *rich*, human pl. | **right**: listed pl; intended 1st (1) | **right**: listed pl; intended 1st (1) | **right**: listed pl; intended 1st (1) |
| 40 | \* | The rich is getting richer. | *rich*, human pl. | **right**: none (1) | **right**: none (1) | wrong: abstract rule (4) |
| 41 | ok | The unknown is frightening. | *unknown*, abstract sg. | wrong: none; intended absent (2) | **right**: new rule; intended 1st (14) | **right**: abstract rule; intended 1st (10) |
| 42 | \* | The unknown are frightening. | *unknown*, abstract sg. | **right**: no parse | wrong: new rule (12) | wrong: human rule (8) |
| 43 | ok | The impoverished are struggling. | *impoverished*, human pl. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: human rule; intended 1st (2) |
| 44 | \* | The impoverished is struggling. | *impoverished*, human pl. | **right**: no parse | wrong: new rule (2) | wrong: abstract rule (2) |
| 45 | ok | The unexpected has happened. | *unexpected*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (3) | **right**: abstract rule; intended 1st (2) |
| 46 | \* | The unexpected have happened. | *unexpected*, abstract sg. | **right**: no parse | wrong: new rule (3) | wrong: human rule (2) |
| 47 | ok | The wounded were evacuated. | *wounded*, human pl. | **right**: listed pl; intended 1st (1) | **right**: listed pl; intended 1st (3) | **right**: listed pl; intended 1st (2) |
| 48 | \* | The wounded was evacuated. | *wounded*, human pl. | **right**: no parse | wrong: new rule (2) | wrong: abstract rule (passive) (1) |
| | | *coordination* | | | | |
| 49 | ok | The boundary between the real and the simulated is blurred. | *simulated*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (4) | wrong: human rule (passive); intended #2 (8) |
| 50 | ok | The boundary between the real and the simulated is blurred. | *real*, abstract sg. | wrong: no parse | wrong: listed pl; intended absent (4) | wrong: listed pl; intended #3 (8) |
| 51 | ok | The rescuer and the rescued met again. | *rescued*, human pl. | wrong: none; intended absent (2) | **right**: new rule; intended 1st (26) | **right**: human rule (passive); intended 1st (36) |
| 52 | ok | The sick and the dying were cared for. | *dying*, human pl. | wrong: none; intended absent (2) | **right**: new rule; intended 1st (6) | wrong: none; intended absent (4) |
| 53 | ok | The sociable but unattractive are often overlooked. | *sociable but unattractive*, human pl. | **right**: ERG partitive; intended 1st (22) | **right**: new rule; intended 1st (54) | **right**: human rule; intended 1st (47) |
| 54 | ok | The rich and powerful meet in Davos. | *rich and powerful*, human pl. | wrong: none; intended #2 (26) | **right**: new rule; intended 1st (30) | **right**: human rule; intended 1st (34) |
| 55 | ok | The old and the young came. | *young*, human pl. | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) | wrong: abstract rule; intended #2 (6) |
| | | *participle* | | | | |
| 56 | ok | The impoverished need help. | *impoverished*, human pl. | wrong: none; intended absent (2) | **right**: new rule; intended 1st (3) | **right**: human rule; intended 1st (3) |
| 57 | ok | The oppressed rose up against the regime. | *oppressed*, human pl. | wrong: none; intended absent (3) | **right**: new rule; intended 1st (19) | wrong: abstract rule (passive); intended #2 (19) |
| 58 | ok | The wounded were taken to the hospital. | *wounded*, human pl. | **right**: listed pl; intended 1st (3) | **right**: listed pl; intended 1st (9) | **right**: listed pl; intended 1st (6) |
| 59 | ok | The privileged rarely notice it. | *privileged*, human pl. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: human rule; intended 1st (4) |
| 60 | ok | The besieged ran out of food. | *besieged*, human pl. | wrong: no parse | **right**: new rule; intended 1st (16) | wrong: abstract rule (passive); intended #2 (16) |
| 61 | ok | The condemned were executed at dawn. | *condemned*, human pl. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: human rule (passive); intended 1st (1) |
| 62 | ok | The marginalized need help. | *marginalized*, human pl. | wrong: none; intended absent (2) | wrong: none; intended absent (2) | wrong: none; intended absent (2) |
| | | *unlisted H* | | | | |
| 63 | ok | The wicked flourish for a while. | *wicked*, human pl. | wrong: none; intended absent (4) | **right**: new rule; intended 1st (10) | **right**: human rule; intended 1st (8) |
| 64 | ok | The righteous will be rewarded. | *righteous*, human pl. | wrong: no parse | **right**: new rule; intended 1st (1) | wrong: abstract rule; intended #2 (2) |
| 65 | ok | The deaf communicate in sign language. | *deaf*, human pl. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: human rule; intended 1st (2) |
| 66 | ok | The guilty were punished. | *guilty*, human pl. | wrong: no parse | **right**: new rule; intended 1st (1) | **right**: human rule; intended 1st (1) |
| 67 | ok | The ignorant are easily fooled. | *ignorant*, human pl. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: human rule; intended 1st (2) |
| 68 | ok | Only the learned could read it. | *learned*, human pl. | wrong: no parse | **right**: new rule; intended 1st (24) | **right**: human rule (passive); intended 1st (16) |
| | | *unlisted A* | | | | |
| 69 | ok | The infinite cannot be grasped. | *infinite*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (1) | **right**: abstract rule; intended 1st (2) |
| 70 | ok | Political leaders are judged by how they handle the unexpected. | *unexpected*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (288) | wrong: human rule; intended #2 (500) |
| 71 | ok | Travelers in search of the picturesque came to the valley. | *picturesque*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (8) | wrong: human rule; intended #2 (16) |
| 72 | ok | The mysterious has always attracted her. | *mysterious*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (5) | **right**: abstract rule; intended 1st (5) |
| 73 | ok | The uncanny is not just a concept. | *uncanny*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (4) | **right**: abstract rule; intended 1st (4) |
| 74 | ok | They crave the unfamiliar. | *unfamiliar*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (4) | wrong: human rule; intended #2 (8) |
| 75 | ok | This author delves into the surreal. | *surreal*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (2) | wrong: human rule; intended #2 (4) |
| 76 | ok | He sought the sublime in nature. | *sublime*, abstract sg. | wrong: no parse | **right**: new rule; intended 1st (2) | **right**: abstract rule; intended 1st (6) |
| | | *attributive control* | | | | |
| 77 | ok | The poor people of the area need help. | *poor*, no nominal | **right**: none (16) | **right**: none (16) | **right**: none (20) |
| 78 | ok | The rich man left early. | *rich*, no nominal | **right**: none (59) | **right**: none (71) | **right**: none (109) |
| 79 | ok | The wounded soldiers left the field. | *wounded*, no nominal | **right**: none (28) | **right**: none (52) | **right**: none (52) |
| 80 | ok | The impoverished families need help. | *impoverished*, no nominal | **right**: none (6) | **right**: none (7) | **right**: none (7) |
| 81 | ok | The unexpected guest arrived late. | *unexpected*, no nominal | **right**: none (2) | **right**: none (2) | **right**: none (2) |
| 82 | ok | The obscenely rich investors bought the island. | *obscenely rich*, no nominal | **right**: none (19) | **right**: none (31) | **right**: none (58) |
| | | *noun/verb* | | | | |
| 83 | ok | The poor people the area. | *poor*, human pl. | wrong: none; intended absent (2) | wrong: none; intended absent (2) | wrong: none; intended absent (2) |
| 84 | ok | The dynamic turn in semantics changed the field. | *dynamic*, no nominal | **right**: none (12) | **right**: none (24) | **right**: none (24) |
| 85 | ok | The privileged benefit from the system. | *privileged*, human pl. | wrong: none; intended absent (1) | **right**: new rule; intended 1st (3) | **right**: human rule; intended 1st (3) |
| 86 | ok | The old man the boats. | *old*, human pl. | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) | **right**: listed pl; intended 1st (2) |
| 87 | ok | The complex houses married soldiers. | *complex*, no nominal | **right**: none (12) | wrong: new rule (14) | wrong: abstract rule (14) |
| | | *anaphoric* | | | | |
| 88 | \* | She chose the blue. | *blue*, abstract sg. | **right**: none (1) | wrong: new rule (2) | wrong: human rule (3) |
| 89 | \* | I bought the red car and she bought the blue. | *blue*, abstract sg. | **right**: none (23) | wrong: new rule (46) | wrong: human rule (69) |
| 90 | \* | Of the two shirts, I prefer the cheap. | *cheap*, abstract sg. | **right**: no parse | wrong: new rule (15) | wrong: abstract rule (42) |
| 91 | ok | She chose the blue one. | *blue*, no nominal | **right**: none (11) | **right**: none (18) | **right**: none (27) |
| | | *not human* | | | | |
| 92 | \* | The wide arose. | *wide*, human pl. | **right**: no parse | wrong: new rule (1) | wrong: abstract rule (2) |
| 93 | \* | The widespread were counted. | *widespread*, human pl. | **right**: no parse | wrong: new rule (1) | wrong: human rule (1) |
| | | *complement* | | | | |
| 94 | ok | The compulsively addicted to chocolate need help. | *compulsively addicted to chocolate*, human pl. | wrong: none; intended absent (12) | wrong: none; intended absent (21) | **right**: human rule (passive); intended 1st (53) |
| 95 | \* | The interested in the life of the beaver met. | *interested in the life of the beaver*, human pl. | **right**: no parse | **right**: none (52) | wrong: abstract rule (290) |
| 96 | ok | The hard of hearing need captions. | *hard of hearing*, human pl. | wrong: no parse | wrong: none; intended absent (14) | wrong: none; intended #16 (54) |
| | | *listed* | | | | |
| 97 | ok | The faithful gathered in the square. | *faithful*, human pl. | **right**: listed pl; intended 1st (6) | **right**: listed pl; intended 1st (15) | **right**: listed pl; intended 1st (64) |
| 98 | ok | The few who came enjoyed it. | *few*, human pl. | **right**: ERG partitive; intended 1st (2) | **right**: ERG partitive; intended 1st (2) | **right**: ERG partitive; intended 1st (2) |
| 99 | ok | The elect will be saved. | *elect*, human pl. | wrong: no parse | wrong: no parse | wrong: abstract rule; intended #2 (2) |
| | | *comparative* | | | | |
| 100 | ok | The poorer suffer most. | *poorer*, human pl. | wrong: no parse | wrong: no parse | **right**: human rule; intended 1st (2) |
| 101 | ok | The oldest arose. | *oldest*, human pl. | **right**: ERG partitive; intended 1st (1) | **right**: ERG partitive; intended 1st (1) | **right**: ERG partitive; intended 1st (1) |

## Family A news sentences

The 68 sentences of `analysis/unify-failures/o118-test/t3-set.tsv`, best reading only.

Table 4: family-A sentences.

| | (a) | (c1) | (c2) |
|---|---:|---:|---:|
| parsed (of 68) | 1 | 53 | 54 |
| parsed, first reading not a fragment | 1 | 51 | 52 |
| first reading has a "the + adjective" nominal | 1 | 53 | 54 |
| first reading uses a new rule | 0 | 53 | 54 |
| total parse time, s | 81.9 | 180.0 | 239.1 |

Both variants recover the construction on every sentence they parse. The status quo parses one sentence, through
Orca's own listed `unprepared_n1`. The sentences that fail in both variants are mostly the tagging errors noted in
FINDINGS (*an early listen*, *a cheerful*, *a vibrant, fully blossomed flower*), plus *a turn for the worse*,
*undead* and *unheard*. Parse time doubles or more, because these are long sentences with many places where the rule
can apply.

## Redwoods regression

Each variant against (a) on all items of the Redwoods 2025 dev and test profiles (`data/profiles-2025`), first-ranked
reading, ACE 0.9.34 with the limits of `scripts/test_erg_proposals.py` (60 s, 4,000 MB chart, 5,000 MB unpacking),
16 processes on mortimer. The base grammar was parsed again in each run; the difference between its two timings
is the run-to-run noise. "Changed" counts items both grammars parsed whose first MRS differs; the gold columns
compare the first MRS with the Redwoods gold tree (variables renamed, properties ignored).

Table 5: Redwoods dev (2,267 items).

| | (c1) vs (a) | (c2) vs (a) |
|---|---:|---:|
| items parsed by (a) | 2,187 | 2,187 |
| items parsed by the variant | 2,185 | 2,180 |
| lost (all ran out of memory) | 8 | 11 |
| gained (none has a gold tree) | 6 | 4 |
| first MRS changed | 21 | 13 |
| ... of which (a)'s first MRS matched gold | 10 | 7 |
| ... of which the variant's first MRS matches gold | 0 | 0 |
| new rule in the first reading | 27 | 17 |
| memory or time-out failures, (a) / variant | 29 / 37 | 29 / 41 |
| total parse time, (a) / variant, s | 1,161 / 1,244 | 1,228 / 1,431 |

Table 6: Redwoods test (9,881 items).

| | (c1) vs (a) | (c2) vs (a) |
|---|---:|---:|
| items parsed by (a) | 9,390 | 9,390 |
| items parsed by the variant | 9,353 | 9,327 |
| lost (all ran out of memory) | 43 | 69 |
| gained | 6 | 6 |
| first MRS changed | 185 | 150 |
| ... of which (a)'s first MRS matched gold | 36 | 25 |
| ... of which the variant's first MRS matches gold | 0 | 0 |
| new rule in the first reading | 192 | 156 |
| memory or time-out failures, (a) / variant | 340 / 382 | 340 / 409 |
| total parse time, (a) / variant, s | 12,120 / 12,753 | 12,303 / 13,967 |

On Redwoods the new rules fire mostly where they should not, and the test profiles show the same pattern as dev.
The changed and gained items are mostly wrong analyses, for example *the Digital Elph S100 has been recommend to
me.*, *looking for IBM Thinkpad you had in the past*, *do you sell the brand-new Siemens S40?* and *In other cases,
the underlying relationships can be very complex and the mathematical form of the dependencies unknown.*, plus
fragments such as *True?* and *Fast.* A few are anaphoric ellipsis with a plausible partitive reading (*There are
two types of training in neural networks used by different networks, supervised and unsupervised training, with
supervised being the most common one.*), which c1's `generic_entity` semantics fits better than c2's
`person`/`thing`. Among c2's test changes some are genuine instances of the construction (*That is the answer the
ungodly will always make when the Church points its fingers at their sins.*, *Like their younger counterparts, the
older elderly are less likely to live with other relatives.*, *Most of those freed had spent at least 25 years in
prison.*), but the gold trees analyze these with listed nouns or other structures, so none of the changed first
readings matches gold. *The ungodly* shows a cost of blocking per reading in c2: the listed entry is human plural
only, so the abstract rule stays open and outranks it.

c1 changes more first readings; it has one rule that applies to every attributive adjective. c2 costs more time
and memory, probably because it has four rules and its passive-VP daughter applies to many participles (not
measured rule by rule). For Orca, whose parser replays only the rules the tagger predicts, this baseline cost matters
only where the tagger predicts the rule wrongly.

## Recommendation

Use c2 in Orca's grammar copy, tagger-gated, and keep the listed entries.
- On the evidence that can separate the two analyses, the suite follows Arnold & Spencer: predicative-only
  adjectives, outer modification, attributive-only adjectives typed as such, and AP complements all come out as
  their analysis predicts and against the MOD-based one.
- c2's semantics separates the human from the abstract reading and does not claim anaphora; c1's `generic_entity`
  is right only for the anaphoric uses, which the literature treats as a different construction.
- c1 is the cheaper change (one rule, inside an existing family) and ranks better today, but only because it makes
  no human/abstract decision at all.

Before c2 could be proposed for the ERG or used in ACE's baseline:
1. Ranking: treebank a few hundred "the + adjective" items so the model learns the human/abstract choice and the
   rule's cost against the attributive analysis; or add a lexical feature for adjectives that allow only one
   reading (the usage survey's H and A classes are a start).
2. Block the non-WH *how*, *however* (and probably *so*, *too*, *as*) as degree specifiers inside the daughter.
3. Decide on passive participles: the passive-VP daughter brings *the oppressed* but also *the alleged*.
4. Animacy: *The wide arose.* needs either the lexical restriction of point 1 or a sortal check.

## Marking the readings in the lexicon (c2m, 1 December 2026)

Point 1 above, done from the usage survey instead of treebanking: each adjective and passive participle gets the
readings its corpus use attests (`readings.json`, from `analysis/unify-failures/the-adjective/the-adjective-usage.csv`
by `the_adjective_variants.py readings`; rules in `lemma_readings`), as two features on the entry, `--NJH` (human
plural) and `--NJA` (abstract singular) (`marks.tdl`). Readings whose corpus examples turned out to be ellipsis,
ordinary nouns or noise were removed by reading them (`readings-eyecheck.tsv`, 55 lemmas). The generic entries for
unknown words get neither reading (`marks-generic.tdl`): with no evidence there is no reading. c2l uses the loose
table (`readings-loose.json`: class N words with a nominal use but no agreement evidence take both readings; no eye
check) and leaves unknown words unmarked, so they take both readings; it differs from c2m in both respects at once.

Suite and family A (`results.json`, now with c2m and c2l; c2l run 1 December, summarized 2 December from
`/mnt/kesha/grammars/o118-marked/results/`):

| | status quo | c1 | c2 | c2m | c2l |
|---|---:|---:|---:|---:|---:|
| correct, all 101 items | 48 | 73 | 67 | 70 | 75 |
| ok nominals (67): intended reading first | 15 | 57 | 51 | 39 | 48 |
| starred (25): no nominal in the best reading | 24 | 8 | 8 | 22 | 18 |
| controls (9): no nominal in the best reading | 9 | 8 | 8 | 9 | 9 |
| mean readings, parsed items | 7.2 | 12.1 | 19.9 | 13.1 | 13.5 |
| family A (68): best reading has the nominal | 1 | 53 | 54 | 24 | 32 |

Redwoods 2025, against the status quo (ACE packed forests, `scripts/ace_forest.py`; items over the memory limit
rerun with fewer parallel jobs; `forest/report-{dev,test}.json`):

| | c2 dev | c2l dev | c2m dev | c2 test | c2l test | c2m test |
|---|---:|---:|---:|---:|---:|---:|
| first MRS changed | 13 | 5 | 3 | 150 | 48 | 30 |
| ... where the status quo matched gold | 7 | 2 | 1 | 25 | 9 | 8 |
| ... where the variant matches gold | 0 | 0 | 0 | 0 | 0 | 0 |
| lost to memory or time limits | 11 | 6 | 2 | 69 | 23 | 15 |
| gained | 4 | 4 | 4 | 6 | 2 | 2 |
| items whose tree count crosses 100 | 15 | 9 | 6 | 67 | 22 | 17 |
| items whose tree count crosses 1,000,000 | 17 | 5 | 3 | 76 | 20 | 13 |
| passive edges, % over the status quo | 11.8 | 2.0 | 2.5 | 10.0 | 3.6 | 2.3 |

Marking does what it is for on precision: the starred items and controls come back to the status quo's level,
and on Redwoods the damage shrinks about fivefold. It costs recall: about half of the family-A sentences lose
the nominal, because the survey gives their adjectives no reading. Those words are productive in news (*the
extraordinary*, *the surreal*, *the underprivileged*, *the impoverished*) but rare as nominals in the survey's
corpora, or attested there only in uses that do not show number (class N with no agreement evidence), and unknown
words now get nothing. Parse times in these runs are not comparable: the status quo ran first on each item and
was slower than every variant, so the run order dominates.

The loose variant c2l sits between c2m and c2, as expected: it has the most correct suite items of any variant and
recovers a third of what c2m loses on family A, but lets more starred items through and costs Redwoods more than
c2m (on test, 48 first readings changed against 30, 23 items lost to limits against 15), still with none changed
toward gold.

Status: no variant is adopted. Every marked variant moves some Redwoods first readings away from gold and none
toward it, so the lexicon cannot make the construction safe on its own: the ranking model has never seen it.
Ranking data with the construction in it (treebanked or judged sentences) is the next step, not another
marking.

## Files

| File | Content |
|---|---|
| `flags.tdl` | features that block the rules for adjectives with listed nominal entries (both variants) |
| `c1.tdl`, `c1-rules.tdl` | variant c1: type and rule instance |
| `c2.tdl`, `c2-rules.tdl` | variant c2: types and rule instances |
| `../the-adjective-suite.txt` | the test suite |
| `marks.tdl`, `marks-generic.tdl` | c2m: readings marked on the lexical entries; no reading for the generic entries |
| `readings.json`, `readings-loose.json`, `readings-eyecheck.tsv` | per-lemma readings from the usage survey (strict and loose), and the readings removed by reading the examples |
| `forest/report-{dev,test}.json` | c2, c2l, c2m against the status quo on Redwoods, from ACE's packed forests (`scripts/ace_forest.py`) |
| `results.json` | suite results per item and variant, suite and family-A summaries, regression summaries |
| `regression/` | per-split regression reports (changed, lost and gained items with their sentences, gold comparison, new rule uses) |
| `scripts/the_adjective_variants.py` | build, suite, family-A run, summary |
| `scripts/the_adjective_rule_uses.py`, `scripts/the_adjective_gold_compare.py` | regression extras: which words the new rule covers in each changed item; comparison with the gold trees |
| `scripts/test_erg_proposals.py` | regression (`parse`, `report`; this task added per-item time, a summary block and `--rule`) |

Rerun:

```
python scripts/the_adjective_variants.py build c1          # and c2; copies to /mnt/kesha/grammars/o118-the-adjective
python scripts/the_adjective_variants.py suite c2 DIR/c2.dat --src DIR/c2 --out DIR/results/suite-c2.json
python scripts/the_adjective_variants.py t3 c2 DIR/c2.dat --src DIR/c2 --out DIR/results/t3-c2.json
# on mortimer, in ~/o118-variants (images copied there; PYTHONPATH=pylib, a copy of PyDelphin 1.6):
python3 scripts/test_erg_proposals.py parse --build build-c2 --base a.dat --new c2.dat --n 100000 --workers 16 --split dev
python3 scripts/test_erg_proposals.py report --build build-c2 --split dev --rule 'n_aj-|n_pas-' --out build-c2/report-dev.json
python scripts/the_adjective_variants.py summarize --regression ...
```

## Not verified

- The suite's judgments come from the literature and are not checked against usage item by item; for AP
  complements the sources disagree.
- "Intended reading" is checked by the rule or entry over the target words, not by inspecting every MRS.
- The status quo image is the local ERG with Orca's additions (`lexicon-orca.tdl`), not the release.
- The gold comparison ignores variable properties and covers only items with a gold tree.
- Parse times are wall-clock times on a shared machine with `nice -n 19`; the base-to-base difference between runs
  gives the noise.

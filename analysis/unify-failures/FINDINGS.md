# O118: what the unification failures say about the ERG's types

Data: `control.jsonl`, `generated.jsonl`, `news.jsonl` in this folder, made by `scripts/mine_failures.py` with the
2025 release grammar (before `lexicon-orca.tdl` existed). Each record is the furthest failure of Orca's best guess
for a sentence Orca could not analyze.

- **control**: Redwoods dev sentences that have a gold analysis. By construction, their failures are tagging errors.
- **generated**: test sentences ACE cannot parse.
- **news**: news sentences of 40 words or fewer on which ACE finished its chart without a parse.

Counts are per distinct sentence. The news set repeats boilerplate ("This page contains spoilers for today's
puzzle.", "Jump to: Tricky Clues", a Spotify footer), which inflated two signatures in `summary.json`.

The failure recorded is where Orca's guess first fails. ACE may reject the sentence for a reason elsewhere in it,
so each candidate below was checked with minimal sentences in ACE 0.9.34 on `data/ace/erg-2025-release.dat`.

## 1. Failures by family and set

| Family | control | generated | news |
|---|---:|---:|---:|
| A the + adjective | 0 (0%) | 2 (2%) | 66 (5%) |
| B a + mass noun | 0 (0%) | 0 (0%) | 27 (2%) |
| C noun phrase lacks its determiner | 4 (3%) | 3 (3%) | 66 (5%) |
| D rule order: modifier/coordination above a bare NP | 1 (1%) | 1 (1%) | 54 (4%) |
| E complement for a head that takes none | 3 (2%) | 4 (4%) | 101 (7%) |
| F punctuation features | 0 (0%) | 0 (0%) | 24 (2%) |
| G category mismatch (HEAD or MOD) | 22 (17%) | 15 (13%) | 317 (22%) |
| H other unification | 35 (28%) | 18 (16%) | 301 (21%) |
| M1 generic entry: POS tag does not license it | 13 (10%) | 35 (31%) | 230 (16%) |
| M2 generic entry: word has a native entry | 3 (2%) | 4 (4%) | 30 (2%) |
| M3 missing entry: punctuation or quote form | 13 (10%) | 5 (4%) | 70 (5%) |
| M4 missing entry: wiki markup | 12 (9%) | 0 (0%) | 0 (0%) |
| M5 missing entry: multiword or split token | 2 (2%) | 6 (5%) | 36 (3%) |
| M6 missing entry: the word lacks the proposed native type | 16 (13%) | 19 (17%) | 98 (7%) |
| Z other (root conditions, replay errors) | 3 (2%) | 0 (0%) | 8 (1%) |
| total failing sentences | 127 | 112 | 1428 |

The control set is small, so a family with a handful of control cases cannot be told apart from one with none.

Families M1 to M6 involve no type:

- **M1.** The tagger proposed an unknown-word type, the word has no native entry, and the generic entry does not
  unify with the token because the POS tagger (TnT) gave it another tag. Checked by rebuilding each token chart and
  testing every generic entry of the proposed type against the token (`orca/tfs/lexfilter.py`). The fix belongs to
  the POS tagger and token mapping. Example: *The automaker's shares tumbled.* gets no parse because *automaker* is
  tagged JJ, while *The automaker sold cars.* parses.

  | Proposed type | POS tag | sentences |
  |---|---|---:|
  | noun | JJ | 96 |
  | noun | VBZ | 59 |
  | adjective | VBZ | 14 |
  | noun | NNS | 9 |
  | noun | VB | 9 |
  | adjective | NN | 8 |
  | adjective | NNP | 8 |

- **M2.** The word has a native entry, so lexical filtering removes the generic one: a tagging error.
- **M3.** Mostly straight `"` and `'`, where the ERG's entries expect the curly forms: an Orca token-form issue.
- **M4, M5.** Wiki markup; multiword entries and split tokens.
- **M6.** Tagging errors, plus real lexical gaps: noun *overreach*, intransitive *transition*, transitive *stream*,
  *center stage*, *word of mouth*, *stop and frisk*.

Families G and H are large in the control too, and they spread over many small signatures. They behave like
tagging errors and were not pursued.

## 2. Candidates

Verdicts: (a) tagging error; (b) ungrammatical or register-specific input; (c) a type constraint that is too strict,
or a missing construction.

### A. "the + adjective" (c: missing construction)

**Signatures.** A missing entry for `n_-_c-pl-def_le` or `n_-_m-def_le`, or `sp-hd_n_c` with `HEAD supnoun & adj`.

**What the grammar does now.** The ERG has 94 entries of type `n_-_c-pl-def_le` (*poor_n1*) and 23 of type
`n_-_m-def_le` (*inevitable_n1*). In news the construction is productive, with a human-plural reading (*the
impoverished, the privileged, the voiceless, the unprepared*) and an abstract reading (*the unfamiliar, the uncanny,
the ordinary, the unexpected*); the adjective phrase can be modified (*the seemingly mundane*).

| Minimal sentence | release |
|---|---|
| The program helps the poor. | parses |
| The program helps the impoverished. | no parse |
| They crave the unfamiliar. | no parse |
| This author delves into the surreal. | no parse |
| The uncanny is not just a concept. | no parse |
| They question the boundaries between the real and the simulated. | no parse |
| The reunion between the rescuer and the rescued moved us. | no parse |

**Proposed change.** A unary phrase rule (`o118-the-adjective.tdl`; test copies of the edited grammar files in
`o118-test/`):
- input: an adjective phrase with `HEAD adj`, `MINORS.MIN norm_rel`, `SPR *olist*`, `COMPS < >`;
- output: an N-bar whose specifier is an `expressed_synsem` with `--MIN def_q_rel`, `AGR.DIV +`;
- semantics: a `generic_entity_rel` on the adjective's `XARG`, as for *the big one*.

**Generalization.** An adjective phrase can head a definite noun phrase denoting either the class of people with the
property or the abstract domain of the property.

**What could break.** Wrong readings when the noun after an attributive adjective is unknown or mistagged; duplicates
of the listed entries (*the latter*, *the former*, *the poor*); colors and other listed adjectives; more memory on long
items. A production version would want two rules (plural human, singular abstract), a `PRD +` restriction, exclusion
of words with listed entries, and ranking features.

**Sentences** (news unless marked otherwise):
- gen-pilot1/1837 (generated): Anyone who has lived in Chicago in January knows that the wind off the lake is cruel to the unprepared.
- Quen14B-2025-llm/12835: Aimee Bock was found guilty on multiple counts of embezzlement for siphoning off more than $240 million from federal food aid programs intended to help the impoverished.
- TinyLlama-2025-llm/16120: For those who crave the unfamiliar, anew and audaciously, here are two books from other shores that will satisfy your wanderlust.
- TinyLlama-2025-llm/27134: With his latest works, Atkins continues to push the limits of what is possible in contemporary art, reminding us that the uncanny is not just an abstract concept but a real and present danger in the world we live in.
- GPT4o-2025-llm/16720: Renowned for their fearless approach to storytelling, this author is not afraid to delve into the surreal and the strange, crafting tales that challenge readers' perceptions and push the limits of imagination.
- NYT-2025-human/19981: Political leaders are judged by how adroitly or incompetently they handle the unexpected.
- Qwen72B-2025-llm/6744: Through her lens, Doe transforms the ordinary into the extraordinary, offering viewers a glimpse into the diverse and dynamic personalities that often go unnoticed in the bustling city.
- NYT-2025-human/9170: Through three seasons of "The White Lotus," he has focused on the nagging dissatisfaction of the privileged — especially when they are supposed to be at leisure.
- Mistral7B_i-2025-llm/32689: His voice, a beacon of hope for the voiceless, echoed loudly in the halls of power, demanding justice and equality for all.
- Mistral7B_i-2025-llm/29451: The current times may be uncertain, but the land of the free and the home of the brave remains steadfast, urging its citizens to 'Be Not Afraid'.
- Llama70B-2025-llm/7669: In a show that celebrates the unseen and the unknown, the works of a prolific street photographer have shed new light on the fascinating characters that inhabit the bustling streets of New York.
- GPT4o-2025-llm/9910: Through compelling imagery, the photographer has succeeded in turning the seemingly mundane into extraordinary moments, inviting viewers to discover the hidden stories that unfold on the city's streets.

The full list of 68 is in `o118-test/t3-set.tsv`. About 14 of them are not this construction (*a cheerful*, *a
vibrant*, *a dangerous*, *a pragmatic*, *an early*, *a backseat*, *for*, *truly*): tagging errors, which still fail
with the rule.

### B. "a" + modified mass noun (c: lexical classification, with a type-level option)

**Signature.** `sp-hd_n_c`, `SPR.FIRST.LOCAL.AGR.DIV - & +`. Every head noun is `n_-_m_le` (or `n_pp_m_le` for
*disregard*): *vigor, calm, evolution, mahogany, allure, willingness, breakage, disregard, nostalgia, momentum,
impossibility, limbo, optimism, abandonment, interference, self-image*. Two cases (*a quick recap*, *a quick sear*)
are tagging errors on *quick*.

| Minimal sentence | release |
|---|---|
| The discussions highlighted renewed vigor. | parses |
| The discussions highlighted a renewed vigor. | no parse |
| It marks significant evolution in tactics. | parses |
| It marks a significant evolution in tactics. | no parse |
| It was accompanied by cheerful indifference. | parses |
| It was accompanied by a cheerful indifference. | no parse |
| He showed a quiet dignity. | parses (*dignity* is `n_-_mc_le`) |
| A petty jealousy now clouds every conversation they have. | no parse |

**Where the constraint sits.** `n_-_m_lexent` takes `mass_noun_synsem`, whose INDEX is `[DIV +, IND -]`
(`basic_mass_noun_synsem`); `n_ms_ilr` gives `LOCAL mass_noun` (`lexrules.tdl`), whose `SPR` requires `AGR.DIV +`;
`n_ms-cnt_ilr` leaves `DIV` open but applies only to `n_-_mc_le` nouns. So the noun's lexical type alone decides
whether *a renewed vigor* parses.

**Generalization.** Abstract mass nouns (qualities, states, processes, colors) take *a/an* when modified (*a renewed
vigor*, *an unusual calm*, *a deep mahogany*); substance nouns do not (\**a cooked rice*).

**Options.**
1. Retype the abstract nouns to `n_-_mc_le`, as the ERG already does for *dignity*. This also admits *a vigor*, and
   gold trees that use `n_ms_ilr` on a retyped entry would need `n_ms-cnt_ilr` instead.
2. A subtype of `n_-_m_le` whose count use requires modification. Precedent for a `DIV` exception: `n_-_m-time_le`
   (*a long time*). Tested in O118 (`theory-log/0018-count-uses-of-abstract-mass-nouns.md`): no rule change is
   needed, because the specifier-head rule identifies the determiner's `SPEC..MODIFD` with the N-bar's `MODIFD`,
   so a count entry can require a modified N-bar through its own `SPR` (`n_-_c-indiv_le`). An earlier version of
   this note said the determiner cannot see `MODIFD`; that was wrong.

**Sentences** (news):
- GPT4o-2025-llm/38739: As the night wore on, discussions about the implications of this decision on university policies continued to echo through the halls, highlighting a renewed vigor in the defense of open discourse.
- Quen14B-2025-llm/17275: There is no shortage of controversy on cable news networks, but on Fox News, the holiday season has brought an unusual calm.
- Quen14B-2025-llm/8289: This quote underscores how drones have become integral to both offensive and defensive strategies, marking a significant evolution in modern warfare tactics.
- NYT-2025-human/20888: When I asked him to fix it, he made it even worse, turning my hair a deep mahogany instead of the golden copper I requested.
- Qwen72B-2025-llm/33972: Asparagus runs on a smoky allure in this unique salad that captures the vegetable's sultry side.
- NYT-2025-human/5299: For the second time, the killing of George Floyd by a police officer has brought about a breakage between President Trump and the American military's most senior leader.
- GPT4o-2025-llm/31352: For others, it may spark a nostalgia for the traditional lexicon while simultaneously embracing the inevitable change.
- Llama70B-2025-llm/20162: What many have deemed an architectural impossibility has been achieved by Ricardo Scofidio, a visionary designer who has spent his career pushing the boundaries of urban planning and design.
- Quen14B-2025-llm/14467: This hiring binge reflects a broader economic optimism and the need for diverse talent pools across various industries.
- GPT4o-2025-llm/43962: Critics argue that the current approach fails to meet international legal standards, potentially leaving thousands of vulnerable migrants in a precarious legal limbo.
- Quen14B-2025-llm/4807: The Trump administration's recent decisions on trade and alliances have left many Europeans feeling betrayed, with officials in Paris and Berlin expressing deep disappointment over what they perceive as a shift towards unilateralism and a disregard for transatlantic cooperation.
- Qwen32B-2025-llm/6359: The move is seen as a dramatic reversal of U.S. policy and has sparked widespread criticism across Europe, where leaders are grappling with how to respond to what they perceive as an abandonment by a longtime ally.

### C. Singular count noun without a determiner (c for some nouns; b and a for the rest)

**Signature.** `SPR.FIRST.OPT - & +`. The family is mixed: count-only nouns used as mass, all `n_-_c_le` (*stigma,
haven, paradigm, foundation, mindset, turnout, footprint, penalty*); missing idioms (*center stage*, *word of mouth*,
*stop and frisk*); headline register (b: *Plane flips ...*, TinyLlama-2025-llm/7538); tagging errors in compounds and
names (a: *acting commissioner*, *speed rail*, *Captain America*).

| Minimal sentence | release |
|---|---|
| This dialogue can help break down barriers, reduce stigma, and create a supportive atmosphere. | no parse |
| The decision to deny them safe haven is a failing. | no parse |
| The decision to deny them a safe haven is a failing. | parses |
| This shift in paradigm is revolutionizing the way people approach innovation. | no parse |
| The actions lack proper foundation. | no parse |
| The judge warned against the possibility of death penalty. | no parse |
| The comedian prepares to take center stage. | no parse |
| The comedian prepares to take the stage. | parses |
| Word of mouth can elevate a restaurant. | no parse |

**Change.** Count-and-mass entries for those nouns and the idiom entries: lexicon changes. The constraint in
`n_-_c_le` is right for count nouns, so no type is involved.

**Sentences:**
- Mistral7B_i-2025-llm/5288: This dialogue can help break down barriers, reduce stigma, and create a supportive atmosphere that benefits both the individual and the team as a whole.
- Llama70B-2025-llm/188: The decision to deny them safe haven is not only a moral failing, but also a strategic blunder that undermines the country's ability to build alliances and promote stability in the region.
- Llama70B-2025-llm/10619: This shift in paradigm is revolutionizing the way people approach innovation, allowing those without extensive programming knowledge to contribute and create.
- Quen14B-2025-llm/9661: Clement argues that the legal actions taken by New York Attorney General Letitia James lack proper foundation and are unjustified.
- TinyLlama-2025-llm/37739: The judge warned against the possibility of death penalty.
- GPT4o-2025-llm/25564: In a dramatic showdown, the duality of Mark's character took center stage, with both his work and personal personas clashing in unexpected ways.

### D. Modifier or coordination above a bare NP (a)

**Signatures.** `hdn-aj_redrel_c` or `hdn-aj_rc_c` over `hdn_bnp_c`, failing on `MODIFD.RPERIPH`; `n-hdn_cpd_c` with
`INFLECTD`; `mrk-nh_n_c` over `hdn_bnp_c`. In all three the ERG requires the modifier, the compound or the conjunct to
combine with the N-bar before the bare-NP rule applies, and the grammar has that analysis: the tagger put the rules in
the wrong order. The fix is on Orca's side. Examples:
- TinyLlama-2025-llm/30003: The president has declared a state of emergency, with aid agencies and international organizations providing assistance to the affected communities.
- Quen14B-2025-llm/24295: Utilizing mobile check-in options and electronic boarding passes streamlines the process, while advance booking of parking and shuttle services reduces last-minute costs.

### E. Complement for a head that takes none (a, plus lexical gaps)

**Signature.** `hd-cmp_u_c` whose head already has `COMPS < >`.
- Tagging errors (these parse in ACE): *Follow our steps.*; *Frieze joins forces with a buyer.*; *The dishes promise
  to please any palate.*; *It is a move that places a longtime legal expert at the helm.*
- Lexical gaps (these do not parse): *Stream it on Netflix.*; *He transitions to politics.*; *The music is center
  stage.*; *Let us guide you every step of the way.*; *They range from folky and subdued to energetic and
  action-packed.*

### F. Smaller signatures

- `v_j-nb-pas-tr_dlr` (`attr_verb_part_psv_lexrule` requires the remaining complements to be optional): *bereaved
  families* parses in ACE (tagging error); *relegated rivals* (TinyLlama-2025-llm/7777) and *swathed tweed*
  (NYT-2025-human/2846) fail because those verbs take an obligatory PP. Relaxing it would admit \**the put book*: not
  worth changing.
- `HEAD verbal & prep`: all *an overreach of ...*; the noun *overreach* is missing.
- `CASE non_nom & nom`: all *as he transitions ...*; intransitive *transition* is missing.

## 3. Test: the "the + adjective" rule

**Setup.** A copy of the grammar matching the release (the `lexicon-orca` include commented out), with the rule from
`o118-the-adjective.tdl` added to `syntax.tdl` and `constructions.tdl` and `najd := unary_ctype.` in `ctype.tdl`;
compiled with ACE 0.9.34 and compared with `erg-2025-release.dat`. Dev regression: 200 items, every k-th item of ecpa
and ws212, first-ranked reading, 60 s timeout. Inputs and outputs in `o118-test/`.

| | release | with the rule |
|---|---:|---:|
| family A sentences parsed (of 68) | 0 | 56 |
| … with the rule in the best reading | — | 56 |
| dev items parsed (of 200) | 182 | 180 |
| dev items with the same first MRS (of 179 parsed by both) | — | 176 |
| dev items whose best reading uses the rule | — | 4 |
| total dev parse time | 620 s | 651 s |

On its target the rule recovers the construction; the family A sentences that still fail are the tagging errors
listed above. On dev it costs a little. Items lost now run out of memory at the default limits (ws212/1000007201570,
ws212/1000007201930, ws212/1000007600420; the lost count may be off by one). The changed readings are wrong or
duplicate listed entries: *colors like red, blue, green* (ws212/1000007201150), *some of them now extinct*
(ws212/1000007400290), *the latter ... the former* (ws212/1000007401310). "Same first MRS" means the same as the
release, not checked against gold. The rule has no ranking weight.

A first version used a plain `synsem` specifier, so the bare-NP rule could fill it (*True?*, *in blue or grey*); it
changed 15 first MRSs and lost 5 items. Requiring `expressed_synsem` fixed this; the table is for the fixed version.

## Not verified

- The failure location is Orca's guess, not ACE's: for A and B minimal sentences confirm the gap; for C and E only the
  listed sentences were checked.
- Orca's guessed trees were not re-derived (CPU tagging stalled on the loaded machine); lexical types of phrasal
  daughters come from the head words' lexicon entries and from ACE probes.
- Option B2 is described, not implemented.
- The M1 check used the local `erg-2025.dat` (with Orca's added entries); about 2 generated sentences may be
  classified differently because of that.

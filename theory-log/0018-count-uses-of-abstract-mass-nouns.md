# 0018: Count uses of abstract mass nouns that need a dependent ("a renewed vigor")

Sources: the usage survey in `analysis/unify-failures/mass-nouns/README.md` (classes, per-corpus counts, sense
notes); the failure mining in `analysis/unify-failures/FINDINGS.md` (family B); the variants, suite and regression
in `data/erg-proposals/mass-nouns/`. Roadmap task O118. Companion change for freely count nouns of the same sense:
`analysis/unify-failures/mass-nouns/count-entries.md`.

## Strain

Many abstract nouns the ERG lists as mass only (`n_-_m_le`) take *a/an* as soon as they are modified, and hardly
ever without: *a renewed vigor*, *an unusual calm*, *a broader economic optimism*, *a precarious legal limbo*,
*a deep distrust of experts*, *a vigor that surprised everyone*; but *?a vigor*, *?an optimism*. The ERG has two
ways to treat a noun: mass only, which rejects every such use (`mass_noun` from `n_ms_ilr` requires a specifier
with `AGR.DIV +`, and *a* is `DIV -`), or mass-or-count (`n_-_mc_le`), which also accepts the unmodified *a N*
and the plural. The release uses the second for some of these nouns (*dignity*, *education*, *anger*) and the
first for most (*vigor*, *calm*, *optimism*, *distrust*, *nostalgia*, *allure*). Where the dependent is a
complement, the ERG already gives the complement-taking entry a count-capable type (*knowledge* `n_pp_mc_le`,
*willingness* `n_vp_mc_le`, *understanding* `n_pp_mc-of-ns_le`); for modifiers it has nothing.

## Evidence

From usage (175 million words; classes from modern text, without Gutenberg; `mass-nouns/README.md`):
- Of the 1,734 `n_-_m_le` entries, 71 single-word nouns are count only with a dependent in modern text (41
  modifier-licensed, 21 complement-licensed, 9 both); with Gutenberg included the class is about three times
  larger, so the pattern is above all a feature of 19th-century prose, but it is alive in Wikipedia and in news.
- By the class definition, these nouns' unmodified *a N* and plural uses stay below the threshold set just above
  19 substance controls (*advice, furniture, information*), while *a/an* with a modifier or complement is above
  its threshold.
- Substance nouns in the same class (*flour, concrete, dough, cream, vinyl*) are kind readings (*a fine flour*):
  a different phenomenon, left out here.
- The 12 family-B news sentences: 8 are this pattern (*vigor, calm, evolution, allure, nostalgia, optimism, limbo,
  abandonment*), 2 are freely count nouns (*breakage, impossibility*), 1 is another sense (*a deep mahogany*, a
  color), 1 a complement-taking mass type (*a disregard for*).

From the literature (verification noted per source):
- Huddleston & Pullum 2002 and Quirk et al. 1985 describe non-count nouns that take *a* when modified (*a good
  knowledge of French*); the pattern is also standard in learner grammars, with the remark that it depends on the
  noun (*a good sleep* vs *\*a good weather*). (Recalled from the grammars, chapter and page not checked; the
  learner-grammar remark seen on teaching pages.)
- Copestake & Briscoe 1995 (Journal of Semantics 12(1): 15–67) treat grinding and portioning as semi-productive
  sense extensions, lexical rules in a typed feature-structure lexicon, distinct from constructional polysemy.
  (Verified: abstract and preprint.) Their extensions change the noun's sense and are licensed per noun; the
  pattern here keeps the sense.
- Tovena 2001 ("Between mass and count", WCCFL 20) analyzes the indefinite article with modified mass nouns.
  (Seen only through citations; not read.)
- Grimm, "Individuating the abstract" (Sinn und Bedeutung 18) asks what makes an abstract noun countable
  (*arrival*) or not (*happiness*); individuation is graded (Grimm 2018, Language 94). (Verified: abstract.)
- Zamparelli 2020, "Countability shifts and abstract nouns" (in Moltmann, ed., Mass and Count in Linguistics,
  Philosophy, and Cognitive Science, 191–224): most "elastic" nouns, used in both count and mass syntax, are
  abstract; seven semi-productive shifts; some count uses of abstract mass nouns quantify over degrees or
  manifestations. Uses the Bochum English Countability Lexicon. (Verified: abstract.)
- Baldwin & Bond 2003 (ACL, P03-1059) learn countability classes from corpus data for a DELPH-IN-style lexicon,
  94.6% precision; their classes are countable, uncountable, bipartite and plural-only, with no class for
  "count only when modified". (Verified: abstract.)

## Competing analyses

- Lexical ambiguity with a full count entry (the ERG's own choice for *dignity*, *anger*): simple, but it licenses
  the unmodified *a N* and the plural, which usage does not support.
- A sense extension or coercion by a lexical rule (Copestake & Briscoe style): the count use is a derived sense
  (a manifestation, an episode, a degree); productive but per-noun, and the modification requirement still has
  to come from somewhere.
- Semantic accounts (Tovena; Zamparelli's degree and manifestation shifts; Grimm's graded individuation): the
  modifier supplies the criterion that individuates a manifestation of the quality; the indefinite article needs
  that criterion. These predict the modifier requirement and say nothing about how a grammar encodes it.

## Consequence for our parser and grammars

The modification requirement can be stated in the lexicon. In the ERG, the specifier-head rule identifies the
determiner's `SPEC..MODIFD` with the `MODIFD` of the N-bar it combines with (`basic_head_spec_phrase`,
`syntax.tdl`), so a noun can require through its own `SPR` that the N-bar it heads be modified (`hasmod`: a
prenominal or a postnominal modifier). The earlier note in `FINDINGS.md` that the determiner cannot see `MODIFD`
was wrong. No rule changes. For Orca, the new entries are ordinary lexical entries: the tagger learns them from
treebank data like any other, and the replay checks the constraint.

## Proposal and test

Two variants on copies of the local ERG, each adding a count entry beside the mass entry for 38 abstract nouns of
the dependent class (same predicate; `data/erg-proposals/mass-nouns/dependent/`):
- V1: the entries are plain `n_-_c_le`, the ERG's precedent.
- V2: the entries are of a new type, `n_-_c-indiv_le` (`v2-type.tdl`): count, specifier *a/an* only
  (`--MIN _a_q_rel`), and `SPR.FIRST..SPEC.FIRST.MODIFD hasmod`.
Prediction: both recover the family-B sentences; V2 rejects the unmodified *a N*, the plural and other
determiners, which V1 accepts; V2 adds fewer readings to the controls and to Redwoods.

Result (30 November 2026; TDL, suite, sentences and reports in `data/erg-proposals/mass-nouns/dependent/` and
`regression/`).

Table 1: the suite (31 items; readings per grammar, ACE 0.9.34, up to 100).

| Items | Status quo parses | V1 parses | V2 parses |
|---|---:|---:|---:|
| count use with a modifier or complement (18) | 0 | 18 | 18 |
| unmodified *a N*, plural, other determiners (8) | 2 | 8 | 2 |
| mass controls (5) | 5 | 5 | 5 |
| controls with more readings than the status quo | – | 3 | 0 |

Of the two negatives V2 still parses, *The discussions highlighted a vigor.* goes through the ERG's fragment
analysis with *a* as a preposition taking a bare N-bar, which any count noun gets; it is not an indefinite use. The
two negatives the status quo parses (*Optimisms grew.*, *The renewed vigors surprised us.*) use generic entries
for the unknown plural forms; V2 keeps the first (the second negative it parses) and loses the second, because *vigors* is now a known form.

Table 2: the 12 family-B news sentences (any analysis).

| Grammar | Parsed |
|---|---:|
| status quo | 0 |
| with the 32 count entries of the companion change | 2 |
| V1 or V2 | 8 |
| count entries and V2 together | 10 |

The two left are *a deep mahogany* (a color, another sense) and *a disregard for* (`n_pp_m_le`, a
complement-taking mass type, not in the variant sets).

Table 3: Redwoods 2025, all items, first-ranked reading, against the status quo compiled from the same source.

| | V1 dev | V2 dev | V1 test | V2 test |
|---|---:|---:|---:|---:|
| items | 2,267 | 2,267 | 9,881 | 9,881 |
| lost / gained | 1 / 0 | 0 / 0 | 0 / 1 | 0 / 1 |
| first MRS changed | 2 | 0 | 10 | 0 |
| ... with a gold tree: matching gold before / after | 2 / 2 | – | 2 / 2 | – |
| memory or time-out failures, status quo / variant | 29 / 30 | 29 / 29 | 340 / 340 | 340 / 340 |

V1 changes first readings on definite and possessive uses (*the significance of*, *its heritage*, *the evolution
of*, *the union's resolve*, *the ambiance of*), where the count entry competes with the mass entry and the ranking
model has no evidence for either; none of the changes reaches or loses a gold analysis. V2 changes nothing on
Redwoods, and the item it gains is the pattern itself: *Some evinced an optimism that had been rewarded when they
didn't flee the market in 1987.* (wsj23/22386008, no gold tree). Parse time moves within the run-to-run noise.

Table 4: V2 against the same source without it, all readings (ACE exhaustive unpacking, 60 s and 4 GB chart
limits; `data/erg-proposals/mass-nouns/ambiguity/`, `scripts/ambiguity_compare.py`). Items counted under both grammars.

| | dev | test |
|---|---:|---:|
| items counted under both | 1,969 | 6,926 |
| readings grow / shrink / same | 0 / 0 / 1,969 | 9 / 0 / 6,917 |
| items crossing 100 readings | 0 | 1 |
| total readings, status quo | 5,938,738 | 55,087,209 |
| total readings, V2 | 5,938,738 | 55,123,725 |
| CPU seconds, status quo / V2 | 2,075 / 2,073 | 13,657 / 13,719 |
| memory GB, status quo / V2 | 308.9 / 308.9 | 2,588.4 / 2,589.6 |

The item that crosses 100 readings is the one V2 gains (wsj23/22386008, none before, 8,184 after). Of the other eight,
four grow by under 10%, three by under 50%, and one doubles, from 12 to 24 readings (cb/6430); none of them uses a V2
entry in its first reading. V2 adds no explosion and costs no measurable time or memory.

On the raw-text samples (2,000 news and novel sentences, 1,000 unseen news, 210 hard news, the generated rounds),
only sentences with *a/an* within four words before one of the 38 nouns can change: 28 items, 25 distinct sentences. ACE's first reading changes
on four of them (the old and the new image, same limits). Three now use the new entry as intended: *of a purity and
weight that suggested...*, *a constant interplay between refinement and rawness*, *preserving a cultural heritage*.
The fourth, *... leaving only a weary and broken emptiness behind*, already needed 5.8 GB and now stops at the
memory limit: V2's extra edges pushed a borderline sentence over, it is not rejected.

## Status

Tested 30 November 2026; adopted 2 December 2026 (orca-local 6ce9cbb). Recommendation was: adopt V2 in the local ERG, the type `n_-_c-indiv_le` (in
`letypes-orca.tdl`) with count entries of that type beside the mass entries of the 38 abstract nouns. It
recovers the pattern with no change to any Redwoods first reading, where the plain count entries (V1, the ERG's own
precedent for *dignity*) change 12 and admit *a vigor* and *vigors*. Not yet done: the other modifier-licensed
abstract nouns of the survey (the 38 are the clearest of the 71 single-word nouns in the class), a complement-taking
counterpart for `n_pp_m_le` nouns (*a disregard for*), and the substance nouns with kind readings (*a fine flour*),
which are a different phenomenon.

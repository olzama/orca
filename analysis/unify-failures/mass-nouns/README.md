# O118 family B: how the ERG's mass-only nouns are used

Family B of the unification failures (`../FINDINGS.md`) is *a/an* + a noun the ERG types as mass only
(*a renewed vigor*, *an unusual calm*). This folder checks every mass-only noun entry against raw English text:
how often it is used bare, with *a/an* alone, with *a/an* and a modifier, with *a/an* and a complement, and in the
plural. Each noun then gets a usage class. The same counts for the ERG's mass-or-count nouns (`n_-_mc_le` and
the other `mc` types) show whether the ERG's current split already follows usage.

## Files

| File | Content |
|---|---|
| `mass-nouns.csv` | one row per mass-only entry (2,134: `n_-_m_le` and the other `n_*_m*_le` types), sorted by frequency |
| `mass-count-nouns.csv` | the same for the 3,884 mass-or-count entries (`n_-_mc_le` and the other `n_*_mc*_le` types) |
| `summary.json` | corpus sizes, thresholds, class counts, the 16-noun comparison, the 30 random `n_-_mc_le` nouns, the controls |
| `sense-notes.json` | hand notes on what the count uses mean, for the frequent class 2 and 3 nouns (copied into the CSV) |
| `../../../scripts/mass_noun_usage.py` | lexicon extraction, text extraction, counting, report |

CSV columns: `class` (pooled), `class_without_llm_news`, `class_without_gutenberg`, `count_capable_entry_elsewhere`
(1 if the same ORTH has another, count-capable noun entry), `free_share` and `dep_share` (the classification ratios),
then the pooled counts, pooled rates per million words (`_pmw`), the main counts and rates per corpus, flags, the
sense note, and up to 3 example contexts per pattern (the noun in `[[...]]`).

## Corpora

| Corpus | Source | Words |
|---|---|---:|
| news-human | NYT 2025 items behind `tsdb/2025-tiered` (skeletons, all three tiers, `i-input`, deduplicated) | 507,380 |
| news-llm | the 7 LLM corpora of the same profiles (GPT-4o, Llama 70B, Mistral 7B, Qwen 14B/32B/72B, TinyLlama) | 6,956,219 |
| gutenberg | `data/raw/gutenberg/en-00000-of-00052-*.parquet` (1,180 books), paragraphs as in `scripts/rawtext.py` | 80,145,173 |
| wikipedia | `data/raw/wikipedia/train-00000-of-00041.parquet` (156,289 articles), same paragraph filter | 85,853,381 |
| redwoods | ERG 2025 `tsdb/gold/*/item` (`i-input`, deduplicated) | 1,649,267 |
| pooled | | 175,111,420 |

The `data/rawtext/{gutenberg,wikipedia}/chunk-*.txt` files are a 14,000-sentence sample each; the parquet files they
were drawn from are 400 times larger, so the counts use those. No larger English corpus was found on kesha. The
human news part is small (0.5 million words), so the news-human column is mostly zeros and ones; the LLM news is
14 times larger.

## Method

**Matching.** Text is tokenized with one regular expression (words with internal hyphens and apostrophes stay one
token). A noun matches its ORTH in lower case, or capitalized at the start of a sentence (not after *Mr.*, *Dr.*
etc.). Multiword ORTHs (192 of the `n_-_m_le` entries, e.g. *old age*, *second place*) are matched as token
sequences. Plurals are the regular *-s/-es/-ies* forms plus the ERG's irregular plurals (`irregs.tab`); nouns ending
in *-s* get no plural count.

**Word classes.** No POS tagger is installed (`.venv` has no spaCy, NLTK or Stanza models, on kesha or mortimer), so
word classes come from the ERG lexicon (`lexicon.tdl`, `lexicon-orca.tdl`, `irregs*.tab`): `aj_` entries are
adjectives, `av_` adverbs, `v_` verbs, `n_` nouns. On top of that: *-er/-est*, *-ly*, *-ed/-ing* forms of listed
stems; the prefixes *un-, in-, non-, dis-, over-, re-* and similar (the ERG derives *unusual* by rule, it is not
listed); hyphenated words; and, for words the lexicon does not have at all, adjectival suffixes (*-ous, -ful,
-ive, -able, -ical*...), *-ly* adverbs and *-ed* participles.

**Patterns.** For each occurrence:

1. If the next word is a noun, an adjective, a hyphenated word, a participle followed by a noun, or a word the
   lexicon does not know, the occurrence is a prenominal modifier (*a mahogany table*, *a garbage scow*) and is not
   counted further.
2. Walk back over up to 3 modifiers (adjective, adverb, participle, numeral, hyphenated word; a noun only right
   before the head, and never for nouns that are also verbs, so *a player might* is not *might* with a modifier; a
   capitalized word stops the walk). The word reached is the determiner slot.
3. Slot *a/an* (lower case, or sentence-initial *A/An*): an indefinite use, split by modification (0 or 1 to 3
   modifiers) and by the next word: *to* + verb, *for, of, that, in, with, about, between*, another preposition, or
   nothing licensing. *That* includes relative clauses (*a vigor that made the air whistle*).
4. Slot *one/each/every/another*: a count use with another determiner (reported, not classified).
5. Otherwise a singular use counts as mass/bare, except verbal uses of noun-verb homographs (after *to*, a modal or
   a subject pronoun, or before an object) and predicative uses of noun-adjective homographs (after a copula or
   degree word).
6. Plurals of nouns that are also verbs (*calms*, *refuses*) count only in a nominal context: right after a
   determiner, quantifier, preposition other than *to*, a numeral, a possessive or a pure adjective. These nouns
   carry the flag `verb-homograph`.

**Measures.** `total` = singular head uses + plurals used. `free` = *a/an* + noun with no modifier and nothing
licensing after it, not followed by a comma or a conjunction (that excludes *a calm and serene smile*), plus plurals.
`dep` = *a/an* + modifier(s) + noun, plus *a/an* + noun + complement (*of* included). Unmodified *a N of* is also
reported on its own (`a_unmod_of`).

**Classes** (pooled counts; shares smoothed as (x + 0.5) / (total + 1)):

| Class | Rule |
|---|---|
| 4 too rare | total < 30 |
| 2 freely count | free ≥ 5 and free share ≥ 3% |
| 3 count only with a dependent | not 2, dep ≥ 5 and dep share ≥ 1.5% |
| 3a modifier-licensed | complement-only uses < 25% of dep |
| 3b complement-licensed | modifier-only uses < 25% of dep |
| 3c both | otherwise |
| 1 mass only | the rest |

**Why these thresholds.** Nineteen substance nouns the ERG types `n_-_m_le` and that are mass for any English
speaker served as controls. Their shares set the noise floor: count uses that come from kind readings (*flours*,
*a free software*), archaic plurals (*advices*, *equipments*) and tagging errors. The thresholds sit just above the
highest control.

| Control | Class | Total | Free | Dep | Free share % | Dep share % |
|---|---|---:|---:|---:|---:|---:|
| advice | 1 | 7202 | 71 | 13 | 0.99 | 0.19 |
| clothing | 1 | 3864 | 1 | 5 | 0.04 | 0.14 |
| electricity | 1 | 2801 | 3 | 1 | 0.12 | 0.05 |
| equipment | 1 | 7365 | 133 | 40 | 1.81 | 0.55 |
| flour | 1 | 1402 | 27 | 17 | 1.96 | 1.25 |
| furniture | 1 | 3356 | 11 | 7 | 0.34 | 0.22 |
| garbage | 2 | 246 | 11 | 0 | 4.66 | 0.20 |
| homework | 1 | 73 | 0 | 0 | 0.68 | 0.68 |
| information | 1 | 20971 | 42 | 17 | 0.20 | 0.08 |
| jewelry | 1 | 698 | 4 | 1 | 0.64 | 0.21 |
| luggage | 1 | 733 | 1 | 3 | 0.20 | 0.48 |
| machinery | 1 | 2608 | 12 | 18 | 0.48 | 0.71 |
| merchandise | 1 | 1091 | 6 | 1 | 0.60 | 0.14 |
| mud | 1 | 2347 | 18 | 8 | 0.79 | 0.36 |
| oxygen | 1 | 1773 | 14 | 1 | 0.82 | 0.08 |
| pollution | 1 | 1441 | 9 | 5 | 0.66 | 0.38 |
| rice | 1 | 2611 | 3 | 5 | 0.13 | 0.21 |
| software | 1 | 4082 | 2 | 41 | 0.06 | 1.02 |
| traffic | 1 | 5421 | 4 | 58 | 0.08 | 1.08 |

Eighteen of the nineteen controls land in class 1. *Garbage* is a known miss: in *a garbage can* the next word is
*can*, which the heuristics read as the modal.

**Precision.** I read 100 randomly drawn sample contexts from class 2 and 3 nouns.

| Pattern | Contexts read | Correctly counted | Errors seen |
|---|---:|---:|---|
| *a/an* + modifier(s) + N | 40 | 37 | prenominal use before "(" (*a decentralized waste segregation (…) system*), a verb particle (*a greedy lighting up*), an adjectival homograph (*a malevolent supernatural being*) |
| *a/an* + N | 30 | 27 | multiword ORTH over a verb phrase (*take a turn around here*), a missed prenominal (*an advertising hoarding*), grammatical-person *a third person* |
| plural | 30 | 28 | a capitalized name (*Alphas*), the verb *resolves* |

About nine in ten counted uses are what they claim to be. The errors push nouns toward the count classes, so
borderline class 2 and 3 nouns need a look at their examples before any lexicon change.

## Results

### Class counts

| Entries | 1 mass only | 2 freely count | 3a | 3b | 3c | 4 too rare | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| `n_-_m_le`, pooled | 836 | 191 | 113 | 40 | 60 | 494 | 1734 |
| `n_-_m_le`, without LLM news | 825 | 191 | 111 | 40 | 64 | 503 | 1734 |
| `n_-_m_le`, without Gutenberg | 830 | 132 | 41 | 24 | 12 | 695 | 1734 |
| `n_-_m_le`, single-word, no count-capable entry elsewhere | 782 | 165 | 106 | 32 | 55 | 358 | 1498 |
| `n_pp_m_le`, pooled | 31 | 8 | 8 | 5 | 5 | 2 | 59 |
| other mass-only types, pooled | 129 | 87 | 20 | 5 | 5 | 95 | 341 |
| `n_-_mc_le`, pooled (for comparison) | 394 | 1611 | 115 | 53 | 61 | 489 | 2723 |

Of the `n_-_m_le` nouns frequent enough to judge, about a third have count uses above the noise floor: about
half of those are freely count and half need a dependent, and modifiers license more of them than complements do.
Dropping the LLM news changes almost nothing, so the LLM texts are not what makes these nouns look count.
Dropping Gutenberg changes a lot: most class 3 nouns fall back to class 1 or 4 without it. *A + adjective +
abstract noun* (*a great tenderness*, *a calm contempt*) is above all a feature of 19th-century prose; in modern
Wikipedia and news it is rarer per occurrence (next table). Some `n_-_m_le` entries share their ORTH with a
count-capable noun entry (*number, game, moment, willingness*); those are flagged, since the grammar already has a
count reading for them. The other mass-only types are mostly special constructions (holidays, seasons, *the deep*,
*a little*, *above*), where the patterns measure something else; their classes are listed in `summary.json` but are
not a basis for changes.

### The patterns per corpus

Single-word `n_-_m_le` nouns with no count-capable entry elsewhere (1,498 entries), summed:

| Corpus | Uses | Uses per million words | *a* N | *a* + mod + N | *a* N + comp | plural | *a* + mod + N per 1,000 uses |
|---|---:|---:|---:|---:|---:|---:|---:|
| news-human | 2284 | 4502 | 10 | 19 | 12 | 10 | 8.3 |
| news-llm | 56201 | 8079 | 40 | 319 | 191 | 133 | 5.7 |
| gutenberg | 459687 | 5736 | 2979 | 6865 | 3694 | 8512 | 14.9 |
| wikipedia | 350582 | 4083 | 1249 | 2601 | 1414 | 4749 | 7.4 |
| redwoods | 7616 | 4618 | 18 | 8 | 5 | 70 | 1.1 |

The LLM news uses these nouns about twice as often per word as Wikipedia or the NYT, but puts *a/an* before them
less often per use than any other corpus except Redwoods. The family-B failures in the news therefore come from the
sheer frequency of abstract nouns in LLM prose, not from an unusual habit of counting them. Gutenberg is where count
uses of mass nouns, with or without a modifier, are most common.

### The 16 nouns of the draft split

Draft: 2 = freely count, 3 = count only with a dependent. Shares in percent.

| Noun | ERG type | Draft | Class | Class without Gutenberg | Total | *a* N | Plural | *a* + mod + N | *a* N + comp | *a* N *of* | Free share | Dep share |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| calm | n_-_m_le | 2 | 2 | 3a | 2457 | 45 | 29 | 143 | 26 | 6 | 3.0 | 5.9 |
| evolution | n_-_m_le | 2 | 2 | 3b | 3856 | 13 | 177 | 95 | 101 | 57 | 4.9 | 3.9 |
| impossibility | n_-_m_le | 2 | 2 | 2 | 876 | 110 | 94 | 64 | 45 | 2 | 23.3 | 10.3 |
| breakage | n_-_m_le | 2 | 2 | 2 | 119 | 4 | 14 | 2 | 2 | 0 | 15.4 | 2.9 |
| abandonment | n_-_m_le | 2 | 3b | 3b | 806 | 2 | 10 | 28 | 46 | 25 | 1.5 | 6.3 |
| interference | n_-_m_le | 2 | 3b | 1 | 2300 | 8 | 40 | 37 | 40 | 1 | 2.1 | 2.1 |
| self-image | n_-_m_le | 2 | 3a | 3a | 56 | 0 | 2 | 17 | 4 | 0 | 4.4 | 30.7 |
| mahogany | n_-_m_le | 2 (other sense) | 1 | 1 | 193 | 0 | 4 | 1 | 0 | 0 | 2.3 | 0.8 |
| limbo | n_-_m_le | 2 (other sense) | 3a | 3a | 263 | 1 | 0 | 15 | 2 | 0 | 0.6 | 5.9 |
| vigor | n_-_m_le | 3 | 3c | 1 | 1139 | 1 | 0 | 12 | 14 | 4 | 0.1 | 1.8 |
| momentum | n_-_m_le | 3 | 1 | 1 | 1540 | 3 | 1 | 21 | 10 | 1 | 0.3 | 1.3 |
| optimism | n_-_m_le | 3 | 3a | 3a | 738 | 0 | 2 | 31 | 15 | 0 | 0.3 | 4.1 |
| allure | n_-_m_le | 3 | 3a | 3a | 442 | 0 | 0 | 13 | 6 | 0 | 0.1 | 2.4 |
| nostalgia | n_-_m_le | 3 | 1 | 1 | 411 | 0 | 0 | 3 | 2 | 0 | 0.1 | 1.1 |
| willingness | n_-_m_le | 3 | 3b | 3b | 1187 | 1 | 0 | 33 | 218 | 0 | 0.1 | 18.7 |
| disregard | n_pp_m_le | 3 | 3b | 3b | 629 | 0 | 3 | 114 | 147 | 12 | 0.6 | 23.4 |

*a* + mod + N and *a* N + comp overlap (*a cautious optimism about*); `dep` counts each use once. *Optimism* has a
second mass-only entry (`n_cp_m-optc_le`) with the same counts.

The draft's "count only with a dependent" group holds up: *optimism, allure, willingness, disregard* and *vigor* have
almost no unmodified *a N* and no plurals, and their *a/an* uses need a modifier (*optimism, allure*), a complement
(*willingness to, disregard for*) or both (*vigor*). *Momentum* and *nostalgia* do occur with a modifier (*a growing
momentum*), but less often than the substance controls do, so by these thresholds they are mass only; licensing
them would rest on the news examples, not on frequency. *Vigor* passes only because of Gutenberg.

The draft's "freely count" group splits. *Impossibility* and *breakage* are freely count in every corpus. *Calm* and
*evolution* are freely count only with Gutenberg in: *a calm came to my spirit* and the nautical *calms*, and
*evolutions* (maneuvers, another sense); in modern text they need a modifier (*calm*) or a complement (*evolution
in, evolution of*). *Abandonment* is complement-licensed (*an abandonment of*), *interference* complement-licensed
and borderline (*an interference with*; the plurals are physics), *self-image* modifier-licensed (*a positive
self-image*). The two "other sense" nouns do not show that sense: *a mahogany* is nearly always prenominal (*a
mahogany table*), which compounding already covers, with one color use (*a deep mahogany*); *limbo* appears as *a
legal limbo* and similar, and the dance sense never turns up in the samples.

### Does the ERG's `n_-_mc_le` split follow usage?

Thirty random single-word `n_-_mc_le` nouns (seed 118), shares in percent:

| Noun | Class | Total | *a* N | Plural | *a* + mod + N | *a* N + comp | Free share | Dep share |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| discomfort | 2 | 894 | 2 | 111 | 9 | 4 | 12.7 | 1.1 |
| incontinence | 1 | 71 | 0 | 0 | 0 | 0 | 0.7 | 0.7 |
| civilisation | 2 | 1101 | 15 | 90 | 74 | 13 | 9.6 | 6.9 |
| luge | 1 | 65 | 0 | 0 | 1 | 0 | 0.8 | 2.3 |
| hormone | 2 | 592 | 14 | 326 | 19 | 13 | 57.4 | 5.0 |
| allegiance | 2 | 1705 | 2 | 86 | 26 | 4 | 5.2 | 0.8 |
| immersion | 3b | 296 | 1 | 5 | 15 | 15 | 2.2 | 6.6 |
| ivory | 2 | 638 | 1 | 20 | 5 | 0 | 3.4 | 0.5 |
| anger | 1 | 4371 | 3 | 3 | 39 | 9 | 0.1 | 0.8 |
| vanity | 2 | 2182 | 8 | 169 | 30 | 19 | 8.1 | 2.0 |
| reserve | 2 | 4291 | 68 | 792 | 179 | 160 | 20.0 | 6.3 |
| runoff | 2 | 503 | 10 | 8 | 9 | 14 | 3.7 | 4.1 |
| vapour | 2 | 568 | 6 | 150 | 31 | 3 | 27.5 | 5.2 |
| landfill | 2 | 296 | 19 | 86 | 13 | 14 | 35.5 | 7.6 |
| sympathy | 2 | 6129 | 14 | 1010 | 128 | 160 | 16.7 | 3.4 |
| scandal | 2 | 3060 | 100 | 493 | 330 | 144 | 19.4 | 12.2 |
| crime | 2 | 11334 | 517 | 4257 | 487 | 291 | 42.1 | 5.8 |
| theater | 2 | 5732 | 68 | 1714 | 322 | 123 | 31.1 | 5.8 |
| sap | 1 | 598 | 0 | 3 | 3 | 0 | 0.6 | 0.6 |
| accounting | 3a | 1086 | 1 | 4 | 32 | 27 | 0.5 | 3.3 |
| energy | 2 | 11969 | 31 | 1310 | 187 | 103 | 11.2 | 1.7 |
| supposition | 2 | 909 | 45 | 127 | 27 | 13 | 19.0 | 3.5 |
| contradiction | 2 | 1506 | 70 | 599 | 82 | 88 | 44.4 | 8.3 |
| menace | 2 | 827 | 35 | 85 | 113 | 26 | 14.6 | 6.9 |
| handiwork | 1 | 237 | 0 | 4 | 0 | 0 | 1.9 | 0.2 |
| blotch | 2 | 112 | 0 | 88 | 10 | 3 | 78.3 | 4.9 |
| wireframe | 4 | 1 | 0 | 0 | 0 | 0 | 25.0 | 25.0 |
| blare | 1 | 63 | 0 | 2 | 0 | 2 | 3.9 | 3.9 |
| stimulant | 2 | 346 | 15 | 139 | 51 | 15 | 44.5 | 13.7 |
| login | 4 | 29 | 1 | 1 | 3 | 0 | 8.3 | 11.7 |

The ERG's mass-or-count entries are mostly `n_-_mc_le`, with the rest spread over three dozen other `mc` types
(mostly `n_pp_mc-of_le` and `n_cp_mc-optc_le`; counts per type in `summary.json`). The split follows usage on the whole: among the nouns frequent enough
to judge, three in four `n_-_mc_le` nouns are freely count, against one in six `n_-_m_le` nouns (class table
above). Two thirds of the random sample are class 2, and most of their free shares sit far above the 3% threshold. Both sides
have misfiled nouns, though. About one in six judged `n_-_mc_le` nouns look mass only (*anger, sap, incontinence,
handiwork*), so the ERG also uses `mc` for nouns that take *a/an* only with a modifier (*an anger that*) or not at
all. The `mc` type therefore already licenses unmodified *a N* for nouns where usage only supports the modified
case; retyping class 3 `m` nouns as `mc` would follow the ERG's own precedent.

### What the classes suggest for the grammar

- Class 2 nouns are the candidates for `n_-_mc_le` or a count entry beside the mass one. Many of the frequent ones
  are a different sense (*heat* = race round, *transport* = troop ship, *radar* = radar set, *equity/equities* =
  stocks) or kind readings of substances (*sugar, oxide, limestone*). For those a separate count entry with its own
  predicate is the faithful fix; `n_-_mc_le` fits same-sense nouns (*impossibility, breakage, frost, woodland,
  jealousy*). The `sense_note` column covers the frequent ones.
- Class 3 nouns (about a third as many without Gutenberg) are the ones option 2 in `../FINDINGS.md`
  (a dependent-licensed count subtype) would serve. Complement licensing (3b, 3c) is half of class 3, so a subtype
  that only reacts to `MODIFD` would leave *a willingness to*, *an abandonment of*, *a disregard for* unparsed.
  Some 3b nouns already have a count entry with a complement (*willingness* has `n_vp_mc_le`), so their failures
  come from the modified, complement-less use.
- Option 1 (retype to `mc`) would over-generate unmodified *a vigor*, *an optimism* for class 3 nouns, as the
  existing `mc` nouns *anger* and *sap* already do.

## Caveats

- No tagger: modifiers, complements and the noun-or-modifier decision come from the ERG lexicon and suffix rules.
  The precision check above puts the counted uses at about 90% correct; the misses lean toward count.
- The *to* + verb test only checks that the word after *to* has a verb entry, so *a disregard to the rules* is
  excluded but *a willingness to work* and *a calm to rest* (rare) both count.
- Mass/bare counts include definite and possessive uses (*the calm, his vigor*), and still contain some verbal
  (*calm the crowd*) and adjectival (*kept calm*) uses of homographs; they serve as the denominator, so the error
  lowers count shares for those nouns.
- Plurals of noun-verb homographs are counted only after determiners, prepositions, numerals and pure adjectives,
  which undercounts real plurals (*calms set in*).
- The human news corpus is small (0.5 million words), so news-human figures have little weight; the pooled classes
  are dominated by Gutenberg and Wikipedia. Gutenberg is 19th and early 20th century English, where count uses of
  abstract nouns are more common; `class_without_gutenberg` is the better guide for present-day text but is based
  on half the words, so more nouns fall into class 4.
- Thresholds are set from 19 controls. Moving the dependent threshold from 1.5% to 2% would drop *vigor* and other
  borderline nouns into class 1.
- Sense notes cover the frequent class 2 and 3 nouns I read (from the top 100 by frequency), not all of them.
- Counts are per ERG entry; two entries with the same ORTH get identical counts.

## Reproduce

```
E=data/erg/2025
.venv/bin/python scripts/mass_noun_usage.py lexicon --lexicon $E/lexicon.tdl $E/lexicon-orca.tdl \
    --irregs $E/irregs.tab $E/irregs-orca.tab --out lex.json
.venv/bin/python scripts/mass_noun_usage.py texts --news /mnt/kesha/llm-syntax-data/tsdb/2025-tiered/skeletons \
    --redwoods $E/tsdb/gold --out input
.venv/bin/python scripts/mass_noun_usage.py flatten --parquet data/raw/gutenberg/*.parquet --source gutenberg \
    | gzip > input/gutenberg/gutenberg.txt.gz          # same for wikipedia
nice -n 19 python scripts/mass_noun_usage.py count --lex lex.json --input input --out counts --workers 14 --shards 7
.venv/bin/python scripts/mass_noun_usage.py report --lex lex.json --counts counts \
    --out analysis/unify-failures/mass-nouns --notes analysis/unify-failures/mass-nouns/sense-notes.json
```

The counting ran on mortimer (`~/o118-mass/`, 14 processes at nice 19, about 4 minutes); the per-shard counts
(171 MB) stay there in `~/o118-mass/counts/`.

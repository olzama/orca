# O118: count entries for mass-only nouns that modern text uses freely as count nouns

Plan approved by Olga on 30 November 2026: classes from modern text (without Gutenberg); nouns that are freely
count in the same sense get a count entry beside the mass entry, checked by eye. This file records the
selection; the entries are `data/erg-proposals/mass-nouns/count-entries.tdl`.

## Selection

1. Candidates: `n_-_m_le` entries with class 2 (freely count) in `class_without_gutenberg` of `mass-nouns.csv` and
   no count-capable noun entry with the same ORTH elsewhere in the ERG: 121 nouns (`count-check/cands.txt`).
2. Contexts: for each, up to 40 sentences from the 2025 news (human and LLM) and Wikipedia with *a/an* + the noun
   and up to 40 with the plural (`count-check/ctx.py`, run on mortimer over the survey's input files;
   `count-check/ctx.json`). A regex search, so the hits include prenominal uses (*a heat sink*) and verbs
   (*heats up*).
3. Reading: each noun's contexts were read and the count use classified as the same sense as the mass entry,
   another sense, a kind reading (varieties, species, compounds) or noise. `scripts/mass_noun_count_entries.py`
   holds the decisions and writes `count-check/decisions.md`.

| Decision | Nouns |
|---|---:|
| count entry (same sense, freely count) | 32 |
| no: kind reading | 27 |
| no: other sense, a verb, prenominal or too few | 62 |

The 32: *jealousy, agony, woodland, frost, impossibility, censure, dissension, bait, merge, overflow, overload,
dysfunction, encirclement, breakage, inefficiency, cognition, dystrophy, orogeny, glaciation, expectancy,
vernacular, muster, transponder, luminosity, periodicity, tonnage, elasticity, headway, reflectance, first prize,
third place, dry dock*.

Kind readings (*a sugar, oxides, limestones, lavas, seaweeds*) are left for a separate decision: a count entry with
the substance's predicate would make *two sugars* mean two portions or two things of sugar, not two kinds. Other
senses (*a silver* = a medal, *a heat* = a race round, *a radar* = a radar set) need their own entries with their
own predicates; they are not added here. Borderline nouns were left out (*residency, plasma, friction*).

## The entries

Each new entry copies the mass entry with type `n_-_c_le` and the same predicate, named with the next free number
(`jealousy_n2`; `frost_n3`, `first_prize_n3`, `third_place_n3`, since `_n2` was taken). Retyping the mass entry
was ruled out earlier: gold trees use the mass entries with `n_ms_ilr`, which the count and mass-or-count types do
not take.

## Test

The local ERG with and without the 32 entries, both compiled from the same source copy, on every item of the
Redwoods 2025 dev and test profiles. First-ranked reading, ACE 0.9.34 with the limits of
`scripts/test_erg_proposals.py` (60 s, 4,000 MB chart, 5,000 MB unpacking), 16 processes on mortimer. Reports in
`data/erg-proposals/mass-nouns/regression/count-*.json`.

| | Dev | Test |
|---|---:|---:|
| items | 2,267 | 9,881 |
| parsed, without / with the entries | 2,187 / 2,187 | 9,390 / 9,390 |
| lost or gained | 0 | 0 |
| first MRS changed | 0 | 2 |
| ... of which matching gold before / after | – | 0 / 0 |
| memory or time-out failures, without / with | 29 / 29 | 340 / 340 |
| total parse time, without / with, s | 1,408 / 1,379 | 12,999 / 13,021 |

The two test changes are uses of the new nouns: *meandering through quiet woodlands* (rondane/3300690, which has a
gold tree; neither reading matches it) and *reached for the vernacular* (wsj23/22369010, no gold tree). Parse time
differs by less than the run-to-run noise. No gold tree can break: the entries are added and nothing is retyped or
removed, so every gold derivation still names entries and types that exist unchanged.

On the family-B news sentences the entries recover the two that use these nouns (*a breakage between*, *an
architectural impossibility*); the other ten are mostly nouns that need a dependent (`../../../theory-log/0018-count-uses-of-abstract-mass-nouns.md`).

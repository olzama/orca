## Count entries for nouns used freely as count nouns (O118)

Thirty-two nouns that the release lists as mass only (`n_-_m_le`) are used in present-day text (2025 news,
Wikipedia) as count nouns in the same sense, with *a/an* alone or in the plural. Each gets a second entry of type
`n_-_c_le` with the mass entry's predicate, as for *muslin*, *ultrasound* and *steel* above, at the end of
`lexicon-orca.tdl`:

*jealousy, agony, woodland, frost, impossibility, censure, dissension, bait, merge, overflow, overload,
dysfunction, encirclement, breakage, inefficiency, cognition, dystrophy, orogeny, glaciation, expectancy,
vernacular, muster, transponder, luminosity, periodicity, tonnage, elasticity, headway, reflectance, first prize,
third place, dry dock*.

Entries are named with the next free number (`jealousy_n2`; `frost_n3`, `first_prize_n3`, `third_place_n3`).
Motivating sentences from the news: *For the second time, the killing ... has brought about a breakage between
President Trump and the American military's most senior leader.* (NYT 2025) and *What many have deemed an
architectural impossibility has been achieved ...* (LLM news 2025).

How they were chosen: from a usage survey of all 1,734 mass-only entries over 175 million words, the nouns that are
freely count in modern text were read in context, and only same-sense count uses were kept; varieties (*sugars,
oxides*) and other senses (*a silver* = a medal) were left out. Effect on Redwoods (dev 2,267 and test 9,881 items,
first-ranked reading): no item gained or lost, no first reading changed on dev, two on test (*through quiet
woodlands*, *reached for the vernacular*), neither to or from the gold analysis. Full record in Orca's
`analysis/unify-failures/mass-nouns/count-entries.md`.

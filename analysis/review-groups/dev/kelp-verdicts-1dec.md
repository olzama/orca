# Kelp verdicts so far (1 Dec 2026): clear and contested cases

57 items (Redwoods dev, gold against Orca's first analysis) with Olga's own verdict in `kelp-review.verdicts.jsonl`
(last line per item; 13 items were revised at least once). Each item is sorted by hand (main session, from the
sentence and Kelp's one-line "what they disagree about") into one kind of difference:

- **Meaning, clear:** attachment, scope or grouping where one reading is plainly what the sentence means.
- **Meaning, ambiguous:** a real meaning difference where the sentence allows both.
- **Analysis only:** the meaning is the same or nearly so; the readings differ in lexical entry, tokenization, or
  whether a capitalized word is an adjective or part of a name.
- **Names:** how a multiword name is built (common nouns or proper names, internal bracketing).
- **Argument or modifier:** whether a PP or predicative phrase is selected by the head (of-PPs of relational nouns,
  know about, switch from/to, have ... in stock, get ... from you) or attached as a modifier.

| Kind | Items | Gold right | Orca right | Both | Neither | Revised |
|---|---|---|---|---|---|---|
| Meaning, clear | 23 | 15 | 7 | 0 | 1 | 0 |
| Meaning, ambiguous | 2 | 0 | 0 | 2 | 0 | 2 |
| Analysis only | 10 | 4 | 0 | 6 | 0 | 7 |
| Names | 11 | 5 | 5 | 1 | 0 | 1 |
| Argument or modifier | 11 | 7 | 3 | 1 | 0 | 3 |
| All | 57 | 31 | 15 | 10 | 1 | 13 |

Items, by kind (verdict):
- Meaning, clear: ws212/1000007600610 (g), ecpa/2227208 (g), ecpa/2207108 (g), ecpa/2221608 (g), ecpa/2280009 (o),
  ws212/1000007200940 (o), ws212/1000007400820 (o), ws212/1000007401860 (neither), ecpa/2264308 (o), ecpa/2246709 (g),
  ecpa/2249508 (g), ecpa/2250608 (g), ecpa/2284209 (g), ws212/1000007600050 (g), ws212/1000007200140 (o),
  ws212/1000007200260 (o), ws212/1000007201640 (g), ecpa/2289509 (o), ecpa/2209111 (g), ecpa/2259208 (g),
  ws212/1000007202320 (g), ws212/1000007201510 (g), ws212/1000007500070 (g)
- Meaning, ambiguous: ecpa/2238208, ws212/1000007200380 (both)
- Analysis only: ecpa/2282009 (g), ecpa/2262608 (g), ecpa/2206609 (both), ecpa/2211311 (g), ws212/1000007401890,
  ecpa/2231008, ws212/1000007401360, ws212/1000007600870, ws212/1000007400390 (both), ecpa/2231908 (g)
- Names: ws212/1000007201160 (g), ws212/1000007500080 (g), ecpa/2210909 (o), ws212/1000007200800 (both),
  ws212/1000007202520 (g), ws212/1000007400330 (g), ws212/1000007401040 (o), ws212/1000007401810 (o),
  ws212/1000007500030 (o), ecpa/2216808 (o), ws212/1000007400050 (g)
- Argument or modifier: ecpa/2249908 (o), ecpa/2222008 (g), ecpa/2269308 (o), ecpa/2223208 (g),
  ws212/1000007401460 (g), ws212/1000007202360 (both), ws212/1000007400610 (g), ws212/1000007400780 (g),
  ws212/1000007600140 (g), ecpa/2299008 (g), ecpa/2244508 (o)

The sorting is one reader's (Claude's) and is itself open to the same disagreement on a few items.

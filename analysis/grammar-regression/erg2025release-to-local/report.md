# Grammar regression test: erg2025release-to-local

Old: `/mnt/kesha/orca/data/erg/2025-release` (f017ef8 Corrected error in Singish config file for ACE.)  
New: `/mnt/kesha/orca/data/erg/2025` (6ce9cbb Local: n_-_c-indiv_le and count entries of that type for 38 abstract mass nouns used with a/an only when modified (O118 V2); no Redwoods first reading changed, one test item gained)  
Tagger: `data/models/tagger-2025bothsurf-debertav3large`, trained for `/mnt/kesha/orca/data/erg/2025`

## Gold derivations replayed with Orca (no label map)

| | old | new |
|---|---|---|
| sentences | 2,062 | 2,062 |
| replay or extraction failed | 76 | 76 |
| treebank MRS unreadable | 0 | 0 |
| same without properties | 1,986 | 1,986 |
| same with properties | 1,986 | 1,986 |
| same with properties and ICONS | 1,986 | 1,986 |

## ACE (Redwoods dev): first readings, ambiguity, cost

| | |
|---|---|
| items | 2,267 |
| first reading: parsed old / new | 2,187 / 2,189 |
| first reading: lost / gained | 0 / 2 |
| first reading: MRS changed | 4 |
| changed items with gold: old = gold / new = gold | 0 / 0 (of 0) |
| first reading: resource failures old / new | 27 / 27 |
| first reading: CPU s old / new | 1530.4 / 1532.8 |
| readings counted old / new | 2,001 / 2,001 |
| count failed only under old / only under new | 0 / 0 |
| readings grow / shrink / same | 6 / 1 / 1,994 |
| growth ratio (<=1.1, <=1.5, <=2, <=10, >10) | 0, 1, 2, 1, 2 |
| items crossing 100 readings | 1 |
| max readings old / new | 180,934 / 180,934 |
| total readings old / new | 7,417,707 / 7,448,216 |
| passive edges old / new | 1,641,870 / 1,644,277 |
| count: CPU s old / new | 2573.4 / 2576.6 |
| count: memory GB old / new | 365.98 / 367.89 |

## Orca (Redwoods dev, replay mode, raw text)

| grammar | sentences | same MRS as gold | gold among accepted | any analysis | replays per sentence | repair seconds | wall seconds | peak memory GB |
|---|---|---|---|---|---|---|---|---|
| old | 2,062 | 1,549 | 1,658 | 1,935 | 173.6 | 162 | 247.16 | 4.6 |
| new | 2,062 | 1,549 | 1,658 | 1,935 | 173.6 | 162 | 210.63 | 4.6 |

Sentences with the gold MRS lost: 0; gained: 0. Analysis lost: 0; gained: 0. Where both have an analysis (1935), the MRS differs in 0.
Why sentences analyzed under the old grammar fail under the new: {}.

**Verdict:** The change in same-MRS-as-gold sentences is within the seed spread: no tagger update needed.


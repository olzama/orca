# Grammar regression test: erg2020-to-2025

Old: `/mnt/kesha/orca/data/erg/2020-orca` (no git history)  
New: `/mnt/kesha/orca/data/erg/2025` (6ce9cbb Local: n_-_c-indiv_le and count entries of that type for 38 abstract mass nouns used with a/an only when modified (O118 V2); no Redwoods first reading changed, one test item gained)  
Tagger: `data/models/tagger-2025bothsurf-debertav3large`, trained for `/mnt/kesha/orca/data/erg/2025`

## Gold derivations replayed with Orca (no label map)

| | old | new |
|---|---|---|
| sentences | 2,062 | 2,062 |
| replay or extraction failed | 414 | 76 |
| treebank MRS unreadable | 0 | 0 |
| same without properties | 1,615 | 1,986 |
| same with properties | 1,615 | 1,986 |
| same with properties and ICONS | 1,615 | 1,986 |

## ACE (Redwoods dev): first readings, ambiguity, cost

| | |
|---|---|
| items | 2,267 |
| first reading: parsed old / new | 2,163 / 2,189 |
| first reading: lost / gained | 4 / 30 |
| first reading: MRS changed | 555 |
| changed items with gold: old = gold / new = gold | 254 / 322 (of 500) |
| first reading: resource failures old / new | 40 / 27 |
| first reading: CPU s old / new | 1876.9 / 1526.8 |
| readings counted old / new | 1,997 / 2,002 |
| count failed only under old / only under new | 22 / 17 |
| readings grow / shrink / same | 544 / 860 / 576 |
| growth ratio (<=1.1, <=1.5, <=2, <=10, >10) | 58, 236, 124, 111, 14 |
| items crossing 100 readings | 36 |
| max readings old / new | 248,380 / 197,759 |
| total readings old / new | 6,813,032 / 5,835,133 |
| passive edges old / new | 1,574,162 / 1,544,790 |
| count: CPU s old / new | 2272.5 / 2006.9 |
| count: memory GB old / new | 284.93 / 295.93 |

## Orca (Redwoods dev, replay mode, raw text)

| grammar | sentences | same MRS as gold | gold among accepted | any analysis | replays per sentence | repair seconds | wall seconds | peak memory GB |
|---|---|---|---|---|---|---|---|---|
| old | 2,062 | 1,420 | 1,509 | 1,771 | 164.0 | 154 | 231.42 | 4.7 |
| new | 2,062 | 1,549 | 1,658 | 1,935 | 173.6 | 163 | 212.32 | 4.6 |

Sentences with the gold MRS lost: 39; gained: 168. Analysis lost: 3; gained: 167. Where both have an analysis (1768), the MRS differs in 145.
Why sentences analyzed under the old grammar fail under the new: {'missing name or entry in B': 2, 'unification failure in B': 1}.

**Verdict:** Orca gains more same-MRS-as-gold sentences than the seed spread under the new grammar: no tagger update needed.


# O118: mass-only nouns with count uses

Two changes to the local ERG (`data/erg/2025`, branch `orca-local`), built and tested on copies; the ERG itself
was not modified.

1. **Count entries for freely count nouns** (plan approved by Olga, 30 November 2026): 32 nouns, same sense, entry
   `n_-_c_le` beside the mass entry. Selection and test: `analysis/unify-failures/mass-nouns/count-entries.md`.
2. **Count uses that need a modifier** (*a renewed vigor*): two variants for 38 abstract nouns; analysis,
   literature and recommendation in `theory-log/0018-count-uses-of-abstract-mass-nouns.md`. Recommended: V2.

| File | Content |
|---|---|
| `count-entries.tdl` | the 32 count entries (change 1), to append to `lexicon-orca.tdl` |
| `README-orca-section.md` | the section for the local ERG's `README-orca.md` (change 1) |
| `dependent/v1-entries.tdl` | V1: 38 plain count entries (`n_-_c_le`) |
| `dependent/v2-type.tdl` | V2: the type `n_-_c-indiv_le`, for `letypes-orca.tdl` |
| `dependent/v2-entries.tdl` | V2: 38 count entries of that type |
| `dependent/suite.txt`, `suite-results.json` | 31-item suite and results (status quo, V1, V2) |
| `dependent/family-b.txt`, `family-b-results.json` | the 12 family-B news sentences and results (status quo, count entries, V1, V2) |
| `regression/count-*.json`, `v1-*.json`, `v2-*.json` | Redwoods dev and test regression reports and gold comparisons |
| `ambiguity/v2-ambiguity-{dev,test}.json` | V2: all readings, edges, CPU time and memory per item against the status quo (`scripts/ambiguity_compare.py`; Table 4 of theory-log/0018) |

Rerun:

```
# grammar copies (no treebanks), each compiled with ACE 0.9.34
rsync -a --exclude tsdb --exclude .git --exclude '*.dat' data/erg/2025/ G/base-src/      # and G/mass-src, G/v1-src, G/v2-src
cat count-entries.tdl >> G/mass-src/lexicon-orca.tdl
cat dependent/v1-entries.tdl >> G/v1-src/lexicon-orca.tdl
cat dependent/v2-entries.tdl >> G/v2-src/lexicon-orca.tdl; cat dependent/v2-type.tdl >> G/v2-src/letypes-orca.tdl
(cd G/X-src && ace -g ace/config.tdl -G ../X.dat)
# suite and family B
python scripts/mass_dependent_suite.py --suite dependent/suite.txt --entries dependent/v1-entries.tdl \
    --entries dependent/v2-entries.tdl --image base=G/base.dat --image V1=G/v1.dat --image V2=G/v2.dat --out ...
# Redwoods regression (on mortimer, ~/o118-mass-reg, run.sh and run2.sh; 16 processes, nice 19)
python3 scripts/test_erg_proposals.py parse --build B --base base.dat --new X.dat --n 100000 --workers 16 --split dev
python3 scripts/test_erg_proposals.py report --build B --split dev --out B/report-dev.json
python3 scripts/erg_proposals_goldcmp.py B/parses-dev.json B/report-dev.json dev B/gold-dev.json
```

The base image here is compiled from the same source copy as the variants; it differs in size from
`data/ace/erg-2025.dat` (compiled at 17:15 on 30 November), so the comparison uses it, not that file.

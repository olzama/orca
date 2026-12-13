# Grammar regression tests (roadmap O23, with O91 step 6)

One command per grammar change: `scripts/grammar_regression.sh NAME OLD_GRAMMAR_DIR NEW_GRAMMAR_DIR`, then
`report.md` / `report.json` in `NAME/` (`scripts/grammar_regression_report.py`). Redwoods dev throughout. It reports:

1. **Gold replay:** every dev gold derivation replayed with Orca under each grammar, no label map; how many still give
   the treebank's MRS.
2. **ACE:** first reading and exhaustive reading count per item under both grammar images
   (`scripts/ambiguity_compare.py`): first readings lost, gained or changed (and whether to or from gold), ambiguity
   growth, items crossing 100 readings, the largest counts, time and memory failures, CPU time, memory.
3. **Orca:** the headline tagger's cached dev output parsed under each grammar (replay mode, raw text), with the type
   map when the grammar is not the tagger's own; meaning, coverage, wall time, peak memory, the sentences whose outcome
   changed, and why sentences fail under the new grammar. If Orca loses more same-MRS-as-gold sentences than the seed
   spread (26), the report says a one-epoch tagger update (O91 step 5) is worth running.

Grammar images are built in `NAME/images/` (not in git). A grammar directory must be a full ERG source, `etc/`
included (ACE reads `etc/erg.smi`); `data/erg/2020-orca` lacked it and got a copy from `~/delphin/erg/2020` on 13 Dec.

## erg2020-to-2025: check of the script (13 Dec)

ERG 2020 against the local ERG 2025. The Orca part reproduces O91 steps 1 to 5 exactly (same MRS as gold 1,420 under
ERG 2020 with the type map, 1,549 under ERG 2025). ERG 2025 is better on every count: more gold derivations replay
with their meaning, ACE's first reading is gold more often among the items whose first reading changed, fewer time or
memory failures, less ambiguity overall, and less CPU time, at about 4% more memory. Not uniform: 36 items cross 100
readings and 14 grow more than tenfold.

## erg2025release-to-local: the local changes (13 Dec)

The ERG 2025 release (f017ef8) against the local grammar (6ce9cbb: the Orca additions, round 2, and O118 V1 and V2).
No change in gold replay, none in Orca (same outcome on every dev sentence), and no change in cost. ACE: two items
gained a first reading, from the round 2 entries meant for them (robust "bust", "top of line"), and four changed
theirs: two through the "advertiz-" spelling in token mapping (round 2) and two through the count entry `gig_n2`
beside the mass one (O118: "20 gig or bigger disk drive", "a couple gigs of storage"). None of the six has a gold
tree. Ambiguity grows on six items; the largest growth, "I need a laptop with a couple gigs of storage and space for
512K of memory." (4,812 to 35,124 readings), also comes from `gig_n2`. One item crosses 100 readings ("This got bust,
…", which had no reading before). Verdict: the local changes do what they were meant to and cost nothing measurable;
`gig_n2` is the one entry whose side effects need a look (it changes first readings and multiplies readings where
"gig" is a unit of storage).

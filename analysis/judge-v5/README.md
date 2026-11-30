# Judge v5 (roadmap O120)

Question: can an LLM judge decide which of two ERG analyses of a sentence is right (A, B, BOTH, NEITHER) about as well as Olga does?

Judge v5 (`scripts/judge_v5.py`) changes what O96 suspected was holding the judge back:

- one sentence per call (v1 to v4 sent batches of 5);
- the model reasons first and ends with `ANSWER: A|B|BOTH|NEITHER` (v1 to v4 allowed no text besides the answer);
- each reading has Kelp's plain-English description and a one-sentence "what they disagree about", written by `kelp/explain.py` from the distinguishing DMRS facts, the tree parts one side lacks, and the grammar's definitions of the differing predicates. The judge also sees the distinguishing facts and those definitions. For the 60 old cases these descriptions were generated here the same way Kelp generates them (`kelp.review` side preparation, `kelp.docs.Lookup` on `data/erg/2025`). For the Kelp items they are the ones Olga saw (`kelp-review.explanations.json`);
- the readings are shown in a seeded random order per run, with no hint of which is gold, ACE or Orca. Kelp's "reading 1/2" wording is rewritten to the run's letters;
- the instructions say to judge as a careful human reader and not to prefer a reading for being simpler or more common;
- three runs per item, each with its own reading order, combined by majority vote (ties go to run 1, as in O96 v4). Model: `claude-opus-5-5` through the `claude -p` command, the same call path `adjudicate.py` uses.

"Plain" is the same judge given only the difference sentence and the two descriptions, without facts or grammar definitions.

Scoring is the same as in `judge_variants.py`. **Exact** means the same verdict as Olga. **Lenient** also counts BOTH against A or B (either direction) as agreement.

## Old cases: Olga's 60 blind verdicts, gold against ACE's first parse

| judge | exact (of 60) | lenient (of 60) |
|---|---|---|
| O96 v1: facts only (current `adjudicate.py`) | 40 | 50 |
| O96 v2: + paraphrases | 45 | 52 |
| O96 v2, rerun | 39 | |
| O96 v3: + paraphrases + ERG docs | 40 | 49 |
| O96 v4: v3, majority of 3 | 42 | 51 |
| v5 full, run 1 | 37 | 50 |
| v5 full, run 2 | 39 | 49 |
| v5 full, run 3 | 39 | 49 |
| **v5 full, majority of 3** | **39** | **49** |
| v5 plain, runs 1 / 2 / 3 | 36 / 37 / 35 | 49 / 50 / 51 |
| v5 plain, majority of 3 | 34 | 49 |

| subset, majority of 3 | cases | O96 v1 exact | v5 full exact | v5 full lenient |
|---|---|---|---|---|
| set 1 (v1 judge had preferred ACE) | 30 | 17 | 14 | 22 |
| set 2 (v1 judge had preferred gold) | 30 | 23 | 25 | 27 |
| without the 3 that Claude decided for Olga | 57 | 37 | 36 | 46 |

Item by item against O96 v1 (exact agreement with Olga):

| | v5 full majority agrees | v5 full majority differs |
|---|---|---|
| **v1 agrees** | 36 | 4 |
| **v1 differs** | 3 | 17 |

Run-to-run stability (three runs each):

| judge | pairs of runs that agree (of 180) | items where all three runs agree (of 60) |
|---|---|---|
| O96 v3 (runs 1 to 3) | 155 | 48 |
| v5 full | 160 | 50 |
| v5 plain | 160 | 50 |

Confusion, v5 full majority (rows: Olga; columns: judge; a = gold, b = ACE):

| Olga \ judge | a | b | both | neither |
|---|---|---|---|---|
| a (gold) | 23 | 6 | 1 | 1 |
| b (ACE) | 3 | 13 | 2 | 1 |
| both | 2 | 5 | 3 | 0 |
| neither | 0 | 0 | 0 | 0 |

**Verdict on the old cases: no change from v1.** v5 and v1 disagree with Olga on almost the same items, and the few items that flip go both ways. The differences among v1 to v5 are smaller than the spread between reruns of a single variant (O96's v2 against its rerun), so none of these variants is shown to be better than another on this set. v5's reasoning makes its runs a little more consistent with each other. It does not bring them closer to Olga. Taking the facts and grammar definitions away (plain) costs a few items, and the two inputs reach the same majority answer on most items, so the descriptions carry most of the signal. Most of the remaining disagreement is on cases Olga called BOTH, where the judge almost always picks a side, and on set 1, which was chosen because an earlier judge had disagreed with gold.

## Kelp items: Olga's Kelp verdicts so far (gold against Orca)

When this was scored, 20 Kelp items had Olga's own verdict: 28 decision lines, with the last line per item counting. Verdicts that a group example passes on to its members are not used.

| judge | exact (of 20) | lenient (of 20) |
|---|---|---|
| v5 full, runs 1 / 2 / 3 | 14 / 13 / 13 | 16 / 15 / 16 |
| **v5 full, majority of 3** | **14** | **17** |
| v5 plain, runs 1 / 2 / 3 | 11 / 11 / 10 | 15 / 14 / 13 |
| v5 plain, majority of 3 | 10 | 14 |

| judge | pairs of runs that agree (of 60) | items where all three runs agree (of 20) |
|---|---|---|
| v5 full | 53 | 17 |
| v5 plain | 52 | 16 |

Confusion, v5 full majority (rows: Olga; columns: judge; a = gold, b = Orca):

| Olga \ judge | a | b | both | neither |
|---|---|---|---|---|
| a (gold) | 8 | 2 | 1 | 1 |
| b (Orca) | 0 | 5 | 1 | 0 |
| both | 0 | 1 | 1 | 0 |
| neither | 0 | 0 | 0 | 0 |

Does the plain explanation suffice? (majority of 3, exact agreement with Olga, same items)

| | Kelp items (20) | old cases (60) |
|---|---|---|
| both full and plain agree with Olga | 10 | 34 |
| only full agrees | 4 | 5 |
| only plain agrees | 0 | 0 |
| neither agrees | 6 | 21 |
| full and plain give the same answer | 15 | 54 |

On Kelp items the judge agrees with Olga about as often as on the old cases. With 20 items, that rate is not measured to better than about ±20 points. When the judge goes against Olga here, it leans toward Orca's reading (it never picked gold against her), but there are too few such items to call this a bias. The descriptions alone are enough for most items. The facts and grammar definitions never turned a right answer wrong and fixed a few, so they are worth keeping. This is the first point where the facts measurably help, but it rests on 9 items across both sets.

## Where the judge and Olga disagree (examples)

- **set1/c27**: "The most popular choice for the non-linearity is the Gaussian." Olga: gold (*Gaussian* as a proper name). The judge picked ACE's common noun in all three runs ("nothing is named Gaussian; it denotes a class of functions").
- **set1/c28**: "i need a new PalmPilot." Olga: BOTH. The judge picked the common-noun reading in all three runs ("the device is not named PalmPilot"). Name against common noun is the most frequent kind of disagreement: c03 (Compaq Presarios), c20 and Kelp `ws212/1000007500030` (SYSTRAN ... United States Department of Defense), and Kelp `ws212/1000007200800` (Federal Reserve Board). The judge has firm views on which analysis of a capitalized word is right. Olga accepts either analysis more often, or prefers the other one.
- **set1/c29**: "I would like to order 399063". Olga: gold (a number modifying an unexpressed noun). The judge chose ACE's bare number as the thing ordered (a product code) in all three runs.
- **set1/c10**: "My laptop is just too heavy to schlep around anymore!" Olga: ACE. The judge chose gold every time, reading *just* as the emphatic "simply" over the whole predication.
- **set1/c22**: "Do you have any left?" Olga: ACE (*left* as a predicative complement of *have*). The judge said BOTH in all three runs, holding that the difference does not change the meaning.
- **set2/d14**: "Thank you." Olga: gold. The judge chose the other reading every time, arguing that an imperative with the addressee doing the thanking gets the roles backwards.
- **Kelp `ecpa/2223208`**: "What brands of cordless phone do you have in stock?" The judge chose the reading where *in stock* is a predicative complement of *have* (Orca's, identical in meaning to ACE's) in all three runs. In Kelp, Olga chose gold (*in stock* modifying the having). On the same pair in the old set (d21, ACE's analysis, which has the same semantics as Orca's), she had chosen ACE. The second overlapping pair, SYSTRAN, got the same verdict from her both times. So on at least one item her own verdicts differ between sessions, and part of the gap to the judge is disagreement a person also has with themselves.
- **Kelp `ws212/1000007201160`**: "Some authors have extended multinomial regression to include feature selection/importance methods such as Random multinomial logit." Olga: gold. The judge said NEITHER in all three runs, because each reading gets one of its two differences right (the scope of *feature*, and *Random* as a name or an adjective).

The full list for each set is in `score.json` under "disagreements (majority vs person)", and every run's reasoning is in `calls-*.jsonl`.

## Cost

| part | calls | USD |
|---|---|---|
| Kelp-style explanations for the 60 old cases | 60 | 1.78 |
| old cases, full, 3 runs | 180 | 4.08 |
| old cases, plain, 3 runs | 180 | 3.73 |
| Kelp items, full, 3 runs | 60 | 1.65 |
| Kelp items, plain, 3 runs | 60 | 1.45 |
| **total** | 540 | **12.69** |

## Conclusion

On the 60 old cases, judge v5 agrees with Olga no better than the current judge (v1). The extra input and the room to reason change neither the overall rate nor which items it gets wrong, and every variant tried so far falls within the run-to-run noise. What remains looks less like missing information and more like differing judgment. That shows on BOTH cases and on name/common-noun choices, where the judge commits to one analysis and Olga does not, or prefers the other. Some of it is also Olga's own variation between sessions (see `ecpa/2223208`). On her Kelp verdicts so far, the judge agrees on roughly 7 items in 10, the same as on the old cases. Its misses lean slightly toward Orca, on too few items to tell. The judge is good enough to triage and to explain its reasons. It does not replace her verdicts. To sharpen the comparison, the most useful next step is more Kelp verdicts and, ideally, a few items Olga judges twice, which would give a ceiling for how well any judge can agree with her.

## Rerunning as Kelp verdicts grow

```
.venv/bin/python scripts/judge_v5.py run --items kelp                 # judges only Kelp items with a verdict and no judgment yet (3 runs)
.venv/bin/python scripts/judge_v5.py run --items kelp --mode plain    # optional: the plain-only comparison
.venv/bin/python scripts/judge_v5.py score                            # rewrites score.json
```

The judge's answers do not depend on Olga's verdict, so a verdict she changes later is picked up by `score` without new calls. Each new Kelp item costs about $0.08 for three full runs.

Files: `old-items.json` (60 old cases as Kelp prepares them: facts, tree notes, grammar definitions, explanation prompt), `old-explanations.json`, `calls-{old,kelp}-{full,plain}.jsonl` (one line per call: reading order, answer, reasoning, cost), `score.json`.

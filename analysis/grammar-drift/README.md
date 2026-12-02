# Grammar drift (roadmap O91)

Steps 1 to 3 (24 November; `run.sh`, `run-map*.sh`, `summary-map.json`, `labels-2020.json`, `compare-2025-2020.json`):
the headline tagger, trained for ERG 2025, run against ERG 2020; a label map between the versions
(`scripts/label_map.py`, `data/label-map/erg-2025-to-2020.json`) and a word-level fallback.

## Step 5: update instead of retrain

Question: when the grammar changes, is a short update of the existing tagger enough, or does it need a full retrain?
Simulated with ERG 2020 as the "new" grammar.

1. Data (`logs/o91-step5/data.sh`, `scripts/drift_update_data.py`): the headline tagger's training, dev and test data
   (`data/encoded-2025-bothall-surface`) replayed under ERG 2020 with the profiles' token feature structures. Lexical
   types ERG 2020 lacks are looked up through the label map and relabeled with the type of the entry replay used;
   rules are not mapped (the map has none). Sentences that do not replay are dropped. Output
   `data/encoded-erg2020-update/` (not in git), with `stats-{train,dev,test}.json` (kept, failures, relabelings).
2. Update (`logs/o91-step5/pipeline.sh`): the headline tagger fine-tuned for one epoch on the kept data, same learning
   rates as the headline recipe (`train_tagger.py --init --init-extend`: labels new to the tagger get output rows).
   `data/models/tagger-erg2020-update1`.
3. Retrain: the headline recipe (DeBERTa-v3 large, 6 epochs, seed 1) from scratch on the same kept data.
   `data/models/tagger-erg2020-retrain`.
4. Evaluation (`logs/o91-step5/eval.sh`, resumable; `scripts/drift_step5_summary.py`): Redwoods dev, raw text, replay
   mode, under ERG 2020, for the untouched, updated and retrained taggers, each with no map and no word fallback, and
   with the type map and the word fallback (step 3). Same meaning = same MRS as the 2025 gold; some gold MRSs may be
   out of ERG 2020's reach, which caps every row alike. Reference row: the untouched tagger on ERG 2025. Seed spread
   on dev: about 26 sentences. Outputs in `step5/`.

Tokens are ACE's ERG 2025 preprocessing throughout (as in step 1).

Data replayed under ERG 2020 (1 December):

| Split | Sentences | Replay under ERG 2020 | Leaves relabeled |
|---|---|---|---|
| train | 590,721 | 354,065 | 26,642 |
| dev | 2,062 | 1,737 | 107 |
| test | 8,004 | 5,985 | 537 |

The silver part loses far more than Redwoods: the silver trees use constructions and entries ERG 2020 lacks more
often. The most frequent relabeling is `p_np_i-nm-no-tm-to_le -> p_np_i-nm-no-tm_le`. The update therefore trains on
60% of the original data; the retrain uses the same 60%, so the comparison between them is fair, but neither has the
data a real treebank update under a new grammar would give (re-parsing the silver text).

Results (Redwoods dev, 2,062 sentences, replay mode, raw text; `step5/summary.json`):

| Tagger | Map + word fallback | Same MRS as gold | Gold among accepted | Any analysis | Replays per sentence |
|---|---|---|---|---|---|
| Headline, on ERG 2025 (reference) | n/a | 1,549 | 1,658 | 1,935 | 173.6 |
| Headline, untouched | no | 1,319 | 1,399 | 1,628 | 146.1 |
| Headline, untouched | yes | 1,420 | 1,509 | 1,771 | 164.0 |
| Updated, 1 epoch | no | 1,377 | 1,456 | 1,724 | 165.1 |
| Updated, 1 epoch | yes | 1,419 | 1,501 | 1,794 | 173.3 |
| Retrained from scratch | no | 1,360 | 1,429 | 1,724 | 162.5 |
| Retrained from scratch | yes | 1,383 | 1,457 | 1,786 | 169.0 |

Verdict (seed spread on dev: about 26 sentences). Without the map, the one-epoch update clearly helps the untouched
tagger, and a full retrain helps less. With the type map and the word fallback, the untouched tagger already does as
well as the updated one on meaning; the update adds a little coverage, near the edge of the spread. The retrain is
worse than the untouched tagger with the map. It sees only the 60% of the training data that replays under ERG 2020,
while the updated tagger keeps what it learned from all of it. So, for a grammar change of this size: map the changed
types and keep the tagger; a short update is optional; a retrain on the replayable subset is not worth its cost.

## Step 4: supertype back-off

Question: when the tagger proposes a lexical type and the word has no entry of it, does it help to try the word's
other entries in order of how close their type is to the proposed one in the type hierarchy (entries under the type
itself first, which is the case of a type the new grammar split into new subtypes, then under its parent, and so on)?
The word fallback of step 3 tries all of the word's entries with the same part of speech in lexicon order.

Run (`logs/o91-step4.sh`, 2 December; outputs in `step4/`): `repair_bench.py --backoff order` (the fallback's entries
reordered) and `--backoff strict` (only the closest group kept), headline tagger, Redwoods dev, replay, raw text,
on ERG 2020 with the type map and on ERG 2025. For a type the new grammar lacks, its supertypes come from the old
grammar through the label map (`scripts/label_map.py` now writes them as `ancestors`;
`data/label-map/erg-2025-to-2020-anc.json`).

| Grammar | Word fallback | Same MRS as gold | Gold among accepted | Any analysis | Replays per sentence |
|---|---|---|---|---|---|
| ERG 2020, type map | same part of speech (step 3) | 1,420 | 1,509 | 1,771 | 164.0 |
| ERG 2020, type map | ordered by supertype | 1,420 | 1,509 | 1,771 | 163.9 |
| ERG 2020, type map | closest supertype only | 1,422 | 1,509 | 1,767 | 165.4 |
| ERG 2025 | same part of speech | 1,549 | 1,658 | 1,935 | 173.6 |
| ERG 2025 | ordered by supertype | 1,550 | 1,659 | 1,936 | 173.5 |
| ERG 2025 | closest supertype only | 1,549 | 1,659 | 1,936 | 174.0 |

Verdict: no change on either grammar; every difference is far inside the seed spread of about 26 sentences. Replay
tries all of a word's fallback entries within the repair budget, so their order rarely decides anything, and the
change from ERG 2020 to 2025 has almost no splits for the back-off to act on (the type map finds 39 renames or merges
and one split). The option stays off. Training the tagger to predict supertypes as well (the plan's other form of
step 4) would only pay off for a grammar change that adds many new subtypes; this pair of versions cannot test it, so
it is not pursued unless such a release appears. Step 6 (a regression test per ERG release) remains.

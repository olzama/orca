# O113 (b): grammar rejections on raw text as negative training evidence

**Question.** Does telling the tagger which of its labels the grammar rejects, on raw text where there is no gold, make its first guesses acceptable more often without making them less often right?

**Why raw text.** O89/O112 used treebank sentences. There, a label the grammar rejects also differs from gold, so cross-entropy already pushes it down, and the unlikelihood term added nothing beyond the seed spread. On raw text, nothing pushes such a label down. A confirmed rejection there is information the tagger has never seen.

## 1. What is saved, and what has to be recomputed

The raw-text parses (`data/rawtext/{wikipedia,gutenberg}/parse-*.jsonl`, `scripts/rawtext.py parse`, headline tagger) keep, per sentence: outcome, number of replays, the costs of the accepted candidates, the chosen derivation's labels (after MaxEnt reranking) and the top-1 probability per word. They do **not** keep the first guess's labels, the top-k distributions or repair traces. Without the first guess the swap test cannot run, so the sentences have to be tagged again.

| Sentences in `data/rawtext` | Wikipedia | Gutenberg |
|---|---|---|
| sampled (`sample.jsonl`) | 50,000 | 50,000 |
| parsed (`parse-*.jsonl`) | 25,110 | 25,094 |
| first guess accepted | 10,002 | 10,341 |
| **accepted after repair** (first guess rejected) | **9,195** | **8,231** |
| replay found nothing (chart or no analysis) | 5,909 | 6,521 |
| never parsed ("fresh": not in the raw1 silver training data) | 24,890 | 24,906 |

## 2. Collecting confirmed rejections (`scripts/rawtext_rejections.py collect`)

For each sentence:

1. Tag it with the headline tagger (`tagger-2025bothsurf-debertav3large`). The first guess F is the top label everywhere.
2. Replay F once. If the grammar accepts it, there is nothing to learn.
3. Run repair with the parser's defaults (budget 600, fanout 8, lexical filter, word fallback) and stop at the first accepted derivation A. Repair is best-first, so A is the accepted label sequence closest to F under the tagger. MaxEnt's choice is not used, because it is often farther from F.
4. For each label where F and A differ (leaf labels, and tree labels before the last word), two swap tests are run, one replay each:
   - **in F:** F with A's label at that word. If the grammar accepts it, that single swap fixes F. Olga's definition is exactly this: label L at word w, in the context of the rest of the derivation, makes replay fail, and swapping L for another label makes it succeed. A label that passes this test is a **confirmed rejection**.
   - **in A:** A with F's label put back. This is O89's culprit test (`culprits.py`), with A in place of gold. A failure means L is rejected in A's context.
   - If no single swap fixes F and three or more labels differ, every pair of swaps is tried in F's context.

The script reuses the parser's own grammar, lexicon and repair objects (`orca_parse.Parser`), so the replays match what the parser does. The output is resumable and can be sharded (`--shard K --shards S`).

## 3. Pilot (CPU, 2 threads, 100 sentences)

Sample: the first 50 Wikipedia and 50 Gutenberg sentences that the earlier raw-text parse repaired (`--pick repaired`). Output: `data/rejections/rawtext/{wikipedia,gutenberg}-repaired.jsonl` and `pilot-summary.json`.

| Sentences | Count |
|---|---|
| first guess now accepted | 1 |
| examined (F rejected, repair found A) | 99 |
| F and A differ in one label | 47 |
| F and A differ in two labels | 24 |
| F and A differ in three labels | 17 |
| F and A differ in four or more labels | 11 |

| Smallest fix of F | Sentences |
|---|---|
| one label (**confirmed single culprit**) | 48 |
| two labels, both needed | 23 |
| three or more labels (no pair of swaps is enough) | 28 |

| Differing labels: kind and test results | Count |
|---|---|
| leaf, rejected in A, fixes F alone | 13 |
| leaf, rejected in A, does not fix F alone | 52 |
| tree, rejected in A, fixes F alone | 35 |
| tree, rejected in A, does not fix F alone | 94 |
| tree, licensed in A | 1 |

| What the 194 culprit labels change | Count |
|---|---|
| tree: node label | 64 |
| tree: attachment and node | 31 |
| tree: attachment | 29 |
| leaf: lexical type | 28 |
| leaf: lexical type and lexical rules | 13 |
| leaf: unary rules (alone or with type or rules) | 21 |
| leaf: lexical rules (alone or with unary rules) | 5 |
| tree: `<none>` (multiword continuation) | 5 |

| Confirmed single culprits (48): tagger probability | Median |
|---|---|
| rejected label (the first guess) | 0.61 |
| label that replays (A's) | 0.33 |

| Time per sentence (busy machine, 2 threads) | Seconds |
|---|---|
| tokens + tagging (DeBERTa-v3-large on CPU) | 6.96 |
| grammar (one replay of F, repair, swap tests) | 0.54 |

**What this means.**

- About half of the rejected first guesses have one label that the grammar rejects in the context of the rest of the guess, and swapping it for the repair's label makes the sentence replay. These are clean negatives, and each comes with a positive (the label that replays). O89's much higher single-culprit share counted "rejected in gold's context", a weaker test (see the next point).
- The "in A" test is almost uninformative here: nearly every label differing between F and A fails when put back into A. Repair changes only what it must, so A has no slack. The strict "in F" test is the one that separates labels.
- In the other half, the failure needs two or more labels changed together, mostly tree labels that jointly encode one bracketing change (one constituent moved shifts several attachment offsets). None of them is a rejection of a single label, so they should not be turned into per-word negatives as they stand (see 4, arm C).
- Tree labels are about three quarters of the culprits. Leaf culprits are mostly lexical-type confusions the grammar can rule out in context. Examples: an intensifying adverb typed as a VP modifier (*financed directly from*, *lies immediately across*), a capitalized adjective typed as a proper noun (*North British Railway*), a plural unknown noun given the regular plural rule instead of the unknown-word plural type (*cafés*), a verb-particle verb that needs a directional PP (*comes out to*), *There is* under `root_strict` instead of `root_informal`.
- The probabilities (table below) show that confirmed culprits are mostly close calls: the label that replays is not far behind the rejected one. That is where a negative term can move the decision.
- On CPU, tagging takes nearly all the time; the grammar side is cheap. The full collection needs a GPU for tagging (see 6).

## 4. Training signal (`scripts/train_tagger.py`, new options)

Raw sentences get no cross-entropy (they have no gold). Only the negative term applies at the confirmed positions. The treebank cross-entropy stays as it is.

| Option | Term at a rejected label L (A's label at that word: G) |
|---|---|
| `--raw-loss unlikelihood` | −log(1 − p(L)), as O89's `--rejections` |
| `--raw-loss pairwise` | softplus(z_L − z_G) = −log p(G) / (p(G) + p(L)): toward the label that replays, leaving the rest of the distribution alone |

Both terms are divided by the words in the batch, so they are on the scale of the per-word cross-entropy, and weighted by `--raw-weight`. `--init MODEL_DIR` continues from a tagger: it reuses that tagger's label vocabulary, encoder and weights. `--raw-rejections FILE` takes the output of `rawtext_rejections.py negatives` (`--strict`: confirmed single culprits only, the default arm). The losses were checked against hand-computed values on dummy logits, and the pilot negatives load with the headline vocabulary (all 194 labels found). No training was run.

Arms. Each arm continues from the headline tagger with the same schedule and seed. The control is needed because continued training alone can move the numbers.

| Arm | Raw-text term |
|---|---|
| 0 control | none (treebank cross-entropy only, same steps and learning rate) |
| A | unlikelihood, confirmed single culprits (`--strict`) |
| B | pairwise, confirmed single culprits (`--strict`) |
| C (later, if A or B helps) | also two-label fixes, as a joint term −log(1 − p(L1)·p(L2)); needs a small extension |

Schedule (to be decided). The treebank has 590,721 training sentences. A full epoch would bury about 17k raw sentences, so a short continuation is proposed instead: about 1/4 epoch, learning rate 5e-6, with the raw sentences oversampled to about 1 in 10 sentences per batch. `train_tagger.py --limit` takes the first N sentences, not a random sample, so a `--sample` and a `--raw-repeat` option would be needed. Both are small additions, not yet written.

## 5. Evaluation

| Set | Measures | Compared against |
|---|---|---|
| Redwoods dev, 2,062 sentences (`orca_parse.py --eval`, `replay_rate.py`) | first guess accepted; accepted within 5 and within 600 replays; same MRS as gold; any analysis (O112's measures) | control arm and headline; seed spread (two seeds of the control) |
| unseen news (`analysis/corpus-modes-unseen`, `corpus_modes.py run/score`) | analysis; same as ACE | control arm and headline |
| hard news (`analysis/corpus-modes-hard`, in the main checkout) | analysis; same as ACE | control arm and headline |
| held-out raw text (fresh sentences not used for negatives) | first guess accepted; replays to first accepted | control arm |

Verdict rule. Better means first-guess acceptance rises beyond the control's seed spread **and** same-MRS-as-gold does not fall. O112's arm was accepted sooner but not more often right, and raw-text negatives must not repeat that.

## 6. GPU step (tomorrow on kesha, or on mortimer if allowed)

Tagging needs the GPU. Replay, repair and the swap tests are single-threaded CPU work, so the collection runs as S shards. Each shard loads its own tagger (about 1.7 GB of GPU memory) and the grammar (about 2 minutes).

```
for k in 0 1 2 3 4 5 6 7; do
  .venv/bin/python scripts/rawtext_rejections.py collect --source wikipedia --pick repaired \
      --device cuda --threads 1 --shard $k --shards 8 &
done; wait          # then gutenberg, then optionally --pick fresh
.venv/bin/python scripts/rawtext_rejections.py summary data/rejections/rawtext/*-repaired-*.jsonl --json ...
.venv/bin/python scripts/rawtext_rejections.py negatives data/rejections/rawtext/*-repaired-*.jsonl --strict \
      --out data/rejections/rawtext/negatives-strict.jsonl
```

| Run | Sentences | Expected confirmed single culprits | Estimated wall time, 8 shards |
|---|---|---|---|
| repaired, both sources | 17,426 | about 8,500 | about 30 min |
| fresh, both sources | 49,796 | about 8,500 (if repaired at the same rate) | about 1–1.5 h |

The time estimates assume 0.54 s of grammar work per repaired sentence (measured), up to about 1.5 s when repair runs out of budget, and negligible tagging on the GPU. Neither has been measured on a GPU machine. Only the confirmed single culprits are used as training negatives.

## Open points

- The schedule (fraction of an epoch, learning rate, oversampling) is a proposal; `--sample` and `--raw-repeat` are not written.
- Arm C (two-label fixes) is designed but not implemented.
- Sentences where replay found nothing (about 12k) have no A. ACE's derivation (`ace-train.jsonl`, where ACE parsed) could serve as the reference instead. This is not implemented.
- The pilot used sentences repaired on 24 November. Only one of them is now accepted at first try, so the earlier outcomes still hold.
- The repaired sentences are in the raw1 silver training data (`encoded-2025-bothall-raw1-surface`). That does not matter for the headline tagger, but it does if the arms later start from a raw1 tagger.

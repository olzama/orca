# O90 step 2: ACE's first reading against its second, out of domain

Question: on text unlike Redwoods, is ACE's first-ranked reading (ERG 2025, MaxEnt model trained on
Redwoods) better than the next reading with a different meaning? Step 1 calibrated the pairwise LLM
judge on Redwoods dev against a person (analysis/judge-check*/, analysis/judge-variants/); this step
applies the same judge (variant v2: DMRS facts plus neutral paraphrases, claude-opus-5-5) to
ACE's first and second meaning on 300 out-of-domain sentences, and to 83 Redwoods dev sentences as a
baseline where the gold tree is known.

## Data and method

- Out of domain: analysis/ace-ranking-ood/nbest30.jsonl (main checkout; 1,500 sentences, ACE 0.9.34,
  erg-2025.dat, 30 best, 6 GB / 60 s). Domains: news (unseen 2025 news, half NYT, half LLM-written
  news), novels (Gutenberg), generated (generation round 3).
- Dev baseline: 100 sentences sampled from data/profiles-2025/dev (ecpa, ws212; seed 90), parsed the
  same way (scripts/ace_nbest.py, 2 workers): dev/nbest30.jsonl.
- Meaning: the multiset of DMRS predicates and links of the normalized MRS (llm_rank.facts on
  compare_mrs.normalized, as in adjudicate.py). Readings with the same multiset count as one meaning.
- "First" is the meaning of ACE's top reading; "second" is the highest-ranked reading whose meaning
  differs. Each pair is shown as the facts the other reading lacks, in random A/B order, with a
  paraphrase of each written by the model from those facts (adjudicate.add_paraphrases). The judge is
  adjudicate.run unchanged (system prompt plus the v2 paraphrase note, batches of 5); it is not told
  which reading is ACE's first.
- Sample: among sentences with at least two meanings, 100 per domain (seed 90).
- Difference categories come from the differing facts, first match wins: word sense (the same lemma
  with a different predicate, which includes a preposition against its `_state` variant, often an
  attachment difference in disguise), word choice (different lemmas, a name against a common noun, a
  number against a year), structural predicate (compound, apposition, coordination and similar
  grammar-internal predicates), modifier attachment (only links differ, and a modifier's ARG1 points
  elsewhere), argument structure (only links differ otherwise), scope or label only.

Script: scripts/ace_ood_judge.py (survey, prepare, run, score, stats, dev-input).

## How many meanings the 30 best hold

All sentences, not only the judged sample (survey-summary.json).

| | news | novels | generated | dev |
|---|---|---|---|---|
| sentences | 500 | 500 | 500 | 100 |
| with readings | 468 | 451 | 490 | 92 |
| with a full 30 readings | 436 | 418 | 364 | 42 |
| distinct meanings in the n best, mean | 23.9 | 21.8 | 20.7 | 14.9 |
| distinct meanings in the n best, median | 26 | 23 | 23 | 16 |
| readings sharing the first meaning, median | 2 | 2 | 1 | 1 |
| with at least 2 meanings | 467 | 448 | 486 | 83 |
| second meaning at rank 2 | 427 | 397 | 435 | 78 |
| second meaning at rank 3 | 32 | 45 | 47 | 3 |
| second meaning at rank 4 or later | 8 | 6 | 4 | 2 |

Where the first and second meaning differ (sentences with at least 2 meanings; primary category):

| category | news | novels | generated | dev |
|---|---|---|---|---|
| word sense | 128 (27%) | 142 (32%) | 172 (35%) | 25 (30%) |
| word choice | 121 (26%) | 131 (29%) | 141 (29%) | 28 (34%) |
| modifier attachment | 123 (26%) | 73 (16%) | 109 (22%) | 16 (19%) |
| structural predicate | 52 (11%) | 61 (14%) | 27 (6%) | 10 (12%) |
| argument structure | 42 (9%) | 39 (9%) | 37 (8%) | 4 (5%) |
| scope or label only | 1 | 2 | 0 | 0 |

The 30 best are almost all different meanings: ACE's list is not padded with spurious variants of one
analysis, so the second meaning nearly always sits right behind the first. Dev sentences are shorter
and hold fewer meanings. The mix of differences is similar everywhere; news has relatively more
attachment ambiguity, the novels more grammar-internal structure (apposition, coordination,
fragments).

## Judge verdicts

| | news | novels | generated | all out of domain | dev |
|---|---|---|---|---|---|
| pairs judged | 100 | 100 | 100 | 300 | 83 |
| first preferred | 52 | 55 | 63 | 170 (57%) | 63 (76%) |
| second preferred | 39 | 28 | 27 | 94 (31%) | 18 (22%) |
| both acceptable | 5 | 5 | 6 | 16 (5%) | 2 (2%) |
| neither | 4 | 12 | 4 | 20 (7%) | 0 |
| first preferred, 95% interval | 42-62% | 45-64% | 53-72% | 51-62% | 66-84% |
| second preferred, 95% interval | 30-49% | 20-37% | 19-36% | 26-37% | 14-32% |
| first preferred, Fisher p vs dev | 0.001 | 0.003 | 0.08 | 0.001 | |
| second preferred, Fisher p vs dev | 0.016 | 0.39 | 0.49 | 0.10 | |

Within news, the human-written (NYT) and LLM-written halves gave the same picture (judge.items ids
carry the source).

By category, pooled (first / second / both / neither):

| category | out of domain | dev |
|---|---|---|
| word sense | 57 / 31 / 5 / 8 | 19 / 6 / 0 / 0 |
| word choice | 45 / 21 / 4 / 4 | 22 / 6 / 0 / 0 |
| modifier attachment | 35 / 23 / 6 / 3 | 10 / 4 / 2 / 0 |
| structural predicate | 20 / 11 / 0 / 3 | 8 / 2 / 0 / 0 |
| argument structure | 12 / 8 / 1 / 2 | 4 / 0 / 0 / 0 |
| scope or label only | 1 / 0 / 0 / 0 | |

### The dev baseline, checked against gold

On dev the gold tree says which meaning is right.

| gold meaning among ACE's 30 best (92 parsed dev sentences) | sentences |
|---|---|
| the first meaning | 78 |
| the second meaning | 3 |
| a lower meaning | 2 |
| not in the 30 best | 9 |

Judge verdicts on the 83 judged dev pairs, by where gold is (when gold is the first meaning, the
judge's "second" rate has a 95% interval of 9-26%):

| gold is | judge: first | judge: second | judge: both | judge: neither |
|---|---|---|---|---|
| the first meaning (69) | 56 | 11 | 2 | 0 |
| the second meaning (3) | 1 | 2 | 0 | 0 |
| neither of the two (11) | 6 | 5 | 0 | 0 |

So on dev, where ACE's first meaning is almost always the gold one, the judge still sides with the
second meaning in a sizable minority of the pairs. Some of these are defensible readings
the treebank did not choose (ws212/1000007202570 "Predictive analytics is taught at the following
institutions:" where the second reading attaches the colon to "institutions"; ws212/1000007400430
"In all, 67,8% of Estonia's population can speak Russian." where "percent" takes the population as
its argument), others are plain judge errors. Either way, a "second preferred" share of this size is
what the judge produces when ACE is right; it is the floor against which the out-of-domain numbers
have to be read, consistent with step 1, where the judge was wrong in roughly a quarter of the cases
in which it preferred the non-gold side.

## What this shows and what it does not

- Out of domain, the judge still prefers ACE's first meaning over its second in every domain, so the
  ranking is not reversed or random on unfamiliar text: the first reading is better more often than
  the next one.
- Its lead over the second meaning shrinks out of domain. The drop in "first preferred" against dev is
  clear for news and novels and borderline for generated sentences. The rise in "second preferred" is
  beyond sampling noise only for news; for novels and generated text it is within what the judge does
  on dev. For the novels, much of the drop goes to "neither": in those sentences both of ACE's top two
  meanings are wrong (Gutenberg prose with archaic idiom, fragments and long coordinations), which a
  pairwise comparison of the first two meanings cannot fix.
- News is where the out-of-domain effect is clearest: more attachment ambiguity and more names, titles
  and idioms ("for sale", "Mar-a-Lago") that Redwoods rarely shows. The excess of "second preferred"
  over the dev floor is a rough estimate of how often MaxEnt ranks the wrong one of the two top
  meanings first on news, and it is modest; for the other two domains it is not distinguishable from
  zero with 100 sentences.
- What it cannot show: (1) whether the first reading is right at all, only whether it beats the next
  meaning; a reading ranked 3rd or lower that is better than both is never seen; (2) the judge's error
  rate out of domain, which was calibrated only on Redwoods dev (60 person-checked cases, plus the
  gold check above), and the paraphrases can mislead it when both readings are odd; (3) small
  differences: with 100 pairs per domain the intervals in the verdict table are wide, and differences
  between domains smaller than about their half-width are not evidence; (4) per-category conclusions, which rest on
  few pairs each.
- The dev baseline uses profiles that may be in the data redwoods.mem was trained on (not checked),
  which would make dev an optimistic baseline for ACE and the out-of-domain gap an upper bound.

## Examples

Verdicts are the judge's. The paraphrases are the model's; "first" is ACE's top meaning.

### News

- news-NYT-2025-human__NYT-2025-human-045/23548 (argument structure; first preferred): "Professors
  suddenly worried about what they could say and teach." First: "say and teach" are coordinated
  inside the clause. Second: "teach" is coordinated with "worried" (professors taught).
- news-Llama70B-2025-llm__Llama70B-2025-llm-069/35525 (modifier attachment; first preferred): "A
  disappointed supporter of Donald Trump is speaking out about the president's latest move, which is
  set to have a major impact on holiday plans for many Americans." First: "for many Americans"
  modifies "plans". Second: it modifies "have (a major impact)".
- news-Qwen32B-2025-llm__Qwen32B-2025-llm-063/32059 (word choice; second preferred): "This week’s
  properties in New York and Connecticut offer a diverse range of homes for sale, from cozy suburban
  dwellings to spacious urban apartments." First: compositional "for" plus the noun "sale". Second:
  the idiom "for sale" (on the market).
- news-NYT-2025-human__NYT-2025-human-045/23572 (modifier attachment; second preferred): "As
  listeners, they slightly outnumber women, too." First: "slightly" modifies "too". Second:
  "slightly" modifies "outnumber".
- news-NYT-2025-human__NYT-2025-human-041/21813 (modifier attachment; neither): "On Dec. 27, Bill
  Gates, the billionaire philanthropist, made a trip to Mar-a-Lago for dinner with Donald J. Trump."
  First: "Mar" is the verb "mar" and "for dinner" modifies the marring. Second: "for dinner" attaches
  to "Lago" inside the name.

### Novels

- gutenberg/430 (modifier attachment; first preferred): "I have seen Sydney men who seemed to me men
  without hearts, as soft and gentle as women in the face of another man's hurt." First: "of another
  man's hurt" attaches to "face" only. Second: "in the face of another man's hurt" modifies "women".
- gutenberg/18604 (word choice; first preferred): "You may say that all the thinkers of influence
  have been writing advice to the Prince." First: common noun "prince". Second: a name "Prince".
- gutenberg/3171 (word sense; second preferred): "In some places the town councils are self-elected;
  in others they are elected by persons paying a specified amount in taxes, or by nobles of a certain
  category; in others, again, they are appointed by the lord of the manor." First: "or by nobles" is
  coordinated with "in taxes", with locative "by" (near the nobles). Second: the two "by" phrases are
  coordinated agents of "elected".
- gutenberg/14313 (word choice; second preferred): "\"I reckon you're pretty near ready,\" he
  observed cheerfully, rubbing his great hairy hands." First: "pretty" modifies "near", which
  modifies "ready". Second: "pretty near" is one degree expression, "almost".
- gutenberg/11438 (structural predicate; neither): "All about her was a wide stretch of green, rising
  and falling from one round height to a lowland where several large ponds spread their black
  waters." First: "one" is a numeral standing for an unnamed thing. Second: "one" is a clock time.

### Generated

- gen-round3/773 (modifier attachment; first preferred): "The species is thought to have diverged
  from its nearest relative about two million years ago." First: the time phrase modifies "diverged".
  Second: it modifies "relative".
- gen-round3/624 (word choice; first preferred): "Kiran is certain to win." First: raising "certain"
  with Kiran as the winner. Second: "to win" is a purpose adjunct.
- gen-round3/1447 (word choice; second preferred): "The flowers growing along the fence were planted
  decades ago by a woman nobody remembers." First: locative "by" (planted beside a woman). Second:
  the passive agent.
- gen-round3/380 (word sense; second preferred): "The decline in the populations of several amphibian
  species living in the wetlands near the coast has prompted scientists to question whether the
  pollution from nearby farms is the only cause." First: "near the coast" modifies the locative
  relation "in the wetlands". Second: it modifies "wetlands".
- gen-round3/1351 (word choice; neither): "When Inés finally opened the door, she found her brother
  sitting on the stairs, his coat still wet from the rain and a suitcase full of his old records
  beside him." First: "brother sitting" is a noun compound. Second: "sitting" is a verb, but "his
  coat" becomes its object.

## Cost

| run | judge calls | cost |
|---|---|---|
| out of domain, 300 pairs (paraphrases and verdicts) | 60 + 60 | $5.10 |
| dev, 83 pairs | 17 + 17 | $1.23 |
| total | | $6.33 |
| (pilot: first 10 out-of-domain pairs, included above) | 2 + 2 | $0.16, projecting $4.80 for 300 (cap $20) |

## Files

- judge/survey.jsonl, dev/survey.jsonl: per sentence, readings, distinct meanings, rank of the second
  meaning, differing facts, category (dev: rank of the gold meaning, 0 = not in the 30 best).
- survey-summary.json: the first two tables.
- judge/items.jsonl, dev/items.jsonl: the pairs as the judge saw them ("first" says where ACE's first
  meaning is), with paraphrases; paraphrases.jsonl, calls.jsonl: raw model calls; score.json:
  verdict per id and the tables above.
- dev/sample.jsonl: the dev sentences. ACE's 30 best for them (20 MB, not in git) are in the main
  checkout at analysis/ace-ranking-ood/dev-nbest30.jsonl, next to nbest30.jsonl.

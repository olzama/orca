# Choosing among lexical entries of the same type (roadmap O122)

When two entries of the predicted lexical type both replay at a position, Orca keeps the first one it tries.
Since 1 December 2026 that order is fixed (irregular forms, then the spelling rules in grammar order), so results
no longer vary between runs, but the choice was arbitrary: for "mating" it took `mat_v1`, where ACE's first reading
has `mate_v2` (both `v_-_unacc_le`).

**The ranking model cannot choose here.** The features of the ERG's model (`redwoods.mem`) name lexical types and
words, never lexical entries, so two analyses that differ only in such an entry get the same score. The one case
found below confirms it: score difference 0.0.

**What was tried.** Treebank frequency: among entries of the same type that fit the same word, try first the one used
most often in the gold derivations of the Redwoods training profiles (86,278 derivations, 27,368 entries;
`train-entry-counts.json`). Ties keep the fixed order.

## Results

Redwoods dev (2,062 sentences, same MRS as gold) and the 1,000 unseen news sentences (same MRS as ACE's first
reading); replay mode, headline tagger on CPU, local ERG, current main.

| | Dev: analysis | Dev: same as gold | News: analysis | News: same as ACE | Seconds per sentence (dev / news) |
|---|---|---|---|---|---|
| Fixed lookup order | 1,935 | 1,549 | 904 | 614 | 0.39 / 0.54 |
| Treebank frequency first | 1,935 | 1,549 | 904 | 615 | 0.39 / 0.54 |

How often the choice arises (from the fixed-order runs, `entry_variants` on each accepted analysis):

| | Dev | News |
|---|---|---|
| Sentences with a same-type alternative that also replays | 0 | 1 |
| ... where the alternative has another MRS | 0 | 1 |
| ... where the ranking model scores the alternative differently | 0 | 0 |
| Sentences with an alternative of another type (word fallback): `be_id_are` / `be_th_cop_are` | 1 | 0 |

- The choice is rare because the ERG separates nearly all same-type entries of one spelling by what they select:
  502 of the lexicon's 43,639 type-and-spelling pairs have more than one entry, mostly verb-particle entries
  (`pick_off_v1`, `pick_out_v1`, `pick_up_v1`), of which only one replays in a given sentence. Truly ambiguous
  cases come from spelling rules that undo a suffix two ways (*mating*: *mate* + *-ing* or *mat* + *-ing*).
- The one news case is "its elaborate mating displays": treebank frequency picks `mate_v2` (6 uses against 0), the
  same as ACE.
- Verdict: no change on dev; one sentence better on news, far inside the seed spread (26 on dev); no time cost.
  Made the default (`orca_parse.py --entry-order treebank`; `--entry-order fixed` restores the lookup order).

Files: `scripts/entry_choice.py` (`counts`, `run`, `summary`), `logs/o122-run.sh`; per-sentence records in
`{dev,news}-{fixed,freq}.json`, totals in `summary.json`.

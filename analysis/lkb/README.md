# LKB-FOS baseline on Redwoods dev (O104)

An LKB-FOS baseline on the 2,062 Redwoods dev items with gold (`data/profiles-2025/dev`) to set beside ACE and Orca. It
measures four things: coverage, whether the first-ranked analysis has the same MRS as gold, whether it matches ACE's
first reading, and seconds per sentence on one core.

## Setup

- **Binary.** LKB-FOS 5.6, the newer release in `data/lkb-fos-latest/x/lkb_fos/lkb.linux_x86_64` (banner: built
  24 Jul 2026). It runs only; nothing in it or in `/home/olga/delphin` is modified.
- **Grammar.** The ERG 2025 release copy, `data/erg/2025-release` (its `lkb/script` loads `redwoods.mem`). LKB loads
  the grammar through `lkb/script`, which lists its lexicon files explicitly. Orca's local entries in `data/erg/2025`
  come in only through `english.tdl`'s `:include "lexicon-orca"`, which LKB does not read. The two `lkb/` directories
  are identical, so loading `data/erg/2025` in LKB would give the release lexicon anyway. Using the release copy says
  so explicitly. The ACE run compared here (`data/ace/dev-ace-1best.jsonl`) uses the release grammar too.
- **Route.** Batch parsing through [incr tsdb()] with `(tsdb:tsdb :process ...)`. `do-parse-tty` is not used: it
  races in the parse-summary thread (`third_party/lkb-report/REPORT.md`). `lkb::*show-parse-p*` is set to nil as well.
  `scripts/lkb_tsdb.py make` writes the dev items into [incr tsdb()] profiles: item relation only, chunks of 100 items,
  fresh i-ids, and the id map in `ids.tsv`. `run` processes them in one LKB process pinned to one core with
  `taskset`. If LKB dies, the chunk is redone item by item and an item that kills LKB is recorded as a crash. `score`
  compares with gold the way `scripts/ace_as_eval.py` does: `compare_mrs.normalized`, then
  `delphin.mrs.is_isomorphic(properties=False)`.
- **Timing.** Wall and CPU seconds of each call to `tsdb::parse-item`, the function [incr tsdb()] calls per item,
  measured inside LKB. This includes MRS extraction but leaves out grammar loading and profile writing.

## Settings

| Setting | Value | Why |
|---|---|---|
| `tsdb::*tsdb-exhaustive-p*` | nil | non-exhaustive: selective unpacking |
| `tsdb::*tsdb-maximal-number-of-analyses*`, `*tsdb-maximal-number-of-results*` | 1 (first pass); 100 (n-best pass) | `parse-item` binds `lkb::*first-only-p*` to this number |
| `lkb::*unpacking-scoring-hook*` | `tsdb::mem-score-configuration` | set by the ERG's `lkb/script` after `tsdb::read-model` of `redwoods.mem`; logged at startup |
| `lkb::*maximum-number-of-edges*`, `tsdb::*tsdb-maximal-number-of-edges*` | 1,000,000 | [incr tsdb()]'s default of 100,000 is reached after a few seconds; at 1,000,000 the 60 s limit binds, as in ACE's first pass |
| time limit per item | 60 s wall (`sb-ext:with-timeout` around `tsdb::parse-item`) | ACE's first pass: 60 s |
| memory | no limit (the binary's 64 GB heap is fixed in its saved runtime options) | ACE's first pass: 6 GB; `--dynamic-space-size` is refused by this binary |
| `lkb::*unpack-edge-allowance*` | 2,000 (LKB default) | limits 1000-best unpacking (see the pilot) |
| `lkb::*show-parse-p*` | nil | the parse-summary race |
| core | 7 (`taskset -c 7`) | one core |

Two workarounds sit inside the run's Lisp file. First, a time limit around `tsdb::parse-item`: [incr tsdb()] has no
time limit of its own. Second, a guard around `tsdb::restore-gc-strategy`: after an item that conses several GB, it
computes a negative `bytes-consed-between-gcs` at the end of a run, and the type error quits LKB before the run is
written. The guard sets the value to 500 MB.

## Is the ranking model applied?

It is applied, but only in part. The checks were run on the pilot items:

- **LKB picks its own top reading.** Twelve pilot items were parsed exhaustively with the model loaded. In each one,
  the first-only reading is the top-scored reading of the exhaustive set by LKB's own scores. So
  `*first-only-p*` with the scoring hook ranks.
- **LKB's scores are not the model's scores.** `scripts/mem_score.py` reimplements the model's features:
  grandparenting 3 with a `^` root marker, lexical types on preterminals, and the lowercased surface form. It
  reproduces ACE's root score in 386 of 411 sampled ACE first-ranked dev derivations, within 0.01. The rest are long
  ws212 sentences. On LKB's own trees it does not reproduce LKB's scores. Recomputing with local features only
  (grandparenting 0) does, to a mean absolute error of 0.08 over 40 trees. In LKB-FOS, selective unpacking scores a
  configuration with `(mem-score-configuration edge daughters)`, which takes no ancestor context, and the model
  read in has no parameters (`*feature-grandparenting* := 3` in the file header is not stored). So every feature
  that needs an ancestor is lost.
- **The lost features change the choice.** In 9 of the 12 items, ACE's reading is in LKB's forest. LKB ranks it below
  its own choice, although under the full model it has the higher score.

The n-best pass works around this. LKB unpacks its 100 best by its own ranking, and `lkb_tsdb.py score --rerank`
picks among them by the full model (`mem_score.py`). That variant is labeled as reranked everywhere. It is not LKB-FOS
out of the box.

## Pilot (100 items, every 20th dev item, one core)

The machine was busy: a load of 10 to 17 on 8 cores. Wall seconds are inflated, so CPU seconds are the better guide
until the full run, which waits for a quiet machine.

| System (same 100 items) | with MRS | same MRS as gold | first = ACE's first (of items both parse) | wall s/sentence (mean / median) | CPU s/sentence (mean / median) |
|---|---|---|---|---|---|
| ACE first-ranked, release grammar (`data/ace/dev-ace-1best.jsonl`) | 98 | 83 | – | – | – |
| LKB first-only, 100,000 edges | 88 | 40 | 40 / 88 | 0.36 / 0.10 | 0.25 / 0.07 |
| LKB first-only, 1,000,000 edges, 60 s (**the setting for the full run**) | 91 | 40 | 40 / 89 | 1.37 / 0.14 | 0.76 / 0.08 |
| LKB 100-best, reranked with the full model | 91 | 66 | 76 / 89 | 1.61 / 0.36 | 0.95 / 0.20 |
| LKB 1000-best, reranked with the full model | 71 | 55 | 64 / 71 | 1.70 / 0.26 | 0.95 / 0.18 |

Reading the table:

- **First-only.** LKB-FOS's first-ranked reading matches gold far less often than ACE's. The gap comes mostly from
  ranking, since LKB has an analysis for nearly as many items. This agrees with the earlier `do-parse-tty` finding,
  where the first reading often differed from ACE's in predicate choice.
- **Edge limit.** Raising it from 100,000 to 1,000,000 gives an analysis for the three items that stopped at the
  lower limit, though none of the three matches gold. It costs time only on those items (half a minute or more each):
  the CPU median barely moves.
- **Reranking.** Reranking LKB's 100 best with the full model closes most of the gap to ACE. The gold reading is
  among the 100 unpacked readings in 80 items.
- **1000-best.** It is worse. LKB's default unpacking allowance of 2,000 edges stops 20 items with no result, which
  is why the full run uses 100.
- **No analysis.** The items with no analysis are mostly ws212 wiki markup lines (`⌊=Grammar¦2=⌋`, `⌊δSYSTRANδ⌋`) and a
  few sentences with words outside the lexicon. LKB has no POS tagger here (`*tagger-application*` points to a TnT
  binary that is not installed), so the ERG's generic entries for unknown words, which ACE reaches through its
  built-in tagger, are out of reach. The tagged pass below gives LKB ACE's tags.

Scratch outputs of the pilot (not kept): `pilot1`, `pilot100`, `pilot1000` under the session scratchpad.

## Full run

`logs/o104-lkb-dev.sh` waits until `logs/o119/quiet.log` has "O119 ALL DONE" and the 1-minute load average is below 2,
polling every 60 s. It then runs two passes, both on one core with the settings above:

1. First-only (LKB-FOS as is): `data/lkb/o104-dev/first/`, scored into **`analysis/lkb/dev-o104.json`**.
2. 100-best by LKB's ranking: `data/lkb/o104-dev/nbest100/`, reranked with the full model and scored into
   `analysis/lkb/dev-o104-nbest100-rerank.json`. In that file, `mrs` and `same MRS` are the reranked choice, and LKB's
   own first reading sits beside it as `mrs (LKB first)` and `same MRS (LKB first)`.

Both files have the shape of `analysis/mrs/*.json`: `{'system', 'records': [{id, same MRS, mrs, ...}]}`. Each record
also has `seconds`, `cpu seconds`, `status` (analysis, no analysis, edge limit, timeout, error, crash), `error`, `same
as ACE first` and `ACE same MRS`. A `summary` holds the counts, mean wall and CPU seconds per sentence, and the
agreement with ACE. `settings` holds the limits. The progress log is `logs/o104/run.log`, and LKB's own log is
`data/lkb/o104-dev/*/lkb.log`.

3. The 100-best pass with tagged input (1 Dec): `data/lkb/o104-dev/nbest100-tagged/`, scored into
   **`analysis/lkb/dev-o104-nbest100-tagged-rerank.json`** (`logs/o104-nbest-tagged.sh`). The first full 100-best run
   crashed on 1,834 items because LKB inherited `DISPLAY` and started its GUI; `lkb_tsdb.py` now drops it, and the
   crashed run is kept as `nbest100-display-crash`.

## Tagged input

LKB-FOS runs the ERG's token mapping (`:chart-mapping` is in its features), but `tsdb::parse-item` never calls a
tagger: each token's `+TNT` comes out empty, so no generic entry for an unknown word can fire. The token-mapping code
takes a token's tags as the optional POS argument of `lkb::create-token-edge-dag`, a flat list `(tag probability)`,
which `parse-item` leaves empty. `lkb_tsdb.py tags --dir D` computes ACE's tokens and tags for every item with
`orca/preprocess.py` (identical to ACE's token chart on dev) and writes `D/tags.lisp`; `run --tags` loads it and
encapsulates `create-token-edge-dag` to pass each token's tag, matched by position (else by form; mismatches go to
`D/tag-mismatches.tsv`). On dev every token matched by position. Nothing in LKB is modified.

| Redwoods dev (2,062), one core, release ERG | With an analysis | Same as gold, 100 best reranked | Gold among the 100 best | s/sentence |
|---|---|---|---|---|
| LKB, no tags | 1,737 | 1,359 | 1,522 | 0.41 |
| LKB, ACE's tags | 1,909 | 1,446 | 1,638 | 0.55 |
| ACE, first reading | 2,048 | 1,766 | – | – |

Tags only add: 172 items gain an analysis and none lose one; 87 become right and none turn wrong. The 144 items still
without an analysis are ws212 wiki markup lines and ecpa items (not inspected one by one); one item hit LKB's limit of
200,000 pending tasks.

## Caveats

- **Time per sentence.** It covers `parse-item` only. The 60 s limit is wall time. A timed-out item counts 60 s and
  has no analysis.
- **Memory.** There is no memory limit. On the three hardest pilot items at 1,000,000 edges, the LKB process peaked
  at 9.8 GB resident, so a few items get more memory than ACE's 6 GB first pass would allow.
- **Limits.** The edge limit of 1,000,000 has no exact counterpart in ACE. In the pilot no item hit it or the 60 s
  limit.
- **Comparison with ACE.** It is against ACE's first pass on the release grammar (`dev-ace-1best.jsonl`). The ACE
  rerun on `data/erg/2025` (O119) adds Orca's local entries, which LKB does not load.
- **Inputs.** They are the profiles' `i-input` strings with whitespace normalized. LKB applies the ERG's REPP from
  `lkb/script`. The wiki markup lines fail in LKB but not in ACE, which points to a difference in active REPP modules
  or root symbols. LKB's `*start-symbol*` is `root_strict root_frag`, while ACE's `parsing-roots` add
  `root_informal`, `root_inffrag`, `root_robust`, `root_robust_frag` and `root_exclam_ques`. This was not checked
  item by item.
- **`mem_score.py`.** It is a reimplementation checked against ACE's scores, not [incr tsdb()] code. On 25 of the 411
  sampled long ws212 derivations it is off by up to 6 points, probably on generic or multiword entries.

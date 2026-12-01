# Replay with Orca's own token chart (O101, 1 December 2026)

`scripts/orca_parse.py --preprocess native` (now the default) builds the token chart with Orca's own preprocessing
(`orca/preprocess.py`, `orca/tokenmap.py`) instead of asking ACE; `--preprocess ace` keeps ACE's chart. The
structures are printed in ACE's feature order, saved once from ACE in `ace-feature-order.json`, so no ACE process
is needed. `--clean-token-mapping` drops ACE's unifier quirk in token mapping.

Runs: Redwoods dev, raw text, replay mode, headline tagger, local ERG, GPU 1 of kesha (`logs/o101-wire*.sh`,
logs in `logs/o101/`). Item-by-item comparison: `dev-replay-compare.json` (`scripts/compare_preprocess_runs.py`).
The per-item run files (`dev-replay-{ace,native,native2,native-clean}.json`, 5.7 MB each) are not in git.

| Token chart | Same MRS as gold | Any analysis | Items differing from the ACE run | Token chart, ms per sentence | Sentences per second |
|---|---|---|---|---|---|
| ACE | 1,549 | 1,935 | – | 25.3 | 5.95 |
| Orca's own | 1,549 | 1,935 | 0 | 14.9 | 7.01 |
| Orca's own, second run | 1,549 | 1,935 | 0 | 14.6 | 7.09 |
| Orca's own, clean token mapping | 1,549 | 1,935 | 0 | 14.6 | 7.90 |

Items compared on outcome, gold match, the chosen MRS and the replayed labels. The machine was shared with other
jobs (load 6 to 11), so whole-run speeds are not comparable with each other or with the quiet-machine headline
(7.9); the token-chart step is the direct measure. ACE's figure includes passing each sentence to a running ACE
process and reading its output.

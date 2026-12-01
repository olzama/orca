#!/bin/bash
# O91 step 5: Redwoods dev, raw text, replay mode, under ERG 2020, for three taggers:
#   headline (untouched, trained for ERG 2025), update1 (fine-tuned one epoch on the replayed data), retrain (from scratch).
# Arms: plain (no label map, no word fallback) and map+fallback (--label-map --map-types, word fallback on).
# Reference: the headline tagger on ERG 2025 (the local grammar) with the same cache.
# Exact = same MRS as the 2025 gold (some gold MRSs may be out of ERG 2020's reach; that ceiling is the same for all).
# Usage: eval.sh cpu   (headline and update1; tags on the CPU while GPU 0 trains)
#        eval.sh all   (everything missing, retrain included; tags on GPU 0)
# Resumable: outputs that exist are skipped. Then scripts/drift_step5_summary.py writes the summary.
cd "$(dirname "$0")/../.."
O=${OUTROOT:-$PWD}/analysis/grammar-drift/step5     # OUTROOT: the checkout that receives the outputs
mkdir -p $O data/bench
G20=data/erg/2020-orca/english.tdl
M=data/label-map/erg-2025-to-2020.json
DEV=data/encoded-2025-bothall-surface/dev.jsonl       # sentence ids and order (its labels are not used)
DEVICE=cpu
NAMES="headline update1"
if [ "$1" = all ]; then DEVICE=cuda; NAMES="headline update1 retrain"; fi
export CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1
model() { case $1 in headline) echo data/models/tagger-2025bothsurf-debertav3large;; update1) echo data/models/tagger-erg2020-update1;;
          retrain) echo data/models/tagger-erg2020-retrain;; esac; }
for n in $NAMES; do
  T=$(model $n); C=data/bench/dev-o91s5-$n.pkl
  [ -f $T/metrics.json ] || { echo "$n: no finished model"; continue; }
  [ -f $C ] || nice .venv/bin/python scripts/repair_bench.py prepare --tagger $T --device $DEVICE --gold $DEV --cache $C > $O/prepare-$n.log 2>&1 || exit 1
  run() { local out=$O/dev-$n-$1.json; shift; [ -f $out ] && return
          nice .venv/bin/python scripts/repair_bench.py run --tagger $T --cache $C --gold-mrs data/profiles-2025/dev "$@" --out $out.tmp > ${out%.json}.log 2>&1 && mv $out.tmp $out; }
  run 2020-plain --grammar $G20 --no-word-fallback
  run 2020-map-fallback --grammar $G20 --label-map $M --map-types
  [ $n = headline ] && run 2025
done
nice .venv/bin/python scripts/drift_step5_summary.py $O > $O/summary.log 2>&1   # run from the checkout root (reads data/encoded-erg2020-update)
echo "eval $1 done $(date)"

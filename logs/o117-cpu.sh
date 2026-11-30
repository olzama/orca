#!/bin/bash
# O117 CPU phase: repair_bench tables on cached DeBERTa-v3 large dev tags with the current defaults
# (lexical filtering, word fallback on): label filter (O86), grammar drift (O91), averaging taggers (ensemble).
cd /mnt/kesha/orca
PY=.venv/bin/python; P=data/profiles-2025/dev; L=logs/o117
B="$PY scripts/repair_bench.py run --cache data/bench/dev-debertav3large-tags.pkl --gold-mrs $P"
T=data/label-filter/erg-2025-gold.json; LF=analysis/label-filter; GD=analysis/grammar-drift
M=data/label-map/erg-2025-to-2020.json; G20=data/erg/2020-orca/english.tdl
run() { local out=$1; shift; [ -s $out ] || nice "$@" --out $out > $L/$(basename $out .json).log 2>&1; echo "$(date +%T) done $out"; }
( run $LF/dev-base-0.001-o117.json $B
  run $LF/dev-filter-0.001-o117.json $B --label-filter $T
  run $LF/dev-base-0.0001-o117.json $B --min-prob 0.0001
  run $LF/dev-filter-0.0001-o117.json $B --label-filter $T --min-prob 0.0001 ) &
( run $GD/dev-2025-o117.json $B
  run $GD/dev-2025-nofallback-o117.json $B --no-word-fallback
  run $GD/dev-2020-o117.json $PY scripts/repair_bench.py run --cache data/bench/dev-debertav3large-tags.pkl --grammar $G20
  run $GD/dev-2020-nofallback-o117.json $PY scripts/repair_bench.py run --cache data/bench/dev-debertav3large-tags.pkl --grammar $G20 --no-word-fallback ) &
( run $GD/dev-2020-maptypes-o117.json $PY scripts/repair_bench.py run --cache data/bench/dev-debertav3large-tags.pkl --grammar $G20 --label-map $M --map-types
  run $GD/dev-2020-maptypes-nofallback-o117.json $PY scripts/repair_bench.py run --cache data/bench/dev-debertav3large-tags.pkl --grammar $G20 --label-map $M --map-types --no-word-fallback
  run $GD/dev-2020-maptypes-fallbackmissing-o117.json $PY scripts/repair_bench.py run --cache data/bench/dev-debertav3large-tags.pkl --grammar $G20 --label-map $M --map-types --word-fallback-missing-only ) &
wait
$PY scripts/label_map_summary.py --ref $GD/dev-2025-o117.json \
  "ERG 2025 (current defaults, word fallback on)=$GD/dev-2025-o117.json" "ERG 2025, no word fallback=$GD/dev-2025-nofallback-o117.json" \
  "ERG 2020=$GD/dev-2020-o117.json" "ERG 2020, no word fallback=$GD/dev-2020-nofallback-o117.json" \
  "ERG 2020, type map=$GD/dev-2020-maptypes-o117.json" "ERG 2020, type map, no word fallback=$GD/dev-2020-maptypes-nofallback-o117.json" \
  "ERG 2020, type map, word fallback for missing types only=$GD/dev-2020-maptypes-fallbackmissing-o117.json" \
  --out $GD/summary-map-o117.json > $L/summary-map.log 2>&1
$PY scripts/grammar_drift_compare.py --a $GD/dev-2025-o117.json --b $GD/dev-2020-o117.json --b-grammar $G20 --labels $GD/labels-2020.json \
  --out $GD/compare-2025-2020-o117.json > $L/drift-compare.log 2>&1
# averaging taggers: same tag caches, current repair and chart
E=data/bench/ens
for c in s1-top5 ens2 ens7; do
  [ -s analysis/ensemble/bench-$c-o117.json ] || OMP_NUM_THREADS=2 $PY scripts/repair_bench.py run --cache $E/$c.pkl --gold-mrs $P --out analysis/ensemble/bench-$c-o117.json > $L/ens-bench-$c.log 2>&1 &
done
wait
for c in s1-top5 ens7; do
  [ -s analysis/ensemble/chart-$c-o117.json ] || $PY scripts/supertag_ace.py --ids all --cache $E/$c.pkl --out analysis/ensemble/chart-$c-o117.json --k 5 --min-prob 0.001 --workers 3 > $L/ens-chart-$c.log 2>&1
done
echo "O117 CPU PHASE DONE $(date)" >> $L/cpu.log

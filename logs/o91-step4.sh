#!/bin/bash
# O91 step 4: supertype back-off. The word fallback's entries ordered by closeness of their type to the proposed one
# in the type hierarchy (--backoff order), or only the closest group (--backoff strict). Headline tagger, Redwoods dev,
# replay, raw text; ERG 2020 with the type map (as step 5's map+fallback row) and ERG 2025 (the default parser).
# Run on mafalda (CPU only; the step 5 cache dev-o91s5-headline.pkl).
cd "$(dirname "$0")/.."
O=analysis/grammar-drift/step4; mkdir -p $O
G20=data/erg/2020-orca/english.tdl; M=data/label-map/erg-2025-to-2020-anc.json
T=data/models/tagger-2025bothsurf-debertav3large; C=data/bench/dev-o91s5-headline.pkl
[ -f $M ] || nice .venv/bin/python scripts/label_map.py --old data/erg/2025/english.tdl --new $G20 --out $M > $O/label-map.log 2>&1 || exit 1
run() { local out=$O/dev-$1.json; shift; [ -f $out ] && return
        nice taskset -c ${CPU:-4} .venv/bin/python scripts/repair_bench.py run --tagger $T --cache $C --gold-mrs data/profiles-2025/dev "$@" --out $out.tmp > ${out%.json}.log 2>&1 && mv $out.tmp $out; }
CPU=4 run 2020-map-fallback --grammar $G20 --label-map $M --map-types &
CPU=5 run 2020-map-order --grammar $G20 --label-map $M --map-types --backoff order &
CPU=6 run 2020-map-strict --grammar $G20 --label-map $M --map-types --backoff strict &
CPU=7 run 2025-fallback &
CPU=8 run 2025-order --backoff order &
CPU=9 run 2025-strict --backoff strict &
wait
echo "step4 done $(date)"

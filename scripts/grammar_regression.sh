#!/bin/bash
# Grammar regression test (roadmap O23, which includes O91 step 6): what changes on Redwoods dev when the grammar
# changes from OLD to NEW, for the grammar itself and for Orca.
#
#   1. Gold replay: every dev gold derivation replayed under each grammar with Orca (no label map), and its MRS
#      compared with the treebank's (scripts/check_treebank_mrs.py).
#   2. ACE: first reading and exhaustive reading count per item under both grammar images, with edges, CPU time and
#      memory (scripts/ambiguity_compare.py): first readings changed (to or from gold), ambiguity growth, items
#      crossing 100 readings, explosions, resource failures.
#   3. Orca: the cached tagger output parsed under each grammar (scripts/repair_bench.py, replay mode, raw text).
#      Under a grammar other than the tagger's own, the tagger's names are mapped (scripts/label_map.py, --map-types;
#      the word fallback is on by default). Wall time and peak memory per run; runs one at a time for clean timing.
#      Why sentences analyzed under OLD fail under NEW: scripts/grammar_drift_compare.py.
#   4. Report (scripts/grammar_regression_report.py): report.json and report.md. If Orca loses more same-MRS-as-gold
#      sentences than the seed spread (26 on dev), the report says that a one-epoch update (O91 step 5) is worth it.
#
# Usage: scripts/grammar_regression.sh NAME OLD_GRAMMAR_DIR NEW_GRAMMAR_DIR
#   e.g. scripts/grammar_regression.sh erg2025release-to-local data/erg/2025-release data/erg/2025
# Env: TAGGER, CACHE (the tagger and its cached dev output), TAGGER_GRAMMAR (the grammar the tagger was trained
#      for, default data/erg/2025), WORKERS (ACE processes, default 6), ORCA_ACE.
# Resumable: finished outputs are skipped. Outputs in analysis/grammar-regression/NAME/ (images in images/, not in git).
set -u
cd "$(dirname "$0")/.."
[ $# -eq 3 ] || { sed -n '2,22p' "$0"; exit 1; }
NAME=$1; OLD=$(realpath "$2"); NEW=$(realpath "$3")
TG=$(realpath "${TAGGER_GRAMMAR:-data/erg/2025}")
T=${TAGGER:-data/models/tagger-2025bothsurf-debertav3large}; C=${CACHE:-data/bench/dev-debertav3large-tags.pkl}
ACE=${ORCA_ACE:-/home/olga/delphin/tools/ACE/ace-0.9.34/ace}
O=analysis/grammar-regression/$NAME; mkdir -p $O/images
PY=".venv/bin/python"
DEV_ENC=data/encoded-2025-bothall-surface/dev.jsonl; DEV_PROF=data/profiles-2025/dev
log() { echo "[$(date +%H:%M)] $*" | tee -a $O/run.log; }
cat > $O/setup.json <<EOF
{"old": "$OLD", "new": "$NEW", "tagger grammar": "$TG", "tagger": "$T", "cache": "$C", "ace": "$ACE",
 "old commit": "$(git -C $OLD log -1 --format='%h %s' -- . 2>/dev/null | head -c 200 | tr '"' "'")",
 "new commit": "$(git -C $NEW log -1 --format='%h %s' -- . 2>/dev/null | head -c 200 | tr '"' "'")",
 "orca commit": "$(git log -1 --format=%h)", "started": "$(date -Iseconds)"}
EOF

# 1. gold replay (one grammar per process)
for g in old new; do
  src=$OLD; [ $g = new ] && src=$NEW
  out=$O/gold-replay-$g.json
  [ -f $out ] || { log "gold replay under $g"; nice $PY scripts/check_treebank_mrs.py --grammar $src/english.tdl \
      --profiles $DEV_PROF --encoded $DEV_ENC --out $out.tmp > $O/gold-replay-$g.log 2>&1 && mv $out.tmp $out; } &
done
wait

# 3. Orca, one run at a time
orca() {
  local g=$1 src=$2 out=$O/orca-$1.json args=()
  [ -f $out ] && return
  if [ "$src" != "$TG" ]; then
    [ -f $O/map-$g.json ] || nice $PY scripts/label_map.py --old $TG/english.tdl --new $src/english.tdl --out $O/map-$g.json > $O/map-$g.log 2>&1 || return 1
    args=(--grammar $src/english.tdl --label-map $O/map-$g.json --map-types)
  fi
  log "Orca under $g"
  /usr/bin/time -f '{"wall seconds": %e, "max RSS KB": %M}' -o $O/orca-$g.time \
    nice $PY scripts/repair_bench.py run --tagger $T --cache $C --gold-mrs $DEV_PROF "${args[@]}" --out $out.tmp \
    > $O/orca-$g.log 2>&1 && mv $out.tmp $out
}
orca old $OLD; orca new $NEW
if [ -f $O/orca-old.json ] && [ -f $O/orca-new.json ]; then
  [ -f $O/labels-new.json ] || nice $PY scripts/grammar_drift.py --tagger-grammar $TG/english.tdl --other $NEW/english.tdl \
      --cache $C --out $O/labels-new.json > $O/labels-new.log 2>&1
  [ -f $O/orca-compare.json ] || nice $PY scripts/grammar_drift_compare.py --a $O/orca-old.json --b $O/orca-new.json \
      --b-grammar $NEW/english.tdl --labels $O/labels-new.json --cache $C --out $O/orca-compare.json > $O/orca-compare.log 2>&1
fi

# 2. ACE images and runs
for g in old new; do
  src=$OLD; [ $g = new ] && src=$NEW
  [ -f $O/images/$g.dat ] || { log "compile ACE image ($g)"; nice $ACE -g $src/ace/config.tdl -G $O/images/$g.dat > $O/images/$g.log 2>&1; } &
done
wait
for g in old new; do
  [ -s $O/images/$g.dat ] || { log "ACE image ($g) did not compile, see $O/images/$g.log"; rm -f $O/images/$g.dat; exit 1; }
done
if [ ! -f $O/ace.done ]; then
  log "ACE first readings and counts"
  # a worker that dies (memory) breaks the pool; the run resumes from the items already written
  for try in 1 2 3; do
    nice $PY scripts/ambiguity_compare.py run --base $O/images/old.dat --new $O/images/new.dat --split dev --build $O \
      --workers ${WORKERS:-4} >> $O/ace-run.log 2>&1 && break
    log "ACE run broke off (try $try), resuming"
  done &&
  nice $PY scripts/ambiguity_compare.py redo --base $O/images/old.dat --new $O/images/new.dat --split dev --build $O \
    --workers 3 >> $O/ace-run.log 2>&1 && touch $O/ace.done
fi
[ -f $O/ace.done ] && $PY scripts/ambiguity_compare.py report --build $O --split dev --out $O/ace-report.json > $O/ace-report.log 2>&1

# 4. report
$PY scripts/grammar_regression_report.py $O && log "done: $O/report.md"

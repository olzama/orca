#!/bin/bash
# O91 step 5: the headline tagger's training data (and its dev/test) replayed under ERG 2020; types ERG 2020 lacks
# relabeled through the label map (scripts/drift_update_data.py).
cd "$(dirname "$0")/../.."
P="data/profiles-2025/train data/profiles-2025/dev data/profiles-2025/test data/profiles-nyt/train data/profiles-nyt/dev data/profiles-nyt/test data/profiles-lit/train data/profiles-lit/dev data/profiles-lit/test"
for s in dev test train; do
  nice .venv/bin/python scripts/drift_update_data.py --grammar data/erg/2020-orca/english.tdl \
    --label-map data/label-map/erg-2025-to-2020.json --encoded data/encoded-2025-bothall-surface/$s.jsonl --profiles $P \
    --out data/encoded-erg2020-update/$s.jsonl --stats data/encoded-erg2020-update/stats-$s.json --workers 6 || exit 1
done
echo "data done $(date)"

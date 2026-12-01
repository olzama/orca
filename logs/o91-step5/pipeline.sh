#!/bin/bash
# O91 step 5, everything after the data (logs/o91-step5/data.sh): on kesha GPU 0 only,
#   1. update: the headline tagger fine-tuned for one epoch on its training data replayed under ERG 2020
#      (vocabulary extended by the relabeled types, new rows start from the old type's row);
#   2. retrain: the headline recipe (DeBERTa-v3 large, 6 epochs, seed 1) from scratch on the same data;
#   then the dev evaluation (eval.sh; CPU; the first two taggers are evaluated while the retrain runs).
# Resumable: a finished step is skipped (model.pt and metrics.json present); training resumes from its checkpoint.
cd "$(dirname "$0")/../.."
# OUTROOT: the checkout that receives logs and analysis outputs (default: this one)
export OUTROOT=${OUTROOT:-$PWD}
L=$OUTROOT/logs/o91-step5; mkdir -p $L
D=data/encoded-erg2020-update
while [ ! -f $D/stats-train.json ]; do sleep 60; done          # data.sh writes this last
export CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1
H=data/models/tagger-2025bothsurf-debertav3large
U=data/models/tagger-erg2020-update1
R=data/models/tagger-erg2020-retrain
if [ ! -f $U/metrics.json ]; then
  nice .venv/bin/python scripts/train_tagger.py --data $D --out $U --init $H --init-extend \
    --init-extend-map data/label-map/erg-2025-to-2020.json --epochs 1 --batch 32 --lr 2e-5 --head-lr 1e-3 --seed 1 \
    --grad-checkpointing --checkpoint-every 2000 --resume > $L/train-update1.log 2>&1 || exit 1
  python3 -c "import json; m=json.load(open('$U/labels.json')); m['forms']='surface'; json.dump(m, open('$U/labels.json','w'))"
fi
(setsid nohup logs/o91-step5/eval.sh cpu > $L/eval-cpu.log 2>&1 < /dev/null &)
if [ ! -f $R/metrics.json ]; then
  nice .venv/bin/python scripts/train_tagger.py --data $D --out $R --encoder microsoft/deberta-v3-large --epochs 6 \
    --batch 32 --lr 2e-5 --head-lr 1e-3 --seed 1 --grad-checkpointing --checkpoint-every 2000 --resume \
    > $L/train-retrain.log 2>&1 || exit 1
  python3 -c "import json; m=json.load(open('$R/labels.json')); m['forms']='surface'; json.dump(m, open('$R/labels.json','w'))"
fi
logs/o91-step5/eval.sh all > $L/eval-all.log 2>&1
echo "pipeline done $(date)"

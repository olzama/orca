#!/bin/bash
# O91 step 5 on mafalda (moved from kesha 1 Dec): update on GPU 0 (resumes from kesha's checkpoint) and
# retrain on GPU 1 in parallel; then the dev evaluation (eval.sh all, tagging on GPU 0).
cd ~/orca
L=logs/o91-step5; mkdir -p $L
D=data/encoded-erg2020-update
H=data/models/tagger-2025bothsurf-debertav3large
U=data/models/tagger-erg2020-update1
R=data/models/tagger-erg2020-retrain
export HF_HUB_OFFLINE=1
(
if [ ! -f $U/metrics.json ]; then
  CUDA_VISIBLE_DEVICES=0 nice -n 19 .venv/bin/python scripts/train_tagger.py --data $D --out $U --init $H --init-extend \
    --init-extend-map data/label-map/erg-2025-to-2020.json --epochs 1 --batch 32 --lr 2e-5 --head-lr 1e-3 --seed 1 \
    --grad-checkpointing --checkpoint-every 2000 --resume >> $L/train-update1.log 2>&1 || exit 1
  .venv/bin/python -c "import json; m=json.load(open('$U/labels.json')); m['forms']='surface'; json.dump(m, open('$U/labels.json','w'))"
fi
echo "update done $(date)"
) &
UP=$!
if [ ! -f $R/metrics.json ]; then
  CUDA_VISIBLE_DEVICES=1 nice -n 19 .venv/bin/python scripts/train_tagger.py --data $D --out $R --encoder microsoft/deberta-v3-large --epochs 6 \
    --batch 32 --lr 2e-5 --head-lr 1e-3 --seed 1 --grad-checkpointing --checkpoint-every 2000 --resume \
    >> $L/train-retrain.log 2>&1 || exit 1
  .venv/bin/python -c "import json; m=json.load(open('$R/labels.json')); m['forms']='surface'; json.dump(m, open('$R/labels.json','w'))"
fi
wait $UP
logs/o91-step5/eval.sh all > $L/eval-all.log 2>&1
echo "pipeline done $(date)"

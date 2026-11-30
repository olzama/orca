#!/bin/bash
# O118 pilot: failure signatures of the tagger's best derivation (control: dev with gold; generated and news ACE failures)
cd /mnt/kesha/orca
export CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1
for s in generated control news; do
  L=""; [ $s = news ] && L="--limit 1500"
  nice .venv/bin/python scripts/mine_failures.py collect --set $s $L --out analysis/unify-failures > logs/unify-failures/$s.log 2>&1
done
.venv/bin/python scripts/mine_failures.py summarize --out analysis/unify-failures > logs/unify-failures/summary.log 2>&1
echo "UNIFY FAILURES DONE $(date)" >> logs/unify-failures/summary.log

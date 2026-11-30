#!/bin/bash
# Headline tagger on the 210 hard-news dev sentences (replay, agreement with ACE): baseline for the clean silver tagger
cd /mnt/kesha/orca; export HF_HUB_OFFLINE=1; O=analysis/corpus-modes-hard
CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/corpus_modes.py run --out $O --mode replay > logs/hard-dev-headline.log 2>&1
.venv/bin/python scripts/corpus_modes.py score --out $O >> logs/hard-dev-headline.log 2>&1
echo "hard-dev-headline done $(date)" >> logs/hard-dev-headline.log

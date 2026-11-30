#!/bin/bash
# Old raw1sel silver tagger on the 210 hard-news dev sentences (none of them in its training): early answer to whether silver helps
cd /mnt/kesha/orca; export HF_HUB_OFFLINE=1; O=analysis/corpus-modes-hard
CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/corpus_modes.py run --out $O --mode replay --tagger data/models/tagger-2025bothraw1selsurf-debertav3large --suffix=-raw1sel > logs/hard-dev-raw1sel.log 2>&1
.venv/bin/python scripts/corpus_modes.py score --out $O --suffix=-raw1sel >> logs/hard-dev-raw1sel.log 2>&1
echo "hard-dev-raw1sel done $(date)" >> logs/hard-dev-raw1sel.log

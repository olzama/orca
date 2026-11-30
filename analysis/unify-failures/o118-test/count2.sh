#!/bin/bash
# usage: count2.sh DAT TSV COL RULE -> per sentence: readings, whether RULE is in the best derivation, id, sentence
while IFS=$'\t' read -r -a f; do
  s="${f[$3]}"
  out=$(printf '%s\n' "$s" | /home/olga/delphin/tools/ACE/ace-0.9.34/ace -g "$1" -1 --timeout=60 --max-chart-megabytes=4000 --max-unpack-megabytes=5000 2>&1)
  n=$(printf '%s' "$out" | grep -oE "NOTE: [0-9]+ readings" | head -1 | grep -oE "[0-9]+")
  u=$(printf '%s' "$out" | grep -c "$4")
  printf '%s\t%s\t%s\t%s\n' "${n:-err}" "$u" "${f[1]}" "$s"
done < "$2"

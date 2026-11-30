#!/bin/bash
# usage: count.sh DAT FILE  -> readings count per sentence (one ACE process per sentence)
while IFS= read -r s; do
  n=$(printf '%s\n' "$s" | /home/olga/delphin/tools/ACE/ace-0.9.34/ace -g "$1" -T --timeout=30 2>&1 | grep -oE "NOTE: [0-9]+ readings|NOTE: ignoring.*|ERROR.*" | head -1)
  printf '%s\t%s\n' "${n:-none}" "$s"
done < "$2"

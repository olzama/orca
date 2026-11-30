#!/bin/bash
# Kill an LKB child of the O104 run that uses no CPU for 5 minutes (exit hangs after a crash); ends with the run.
while kill -0 ${1:-777886} 2>/dev/null; do
  for p in $(pgrep -P ${1:-777886}); do
    t1=$(awk '{print $14+$15}' /proc/$p/stat 2>/dev/null); sleep 300
    t2=$(awk '{print $14+$15}' /proc/$p/stat 2>/dev/null)
    [ -n "$t1" ] && [ "$t1" = "$t2" ] && { kill -9 $p; echo "$(date) killed idle LKB $p" >> logs/o104/run.log; }
  done
  sleep 10
done

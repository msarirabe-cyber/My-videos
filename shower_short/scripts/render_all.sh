#!/bin/bash
# render every take at the check resolution; logs per-take wall time
cd /home/user/My-videos
export RES=${RES:-340x604} OUT=${OUT:-low}
LOG=shower_short/render/${OUT}_times.txt; mkdir -p shower_short/render/$OUT
for t in ${TAKES:-T2 T3 T4 T5 T5b T6 T7 T8 T9 T10}; do
  case $t in T2|T3|T4) S=film.py;; *) S=film2.py;; esac
  t0=$(date +%s)
  /opt/bl/venv/bin/python shower_short/scripts/$S $t render > shower_short/render/${OUT}_$t.log 2>&1
  echo "$t $(( $(date +%s) - t0 ))s exit=$?" >> $LOG
done
echo DONE >> $LOG

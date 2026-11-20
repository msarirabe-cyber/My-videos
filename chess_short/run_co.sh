#!/bin/bash
# check-only (no render) pass: scripted checks every 3rd frame
cd /home/user/chess_work
for spec in "AB:shot_AB.py" "C:shot_C.py" "D:shot_D.py" "E12:shot_E.py E12" "E3:shot_E.py E3" "F1:shot_F.py F1" "F2:shot_F.py F2" "F3:shot_F.py F3" "F4:shot_F.py F4" "G:shot_G.py" "H:shot_H.py" "I1:shot_I.py I1" "I2:shot_I.py I2"; do
  n=${spec%%:*}; cmd=${spec#*:}; set -- $cmd
  if [ -n "$ONLY" ] && ! echo " $ONLY " | grep -q " $n "; then continue; fi
  CHECKONLY=3 /home/user/bvenv/bin/python $1 -- check all $2 > log_co_$n.txt 2>&1
  echo "$n exit $? | $(grep -hE 'CHECK |CHECK_ERROR|Traceback|GROUND_FIX|^CLEAR.* 0\.0 ' log_co_$n.txt | tr '\n' ' ')"
done
echo CO_DONE

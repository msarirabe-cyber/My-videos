cd /home/user/chess_work
P=/home/user/bvenv/bin/python
run(){ n=$1; shift; t0=$(date +%s); $P "$@" > log_chk_$n.txt 2>&1; echo "$n exit $? $(( ($(date +%s)-t0)/60 ))min $(grep -c '^FRAME' log_chk_$n.txt) frames | $(grep -h '^CHECK' log_chk_$n.txt | tr '\n' ' ') $(grep -m1 -E 'Error|Traceback' log_chk_$n.txt)"; }
run AB shot_AB.py -- check
run C shot_C.py -- check
run D shot_D.py -- check
run E12 shot_E.py -- check all E12
run E3 shot_E.py -- check all E3
for p in F1 F2 F3 F4; do run $p shot_F.py -- check all $p; done
run G shot_G.py -- check
run H shot_H.py -- check
run I1 shot_I.py -- check all I1
run I2 shot_I.py -- check all I2
ls full/check/frames | wc -l
echo ALLDONE

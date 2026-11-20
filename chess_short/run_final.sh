cd /home/user/chess_work
P=/home/user/bvenv/bin/python
run(){ n=$1; shift; t0=$(date +%s); $P "$@" > log_fin_$n.txt 2>&1; echo "$n exit $? $(( ($(date +%s)-t0)/60 ))min $(grep -c '^FRAME' log_fin_$n.txt) frames | $(grep -h '^CHECK' log_fin_$n.txt | tr '\n' ' ') $(grep -m1 -E 'Error|Traceback' log_fin_$n.txt)"; }
run AB shot_AB.py -- final
run C shot_C.py -- final
run D shot_D.py -- final
run E12 shot_E.py -- final all E12
run E3 shot_E.py -- final all E3
for p in F1 F2 F3 F4; do run $p shot_F.py -- final all $p; done
run G shot_G.py -- final
run H shot_H.py -- final
run I1 shot_I.py -- final all I1
run I2 shot_I.py -- final all I2
ls full/final/frames | wc -l
echo ALLDONE

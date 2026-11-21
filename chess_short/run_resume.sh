cd /home/user/chess_work
P=/home/user/bvenv/bin/python
run(){ n=$1; shift; t0=$(date +%s); $P "$@" > log_fin_$n.txt 2>&1; echo "$n exit $? $(( ($(date +%s)-t0)/60 ))min $(grep -c '^FRAME' log_fin_$n.txt) frames | $(grep -h '^CHECK' log_fin_$n.txt | tr '\n' ' ') $(grep -m1 -E 'Error|Traceback' log_fin_$n.txt)"; }
run H shot_H.py -- final
run I1 shot_I.py -- final all I1
run I2 shot_I.py -- final all I2
ls full/final/frames | wc -l
echo ALLDONE

cd /home/user/franz_work
for s in EF GH I JK; do
  t0=$(date +%s); /home/user/bvenv/bin/python shot_$s.py -- final > log_final_$s.txt 2>&1
  echo "$s exit $? $(( ($(date +%s)-t0)/60 )) min $(grep -h AVG_FRAME log_final_$s.txt | tr '\n' ' ')" >> final_times.txt
done
echo DONE >> final_times.txt

#!/bin/bash
# sequential check renders (one at a time, no wait loops)
cd /home/user/franz_work
del() { for f in $(seq $1 $2); do rm -f full/check/frames/$(printf %04d $f).png; done; }
/home/user/bvenv/bin/python shot_JK.py -- check 1128,1136,1144,1150,1160 > log_JK_t.txt 2>&1; echo "Ktest $(grep CHECK log_JK_t.txt)"
del 302 490; rm -f full/check/data/C.json full/check/data/D.json
/home/user/bvenv/bin/python shot_CD.py -- check > log_CD3.txt 2>&1; echo "CD $(grep CHECK log_CD3.txt)"
del 717 850; rm -f full/check/data/G1.json full/check/data/G2.json full/check/data/H.json
/home/user/bvenv/bin/python shot_GH.py -- check > log_GH3.txt 2>&1; echo "GH $(grep CHECK log_GH3.txt)"
del 851 1000; rm -f full/check/data/I*.json
/home/user/bvenv/bin/python shot_I.py -- check > log_I2.txt 2>&1; echo "I $(grep CHECK log_I2.txt)"
del 1001 1220; rm -f full/check/data/J*.json full/check/data/K.json
/home/user/bvenv/bin/python shot_JK.py -- check > log_JK2.txt 2>&1; echo "JK $(grep CHECK log_JK2.txt)"
ls full/check/frames | wc -l
grep -h FAIL log_CD3.txt log_GH3.txt log_I2.txt log_JK2.txt | head -20

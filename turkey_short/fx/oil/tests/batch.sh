#!/bin/bash
# Renders every test still (720x1280) and 2 s clip (360x640). Logs times to tests/render_times.txt
cd "$(dirname "$0")"
PY=~/bpyenv/bin/python
log=render_times.txt; : > $log
run() { local t0=$(date +%s); env "$@" $PY ${SCRIPT} > /tmp/batch_last.log 2>&1; echo "$* : $(( $(date +%s)-t0 )) s  $(grep -c rror /tmp/batch_last.log) errors" >> $log; }
SCRIPT=test_frost.py; run MODE=still SAMPLES=32
SCRIPT=test_oil.py;   run MODE=boil STILL=24,45 SAMPLES=32 FROST=1
SCRIPT=test_oil.py;   run MODE=overflow STILL=66,80 SAMPLES=32 FROST=1
SCRIPT=test_oil.py;   run MODE=steam STILL=34 SAMPLES=32 FROST=1
SCRIPT=test_oil.py;   run MODE=boil SAMPLES=12 FROST=1
SCRIPT=test_oil.py;   run MODE=overflow SAMPLES=12 FROST=1
SCRIPT=test_oil.py;   run MODE=steam SAMPLES=12 FROST=1
SCRIPT=test_frost.py; run MODE=mp4 SAMPLES=12
echo ALLDONE >> $log

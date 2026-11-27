#!/bin/bash
# run the every-frame scan on all blocks (2 at a time), logs in work/scan_*.log
cd "$(dirname "$0")/.."
P=~/bvenv/bin/python
run(){ $P scripts/scan.py -- $1 $2 $3 > work/scan_$1_$2_$3.log 2>&1; grep -E "SUMMARY|FIT|Traceback|Error" work/scan_$1_$2_$3.log; }
run room 1 110 & run office 111 252 & wait
run room 253 273 & run lot 274 429 & wait
run house 430 511 & run arrest 512 588 & wait

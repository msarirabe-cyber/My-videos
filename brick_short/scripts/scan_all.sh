#!/bin/bash
cd "$(dirname "$0")"
for s in ${SHOTS:-1 2 3 4 5 6 7}; do
  /opt/bpyenv/bin/python scan.py -- $s ../work/scan > ../work/log_scan_$s.txt 2>&1
  grep -E "^SCAN|^INTENDED|Error" ../work/log_scan_$s.txt
done

#!/bin/bash
# full render of every shot (PS1 internal 270x480 -> 540x960 frames)
cd "$(dirname "$0")"
for s in 1 2 3 4; do /root/bpyenv/bin/python shot$s.py -- final > /tmp/claude-0/x/log_shot$s.txt 2>&1; echo "shot $s done $(date +%T)"; done
for s in 5 6; do /root/bpyenv/bin/python shot56.py -- $s final > /tmp/claude-0/x/log_shot$s.txt 2>&1; echo "shot $s done $(date +%T)"; done

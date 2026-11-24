#!/bin/bash
# run a bpy script: run.sh script.py args...
s=$1; shift
cd /home/user/My-videos/posted_short/work && /root/bvenv/bin/python -c "import sys,runpy;sys.argv=['$s','--']+sys.argv[1:];runpy.run_path('$s',run_name='__main__')" "$@" 2>&1 | grep -v "^Warning\|^Info\|^WARNING\|^Fra:\|^read_" 

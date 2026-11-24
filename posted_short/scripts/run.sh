#!/bin/bash
s=$1; shift
cd /home/user/My-videos/posted_short/scripts && /root/bvenv/bin/python -c "import sys,runpy;sys.path.insert(0,'.');sys.argv=['$s','--']+sys.argv[1:];runpy.run_path('$s',run_name='__main__')" "$@" 2>&1 | grep -v "^Warning\|^Info\|INFO\|^WARNING\|^Fra:\|^read_\|^Blender create\|^Saved\|^Time\|^$"

import sys,re
src=open("/home/user/My-videos/shower_short/scripts/walk_tests.py").read()
src=src.replace("s.frame_start=1; s.frame_end=n","s.frame_start=int(sys.argv[1]); s.frame_end=n")
exec(compile(src,"walk_tests","exec"))

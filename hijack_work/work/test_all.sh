cd /home/user/My-videos/hijack_work
P=/root/bvenv/bin/python
$P -I scripts/feed_scifi.py > work/log_scifi.txt 2>&1
$P -I scripts/mask_scene.py -- FG feed 580 900 > work/log_fgfeed.txt 2>&1
python3 scripts/feed_compose.py tvB; python3 scripts/feed_compose.py tvM
$P -I scripts/mask_scene.py -- C vert 193 298 200,240,270,295 > work/log_t_mc.txt 2>&1
$P -I scripts/mask_scene.py -- FG vert 586 859 600,670,700,740,770,800,830,850 > work/log_t_mfg.txt 2>&1
$P -I scripts/shot_roomB.py -- list 455,480,505,520,545,560,580,790,870,900,920,940 30 6 work/test/B_ > work/log_t_b.txt 2>&1
$P -I scripts/shot_office.py -- list 945,965,985,1040,1080,1100,1120,1150 30 6 work/test/O_ > work/log_t_o.txt 2>&1
$P -I scripts/shot_control.py -- list 992,1015,1036 30 6 work/test/J_ > work/log_t_j.txt 2>&1
$P -I scripts/shot_city.py -- list 1160,1190,1210,1235,1258 30 6 work/test/L_ > work/log_t_l.txt 2>&1
$P -I scripts/shot_phone.py -- list 1262,1290,1320,1360,1400,1420,1450,1500 30 6 work/test/M_ > work/log_t_m.txt 2>&1
$P -I scripts/shot_roomA.py -- list 40,50,60,300,320,345,370,400,420,440 30 6 work/test/A_ > work/log_t_a.txt 2>&1
echo ALLDONE > work/test_done.txt

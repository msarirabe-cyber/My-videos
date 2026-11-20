import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import chars as CH; import walk as WK; from rig import upd
reset(); t=time.time()
src = WK.load_source("mr", "mixamo.com")
src.root.location.x = 3
al = CH.make_alice(); upd()
tab = WK.make_table(src, al, 24)
print("table secs", time.time()-t)
for i,pose in enumerate(tab):
    WK.key_pose(al, 1, pose); upd()
    lf = al.arm.matrix_world @ al.bones["LeftFoot"].head; rf = al.arm.matrix_world @ al.bones["RightFoot"].head
    lt = al.arm.matrix_world @ al.bones["LeftToeBase"].head
    print(i, "L", tuple(round(v,3) for v in lf), "R", tuple(round(v,3) for v in rf), "Ltoe z", round(lt.z,3))
import pickle
pickle.dump([{b:(tuple(q),tuple(l)) for b,(q,l) in p.items()} for p in tab], open("build/walk_alice.pkl","wb"))

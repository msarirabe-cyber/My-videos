import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
want = ["s18","s19","s20"]
W = build(want)
for n in want: SHOTS[n](W)
SEG = [("LeftUpLeg","LeftLeg",.07),("LeftLeg","LeftFoot",.055),("LeftFoot","LeftToeBase",.07),("RightUpLeg","RightLeg",.07),("RightLeg","RightFoot",.055),("RightFoot","RightToeBase",.05),
       ("Hips","Spine2",.2),("Spine2","Neck",.17),("LeftArm","LeftForeArm",.05),("RightArm","RightForeArm",.05),("LeftForeArm","LeftHand",.04),("RightForeArm","RightHand",.04)]
def segs(c):
    mw = c.arm.matrix_world; out = []
    for a, b, r in SEG:
        if a in c.bones and b in c.bones: out.append((a, mw @ c.bones[a].head, mw @ c.bones[b].head, r))
    return out
def segdist(p1, q1, p2, q2):
    import numpy as np
    return mocap._seg_dist(np.array(p1), np.array(q1), np.array(p2), np.array(q2))
j, c1, c2 = W["J_arrest"], W["Cop1"], W["Cop2"]
c1b = W["Cop1b"]
for f in range(fr("s18")[0], fr("s20")[1] + 1, 6):
    bpy.context.scene.frame_set(f); sj = segs(j)
    for name, c in (("cop1", c1) if f <= fr("s19")[1] else ("cop1b", c1b), ("cop2", c2)):
        worst = (0, None)
        for n1, a1, b1, r1 in segs(c):
            for n2, a2, b2, r2 in sj:
                pen = r1 + r2 - segdist(a1, b1, a2, b2)
                if pen > worst[0]: worst = (round(pen * 100, 1), f"{n1}/{n2}")
        if worst[1]: print("F", f, name, worst)

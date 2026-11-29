"""How much do the 10.2 Limit Rotation constraints change real mocap? (should be ~0 on good motion)
~/bpyenv/bin/python test_limits.py -- in.blend clip1,clip2,..."""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import mocap, posefix, limits
rig = bpy.data.objects["OldWoman.rig"]
rep = limits.add(rig)
print("LIMITS", json.dumps(rep)[:1500])
sc = bpy.context.scene
cons = [c for pb in rig.pose.bones for c in pb.constraints if c.type == 'LIMIT_ROTATION']


def snap():
    out = {}
    for pb in rig.pose.bones:
        if pb.constraints:
            m = pb.matrix if pb.parent is None else pb.parent.matrix.inverted() @ pb.matrix
            out[pb.name] = m.to_quaternion()
    return out


for clip in a[1].split(","):
    seq = mocap.Sequence(fps=30); seq.add(clip, end=12.0)
    res = posefix.apply_clean(rig, seq, name="t_" + clip)
    worst = {}
    for f in range(res.frames[0], res.frames[1] + 1, 2):
        for c in cons: c.mute = True
        sc.frame_set(f); A = snap()
        for c in cons: c.mute = False
        sc.frame_set(f); B = snap()
        for n in A:
            d = math.degrees(A[n].rotation_difference(B[n]).angle); d = min(d, 360 - d)
            if d > worst.get(n, (0, 0))[0]:
                worst[n] = (round(d, 1), f)
    bad = {k: v for k, v in sorted(worst.items(), key=lambda kv: -kv[1][0]) if v[0] > 2.0}
    print("CLAMP", clip, json.dumps(bad))

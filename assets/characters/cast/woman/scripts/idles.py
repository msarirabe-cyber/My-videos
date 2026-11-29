"""woman__idle_stand and woman__idle_sit (CLAUDE 10.3 / 10.12 A): calm, alive, never frozen, never fidgety.
idle_stand: CMU 113_21 'Standing Still' (calm standing, breathing, small weight shifts + head settles), 10 s,
            extra-calm smoothing on the upper body, blinks every 2-6 s (eased, 4 frames).
idle_sit  : CMU 111_09 'Get up from chair' - only its calm seated first 1.6 s, played slowed (0.6x) forward /
            backward / forward (a ping-pong of real seated mocap, ~8 s), on a fitted chair; blinks.
~/bpyenv/bin/python idles.py -- <woman.blend in> <woman.blend out>"""
import bpy, sys, os, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import common, mocap, pipeline, libtools, limits, expressions as X

a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
rig = common.rig()
pipeline.install()
T = limits.table(rig)
out = {}


def blinks(f0, f1, seed):
    rnd = random.Random(seed)
    f = f0 + rnd.randint(20, 60)
    X.key(rig, {}, f0)
    while f < f1 - 8:
        X.blink(rig, f)
        f += rnd.randint(60, 180)          # every 2-6 s
    X.key(rig, {}, f1)


def finish(name, res, r, obstacles=()):
    act = rig.animation_data.action
    act["prop_boxes"] = json.dumps({o.name: [round(x, 3) for x in o.location] + [round(x, 3) for x in o.dimensions]
                                    for o in obstacles if o.type == 'MESH'})
    act.use_fake_user = True
    out[name] = r


# ---------------- standing idle
seq = mocap.Sequence(fps=30); seq.add("idle_still", start=0.5, end=10.5)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name="woman__idle_stand")
r = {}
libtools.smooth_action(rig.animation_data.action, 2.0, skip={"Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg",
                                                            "RightLeg", "LeftFoot", "RightFoot"})
pipeline.process(rig, res, "woman__idle_stand", r, lying=False, obstacles=[], T=T)
blinks(*res.frames, seed=3)
finish("woman__idle_stand", res, r)
rig.animation_data.action = None

# ---------------- seated idle: ping-pong of the calm seated start of 111_09
src = os.path.join(common.ROOT, "mocap", "clips", "get_up_from_chair.bvh")
lines = open(src).read().splitlines()
m = next(i for i, l in enumerate(lines) if l.strip().startswith("Frame Time"))
ft = float(lines[m].split()[-1])
frames = [l for l in lines[m + 1:] if l.strip()]
seg = frames[1:1 + int(1.6 / ft)]
pp = seg + seg[::-1][1:] + seg[1:]
os.makedirs("/tmp/claude-0", exist_ok=True)
pth = "/tmp/claude-0/idle_sit_pingpong.bvh"
hdr = lines[:m + 1]
hdr = [l if not l.startswith("Frames:") else f"Frames: {len(pp) + 1}" for l in hdr]
open(pth, "w").write("\n".join(hdr + [frames[0]] + pp) + "\n")
seq = mocap.Sequence(fps=30); seq.add(pth, speed=0.6)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name="woman__idle_sit")
_sf = mocap._seated_frames
mocap._seated_frames = lambda T_, P_, H_: np.arange(len(P_))
chair = mocap.fit_chair(rig, res)
mocap._seated_frames = _sf
mocap.fix_hands(rig, res, chair)
r = {}
libtools.smooth_action(rig.animation_data.action, 2.0, skip={"Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg",
                                                            "RightLeg", "LeftFoot", "RightFoot"})
pipeline.process(rig, res, "woman__idle_sit", r, lying=False, obstacles=chair, T=T)
blinks(*res.frames, seed=5)
finish("woman__idle_sit", res, r, chair)
for o in chair:
    bpy.data.objects.remove(o)
for c in [c for c in bpy.data.collections if c.name.startswith("Chair")]:
    bpy.data.collections.remove(c)
rig.animation_data.action = bpy.data.actions["woman__idle_stand"]
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
json.dump(out, open(a[1].replace(".blend", "_idles.json"), "w"), indent=1)
for k, v in out.items():
    print("IDLE", k, "fails", v.get("fails"), v.get("check"), v.get("slide_cm"))

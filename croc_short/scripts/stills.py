"""croc_short checkpoint 1: stills of the kid, mom, croc and the river set.
usage: python stills.py -- OUTDIR"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import c_set as S
from mathutils import Vector
import numpy as np
from common import upright

out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)
sc = S.reset(res=(540, 960), samples=24)
S.build_set()

# characters on the dry bank
kid, kid_m = S.load_toddler(height=0.82, at=(0.0, 3.0, 0.0))
mom, mom_objs = S.load_mom("casual")
croc, croc_m, big = S.load_gator(length=4.6, at=(0, 0, 0))

def idle(arm, at, heading, clip="idle_still", t0=1.0):
    seq = mocap.Sequence(fps=30); seq.add(clip, start=t0, end=t0 + 3)
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading)
    try: upright(arm, bones=[b.name for b in arm.pose.bones if any(k in b.name.lower() for k in ("spine", "neck", "head"))])
    except Exception as e: print("upright", e)
    return res
mocap = S.mocap
idle(kid, (0.0, 3.0), 0)
idle(mom, (1.2, 3.4), 20)

# croc: put it in the shallows, mouth open (frame of BigMouth with the widest jaw)
croc.animation_data.action = big
jaw = croc.pose.bones.get('ago')
best, bf = -1, 1
for f in range(1, 137, 2):
    sc.frame_set(f)
    a = jaw.matrix.to_quaternion().angle if jaw else 0
    q = (jaw.matrix_basis.to_quaternion().angle) if jaw else 0
    if q > best: best, bf = q, f
print("widest jaw frame", bf, best)
FRAME = 30
croc.animation_data.action = big
big_off = bf - FRAME   # play the big-mouth frame at FRAME
for fc in big.fcurves:
    for k in fc.keyframe_points:
        k.co.x -= big_off; k.handle_left.x -= big_off; k.handle_right.x -= big_off
sc.frame_set(FRAME)
# rest it on the mud: lowest point at the bank height there
bpy.context.view_layer.update()
lo, hi = S.mocap_bounds(croc_m)
croc.location.x += -2.6 - (lo[0] + hi[0]) / 2
croc.location.y += 0.6 - (lo[1] + hi[1]) / 2
croc.location.z += (-0.12) - lo[2] + 0.02
bpy.context.view_layer.update()

cam = S.camera((0, -3, 1.2), (0, 3, 0.6), 35)
S.rim_light((0.6, 3.2, 1.0), from_dir=(0.2, 1, 0.7), power=900)

BASE = None
def shot(name, loc, tgt, lens, hide=()):
    global BASE
    if os.environ.get('ONLY') and not name.startswith(tuple(os.environ['ONLY'].split(','))): return
    if BASE is None: BASE = {o.name: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        o.hide_render = BASE.get(o.name, False)
    for o in hide:
        o.hide_render = True
    S.aim(cam, Vector(loc), Vector(tgt), lens)
    sc.render.filepath = os.path.join(out, name + ".png")
    sc.frame_set(FRAME)
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)

kc = Vector((0, 3.0, 0.42)); mc = Vector((1.2, 3.4, 0.85))
crocs = [croc] + croc_m
moms = [mom] + [o for o in mom_objs]
kids = [kid] + kid_m
lo, hi = S.mocap_bounds(croc_m); cc = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
only = lambda keep: [o for o in kids + moms + crocs if o not in keep]
shot("kid_front", kc + Vector((0, -1.9, 0.1)), kc, 40, only(kids))
shot("kid_side", kc + Vector((1.9, 0, 0.1)), kc, 40, only(kids))
shot("kid_back", kc + Vector((0, 1.9, 0.2)), kc, 40, only(kids))
shot("mom_front", mc + Vector((0, -3.4, 0.0)), mc, 40, only(moms))
shot("mom_side", mc + Vector((3.4, 0, 0.0)), mc, 40, only(moms))
shot("mom_back", mc + Vector((0, 3.4, 0.2)), mc, 40, only(moms))
shot("croc_side", cc + Vector((0, -5.5, 1.2)), cc, 35, only(crocs))
shot("croc_mouth", cc + Vector((3.6, -2.0, 0.8)), cc + Vector((1.5, 0, 0.15)), 30, only(crocs))
shot("set_wide", Vector((3.5, -4.5, 2.4)), Vector((-0.6, 2.2, 0.5)), 24)
sys.stdout.flush(); os._exit(0)

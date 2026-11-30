"""hands.png for lead_man: relaxed, fist, pointing, cup grip, handle grip, handshake with the copcar Officer
(assets/characters/mh_cast, owner OK'd cast member). Body poses = CMU mocap frames; fingers = poses / auto-grip.
~/bpyenv/bin/python hands_lead.py -- <lead_man.blend> <outdir> [spp] [threads]"""
import bpy, bmesh, sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 32
threads = int(a[3]) if len(a) > 3 else 0
bpy.ops.wm.open_mainfile(filepath=src)
import lead, pose_util, look_common, grip, mocap
from mathutils import Vector, Matrix
os.makedirs(outd, exist_ok=True)
T = os.path.join(outd, "_tmp"); os.makedirs(T, exist_ok=True)
R = lead.rig()
sc = bpy.context.scene
look_common.studio(sc, spp, 720, 720)
if threads:
    sc.render.threads_mode = 'FIXED'; sc.render.threads = threads
lead.set_outfit(R, "hoodie")


def W(pb, tail=False):
    return R.matrix_world @ (pb.tail if tail else pb.head)


def pose_clip(clip, t0, t1, frame, rig=None, at=(0, 0), heading=0):
    rig = rig or R
    seq = mocap.Sequence(fps=30); seq.add(clip, start=t0, end=t1)
    res = mocap.apply(rig, seq, start_frame=1, at=at, heading=heading)
    pose_util.upright(rig, act=rig.animation_data.action)
    if rig == R:
        lead.strip_bones(R, lead.FACE_BONES | lead.FINGER_BONES | {"LeftHand", "RightHand"})
        for w_ in ("LeftHand", "RightHand"):          # neutral wrists, as in the library
            R.pose.bones[w_].rotation_quaternion = (1, 0, 0, 0)
    sc.frame_set(frame)
    return res


def palm(side, rig=None):
    """palm centre, palm normal (out of the palm), finger direction, knuckle line (index -> pinky)"""
    rig = rig or R
    P = rig.pose.bones
    h = rig.matrix_world @ P[f"{side}Hand"].head
    i1 = rig.matrix_world @ P[f"{side}HandIndex1"].head
    m1 = rig.matrix_world @ P[f"{side}HandMiddle1"].head
    p1 = rig.matrix_world @ P[f"{side}HandPinky1"].head
    x = (rig.matrix_world.to_3x3() @ P[f"{side}Hand"].matrix.to_3x3()).col[0].normalized()
    n = -x if side == "Right" else x            # MakeHuman: palm = -X (right) / +X (left) of the hand bone
    c = h + (m1 - h) * 0.55
    return c, n, (m1 - h).normalized(), (p1 - i1).normalized()


def material(name, rgb, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m


def lathe(name, prof, axis_c, axis_d, mat, seg=48):
    """surface of revolution (prof = [(r, h)]) centred at axis_c along axis_d"""
    bm = bmesh.new()
    rings = []
    for r, hgt in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), hgt))
                      for k in range(seg)])
    for A, B in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bm.faces.new(rings[-1]); bm.faces.new(list(reversed(rings[0])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    rot = Vector(axis_d).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    o.matrix_world = Matrix.Translation(axis_c) @ rot
    return o


def hand_cam(side, path, back=0.32, from_dir=None, lens=60, extra=None):
    c, n, d, k = palm(side)
    back *= 1.5; lens = 50
    tgt = (c + d * 0.035) if extra is None else (c + extra) / 2
    v = (from_dir if from_dir is not None else (n * 0.4 + Vector((0, -1, 0.3)))).normalized()
    look_common.cam(sc, tgt + v * back, tgt, lens)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def fit_on_palm(obj_radius, side):
    """centre of an object of radius r resting in the palm (palm skin ~1.4 cm under the bone line)"""
    c, n, d, k = palm(side)
    return c + n * (0.014 + obj_radius)


shots = []
# 1 relaxed (idle)
pose_clip("idle_standing", 0, 2, 20)
lead.relax_hands(R)
p = f"{T}/h1_relaxed.png"; hand_cam("Right", p, from_dir=Vector((0.2, -1, 0.15))); shots.append(p)
# 2 fist: fingers curled into the palm, thumb across the index/middle fingers (lead.FIST)
lead.hand_pose(R, "Right", lead.FIST)
p = f"{T}/h2_fist.png"; hand_cam("Right", p, from_dir=Vector((0.6, -1, 0.15))); shots.append(p)
# 3 pointing: arm extended in the CMU "teaching" clip
res = pose_clip("point", 0, 14, 1)
best, bf = -1, 1
for f in range(1, res.frames[1] + 1, 3):
    sc.frame_set(f)
    hnd = W(R.pose.bones["RightHand"]); sh = W(R.pose.bones["RightArm"])
    dist = (hnd - sh).length + max(0, hnd.z - sh.z)
    if dist > best:
        best, bf = dist, f
sc.frame_set(bf)
lead.relax_hands(R); lead.hand_pose(R, "Right", lead.POINT)
c, n, d, k = palm("Right")
side_dir = d.cross(Vector((0, 0, 1))).normalized()
if side_dir.dot(Vector((0, -1, 0))) < 0:
    side_dir = -side_dir
p = f"{T}/h3_point.png"; hand_cam("Right", p, back=0.45, from_dir=side_dir * 0.5 + Vector((0.3, -1, 0.3))); shots.append(p)
# 4 cup (paper coffee cup, built prop) held in the CMU "sipping coffee" clip, hand at chest height
res = pose_clip("drink_coffee", 0, 9, 1)
best, bf = 9, 1
for f in range(1, res.frames[1] + 1, 2):
    sc.frame_set(f)
    hz = W(R.pose.bones["RightHand"]).z
    target = 1.10
    if abs(hz - target) < best and W(R.pose.bones["RightHand"]).y < -0.15:
        best, bf = abs(hz - target), f
sc.frame_set(bf)
lead.relax_hands(R)
for F_ in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
    for k in (1, 2, 3):
        R.pose.bones[f"RightHand{F_}{k}"].rotation_quaternion = (1, 0, 0, 0)
bpy.context.view_layer.update()
c, n, d, k = palm("Right")
r = 0.038
cup = lathe("cup", [(0.002, -0.06), (0.029, -0.06), (0.0335, 0.0), (0.038, 0.055), (0.0395, 0.058), (0.0395, 0.062),
                    (0.0365, 0.062), (0.0355, 0.055), (0.0265, -0.054), (0.002, -0.054)],
            fit_on_palm(r, "Right"), (k if k.z > 0 else -k), material("cup_paper", (0.85, 0.82, 0.76), 0.6))
# make the cup upright-ish: axis along the knuckle line tilted to world up
g = grip.autogrip(R, "Right", [cup])
p = f"{T}/h4_cup.png"; hand_cam("Right", p, back=0.36, from_dir=Vector((0.5, -1, 0.25))); shots.append(p)
cup.hide_render = True
# 5 handle (bag handle bar, built prop) in the hanging hand of the idle pose
pose_clip("idle_standing", 0, 2, 20)
for F_ in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
    for k_ in (1, 2, 3):
        R.pose.bones[f"RightHand{F_}{k_}"].rotation_quaternion = (1, 0, 0, 0)
bpy.context.view_layer.update()
c, n, d, k = palm("Right")
rr = 0.012
bar_c = c + n * (0.012 + rr) + d * 0.05
bar = lathe("handle", [(rr, -0.055), (rr, 0.055)], bar_c, k, material("handle_black", (0.03, 0.03, 0.03), 0.4))
grip.autogrip(R, "Right", [bar])
# the bag the handle belongs to: two short straps down to a small zipped bag (built prop), clear of the leg
import bmesh as _bm
def _rbox(name, center, size, x_ax, mat):
    bmh = _bm.new(); _bm.ops.create_cube(bmh, size=1.0)
    for v_ in bmh.verts:
        v_.co = Vector((v_.co.x * size[0], v_.co.y * size[1], v_.co.z * size[2]))
    _bm.ops.bevel(bmh, geom=list(bmh.edges), offset=0.012, segments=3, affect='EDGES')
    me_ = bpy.data.meshes.new(name); bmh.to_mesh(me_); bmh.free()
    for pg in me_.polygons:
        pg.use_smooth = True
    me_.materials.append(mat)
    o_ = bpy.data.objects.new(name, me_); sc.collection.objects.link(o_)
    xa = Vector((x_ax.x, x_ax.y, 0)).normalized(); za = Vector((0, 0, 1)); ya = za.cross(xa)
    M_ = Matrix((xa, ya, za)).transposed().to_4x4(); M_.translation = center
    o_.matrix_world = M_
    return o_
bagmat = material("bag_canvas", (0.08, 0.1, 0.13), 0.7)
from safebvh import world_bvh
legs = world_bvh([lead.part(R, "jeans")])
away = Vector((-n.x, -n.y, 0)).normalized()
for shift in [i * 0.01 for i in range(0, 12)]:
    bag_c = bar_c + Vector((0, 0, -0.17)) + away * shift
    bag = _rbox("bag", bag_c, (0.26, 0.08, 0.2), k, bagmat)
    straps = [_rbox(f"strap{j}", bar_c + k * (j * 0.045) + Vector((0, 0, -0.04)) + away * shift * 0.5,
                    (0.012, 0.004, 0.08), k, bagmat) for j in (-1, 1)]
    bpy.context.view_layer.update()
    if not world_bvh([bag] + straps).overlap(legs) or shift >= 0.11:
        break
    for o_ in [bag] + straps:
        bpy.data.objects.remove(o_)
view = k.cross(Vector((0, 0, 1))).normalized()          # look across the bar (perpendicular to its axis)
if view.dot(Vector((0, -1, 0))) < 0:
    view = -view
p = f"{T}/h5_handle.png"; hand_cam("Right", p, back=0.36, from_dir=view + Vector((0, 0, 0.15))); shots.append(p)
bar.hide_render = True
for o_ in [bag] + straps:
    o_.hide_render = True
# 6 handshake with the copcar Officer (mh_cast)
MH = os.path.join(REPO, "assets/characters/mh_cast")
with bpy.data.libraries.load(os.path.join(MH, "officer.blend")) as (src_, dst):
    dst.objects = [n_ for n_ in src_.objects]
for o in dst.objects:
    if o is not None:
        sc.collection.objects.link(o)
O = bpy.data.objects["Officer.rig"]
sys.path.insert(0, os.path.join(MH, "scripts"))
import importlib, importlib.util
import mhlook as _mhl
tex_mine = _mhl.TEX
_mhl.TEX = os.path.join(MH, "textures")
spec = importlib.util.spec_from_file_location("look_cast_mh", os.path.join(MH, "scripts", "look_cast.py"))
lcm = importlib.util.module_from_spec(spec); spec.loader.exec_module(lcm)
lcm.mhlook.TEX = os.path.join(MH, "textures")
lcm.apply("officer")
_mhl.TEX = tex_mine
resL = pose_clip("handshake", 0, 2.1, 1, rig=R, at=(0, 0), heading=0)
resO = pose_clip("handshake", 0, 2.1, 1, rig=O, at=(0, -1.2), heading=180)
for pb in O.pose.bones:
    if pb.name.startswith(("LeftHand", "RightHand")) and pb.name[-1] in "123":
        pb.rotation_quaternion = (1, 0, 0, 0)
lead.relax_hands(R)
# frame where the two right hands are closest; then slide the officer so the palms meet (1.5 cm skin + 1.5 cm)
best, bf = 9, 1
for f in range(1, min(resL.frames[1], resO.frames[1]) + 1):
    sc.frame_set(f)
    dd = (W(R.pose.bones["RightHand"]) - (O.matrix_world @ O.pose.bones["RightHand"].head)).length
    if dd < best:
        best, bf = dd, f
sc.frame_set(bf)
for F_ in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
    for k_ in (1, 2, 3):
        R.pose.bones[f"RightHand{F_}{k_}"].rotation_quaternion = (1, 0, 0, 0)
bpy.context.view_layer.update()
cL, nL, _, _ = palm("Right")
cO, nO, _, _ = palm("Right", O)
cL2, nL2, dL2, kL2 = palm("Right"); cO2, nO2, dO2, kO2 = palm("Right", O)
shift = (cL + nL * 0.028 + dL2 * 0.035) - (cO + dO2 * 0.035)
O.location += shift
bpy.context.view_layer.update()
oh = [o for o in bpy.data.objects if o.parent == O and o.type == 'MESH' and o.name == "Officer"]
lh = [lead.body()]
grip.autogrip(R, "Right", oh, gap=0.003)
import pose_cast as _pc
for side in ("Right",):
    # officer fingers around lead_man's hand (MakeHuman finger axes are the same)
    grip.autogrip(O, side, lh, gap=0.003)
c, n, d, k = palm("Right")
look_common.cam(sc, c + Vector((0.42, -0.08, 0.12)), c, 55)
p = f"{T}/h6_handshake.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
from PIL import Image
ims = [Image.open(x).convert("RGB").resize((360, 360), Image.LANCZOS) for x in shots]
G = Image.new("RGB", (360 * 3, 360 * 2))
for i, im in enumerate(ims):
    G.paste(im, ((i % 3) * 360, (i // 3) * 360))
G.save(os.path.join(outd, "hands.png"))
print("HANDS DONE", best)

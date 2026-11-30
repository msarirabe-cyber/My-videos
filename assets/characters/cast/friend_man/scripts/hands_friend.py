"""hands.png for friend_man: relaxed, fist, pointing, cup grip (auto-grip), handle grip (auto-grip), handshake with
another cast member (MakeHuman officer from assets/characters/mh_cast).
    ~/bpyenv/bin/python hands_friend.py -- <base.blend> <outdir> [spp] [only]"""
import bpy, bmesh, sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 32
only = a[3].split(",") if len(a) > 3 else None
os.makedirs(outd, exist_ok=True)
from mathutils import Vector, Matrix, Quaternion


def reset():
    bpy.ops.wm.open_mainfile(filepath=src)


def setup(clip, sec, frame_pick=None):
    """pose friend_man with a mocap clip, return (rig, frame)"""
    import fm_tools, look_friend, limits
    from fm_tools import mocap, pose_cast
    rig = fm_tools.rig()
    limits.add(rig)
    seq = mocap.Sequence(fps=30); seq.add(clip, start=sec[0], end=sec[1])
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
    fm_tools.upright(rig)
    fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
    pose_cast.relax_hands(rig)
    f = frame_pick(rig, res) if frame_pick else 10
    bpy.context.scene.frame_set(f)
    return rig, res, f


def finger(rig, side, F, angs, frame=None):
    for k, ang in zip((1, 2, 3), angs):
        pb = rig.pose.bones[f"{side}Hand{F}{k}"]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
    bpy.context.view_layer.update()


def palm(rig, side):
    """palm centre (on the skin) and palm normal, world"""
    P = rig.pose.bones; mw = rig.matrix_world
    h = mw @ P[side + "Hand"].head
    m = mw @ P[side + "HandMiddle1"].head
    i = mw @ P[side + "HandIndex1"].head; p = mw @ P[side + "HandPinky1"].head
    x = (mw.to_3x3() @ P[side + "Hand"].matrix.to_3x3()).col[0].normalized()
    n = -x if side == "Right" else x
    fwd = (m - h).normalized()
    across = (i - p).normalized()
    c = h.lerp(m, 0.62) + n * 0.012
    return c, n, fwd, across


def mat(name, rgb, rough=0.4, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def mug(center, axis, handle_dir, r=0.041, h=0.095):
    """ceramic mug: revolved profile (open top, 5 mm wall, rounded rim), coffee inside, curved handle"""
    import bmesh
    prof = [(0.0, 0.0), (r - 0.006, 0.0), (r - 0.001, 0.002), (r, 0.008), (r * 1.03, h - 0.003), (r * 1.03 - 0.0025, h),
            (r * 1.03 - 0.005, h - 0.003), (r - 0.005, 0.012), (r - 0.012, 0.007), (0.0, 0.007)]
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z - h / 2)) for x, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.radians(360), steps=48, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new("mug"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("Mug", me); bpy.context.scene.collection.objects.link(o)
    cer = mat("ceramic", (0.80, 0.76, 0.68), 0.22)
    me.materials.append(cer)
    # coffee surface
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=r * 1.03 - 0.0055, fill_type='NGON', location=(0, 0, h / 2 - 0.018))
    cf = bpy.context.object; cf.name = "Coffee"; cf.data.materials.append(mat("coffee", (0.05, 0.025, 0.012), 0.08))
    cf.parent = o
    # handle: on the mug's local +X
    cu = bpy.data.curves.new("mug_handle", 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    for bp, co in zip(sp.bezier_points, ((r - 0.001, 0, h * 0.28), (r + 0.032, 0, 0.0), (r - 0.001, 0, -h * 0.28))):
        bp.co = co; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = 0.0058; cu.bevel_resolution = 4
    ho = bpy.data.objects.new("MugHandle", cu); bpy.context.scene.collection.objects.link(ho)
    ho.data.materials.append(cer)
    ho.parent = o
    z = Vector(axis).normalized()
    x = Vector(handle_dir); x = (x - z * x.dot(z)).normalized()
    rot = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    o.matrix_world = Matrix.Translation(center) @ rot
    bpy.context.view_layer.update()
    return o, ho


def bar(center, axis, r=0.0135, L=0.13):
    """suitcase handle: rounded bar + two posts + a suitcase body underneath"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r, depth=L)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=3, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new("handle"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("Handle", me); bpy.context.scene.collection.objects.link(o)
    black = mat("rubber", (0.03, 0.03, 0.035), 0.55)
    me.materials.append(black)
    z = Vector(axis).normalized()
    rot = z.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    o.matrix_world = Matrix.Translation(center) @ rot
    bpy.context.view_layer.update()
    # posts + case (below the handle in world -Z)
    parts = []
    for s in (-1, 1):
        p = center + z * s * (L / 2 - 0.008) + Vector((0, 0, -0.03))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.05, location=p)
        po = bpy.context.object; po.data.materials.append(black); parts.append(po)
        bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cube_add(size=1, location=center + Vector((0, 0, -0.055 - 0.2)))
    case = bpy.context.object
    case.scale = (0.12 if abs(z.x) < 0.5 else 0.42, 0.42 if abs(z.x) < 0.5 else 0.12, 0.40)
    case.rotation_euler = (0, 0, 0)
    bev = case.modifiers.new("b", 'BEVEL'); bev.width = 0.02; bev.segments = 4
    case.data.materials.append(mat("case", (0.02, 0.025, 0.04), 0.5))
    bpy.ops.object.shade_smooth()
    parts.append(case)
    return o, parts


def frame_where(score):
    def pick(rig, res):
        best, bf = -1e9, 1
        for f in range(res.frames[0], res.frames[1] + 1, 2):
            bpy.context.scene.frame_set(f)
            s = score(rig)
            if s > best:
                best, bf = s, f
        return bf
    return pick


def stage_cam(target, from_dir, dist=0.45, lens=60, spp_=None):
    import mhlook, look_friend
    look_friend.mhlook.TEX = mhlook.TEX
    look_friend.apply()
    mhlook.stage(); mhlook.render_settings(540, 540, spp_ or spp)
    loc = Vector(target) + Vector(from_dir).normalized() * dist
    mhlook.camera(tuple(loc), tuple(target), lens)


def render(name):
    sc = bpy.context.scene
    sc.render.filepath = os.path.join(outd, f"hand_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)


def want(n):
    return only is None or n in only


import grip
grip.RAD.update({1: 0.0095, 2: 0.0085, 3: 0.0075})

# ---------------- relaxed / fist / pointing (idle pose, right hand)
for name in ("relaxed", "fist", "pointing"):
    if not want(name):
        continue
    reset()
    import fm_tools, pose_cast
    if name == "pointing":
        rig, res, f = setup("point", (0, 6), frame_where(lambda r: (r.matrix_world @ r.pose.bones["RightHand"].head).z
                                                         - (r.matrix_world @ r.pose.bones["RightArm"].head).z * 0.0
                                                         - abs((r.matrix_world @ r.pose.bones["RightHand"].head).y + 0.5)))
    else:
        rig, res, f = setup("idle_still", (0, 3))
    fm_tools.strip(rig, set(pose_cast.finger_bones(rig)))
    pose_cast.relax_hands(rig)
    if name == "relaxed":
        finger(rig, "Right", "Thumb", (14, 18, 14))
        for F, ang in (("Index", (16, 22, 14)), ("Middle", (19, 26, 16)), ("Ring", (22, 28, 17)), ("Pinky", (26, 30, 18))):
            finger(rig, "Right", F, ang)
    if name == "fist":
        for F, ang in (("Index", (82, 96, 62)), ("Middle", (86, 98, 62)), ("Ring", (88, 98, 60)), ("Pinky", (90, 96, 58))):
            finger(rig, "Right", F, ang)
        finger(rig, "Right", "Thumb", (34, 46, 40))          # thumb wrapped over the index/middle
    if name == "pointing":
        finger(rig, "Right", "Index", (4, 5, 4))
        for F, ang in (("Middle", (82, 96, 60)), ("Ring", (86, 96, 58)), ("Pinky", (88, 94, 56))):
            finger(rig, "Right", F, ang)
        finger(rig, "Right", "Thumb", (12, 22, 18))
    c, n, fwd, across = palm(rig, "Right")
    d = (n * 0.4 + Vector((0.2, -1.0, 0.15))).normalized() if name != "pointing" else Vector((0.35, -1.0, -0.15))  # from the front, below the key light (no washed-out skin)
    stage_cam(c, d, 0.42 if name != "pointing" else 0.6)
    render(name)

# ---------------- cup (drink_coffee: forearm forward, thumb up)
if want("cup"):
    reset()
    import fm_tools, pose_cast
    def sc_cup(r):
        c, n, fwd, across = palm(r, "Right")
        ax = fwd.cross(n)
        return abs(ax.z) - abs(fwd.z) * 0.5 + (0.0 if c.z > 1.0 else -1.0)
    rig, res, f = setup("drink_coffee", (0, 9), frame_where(sc_cup))
    for F in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
        finger(rig, "Right", F, (0, 0, 0))
    c, n, fwd, across = palm(rig, "Right")
    ax = fwd.cross(n).normalized()
    if ax.z < 0:
        ax = -ax
    cup, hd = mug(c + n * (0.041 + 0.003) + fwd * 0.005, ax, -fwd + Vector((0, -0.6, 0)))
    out = grip.autogrip(rig, "Right", [cup], step=2.0, gap=0.001)
    print("GRIP cup", {k: (round(v[0]), v[1]) for k, v in out.items()})
    stage_cam(c + n * 0.04, Vector((-0.35, -1.0, 0.35)), 0.55)
    render("cup")

# ---------------- handle (hanging arm, suitcase)
if want("handle"):
    reset()
    import fm_tools, pose_cast
    rig, res, f = setup("idle_still", (0, 3))
    for F in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
        finger(rig, "Right", F, (0, 0, 0))
    c, n, fwd, across = palm(rig, "Right")
    ax = across.normalized()
    hnd, parts = bar(c + n * (0.0135 + 0.003) + fwd * 0.02, ax)
    out = grip.autogrip(rig, "Right", [hnd], step=2.0, gap=0.001)
    print("GRIP handle", {k: (round(v[0]), v[1]) for k, v in out.items()})
    stage_cam(c + Vector((0, 0, -0.03)), Vector((-0.5, -1.0, 0.1)), 0.6)
    render("handle")

# ---------------- handshake with the MakeHuman officer (assets/characters/mh_cast/officer.blend)
if want("handshake"):
    reset()
    import fm_tools, pose_cast, limits, handpose
    from fm_tools import mocap
    MH = os.path.join(fm_tools.ROOT, "assets", "characters", "mh_cast")
    with bpy.data.libraries.load(os.path.join(MH, "officer.blend")) as (src_, dst):
        dst.objects = [n for n in src_.objects]
    for o in dst.objects:
        if o is not None and o.name not in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.link(o)
    off = bpy.data.objects["Officer.rig"]
    fm = fm_tools.rig()
    limits.add(fm)
    off.location = (0.0, -0.92, off.location.z)
    off.rotation_euler = (0, 0, math.pi)
    bpy.context.view_layer.update()
    rs = {}
    def put(r, hd, at):
        seq = mocap.Sequence(fps=30); seq.add("handshake", start=0.0, end=2.1)
        rs[r.name] = mocap.apply(r, seq, start_frame=1, at=at, heading=hd)
        fm_tools.upright(r)
    put(fm, 0, (0, 0))
    # the frame where friend_man's right hand is furthest forward = the shake
    best, bf = 9, 1
    for f in range(1, rs[fm.name].frames[1]):
        bpy.context.scene.frame_set(f)
        y = (fm.matrix_world @ fm.pose.bones["RightHand"].head).y - (fm.matrix_world @ fm.pose.bones["Hips"].head).y
        if y < best:
            best, bf = y, f
    bpy.context.scene.frame_set(bf)
    hf = fm.matrix_world @ fm.pose.bones["RightHand"].head
    at = Vector((0.0, -1.6))
    for _ in range(3):              # place the officer so both right hands meet at frame bf
        put(off, 180, tuple(at))
        bpy.context.scene.frame_set(bf)
        ho = off.matrix_world @ off.pose.bones["RightHand"].head
        dx = Vector((hf.x - ho.x, hf.y - ho.y))
        at = at + dx
    put(off, 180, tuple(at))
    bpy.context.scene.frame_set(bf)
    print("closest", ((fm.matrix_world @ fm.pose.bones["RightHand"].head) - (off.matrix_world @ off.pose.bones["RightHand"].head)).length, bf)
    k = bf - 1
    bpy.context.scene.frame_set(bf)
    m = ((fm.matrix_world @ fm.pose.bones["RightHand"].head) + (off.matrix_world @ off.pose.bones["RightHand"].head)) / 2
    m = Vector((0.0, m.y, max(m.z, 1.02)))
    # palms face each other along X; fingers point at the other person; thumbs up
    spec = {fm.name: (np.array([0, -1.0, -0.12]), np.array([1.0, 0, 0]), -1),
            off.name: (np.array([0, 1.0, -0.12]), np.array([-1.0, 0, 0]), 1)}
    k = bf - 1
    sign = {}
    for r in (fm, off):          # which palm_sign makes handpose's palm normal match ours (palm = -X right hand)?
        res = rs[r.name]; T = res.T
        fwd, pn, sx = spec[r.name]
        for sg in (1.0, -1.0):
            Mt = handpose.set_hand(T, res.M.copy(), "Right", [k], fwd, pn, palm_sign=sg)
            mocap.write_action(T, Mt, res.hips, 1, res.action.name)
            bpy.context.scene.frame_set(bf)
            c, n, fw_, ac = palm(r, "Right")
            if n.dot(Vector(pn)) > 0.5:
                sign[r.name] = sg
                break
        print("palm sign", r.name, sign.get(r.name))
    for _ in range(4):
        for r in (fm, off):
            res = rs[r.name]; T = res.T
            fwd, pn, sx = spec[r.name]
            sg = sign.get(r.name, 1.0)
            res.M = handpose.set_hand(T, res.M, "Right", range(len(res.M)), fwd, pn, palm_sign=sg)
            mocap.write_action(T, res.M, res.hips, 1, res.action.name)
            bpy.context.scene.frame_set(bf)
            c, n, fw_, ac = palm(r, "Right")
            wrist = r.matrix_world @ r.pose.bones["RightHand"].head
            # palms overlap, thumb webs together: each palm pulled back 1.2 cm so the fingers wrap the other palm, not the wrist
            target_palm = m + Vector((sx * 0.012, 0, 0)) - Vector(fwd).normalized() * 0.012
            tgt = np.array(target_palm - (c - wrist))
            res.M = handpose.reach(T, res.M, res.hips, "Right", tgt)
            res.M = handpose.set_hand(T, res.M, "Right", range(len(res.M)), fwd, pn, palm_sign=sg)
            mocap.write_action(T, res.M, res.hips, 1, res.action.name)
            bpy.context.scene.frame_set(bf)
            Pk = mocap.target_fk(T, res.M, res.hips)[k, T.map["RightHand"]]
            print("reach", r.name, np.round(tgt, 3), "fk", np.round(Pk, 3), "eval", tuple(round(x, 3) for x in (r.matrix_world @ r.pose.bones["RightHand"].head)))
    bpy.context.scene.frame_set(bf)
    for r in (fm, off):
        c, n, fw_, ac = palm(r, "Right")
        print("palm", r.name, tuple(round(x, 3) for x in c), tuple(round(x, 2) for x in n))
    for r in (fm, off):
        fm_tools.strip(r, set(pose_cast.finger_bones(r)))
        pose_cast.relax_hands(r)
        for F in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
            finger(r, "Right", F, (0, 0, 0))
    bpy.context.scene.frame_set(bf)
    # each hand wraps the other hand (auto-grip against the other character's evaluated body mesh)
    fb = bpy.data.objects["FriendMan"]; ob = bpy.data.objects["Officer"]
    g1 = grip.autogrip(fm, "Right", [ob], step=2.0, gap=0.001)
    g2 = grip.autogrip(off, "Right", [fb], step=2.0, gap=0.001)
    print("GRIP shake", {k: round(v[0]) for k, v in g1.items()}, {k: round(v[0]) for k, v in g2.items()})
    # officer's look (materials, badge ...) then ours
    sys.path.insert(1, os.path.join(MH, "scripts"))
    import importlib, mhlook
    lc_spec = importlib.util.spec_from_file_location("look_cast", os.path.join(MH, "scripts", "look_cast.py"))
    look_cast = importlib.util.module_from_spec(lc_spec)
    saved_tex = mhlook.TEX
    lc_spec.loader.exec_module(look_cast)
    look_cast.apply("officer")
    mhlook.TEX = saved_tex
    c, n, fw_, ac = palm(fm, "Right")
    stage_cam(m, Vector((-1.0, -0.25, 0.25)), 0.75, 50)
    render("handshake")
    # wide shot too
    import mhlook as _m
    _m.camera(tuple(m + Vector((-2.6, -0.4, 0.2))), tuple(m + Vector((0, 0, -0.05))), 35)
    render("handshake_wide")

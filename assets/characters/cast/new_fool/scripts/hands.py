"""hands.png for the New Fool: relaxed hand, fist, pointing, gripping a cylinder (ceramic cup, built here), gripping a door-pull
handle (steel bar on a wooden door leaf, built here), handshake with another cast member (a second New Fool in the guard outfit - the other
cast characters are built in parallel sessions). Arm poses come from mocap frames (idle_still, point, drink_coffee,
handshake); fingers from grip.autogrip (each joint curls until its phalanx touches the object).
    ~/bpyenv/bin/python hands.py -- <new_fool.blend> <outdir> [spp]"""
import bpy, sys, os, math, bmesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import studio, face_ctl, look_fool, lib_tools as L, mocap, grip, pose_cast
from mathutils import Vector, Matrix, Quaternion

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]; spp = int(a[2]) if len(a) > 2 else 32
only = a[3].split(",") if len(a) > 3 else None
os.makedirs(out, exist_ok=True)
PROPS = os.path.join(HERE, "..", "props")
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["NewFool.rig"]
sc = bpy.context.scene
studio.render_settings(720, 720, spp); studio.stage()
FING = ("Index", "Middle", "Ring", "Pinky")


def world(rig, bn, tail=False):
    pb = rig.pose.bones[bn]
    return rig.matrix_world @ (pb.tail if tail else pb.head)


def hand_frame(rig, side):
    """palm centre, palm normal (out of the palm), finger direction, thumb-side across direction"""
    h = world(rig, side + "Hand"); i1 = world(rig, side + "HandIndex1"); p1 = world(rig, side + "HandPinky1")
    m1 = world(rig, side + "HandMiddle1")
    fwd = (m1 - h).normalized()
    across = (i1 - p1).normalized()
    n = fwd.cross(across).normalized()
    # out of the palm = the side the fingers curl toward: test by curling the middle finger
    pb = rig.pose.bones[side + "HandMiddle2"]; q0 = pb.rotation_quaternion.copy()
    pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(60)); bpy.context.view_layer.update()
    tip = world(rig, side + "HandMiddle3", tail=True)
    pb.rotation_quaternion = q0; bpy.context.view_layer.update()
    if (tip - m1).dot(n) < 0:
        n = -n
    centre = h.lerp(m1, 0.55)
    return centre, n, fwd, across


def set_fingers(rig, side, angs, thumb=(0, 0, 0)):
    for F in FING:
        for k in (1, 2, 3):
            pb = rig.pose.bones[f"{side}Hand{F}{k}"]; pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(angs[F][k - 1] if isinstance(angs, dict) else angs[k - 1]))
    for k in (1, 2, 3):
        pb = rig.pose.bones[f"{side}HandThumb{k}"]; pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(thumb[k - 1]))
    bpy.context.view_layer.update()


def pose_clip(clip, frame_pick, start=0.0, end=None):
    seq = mocap.Sequence(30); seq.add(clip, start=start, end=end)
    res = L.apply_clean(rig, seq, sigma=2.6)
    f = frame_pick(res) if callable(frame_pick) else frame_pick
    sc.frame_set(f)
    pose_cast.strip_fcurves(rig, L.FINGERS)
    face_ctl.pose(rig)
    return res, f


def cam_on(p, n, side_dir, dist=0.42, lens=55, up=0.05):
    loc = Vector(p) + n.normalized() * dist * 0.75 + side_dir.normalized() * dist * 0.6 + Vector((0, 0, up))
    c = studio.camera(p, (loc - Vector(p)).length, 0, 0, lens)
    c.location = loc
    c.rotation_euler = (Vector(p) - loc).to_track_quat('-Z', 'Y').to_euler()
    return c


def shot(name):
    sc.render.filepath = f"{out}/hand_{name}.png"; bpy.ops.render.render(write_still=True); print("DONE", name, flush=True)


def ceramic(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = 0.18
    b.inputs["Coat Weight"].default_value = 0.4
    return m


def make_cup():
    """ceramic tumbler: 9.5 cm tall, 8 cm across the rim, 4 mm wall, rounded rim and base (lathe profile)"""
    prof = [(0.0, 0.0), (0.030, 0.0), (0.0335, 0.003), (0.034, 0.008), (0.0395, 0.092), (0.0398, 0.0945),
            (0.0385, 0.095), (0.0358, 0.0925), (0.0302, 0.012), (0.0, 0.011)]
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for i in range(len(vs) - 1):
        bm.edges.new((vs[i], vs[i + 1]))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], axis=(0, 0, 1), cent=(0, 0, 0), steps=48, angle=math.tau)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    me = bpy.data.meshes.new("cup"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("Cup", me); sc.collection.objects.link(o)
    me.materials.append(ceramic("cup_ceramic", (0.75, 0.18, 0.12)))
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    return o


def make_pull(c, n, ac):
    """steel door pull: 22 cm bar (2.2 cm thick, rounded ends) on two 4.5 cm posts, screwed to a wooden door leaf.
    Built along local Z (bar) / +X (posts, toward the door), then turned so the bar lies across the palm and the door is
    beyond the fingers."""
    steel = bpy.data.materials.new("pull_steel"); steel.use_nodes = True
    b = steel.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.62, 0.62, 0.64, 1); b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.28; b.inputs["Anisotropic"].default_value = 0.6
    wood = bpy.data.materials.new("door_wood"); wood.use_nodes = True
    nt = wood.node_tree; b2 = nt.nodes["Principled BSDF"]
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 3.0; wv.inputs["Distortion"].default_value = 6.0
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.20, 0.10, 0.05, 1); cr.color_ramp.elements[1].color = (0.36, 0.20, 0.10, 1)
    nt.links.new(wv.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b2.inputs["Base Color"]); b2.inputs["Roughness"].default_value = 0.5
    parts = []
    def capsule(name, p0, p1, r):
        bm = bmesh.new()
        L = (Vector(p1) - Vector(p0)).length
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r, depth=L)
        for v in bm.verts:                                  # round the ends (half-sphere-ish)
            z = v.co.z
            if abs(abs(z) - L / 2) < 1e-6:
                rr = (v.co.x ** 2 + v.co.y ** 2) ** 0.5
                if rr < 1e-6:
                    v.co.z = np.sign(z) * (L / 2 + r * 0.25)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        bv = o.modifiers.new("bevel", 'BEVEL'); bv.width = r * 0.45; bv.segments = 4; bv.limit_method = 'ANGLE'
        o.data.shade_auto_smooth() if hasattr(o.data, "shade_auto_smooth") else None
        o.matrix_world = Matrix.Translation((Vector(p0) + Vector(p1)) / 2) @ Vector((0, 0, 1)).rotation_difference(Vector(p1) - Vector(p0)).to_matrix().to_4x4()
        me.materials.append(steel); parts.append(o)
        return o
    capsule("Pull_bar", (0, 0, -0.11), (0, 0, 0.11), 0.011)
    for z in (-0.08, 0.08):
        capsule("Pull_post", (0.005, 0, z), (0.058, 0, z), 0.007)
    bpy.ops.mesh.primitive_cube_add(size=1); door = bpy.context.object; door.name = "Pull_door"
    door.matrix_world = Matrix.Translation((0.075, 0.0, 0.2)) @ Matrix.Diagonal((0.04, 0.8, 1.6, 1.0))
    bv = door.modifiers.new("bevel", 'BEVEL'); bv.width = 0.004; bv.segments = 3
    door.data.materials.append(wood); parts.append(door)
    # local frame -> world: Z = across the palm, X = out of the palm
    zw = ac.normalized(); xw = (n - n.project(zw)).normalized(); yw = zw.cross(xw)
    R = Matrix((xw, yw, zw)).transposed().to_4x4()
    T = Matrix.Translation(c + n * (0.013 + 0.011)) @ R
    for o in parts:
        o.matrix_world = T @ o.matrix_world
    bpy.context.view_layer.update()
    return parts[0]


def place_in_palm(obj, centre, n, fwd, across, axis_local, gap):
    """object axis (local) along `across` (so fingers wrap round it), surface `gap` off the palm"""
    rot = Vector(axis_local).rotation_difference(across).to_matrix().to_4x4()
    obj.matrix_world = rot
    bpy.context.view_layer.update()
    obj.location = centre + n * gap
    bpy.context.view_layer.update()


tiles = []
# ---------------------------------------------------------------- relaxed + fist (idle pose, right hand)
if not only or "relaxed" in only or "fist" in only:
    res, f = pose_clip("idle_still", 40, 2.0, 5.0)
    pose_cast.relax_hands(rig)
    c, n, fw, ac = hand_frame(rig, "Right")
    cam_on(c, -n + Vector((0, -1.5, 0)), Vector((-0.4, -1, 0.3)), dist=0.38)
    shot("relaxed")
    set_fingers(rig, "Right", (72, 85, 55), thumb=(25, 35, 35))
    for F in FING:
        pass
    shot("fist")
# ---------------------------------------------------------------- pointing
if not only or "point" in only:
    def far(res):
        P = mocap.target_fk(res.T, res.M, res.hips)
        d = np.linalg.norm(P[:, res.T.map["RightHand"]] - P[:, res.T.map["RightArm"]], axis=1)
        hz = P[:, res.T.map["RightHand"], 2] - P[:, res.T.map["RightArm"], 2]
        return res.frames[0] + int(np.argmax(d + 2.0 * np.minimum(hz, 0.05)))      # arm reaching out, about shoulder height
    res, f = pose_clip("point", far, 0.0, 8.0)
    pose_cast.relax_hands(rig)
    set_fingers(rig, "Right", {"Index": (0, 4, 4), "Middle": (68, 78, 45), "Ring": (72, 78, 45), "Pinky": (76, 78, 45)},
                thumb=(35, 40, 30))
    c, n, fw, ac = hand_frame(rig, "Right")
    cam_on(c, ac + Vector((0, -0.6, 0.2)), -n, dist=0.45)
    shot("point")
# ---------------------------------------------------------------- cup (cylinder grip)
if not only or "cup" in only:
    def chest(res):
        P = mocap.target_fk(res.T, res.M, res.hips)
        hz = P[:, res.T.map["RightHand"], 2]; sh = P[:, res.T.map["RightArm"], 2]
        ok = np.nonzero((hz > sh - 0.40) & (hz < sh - 0.22))[0]
        return res.frames[0] + int(ok[len(ok) // 2] if len(ok) else 0)
    res, f = pose_clip("drink_coffee", chest, 0.0, 9.0)
    pose_cast.relax_hands(rig); set_fingers(rig, "Right", (0, 0, 0), thumb=(0, 0, 0))
    c, n, fw, ac = hand_frame(rig, "Right")
    cup = make_cup()
    # cup upright-ish: its axis along the palm's across direction tilted to world up
    up_axis = (ac * 0.35 + Vector((0, 0, 1))).normalized()
    cup.matrix_world = Vector((0, 0, 1)).rotation_difference(up_axis).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    cup.location = c + n * (0.012 + 0.037) - up_axis * 0.045
    bpy.context.view_layer.update()
    g = grip.autogrip(rig, "Right", [cup], step=2.0, gap=0.0015)
    print("CUP GRIP", {k: (round(v[0]), v[1]) for k, v in g.items()})
    cam_on(c, n * -1 + ac * 0.6 + Vector((0, -1, 0)), Vector((0, -1, 0.2)), dist=0.42)
    shot("cup")
    bpy.data.objects.remove(cup)
# ---------------------------------------------------------------- jug by the handle (arm hanging, idle)
if not only or "handle" in only:
    def chest(res):
        P = mocap.target_fk(res.T, res.M, res.hips)
        hz = P[:, res.T.map["RightHand"], 2]; sh = P[:, res.T.map["RightArm"], 2]
        ok = np.nonzero((hz > sh - 0.40) & (hz < sh - 0.22))[0]
        return res.frames[0] + int(ok[len(ok) // 2] if len(ok) else 0)
    def reach(res):
        P = mocap.target_fk(res.T, res.M, res.hips)
        d = np.linalg.norm(P[:, res.T.map["RightHand"]] - P[:, res.T.map["Spine2"]], axis=1)
        hz = P[:, res.T.map["RightHand"], 2] - P[:, res.T.map["RightArm"], 2]
        return res.frames[0] + int(np.argmax(d - 2 * np.abs(hz + 0.3)))   # hand out in front, a bit below the shoulder
    res, f = pose_clip("pass_object", reach, 0.0, 7.0)
    pose_cast.relax_hands(rig); set_fingers(rig, "Right", (0, 0, 0), thumb=(0, 0, 0))
    c, n, fw, ac = hand_frame(rig, "Right")
    jug = make_pull(c, n, ac)
    g = grip.autogrip(rig, "Right", [jug], step=2.0, gap=0.0015)
    print("PULL GRIP", {k: (round(v[0]), v[1]) for k, v in g.items()})
    sd = ac.cross(n).normalized()
    body_c = world(rig, "Spine2")
    if sd.dot(c - body_c) < 0:
        sd = -sd                                            # look from the side away from his body
    cam_on(c, sd + fw * 0.4, -n * 0.6 + Vector((0, 0, 0.3)), dist=0.45, lens=50)
    if False: print("CAMDBG", tuple(round(x,3) for x in cm.location), tuple(round(x,3) for x in c), [(o.name, tuple(round(x,2) for x in o.matrix_world.translation), tuple(round(x,2) for x in o.dimensions)) for o in bpy.data.objects if o.name.startswith("Pull")])
    shot("handle")
    for o in [o for o in bpy.data.objects if o.name.startswith("Pull")]:
        bpy.data.objects.remove(o)
# ---------------------------------------------------------------- handshake with a second cast member
if not only or "handshake" in only:
    seq = mocap.Sequence(30); seq.add("handshake")
    resA = L.apply_clean(rig, seq, sigma=2.6)
    P = mocap.target_fk(resA.T, resA.M, resA.hips)
    fA = int(np.argmax(-np.linalg.norm(P[:, resA.T.map["RightHand"]] - P[:, resA.T.map["RightArm"]], axis=1) * 0
                       + np.linalg.norm(P[:, resA.T.map["RightHand"]] - P[:, resA.T.map["Hips"]], axis=1)))
    # second character: a full copy of the rig + meshes, guard outfit
    objs = [rig] + [o for o in bpy.data.objects if o.parent == rig]
    copies = {}
    for o in objs:
        c2 = o.copy()
        if o.data and o.type == 'MESH':
            c2.data = o.data
        sc.collection.objects.link(c2); copies[o] = c2
    rigB = copies[rig]
    for o, c2 in copies.items():
        if o is not rig:
            c2.parent = rigB
            for md in c2.modifiers:
                if md.type == 'ARMATURE':
                    md.object = rigB
    rigB.data = rig.data.copy()
    for o, c2 in copies.items():
        if o.get("outfit"):
            on = o["outfit"] == "guard"
            c2.hide_render = not on; c2.hide_viewport = not on
    bodyB = copies[bpy.data.objects["NewFool"]]
    resB = L.apply_clean(rigB, seq, sigma=2.6)
    sc.frame_set(resA.frames[0] + fA)
    # B faces A: turn B 180 deg about the point between them, then slide so the right palms meet
    pA, nA, fwA, acA = hand_frame(rig, "Right")
    rigB.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ rigB.matrix_world
    bpy.context.view_layer.update()
    pB, nB, fwB, acB = hand_frame(rigB, "Right")
    shift = (pA + nA * 0.045) - pB; shift.z = (pA - pB).z
    rigB.location += shift; bpy.context.view_layer.update()
    pose_cast.relax_hands(rig); pose_cast.relax_hands(rigB)
    set_fingers(rig, "Right", (0, 0, 0)); set_fingers(rigB, "Right", (0, 0, 0))
    for o in (bpy.data.objects["NewFool"], bodyB):
        pass
    gA = grip.autogrip(rig, "Right", [bodyB], step=2.0, gap=0.002)
    gB = grip.autogrip(rigB, "Right", [bpy.data.objects["NewFool"]], step=2.0, gap=0.002)
    print("SHAKE GRIP", {k: round(v[0]) for k, v in gA.items()}, {k: round(v[0]) for k, v in gB.items()})
    mid = pA
    side = (world(rig, "Hips") - world(rigB, "Hips")).cross(Vector((0, 0, 1))).normalized()
    # partly hidden grip framing allowed (UPDATES 2026-11-29 rule 7): both men from the side, waist up
    cam_on(mid + Vector((0, 0, 0.15)), side, Vector((0, 0, 0.25)), dist=1.6, lens=45)
    shot("handshake")
print("HANDS DONE")

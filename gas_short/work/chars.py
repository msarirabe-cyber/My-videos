import bpy, math, bmesh
from mathutils import Vector, Matrix
from lib import *

TORSO = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "LeftShoulder", "RightShoulder")
def is_(*names): return lambda b, p: b in names
def has(*subs): return lambda b, p: any(s in b for s in subs)
ALWAYS = lambda b, p: True

def rest_eval(ch):
    ad = ch["arm"].animation_data_create(); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    for pb in ch["arm"].pose.bones:
        pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = (1,0,0,0); pb.location = (0,0,0); pb.scale = (1,1,1)
    bpy.context.view_layer.update()

def world_bbox(obs):
    pts = [o.matrix_world @ Vector(v) for o in obs for v in o.bound_box]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))

def surface_point(ob, origin, direction):
    """ray cast in world space against evaluated mesh"""
    dg = bpy.context.evaluated_depsgraph_get()
    mi = ob.matrix_world.inverted()
    ok, loc, nor, idx = ob.evaluated_get(dg).ray_cast(mi @ origin, (mi.to_3x3() @ direction).normalized())
    if not ok: return None, None
    return ob.matrix_world @ loc, (ob.matrix_world.to_3x3() @ nor).normalized()

def face_forward(ch):
    """+Y or -Y? character's facing direction in world (from toes vs heels)"""
    t = bone_world(ch, "LeftToeBase"); f = bone_world(ch, "LeftFoot")
    d = t - f; d.z = 0; return d.normalized()

def clerk(name, variant=1):
    ch = import_char(ASSET + "cool_man/scene.gltf", name, height=1.79 if variant == 1 else 1.74)
    rest_eval(ch)
    top = mesh_by_mat(ch, "Outfit_Top"); hair = mesh_by_mat(ch, "Wolf3D_Hair"); glasses = mesh_by_mat(ch, "Glasses")
    vest_col = (0.55, 0.02, 0.02) if variant == 1 else (0.03, 0.30, 0.08)
    vest = mat(f"vest_{variant}", vest_col, 0.75, noise=(180, 0.12))
    shirt = mat(f"shirt_{variant}", (0.03, 0.035, 0.05) if variant == 1 else (0.6, 0.6, 0.58), 0.7, noise=(200, 0.1))
    top.data.materials.clear()
    hz = bone_world(ch, "Hips").z - 0.02; tmw = top.matrix_world
    assign_by_bone(top, [(has("UpLeg", "Leg"), "DELETE"), (lambda b_, p_: b_ in ("Hips", "Spine") and (tmw @ p_.center).z < hz, "DELETE"),
                         (is_("Neck"), shirt), (is_(*TORSO), vest), (ALWAYS, shirt)])
    # hair color
    hm = mat(f"hair_{variant}", (0.035, 0.022, 0.015) if variant == 1 else (0.45, 0.22, 0.06), 0.55, noise=(400, 0.25))
    hair.data.materials.clear(); hair.data.materials.append(hm)
    if variant == 2 and glasses: glasses.hide_render = True; glasses.hide_viewport = True
    fwd = face_forward(ch)
    bpy.context.view_layer.update()
    lo, hi = world_bbox([hair])
    head_c = (bone_world(ch, "Head") + bone_world(ch, "HeadTop_End")) / 2
    extras = []
    if variant == 1:
        capm = mat("cap", (0.5, 0.02, 0.02), 0.8, noise=(150, 0.1))
        r = max(hi.x - lo.x, hi.y - lo.y) / 2 * 1.06
        cap = add_prim("sphere", name + "_cap", loc=(head_c.x, head_c.y, hi.z - r * 0.62), scale=(r, r * 1.05, r * 0.7), m=capm, col=ch["col"], segments=32, ring_count=16)
        bm = bmesh.new(); bm.from_mesh(cap.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0.05], context="VERTS"); bm.to_mesh(cap.data); bm.free()
        cap.modifiers.new("s", "SOLIDIFY").thickness = 0.04
        ang = math.atan2(fwd.y, fwd.x)
        brim = add_prim("cyl", name + "_brim", loc=(head_c.x + fwd.x * r * 0.9, head_c.y + fwd.y * r * 0.9, hi.z - r * 0.6),
                        rot=(0, math.radians(-12), ang), scale=(r * 0.75, r * 0.9, 0.006), m=capm, col=ch["col"], vertices=32)
        for o in (cap, brim):
            for p in o.data.polygons: p.use_smooth = True
            parent_to_bone(o, ch, "Head"); extras.append(o)
    # name tag on chest (left side of chest)
    chest = bone_world(ch, "Spine2"); side = Vector((fwd.y, -fwd.x, 0))  # character's left? choose one side
    o_ = chest + side * 0.09 + Vector((0, 0, -0.04)) + fwd * 0.5
    p, n = surface_point(top, o_, -fwd)
    if p:
        tagm = mat("tag_white", (0.9, 0.9, 0.88), 0.4)
        tag = add_prim("cube", name + "_tag", loc=p + n * 0.006, scale=(0.045, 0.004, 0.018), m=tagm, col=ch["col"])
        tag.rotation_euler = (0, 0, math.atan2(n.y, n.x) - math.pi / 2)
        txt = text_obj(name + "_tagtxt", "SAM" if variant == 1 else "JAKE", 0.018, p + n * 0.011, (math.pi / 2, 0, math.atan2(n.y, n.x) - math.pi / 2 + math.pi * (0 if n.y < 0 else 1)), mat("ink", (0.02, 0.02, 0.02), 0.5), col=ch["col"])
        for o in (tag, txt): parent_to_bone(o, ch, "Spine2"); extras.append(o)
    ch["extras"] = extras
    return ch

def robber(name, idx):
    h = 1.86 if idx == 1 else 1.72
    ch = import_char(ASSET + "mr_man/scene.gltf", name, height=h)
    rest_eval(ch)
    hood_col = (0.012, 0.012, 0.014) if idx == 1 else (0.05, 0.05, 0.055)
    mask_col = (0.01, 0.01, 0.012) if idx == 1 else (0.025, 0.03, 0.05)
    hoodie = mat(f"hoodie_{idx}", hood_col, 0.9, noise=(250, 0.3))
    maskm = mat(f"mask_{idx}", mask_col, 0.95, noise=(600, 0.5))
    glove = mat("glove", (0.015, 0.015, 0.015), 0.5, noise=(300, 0.2))
    pants = mat(f"rpants_{idx}", (0.03, 0.035, 0.05) if idx == 1 else (0.04, 0.04, 0.035), 0.85, noise=(300, 0.2))
    shoes = mat("rshoes", (0.02, 0.02, 0.02), 0.6)
    for key in ("Hairmat", "Beardmat", "Moustachemat", "Eyewearmat"):
        o = mesh_by_mat(ch, key)
        if o: o.hide_render = True; o.hide_viewport = True
    top = mesh_by_mat(ch, "Topmat"); top.data.materials.clear(); top.data.materials.append(hoodie)
    bot = mesh_by_mat(ch, "Bottommat"); bot.data.materials.clear(); bot.data.materials.append(pants)
    sh = mesh_by_mat(ch, "Shoesmat"); sh.data.materials.clear(); sh.data.materials.append(shoes)
    body = [m for m in ch["meshes"] if len(m.data.vertices) == 9904][0]
    eyes = [m for m in ch["meshes"] if len(m.data.vertices) == 804][0]
    bpy.context.view_layer.update()
    # eye centers: split eyes mesh by x sign in world
    pts = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
    cx = sum(p.x for p in pts) / len(pts)
    eL = [p for p in pts if p.x < cx]; eR = [p for p in pts if p.x >= cx]
    cL = sum(eL, Vector()) / len(eL); cR = sum(eR, Vector()) / len(eR)
    mw = body.matrix_world
    eye_r = (cR - cL).length * 0.62
    def near_eye(b, p):
        c = mw @ p.center
        return min((c - cL).length, (c - cR).length) < eye_r
    def eye_band(b, p):  # skin in a horizontal slit across both eyes
        c = mw @ p.center; mid = (cL + cR) / 2
        return abs(c.z - mid.z) < eye_r * 0.42 and abs((c - mid).dot((cR - cL).normalized())) < (cR - cL).length * 0.95 and (c - mid).length < (cR - cL).length
    body.data.materials.append(body.data.materials[0])  # keep skin at slot 0
    assign_by_bone(body, [(lambda b, p: b in ("Head", "Neck", "HeadTop_End", "LeftEye", "RightEye") and not eye_band(b, p), maskm),
                          (has("Hand"), glove), (has("Arm", "Shoulder", "Spine", "Hips"), hoodie)])
    # hood bunched behind neck
    fwd = face_forward(ch)
    neck = bone_world(ch, "Neck")
    hood = add_prim("torus", name + "_hood", loc=neck - fwd * 0.03 + Vector((0, 0, 0.0)), m=hoodie, col=ch["col"],
                    major_radius=0.085 * h / 1.8, minor_radius=0.035 * h / 1.8)
    hood.scale = (1.15, 1.25, 0.9)
    for p in hood.data.polygons: p.use_smooth = True
    parent_to_bone(hood, ch, "Spine2")
    ch["extras"] = [hood]
    return ch

def manager(name):
    ch = import_char(ASSET + "dancer/source/Wave Hip Hop Dance (1).fbx", name, height=1.68)
    rest_eval(ch)
    T = ASSET + "dancer/textures/Sasha3_Coat_"
    skin = tex_mat("sasha_tex", T + "BaseColor.tga.png", T + "Normal.tga.png", T + "Roughness.tga.png")
    blouse = mat("blouse", (0.72, 0.78, 0.86), 0.6, noise=(300, 0.08))
    slacks = mat("slacks", (0.06, 0.065, 0.08), 0.7, noise=(300, 0.15))
    shoes = mat("mshoes", (0.02, 0.015, 0.012), 0.35)
    body = ch["meshes"][0]
    body.data.materials.clear(); body.data.materials.append(skin)
    hipz = bone_world(ch, "Hips").z + 0.02; bmw = body.matrix_world
    assign_by_bone(body, [(lambda b, p: b == "Hips" and (bmw @ p.center).z < hipz, slacks), (is_("Hips", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm", "LeftForeArm", "RightForeArm"), blouse),
                          (has("UpLeg", "Leg"), slacks), (has("Foot", "Toe"), shoes)])
    for p in body.data.polygons: p.use_smooth = True
    # lanyard: thin curve from both sides of neck down to a badge on the chest
    fwd = face_forward(ch); side = Vector((fwd.y, -fwd.x, 0))
    neck = bone_world(ch, "Neck"); chest = bone_world(ch, "Spine2")
    pa, na = surface_point(body, chest + fwd * 0.5 + Vector((0, 0, -0.06)), -fwd)
    extras = []
    if pa:
        badge_p = pa + na * 0.012
        cu = bpy.data.curves.new(name + "_lan", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.004
        sp = cu.splines.new("POLY")
        ptsl = [neck + side * 0.065 - fwd * 0.02 + Vector((0, 0, 0.02)), neck + side * 0.07 + fwd * 0.06,
                badge_p + side * 0.02 + Vector((0, 0, 0.05)) + na * 0.01, badge_p + Vector((0, 0, 0.035)),
                badge_p - side * 0.02 + Vector((0, 0, 0.05)) + na * 0.01, neck - side * 0.07 + fwd * 0.06, neck - side * 0.065 - fwd * 0.02 + Vector((0, 0, 0.02))]
        sp.points.add(len(ptsl) - 1)
        for i, q in enumerate(ptsl): sp.points[i].co = (*q, 1)
        lan = bpy.data.objects.new(name + "_lanyard", cu); ch["col"].objects.link(lan); cu.materials.append(mat("lanyard", (0.02, 0.1, 0.5), 0.5))
        badge = add_prim("cube", name + "_badge", loc=badge_p, scale=(0.03, 0.003, 0.04), m=mat("badge", (0.92, 0.92, 0.9), 0.3), col=ch["col"])
        badge.rotation_euler = (0, 0, math.atan2(na.y, na.x) - math.pi / 2)
        for o in (lan, badge): parent_to_bone(o, ch, "Spine2"); extras.append(o)
    ch["extras"] = extras
    return ch

def add_eyelids(ch):
    """upper-lid hemispheres over each eye, parented to Head. object rotation about local X: -40 open, 0 droopy, 85 closed"""
    import numpy as np
    eyes = [m for m in ch["meshes"] if any(s and "Eye" in s.name for s in m.data.materials)]
    skin_m = [s for m in ch["meshes"] for s in m.data.materials if s and "Skin" in s.name][0]
    img = [n for n in skin_m.node_tree.nodes if n.type == "TEX_IMAGE"][0].image
    px = np.array(img.pixels[:]).reshape(-1, 4)[:, :3]
    px = px[(px.sum(1) > 0.6)]; col = tuple(float(c) for c in np.median(px, 0))
    lidm = mat("lid_" + ch["name"], tuple(c ** 2.2 for c in col), 0.5)
    bpy.context.view_layer.update()
    lids = []
    for i, e in enumerate(eyes):
        lo, hi = world_bbox([e]); c = (lo + hi) / 2; r = max(hi.x - lo.x, hi.z - lo.z) / 2
        piv = bpy.data.objects.new(f"{ch['name']}_lid{i}", None); ch["col"].objects.link(piv); piv.location = c
        s = add_prim("sphere", f"{ch['name']}_lidmesh{i}", loc=c, scale=(r * 1.12, r * 1.12, r * 1.12), m=lidm, col=ch["col"], segments=24, ring_count=12)
        bm = bmesh.new(); bm.from_mesh(s.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context="VERTS"); bm.to_mesh(s.data); bm.free()
        for p in s.data.polygons: p.use_smooth = True
        s.modifiers.new("sol", "SOLIDIFY").thickness = 0.15
        s.parent = piv; s.matrix_parent_inverse = piv.matrix_world.inverted()
        parent_to_bone(piv, ch, "Head"); lids.append(piv)
    ch["lids"] = lids; ch["lid_rest"] = [l.rotation_euler.copy() for l in lids]
    return lids

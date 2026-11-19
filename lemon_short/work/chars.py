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
        pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def world_bbox(obs):
    pts = [o.matrix_world @ Vector(v) for o in obs for v in o.bound_box]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))

def deformed_pts(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg)
    return [ob.matrix_world @ v.co for v in e.data.vertices]

def surface_point(ob, origin, direction):
    dg = bpy.context.evaluated_depsgraph_get()
    mi = ob.matrix_world.inverted()
    ok, loc, nor, idx = ob.evaluated_get(dg).ray_cast(mi @ origin, (mi.to_3x3() @ direction).normalized())
    if not ok: return None, None
    return ob.matrix_world @ loc, (ob.matrix_world.to_3x3() @ nor).normalized()

def face_forward(ch):
    t = bone_world(ch, "LeftToeBase"); f = bone_world(ch, "LeftFoot")
    d = t - f; d.z = 0; return d.normalized()

def smooth_all(o):
    for p in o.data.polygons: p.use_smooth = True

def plaid(name, c1, c2, c3, scale=9.0):
    """procedural plaid: two perpendicular stripe waves multiplied"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord")
    out = None
    stripes = []
    for axis in (0, 1):
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs[0])
        mth = nt.nodes.new("ShaderNodeMath"); mth.operation = "MULTIPLY"; mth.inputs[1].default_value = scale
        nt.links.new(sep.outputs[axis], mth.inputs[0])
        fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(mth.outputs[0], fr.inputs[0])
        st = nt.nodes.new("ShaderNodeMath"); st.operation = "LESS_THAN"; st.inputs[1].default_value = 0.42
        nt.links.new(fr.outputs[0], st.inputs[0])
        th = nt.nodes.new("ShaderNodeMath"); th.operation = "MULTIPLY"; th.inputs[1].default_value = scale * 4
        nt.links.new(sep.outputs[axis], th.inputs[0])
        fr2 = nt.nodes.new("ShaderNodeMath"); fr2.operation = "FRACT"; nt.links.new(th.outputs[0], fr2.inputs[0])
        st2 = nt.nodes.new("ShaderNodeMath"); st2.operation = "LESS_THAN"; st2.inputs[1].default_value = 0.12
        nt.links.new(fr2.outputs[0], st2.inputs[0])
        stripes.append((st, st2))
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    nt.links.new(stripes[0][0].outputs[0], add.inputs[0]); nt.links.new(stripes[1][0].outputs[0], add.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.5
    nt.links.new(add.outputs[0], mul.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*c1, 1); mix.inputs["B"].default_value = (*c2, 1)
    nt.links.new(mul.outputs[0], mix.inputs["Factor"])
    th_add = nt.nodes.new("ShaderNodeMath"); th_add.operation = "MAXIMUM"
    nt.links.new(stripes[0][1].outputs[0], th_add.inputs[0]); nt.links.new(stripes[1][1].outputs[0], th_add.inputs[1])
    mix2 = nt.nodes.new("ShaderNodeMix"); mix2.data_type = "RGBA"; mix2.inputs["B"].default_value = (*c3, 1)
    nt.links.new(mix.outputs["Result"], mix2.inputs["A"]); nt.links.new(th_add.outputs[0], mix2.inputs["Factor"])
    # fabric noise
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 400
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(mix2.outputs["Result"], b.inputs["Base Color"])
    return m

def inflate(ob, strength, group=None):
    """push rest-pose vertices out along their normals (baked into the mesh, no modifier)"""
    me = ob.data
    gi = ob.vertex_groups[group].index if group else None
    S = ob.matrix_world.to_3x3()
    sc_ = (S @ Vector((1, 0, 0))).length      # mesh units per meter
    for v in me.vertices:
        w = 1.0
        if gi is not None:
            w = 0.0
            for g in v.groups:
                if g.group == gi: w = g.weight
        n = v.normal
        if n.length > 1e-6: v.co = v.co + n.normalized() * (strength * w / max(sc_, 1e-9))
    me.update()

def detach_rigid(ob, ch, bone):
    """bake current deformation, drop the armature modifier, put origin at center and parent to bone"""
    bpy.context.view_layer.update()
    pts = deformed_pts(ob)
    for md in list(ob.modifiers):
        if md.type == "ARMATURE": ob.modifiers.remove(md)
    ob.parent = None; ob.matrix_world = Matrix.Identity(4)
    for v, p in zip(ob.data.vertices, pts): v.co = p
    c = sum(pts, Vector()) / len(pts)
    for v in ob.data.vertices: v.co -= c
    ob.location = c
    for c_ in list(ob.users_collection): pass
    parent_to_bone(ob, ch, bone)
    return c

def wheeler():
    ch = import_char(ASSET + "cool_man/scene.gltf", "wheeler", height=1.84)
    rest_eval(ch)
    top = mesh_by_mat(ch, "Outfit_Top"); bot = mesh_by_mat(ch, "Outfit_Bottom"); foot = mesh_by_mat(ch, "Footwear")
    hair = mesh_by_mat(ch, "Wolf3D_Hair"); glasses = mesh_by_mat(ch, "Glasses"); head = mesh_by_mat(ch, "Wolf3D_Skin")
    body = mesh_by_mat(ch, "Wolf3D_Body"); eyes = [m for m in ch["meshes"] if any(s and "Eye" in s.name for s in m.data.materials)]
    glasses.hide_render = True; glasses.hide_viewport = True
    shirt = plaid("plaid", (0.32, 0.03, 0.03), (0.05, 0.06, 0.16), (0.75, 0.68, 0.45), scale=20.0)
    top.data.materials.clear(); top.data.materials.append(shirt)
    jeans = mat("jeans", (0.06, 0.11, 0.24), 0.9, noise=(500, 0.25))
    bot.data.materials.clear(); bot.data.materials.append(jeans)
    sneak = mat("sneakers", (0.8, 0.8, 0.78), 0.55, noise=(300, 0.08))
    foot.data.materials.clear(); foot.data.materials.append(sneak)
    hm = mat("w_hair", (0.02, 0.014, 0.01), 0.6, noise=(500, 0.3))
    hair.data.materials.clear(); hair.data.materials.append(hm)
    hc_ = hair.matrix_world.inverted() @ ((bone_world(ch, "Head") + bone_world(ch, "HeadTop_End")) / 2)
    for v in hair.data.vertices: v.co = hc_ + (v.co - hc_) * 0.93
    # bulk: baggy shirt + belly, baggy jeans
    bpy.context.view_layer.update()
    sp = bone_world(ch, "Spine"); sp1 = bone_world(ch, "Spine1"); fwd = face_forward(ch)
    vg = top.vertex_groups.new(name="belly"); mw = top.matrix_world
    for v in top.data.vertices:
        p = mw @ v.co; dz = p.z - (sp.z + sp1.z) / 2; front = (p - sp).dot(fwd)
        w = math.exp(-(dz / 0.17) ** 2) * max(0.0, min(1.0, 0.3 + front / 0.12))
        collar = max(0.0, min(1.0, (p.z - (bone_world(ch, "Spine2").z + 0.06)) / 0.08))
        vg.add([v.index], (0.35 + 0.65 * w) * (1 - 0.85 * collar), "REPLACE")
    inflate(top, 0.03, "belly")
    inflate(bot, 0.022)
    inflate(body, 0.006)
    # juice sheen on the face skin: animated coat weight (0 dry -> 1 wet)
    skin = head.data.materials[0]; b = skin.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Tint"].default_value = (1.0, 0.85, 0.25, 1); b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Coat IOR"].default_value = 1.45; b.inputs["Coat Weight"].default_value = 0.0
    nt = skin.node_tree; nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 260; nz.inputs["Detail"].default_value = 3
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Coat Normal"])
    ch["juice"] = b.inputs["Coat Weight"]; ch["skin_mat"] = skin
    # rigid eyes (for cross-eyed look)
    ch["eyes"] = []
    for e in eyes:
        c = detach_rigid(e, ch, "Head"); ch["eyes"].append(e)
    ch["eye_rest"] = [e.rotation_euler.copy() for e in ch["eyes"]]; ch["eye_scale"] = [e.scale.copy() for e in ch["eyes"]]
    ch.update(head=head, hair=hair, top=top, bot=bot, body=body, teeth=mesh_by_mat(ch, "Teeth"))
    goofy_parts(ch)
    return ch

def goofy_parts(ch):
    """tongue, uneven eyebrows, lemon slices in the ears - hidden unless keyed visible"""
    bpy.context.view_layer.update()
    head = ch["head"]; fwd = face_forward(ch); side = Vector((fwd.y, -fwd.x, 0)).normalized()
    hp = deformed_pts(head)
    hb = bone_world(ch, "Head"); ht = bone_world(ch, "HeadTop_End")
    teeth = deformed_pts(ch["teeth"]); tc = sum(teeth, Vector()) / len(teeth)
    parts = []
    # mouth front point
    mp, mn = surface_point(head, tc + fwd * 0.3 + Vector((0, 0, -0.012)), -fwd)
    tm = mat("tongue", (0.65, 0.12, 0.14), 0.35)
    tongue = add_prim("sphere", "w_tongue", loc=mp + fwd * 0.014 + side * 0.012 + Vector((0, 0, -0.004)), scale=(0.018, 0.026, 0.007), m=tm, col=ch["col"], segments=24, ring_count=12)
    tongue.rotation_euler = (math.radians(-35), math.radians(18), math.atan2(fwd.y, fwd.x) - math.pi / 2)
    smooth_all(tongue)
    # dark mouth slit behind the tongue
    lipm = mat("mouth_dark", (0.12, 0.03, 0.03), 0.6)
    mouth = add_prim("sphere", "w_mouth", loc=mp + fwd * 0.001 + side * 0.006 + Vector((0, 0, 0.006)), scale=(0.022, 0.005, 0.006), m=lipm, col=ch["col"], segments=20, ring_count=10)
    mouth.rotation_euler = (0, 0, math.atan2(fwd.y, fwd.x) - math.pi / 2); smooth_all(mouth)
    for o_ in (tongue, mouth): bpy.data.objects.remove(o_)   # removed at the user's request
    # eyebrows
    em = mat("brow", (0.015, 0.01, 0.008), 0.8)
    eyes_c = [e.matrix_world.translation for e in ch["eyes"]]
    for i, ec in enumerate(eyes_c):
        lift = 0.032 if i == 0 else 0.016
        bp, bn = surface_point(head, ec + Vector((0, 0, lift)) + fwd * 0.2, -fwd)
        brow = add_prim("cyl", f"w_brow{i}", loc=bp + bn * 0.002, scale=(0.0045, 0.0045, 0.019), m=em, col=ch["col"], vertices=12)
        tilt = 14 if i == 0 else -10
        brow.rotation_euler = (0, math.radians(90), math.atan2(side.y, side.x))
        brow.rotation_euler.rotate(Euler((0, 0, 0)))
        brow.matrix_world = Matrix.Translation(bp + bn * 0.002) @ Matrix.Rotation(math.radians(tilt), 4, fwd) @ Matrix.Rotation(math.atan2(side.y, side.x), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Diagonal((0.0045, 0.0045, 0.019, 1))
        bpy.data.objects.remove(brow)   # extra eyebrows removed at the user's request
    # lemon slices in ears: find the head extent along the side axis at ear height
    ez = (eyes_c[0].z + eyes_c[1].z) / 2 - 0.02
    hc = (hb + ht) / 2
    lemon_slice_m = lemon_slice_mat()
    for sgn in (1, -1):
        cand = [p for p in hp if abs(p.z - ez) < 0.025 and abs((p - hc).dot(fwd) + 0.01) < 0.03]
        ep = max(cand, key=lambda p: sgn * (p - hc).dot(side))
        sl = add_prim("cyl", f"w_ear_lemon{'L' if sgn > 0 else 'R'}", loc=ep + side * sgn * 0.004, scale=(0.026, 0.026, 0.004), m=lemon_slice_m, col=ch["col"], vertices=32)
        sl.matrix_world = Matrix.Translation(ep + side * sgn * 0.003 + fwd * 0.004) @ Matrix.Rotation(math.atan2(side.y, side.x), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Rotation(math.radians(sgn * 25), 4, "X") @ Matrix.Diagonal((0.024, 0.024, 0.004, 1))
        parts.append(sl)
    for o in parts:
        parent_to_bone(o, ch, "Head"); o.hide_render = True
    ch["goofy"] = parts
    return parts

_LSM = {}
def lemon_slice_mat():
    if "m" in _LSM: return _LSM["m"]
    m = bpy.data.materials.new("lemon_slice"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load("/home/user/My-videos/lemon_short/work/lemon_slice.png")
    nt.links.new(tc.outputs["Generated"], ti.inputs[0]); nt.links.new(ti.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.2; b.inputs["Subsurface Weight"].default_value = 0.2
    _LSM["m"] = m; return m
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.05, 1.05, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], grad.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.85, 0.75, 0.05, 1)
    cr.elements[1].position = 0.06; cr.elements[1].color = (0.95, 0.92, 0.65, 1)
    e = cr.elements.new(0.12); e.color = (0.95, 0.80, 0.15, 1)
    e = cr.elements.new(0.85); e.color = (0.98, 0.88, 0.25, 1)
    e = cr.elements.new(0.9); e.color = (0.95, 0.93, 0.7, 1)
    # segments: radial wave
    nt.links.new(grad.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.25; b.inputs["Subsurface Weight"].default_value = 0.3
    _LSM["m"] = m; return m

def lemon_mat():
    m = bpy.data.materials.get("lemon")
    if m: return m
    m = mat("lemon", (0.95, 0.78, 0.05), 0.35, noise=(900, 0.12))
    return m

# ---------------- mr_man variants ----------------
PEOPLE = {
    # name: height, top, bottom, shoes, hair(col or None=hidden), beard, moustache, glasses, extras
    "teller1":   dict(h=1.76, top=(0.85, 0.85, 0.83), bot=(0.08, 0.08, 0.1), shoes=(0.03, 0.02, 0.015), hair=(0.05, 0.03, 0.02), beard=False, mous=False, glasses=False, tie=(0.35, 0.03, 0.05)),
    "teller2":   dict(h=1.66, top=(0.55, 0.72, 0.85), bot=(0.12, 0.1, 0.09), shoes=(0.03, 0.02, 0.015), hair=(0.35, 0.18, 0.06), beard=False, mous=True, glasses=True, tie=(0.05, 0.12, 0.3)),
    "cop1":      dict(h=1.85, top=(0.02, 0.03, 0.09), bot=(0.02, 0.03, 0.09), shoes=(0.01, 0.01, 0.01), hair=(0.03, 0.02, 0.015), beard=False, mous=True, glasses=False, cop=True),
    "cop2":      dict(h=1.78, top=(0.025, 0.035, 0.1), bot=(0.025, 0.035, 0.1), shoes=(0.01, 0.01, 0.01), hair=(0.4, 0.3, 0.15), beard=False, mous=False, glasses=False, cop=True),
    "anchor":    dict(h=1.80, top=(0.04, 0.05, 0.08), bot=(0.04, 0.05, 0.08), shoes=(0.01, 0.01, 0.01), hair=(0.25, 0.25, 0.25), beard=False, mous=False, glasses=False, tie=(0.5, 0.05, 0.05), suit=True),
    "sci1":      dict(h=1.88, top=(0.9, 0.9, 0.9), bot=(0.15, 0.13, 0.1), shoes=(0.05, 0.03, 0.02), hair=(0.3, 0.3, 0.3), beard=True, mous=True, glasses=True, coat=True),
    "sci2":      dict(h=1.68, top=(0.9, 0.9, 0.9), bot=(0.1, 0.1, 0.12), shoes=(0.02, 0.02, 0.02), hair=None, beard=False, mous=False, glasses=True, coat=True),
    "viewer":    dict(h=1.78, top=(0.15, 0.32, 0.2), bot=(0.12, 0.12, 0.13), shoes=(0.7, 0.7, 0.7), hair=(0.08, 0.05, 0.03), beard=False, mous=False, glasses=False, hoodie=True),
}

def person(name):
    P = PEOPLE[name]
    ch = import_char(ASSET + "mr_man/scene.gltf", name, height=P["h"])
    rest_eval(ch)
    def setm(key, m):
        o = mesh_by_mat(ch, key); o.data.materials.clear(); o.data.materials.append(m); return o
    top = setm("Topmat", mat(f"top_{name}", P["top"], 0.75 if not P.get("coat") else 0.6, noise=(300, 0.08)))
    bot = setm("Bottommat", mat(f"bot_{name}", P["bot"], 0.8, noise=(400, 0.15)))
    setm("Shoesmat", mat(f"shoe_{name}", P["shoes"], 0.4))
    for key, on in (("Beardmat", P["beard"]), ("Moustachemat", P["mous"]), ("Eyewearmat", P["glasses"])):
        o = mesh_by_mat(ch, key)
        if not on: o.hide_render = True; o.hide_viewport = True
    hair = mesh_by_mat(ch, "Hairmat")
    if P["hair"] is None: hair.hide_render = True; hair.hide_viewport = True
    else:
        hm = mat(f"hair_{name}", P["hair"], 0.6, noise=(500, 0.3))
        hair.data.materials.clear(); hair.data.materials.append(hm)
        for key in ("Beardmat", "Moustachemat"):
            o = mesh_by_mat(ch, key); o.data.materials.clear(); o.data.materials.append(hm)
    bpy.context.view_layer.update()
    fwd = face_forward(ch); side = Vector((fwd.y, -fwd.x, 0)).normalized()
    extras = []
    ang = math.atan2(fwd.y, fwd.x)
    if P.get("tie"):
        chest = bone_world(ch, "Spine2"); neck = bone_world(ch, "Neck")
        p, n = surface_point(top, (chest + neck) / 2 + fwd * 0.5, -fwd)
        tm = mat(f"tie_{name}", P["tie"], 0.45)
        tie = add_prim("cube", name + "_tie", loc=p + n * 0.02 - Vector((0, 0, 0.11)), scale=(0.028, 0.004, 0.13), m=tm, col=ch["col"])
        tie.rotation_euler = (0, 0, ang - math.pi / 2)
        knot = add_prim("cube", name + "_knot", loc=p + n * 0.022 + Vector((0, 0, 0.03)), scale=(0.022, 0.008, 0.02), m=tm, col=ch["col"])
        knot.rotation_euler = (0, 0, ang - math.pi / 2)
        for o in (tie, knot): parent_to_bone(o, ch, "Spine2"); extras.append(o)
    if P.get("suit"):
        # lapels: white shirt V at the chest
        chest = bone_world(ch, "Spine2"); neck = bone_world(ch, "Neck")
        p, n = surface_point(top, (chest + neck) / 2 + fwd * 0.5, -fwd)
        sv = add_prim("cube", name + "_shirtV", loc=p + n * 0.014 - Vector((0, 0, 0.05)), scale=(0.05, 0.003, 0.09), m=mat("white_shirt", (0.9, 0.9, 0.9), 0.5), col=ch["col"])
        sv.rotation_euler = (0, 0, ang - math.pi / 2); parent_to_bone(sv, ch, "Spine2"); extras.append(sv)
        for e in extras[:2]: e.location += Vector()  # tie stays on top
    if P.get("cop"):
        head_c = (bone_world(ch, "Head") + bone_world(ch, "HeadTop_End")) / 2
        hairo = hair
        bodym = [m for m in ch["meshes"] if len(m.data.vertices) == 9904][0]
        bp_ = deformed_pts(bodym); top_z = max(p.z for p in bp_)
        band_z = top_z - 0.075
        ring = [p for p in bp_ if abs(p.z - band_z) < 0.012]
        hc2 = sum(ring, Vector()) / len(ring)
        r = max(((p - hc2).to_2d().length for p in ring)) * 1.06
        cm = mat("cop_cap", (0.015, 0.02, 0.05), 0.5)
        cap = add_prim("cone", name + "_cap", loc=(hc2.x, hc2.y, band_z + 0.066), m=cm, col=ch["col"], vertices=32, radius1=r * 1.0, radius2=r * 1.28, depth=0.036)
        cap.scale = (1.0, 1.1, 1.0); cap.rotation_euler = (0, 0, ang - math.pi / 2); smooth_all(cap)
        band = add_prim("cyl", name + "_band", loc=(hc2.x, hc2.y, band_z + 0.024), scale=(r * 1.0, r * 1.1, 0.024), m=mat("cop_band", (0.01, 0.01, 0.01), 0.3), col=ch["col"], vertices=32)
        band.rotation_euler = (0, 0, ang - math.pi / 2)
        bl = Vector((hc2.x, hc2.y, band_z)) + fwd * r * 1.0
        brim = add_prim("cyl", name + "_brim", loc=bl, m=mat("visor", (0.005, 0.005, 0.005), 0.15), col=ch["col"], vertices=32)
        brim.matrix_world = Matrix.Translation(bl) @ Matrix.Rotation(math.radians(-16), 4, side) @ Matrix.Rotation(ang - math.pi / 2, 4, "Z") @ Matrix.Diagonal((r * 0.75, r * 0.5, 0.005, 1))
        bc = Vector((hc2.x, hc2.y, band_z + 0.068)) + fwd * r * 1.17
        badge_c = add_prim("cyl", name + "_capbadge", loc=bc, m=mat("gold", (0.8, 0.6, 0.15), 0.25, metal=1.0), col=ch["col"], vertices=16)
        badge_c.matrix_world = Matrix.Translation(bc) @ Matrix.Rotation(ang - math.pi / 2, 4, "Z") @ Matrix.Rotation(math.radians(80), 4, "X") @ Matrix.Diagonal((0.017, 0.017, 0.003, 1))
        hairo.hide_render = True; hairo.hide_viewport = True  # cap covers the hair; sideburn color via skin
        for o in (cap, band, brim, badge_c): parent_to_bone(o, ch, "Head"); extras.append(o)
        # chest badge + belt
        chest = bone_world(ch, "Spine2")
        p, n = surface_point(top, chest + side * 0.08 + fwd * 0.5, -fwd)
        if p:
            bd = add_prim("cube", name + "_badge", loc=p + n * 0.004, scale=(0.022, 0.003, 0.028), m=mat("gold", (0.8, 0.6, 0.15), 0.25, metal=1.0), col=ch["col"])
            bd.rotation_euler = (0, 0, math.atan2(n.y, n.x) - math.pi / 2); parent_to_bone(bd, ch, "Spine2"); extras.append(bd)
        hip = bone_world(ch, "Hips")
        belt = add_prim("torus", name + "_belt", loc=hip + Vector((0, 0, 0.02)), m=mat("belt", (0.01, 0.01, 0.01), 0.3), col=ch["col"], major_radius=0.165 * P["h"] / 1.8, minor_radius=0.022)
        belt.scale = (1.0, 0.78, 1.0); belt.rotation_euler = (0, 0, ang)
        parent_to_bone(belt, ch, "Hips"); extras.append(belt)
    if P.get("coat"):
        # lab coat skirt: white cone from the hips down to mid-thigh
        hip = bone_world(ch, "Hips"); knee = bone_world(ch, "LeftLeg")
        cm = mat(f"top_{name}", P["top"], 0.6)
        L = (hip.z - knee.z) * 1.05
        skirt = add_prim("cone", name + "_coat", loc=hip - Vector((0, 0, L / 2 - 0.03)), scale=(1, 1, 1), m=cm, col=ch["col"], vertices=40, radius1=0.205 * P["h"] / 1.8, radius2=0.178 * P["h"] / 1.8, depth=L, end_fill_type="NOTHING")
        bm = bmesh.new(); bm.from_mesh(skirt.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if abs(math.degrees(math.atan2(f_.calc_center_median().y, f_.calc_center_median().x))) < 16], context="FACES")
        bm.to_mesh(skirt.data); bm.free()
        skirt.scale = (0.82, 1.0, 1.0); skirt.rotation_euler = (0, 0, ang)
        skirt.modifiers.new("s", "SOLIDIFY").thickness = 0.008; smooth_all(skirt)
        parent_to_bone(skirt, ch, "Hips"); ch["coat_skirt"] = skirt; extras.append(skirt)
        # pocket pen
        chest = bone_world(ch, "Spine2")
        p, n = surface_point(top, chest + side * 0.09 + fwd * 0.5, -fwd)
        if p:
            pen = add_prim("cyl", name + "_pen", loc=p + n * 0.008, scale=(0.005, 0.005, 0.05), m=mat("pen_blue", (0.02, 0.05, 0.4), 0.3), col=ch["col"], vertices=8)
            parent_to_bone(pen, ch, "Spine2"); extras.append(pen)
    if P.get("hoodie"):
        neck = bone_world(ch, "Neck")
        hood = add_prim("torus", name + "_hood", loc=neck - fwd * 0.035, m=top.data.materials[0], col=ch["col"], major_radius=0.085 * P["h"] / 1.8, minor_radius=0.035 * P["h"] / 1.8)
        hood.scale = (1.15, 1.25, 0.9); smooth_all(hood); parent_to_bone(hood, ch, "Spine2"); extras.append(hood)
    ch["extras"] = extras
    return ch

def cross_eyes(ch, amount, deg=17):
    """rotate each rigid eye about world up through its center so the pupils turn toward the nose"""
    bpy.context.view_layer.update()
    eyes = ch["eyes"]; c0 = (eyes[0].matrix_world.translation + eyes[1].matrix_world.translation) / 2
    fwd = face_forward(ch)
    for e, r in zip(eyes, ch["eye_rest"]):
        e.rotation_euler = r.copy(); bpy.context.view_layer.update()
        p = e.matrix_world.translation.copy(); to_c = c0 - p
        sgn = 1 if fwd.cross(to_c).z > 0 else -1
        e.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg * amount * sgn), 4, "Z") @ Matrix.Translation(-p) @ e.matrix_world

def mouth_from_eyes(ch, head, drop=0.072):
    bpy.context.view_layer.update()
    eyes = [m for m in ch["meshes"] if len(m.data.vertices) == 804][0]
    ep = deformed_pts(eyes); e = sum(ep, Vector()) / len(ep); fwd = face_forward(ch)
    p, _ = surface_point(head, Vector((e.x, e.y, e.z - drop)) + fwd * 0.3, -fwd)
    return p

def face_keys(ch, head, teeth, scale=1.0, mouth_pt=None, half_w=None, cav_depth=0.016):
    """procedural shape keys on a head mesh: smile, smirk (one-sided), jaw (open), oh (round open)"""
    bpy.context.view_layer.update()
    fwd = face_forward(ch); side = Vector((fwd.y, -fwd.x, 0)).normalized(); up = Vector((0, 0, 1))
    if teeth is not None:
        tp = deformed_pts(teeth); tc = sum(tp, Vector()) / len(tp)
        tw = max((p - tc).dot(side) for p in tp)
    else:
        tc = mouth_pt - fwd * 0.012; tw = half_w
    mw = head.matrix_world; mi = mw.inverted().to_3x3()
    # front surface point of the lips
    lp, _ = surface_point(head, tc + fwd * 0.3, -fwd)
    mouth = Vector((tc.x, tc.y, tc.z)) if lp is None else lp
    if mouth_pt is not None: mouth = mouth_pt
    if not head.data.shape_keys: head.shape_key_add(name="Basis")
    pts = deformed_pts(head)
    s = scale
    def add(name, fn):
        k = head.shape_key_add(name=name, from_mix=False)
        for i, p in enumerate(pts):
            d = fn(p)
            if d is not None and d.length > 1e-6: k.data[i].co = k.data[i].co + mi @ d
        k.value = 0.0
        return k
    corners = [mouth + side * tw * 1.25 * sg - fwd * 0.006 for sg in (1, -1)]
    def smile_fn(p, sides=(0, 1)):
        out = Vector()
        for k_ in sides:
            c = corners[k_]; sg = 1 if k_ == 0 else -1
            d = (p - c).length; w = math.exp(-(d / (0.022 * s)) ** 2)
            if (p - mouth).dot(fwd) < -0.04 * s: w = 0
            out += (up * 0.011 + side * sg * 0.006 - fwd * 0.004) * s * w
        # cheeks bunch up a little
        return out
    add("smile", smile_fn)
    add("smirk", lambda p: smile_fn(p, (0,)) * 1.25)
    def jaw_fn(p):
        below = mouth.z - p.z
        if below < -0.002 * s: return None
        lat = abs((p - mouth).dot(side)); front = (p - mouth).dot(fwd)
        if front < -0.07 * s: return None
        w = min(1.0, (below + 0.002 * s) / (0.012 * s)) * math.exp(-(lat / (0.05 * s)) ** 2) * math.exp(-(max(0, below - 0.05 * s) / (0.03 * s)) ** 2)
        return (-up * 0.016 - fwd * 0.003) * s * w
    add("jaw", jaw_fn)
    def oh_fn(p):
        d = (p - mouth); lat = d.dot(side); vz = d.z
        if d.dot(fwd) < -0.04 * s: return None
        r = math.sqrt(lat ** 2 + vz ** 2); w = math.exp(-(r / (0.03 * s)) ** 2)
        out = -side * lat * 0.35 * w
        if vz < 0: out += -up * 0.012 * s * min(1, -vz / (0.006 * s) + 0.3) * math.exp(-(lat / (0.035 * s)) ** 2)
        return out
    add("oh", oh_fn)
    # dark mouth cavity just behind the lips (hidden while the lips are closed)
    cav = add_prim("sphere", ch["name"] + "_mouthcav", loc=mouth - fwd * cav_depth - up * 0.004, scale=(0.02 * s, 0.01 * s, 0.012 * s), m=mat("mouth_cavity", (0.08, 0.01, 0.015), 0.7), col=ch["col"], segments=16, ring_count=8)
    cav.rotation_euler = (0, 0, math.atan2(fwd.y, fwd.x) - math.pi / 2)
    parent_to_bone(cav, ch, "Head")
    ch["face_keys"] = head.data.shape_keys; ch["mouth"] = mouth
    return head.data.shape_keys

def set_face(ch, f, **vals):
    keys = ch["face_keys"].key_blocks
    for n in ("smile", "smirk", "jaw", "oh"):
        keys[n].value = vals.get(n, 0.0); keys[n].keyframe_insert("value", frame=f)

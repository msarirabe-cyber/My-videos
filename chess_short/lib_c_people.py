"""Characters for 'The King's Chessboard': inventor (Cool Man), king + servants (Mr Man Walking).
Clothes are recolors plus fitted extra meshes skinned to the rig; eyelids for blinking."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import lib_char as C
import lib_people as P

COOL = "/home/user/My-videos/assets/characters/cool_man/scene.gltf"
MRMAN = "/home/user/My-videos/assets/characters/mr_man_walking/scene.gltf"


# ------------------------------------------------------------------ materials
def brocade(name, base, gold=(0.85, 0.6, 0.18), scale=60.0, amount=0.35, rough=0.55, obj_scale=1.0, dots=False, wraps=False):
    """Fabric with a woven gold motif (procedural). scale = cells per metre; obj_scale = the
    mesh object's world scale (object coordinates are in its local units)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (obj_scale,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = scale
    vor.feature = 'F1' if dots else 'DISTANCE_TO_EDGE'
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.18 if dots else 0.0
    ramp.color_ramp.elements[1].position = 0.22 if dots else 0.025
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*gold, 1); mix.inputs[7].default_value = (*base, 1)
    nt.links.new(ramp.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    mt = nt.nodes.new("ShaderNodeMix"); mt.data_type = 'FLOAT'
    mt.inputs[2].default_value = 0.9 * amount * 2; mt.inputs[3].default_value = 0.0
    nt.links.new(ramp.outputs["Color"], mt.inputs[0]); nt.links.new(mt.outputs[0], b.inputs["Metallic"])
    b.inputs["Roughness"].default_value = rough
    if wraps:   # diagonal cloth wraps (turban)
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.bands_direction = 'DIAGONAL'; wv.inputs["Scale"].default_value = 9
        wv.inputs["Distortion"].default_value = 2.0
        nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.01
        nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    else:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def cloth(name, col, rough=0.85, sheen=0.3, scale=900, bump=0.15):
    m = P.mat(name, col, rough, sheen=sheen)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def gold_mat(name="Gold", col=(1.0, 0.72, 0.28), rough=0.25):
    return P.mat(name, col, rough, metal=1.0)


def gem_mat(name, col):
    m = P.mat(name, col, 0.05)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.6; b.inputs["IOR"].default_value = 1.76
    b.inputs["Coat Weight"].default_value = 1.0
    return m


def set_material(o, m):
    o.data.materials.clear(); o.data.materials.append(m)


# ------------------------------------------------------------------ helpers
def mesh_by(ch, key):
    for o in ch["meshes"]:
        if o.material_slots and o.material_slots[0].material and key in o.material_slots[0].material.name:
            return o
    return None


def world_verts(o):
    return np.array([list(o.matrix_world @ v.co) for v in o.data.vertices])


def bone_weight_sum(o, keys):
    """Per-vertex sum of weights of vertex groups whose name contains any of keys."""
    idx = {g.index for g in o.vertex_groups if any(k in g.name for k in keys)}
    out = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        out[v.index] = sum(g.weight for g in v.groups if g.group in idx)
    return out


def skin_like(o, src, arm):
    """Give mesh o the armature deformation of src (nearest-surface interpolated weights)."""
    for g in src.vertex_groups:
        if g.name not in o.vertex_groups: o.vertex_groups.new(name=g.name)
    dt = o.modifiers.new("dt", 'DATA_TRANSFER'); dt.object = src
    dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=dt.name)
    # parent with the same parent/transform as src so the armature modifier works
    mw = o.matrix_world.copy()
    o.parent = src.parent; o.matrix_parent_inverse = src.matrix_parent_inverse.copy()
    o.matrix_world = mw
    am = o.modifiers.new("arm", 'ARMATURE'); am.object = arm
    # keep cloth modifiers after the armature
    return o


def to_local(o, ws):
    inv = o.matrix_world.inverted()
    return [inv @ Vector(w) for w in ws]


def cross_section(pts, z, dz=0.012):
    sel = pts[np.abs(pts[:, 2] - z) < dz]
    return sel


# ------------------------------------------------------------------ garments
def tunic_skirt(ch, coll, top, bottom, z_top, z_end, material, margin=0.018, flare=0.05,
                slit_from=None, name="skirt"):
    """Kurta / robe lower part: rings fitted around the legs from z_top down to z_end,
    open side slits below slit_from, skinned to the legs."""
    bpy.context.view_layer.update()
    legs = np.concatenate([world_verts(bottom)])
    floor = min(world_verts(o)[:, 2].min() for o in ch["meshes"] if o.type == 'MESH' and o.visible_get())
    z_end = floor + z_end
    tp = world_verts(top)
    N = 48; rings = []
    zs = np.linspace(z_top, z_end, 9)
    for k, z in enumerate(zs):
        sec = cross_section(legs, z)
        if len(sec) < 6: sec = cross_section(legs, z, 0.03)
        if k == 0:
            st = cross_section(tp, z + 0.01, 0.02)
            if len(st): sec = np.concatenate([sec, st])
        cx, cy = sec[:, 0].mean(), sec[:, 1].mean()
        t = k / (len(zs) - 1)
        rx = np.abs(sec[:, 0] - cx).max() + margin + flare * t
        ry = np.abs(sec[:, 1] - cy).max() + margin + flare * 0.6 * t
        rings.append((cx, cy, rx, ry, z))
    bm = bmesh.new(); vr = []
    for (cx, cy, rx, ry, z) in rings:
        vr.append([bm.verts.new((cx + rx * math.cos(2 * math.pi * i / N), cy + ry * math.sin(2 * math.pi * i / N), z)) for i in range(N)])
    slit_k = len(zs) if slit_from is None else int(np.searchsorted(-zs, -slit_from))
    for k in range(len(vr) - 1):
        for i in range(N):
            j = (i + 1) % N
            if k >= slit_k and i in (N - 1, N // 2 - 1):
                continue      # side slits at +x and -x
            bm.faces.new((vr[k][i], vr[k][j], vr[k + 1][j], vr[k + 1][i]))
    o = P.new_obj(ch["name"] + "_" + name, bm, material, coll)
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 1
    skin_like(o, bottom, ch["arm"])
    o.modifiers.move(o.modifiers.find("arm"), 0)
    return o


def vest_region(ch, top, vest_mat):
    """Paint a sleeveless V-neck vest onto the top: smooth per-vertex mask (colour attribute 'vest')
    mixing the kurta material with the vest material -> clean edges, no extra geometry."""
    arm_w = bone_weight_sum(top, ("Arm", "Hand", "Shoulder"))
    neck_w = bone_weight_sum(top, ("Neck", "Head"))
    ws = world_verts(top)
    nb = P.wpos(ch["arm"], C.pb(ch["arm"], "Neck")); L, F = P.body_frame(ch["arm"])
    def sstep(e0, e1, x):
        t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
    val = np.zeros(len(ws))
    for i, w in enumerate(ws):
        rel = Vector(w) - nb; side = abs(rel.dot(L)); fwd = rel.dot(F)
        v = 1.0 - sstep(0.15, 0.35, arm_w[i])                       # no sleeves
        v *= 1.0 - sstep(0.15, 0.45, neck_w[i]) * sstep(-0.10, -0.04, rel.z)
        v *= 1.0 - sstep(-0.09, -0.05, rel.z) * (1.0 if fwd < 0.02 else 0.0)   # hood / back collar stay cream
        vw = 0.012 + max(0.0, rel.z + 0.30) * 0.12                  # V opening half-width
        if fwd > 0: v *= sstep(vw, vw + 0.012, side)
        v *= 1.0 - sstep(0.17, 0.20, side)
        v *= sstep(-0.64, -0.60, rel.z)
        val[i] = v
    me = top.data
    if "vest" in me.color_attributes: me.color_attributes.remove(me.color_attributes["vest"])
    ca = me.color_attributes.new("vest", 'FLOAT_COLOR', 'POINT')
    for i in range(len(ws)): ca.data[i].color = (val[i], val[i], val[i], 1)
    # combine materials in the kurta material
    km = top.material_slots[0].material
    nt = km.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    kb = out.inputs["Surface"].links[0].from_node
    vt = vest_mat.node_tree
    # copy vest nodes by building a group-free duplicate: simplest is a second BSDF with the vest colour
    vb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    src = [n for n in vt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    vb.inputs["Base Color"].default_value = (0.035, 0.07, 0.055, 1); vb.inputs["Roughness"].default_value = 0.7
    vb.inputs["Sheen Weight"].default_value = 0.3
    attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "vest"
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.45; rp.color_ramp.elements[1].position = 0.55
    nt.links.new(attr.outputs["Fac"], rp.inputs["Fac"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rp.outputs["Color"], mx.inputs["Fac"])
    nt.links.new(kb.outputs[0], mx.inputs[1]); nt.links.new(vb.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return int((val > 0.5).sum())


def vest_from(ch, coll, top, material, push=0.007, name="vest", drop_front=True):
    """A sleeveless vest: copy of the top's torso (no sleeves), pushed out, open V at the front."""
    arm_w = bone_weight_sum(top, ("Arm", "ForeArm", "Hand", "Shoulder"))
    me = top.data.copy(); o = bpy.data.objects.new(ch["name"] + "_" + name, me)
    coll.objects.link(o); o.matrix_world = top.matrix_world.copy()
    o.parent = top.parent; o.matrix_parent_inverse = top.matrix_parent_inverse.copy()
    o.matrix_world = top.matrix_world.copy()
    bpy.context.view_layer.update()
    ws = world_verts(o)
    nb = P.wpos(ch["arm"], C.pb(ch["arm"], "Neck"))
    L, F = P.body_frame(ch["arm"])
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    kill = []
    for v in bm.verts:
        w = Vector(ws[v.index]); rel = w - nb
        if arm_w[v.index] > 0.35: kill.append(v); continue
        side = abs(rel.dot(L)); fwd = rel.dot(F)
        if drop_front and fwd > 0.03 and side < 0.012 + max(0.0, (rel.z + 0.30)) * 0.12 and rel.z > -0.30:
            kill.append(v); continue          # V-neck opening
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    for v in bm.verts: v.co += v.normal * (push / max(o.matrix_world.to_scale()[0], 1e-6))
    bm.to_mesh(me); bm.free()
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    set_material(o, material)
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.003 / max(o.matrix_world.to_scale()[0], 1e-6)
    return o


def turban(ch, coll, mat_cloth, height=0.10, bulge=1.18, jewel=None, feather=False, tilt=6):
    """Wrapped turban fitted over the skull (rings with twisted folds)."""
    arm = ch["arm"]; hb = C.pb(arm, "Head")
    pts = P.head_points(ch, 0)
    top = max(p.z for p in pts)
    base_z = top - 0.105
    hp = P.head_points(ch, base_z)
    cx = sum(p.x for p in hp) / len(hp); cy = sum(p.y for p in hp) / len(hp)
    rx, ry = P._ellipse_fit(hp, cx, cy, 0.008)
    bm = bmesh.new(); rings = []
    prof = [(1.0, 0.0), (1.08, 0.015), (1.16, 0.035), (bulge + 0.08, 0.06), (bulge + 0.1, 0.085), (bulge, 0.105),
            (0.95, 0.122), (0.6, 0.133), (0.0, 0.137)]
    N = 72
    for f, dz in prof:
        dz = dz * height / 0.10
        ring = []
        for i in range(N):
            a = 2 * math.pi * i / N
            # diagonal wraps: ridges that climb around the head
            wob = 1 + 0.035 * math.sin(2 * a + dz * 95) + 0.015 * math.sin(5 * a - dz * 40)
            ring.append(bm.verts.new((cx + (rx * f + 1e-4) * wob * math.cos(a), cy + (ry * f + 1e-4) * wob * math.sin(a), base_z + dz)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]): P.bridge(bm, a, b)
    o = P.new_obj(ch["name"] + "_turban", bm, mat_cloth, coll)
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    objs = [o]
    front = Vector((cx, cy - ry * (bulge + 0.12), base_z + 0.07 * height / 0.10))
    if jewel:
        g = gold_mat("TurbanGold")
        bmj = bmesh.new(); bmesh.ops.create_uvsphere(bmj, u_segments=20, v_segments=12, radius=0.016)
        j = P.new_obj(ch["name"] + "_jewelset", bmj, g, coll); j.location = front + Vector((0, -0.012, 0)); j.scale = (1.2, 0.5, 1.5)
        bmg = bmesh.new(); bmesh.ops.create_icosphere(bmg, subdivisions=2, radius=0.011)
        gem = P.new_obj(ch["name"] + "_gem", bmg, gem_mat("Gem", jewel), coll, smooth=False); gem.location = front + Vector((0, -0.02, 0.002)); gem.scale = (1.2, 0.8, 1.4)
        objs += [j, gem]
    if feather:
        bmf = bmesh.new(); n = 14; prev = None
        for i in range(n + 1):
            t = i / n
            p = front + Vector((0.004 * t, 0.06 * t * t + 0.005 * t, 0.02 + 0.17 * t))
            w = 0.022 * math.sin(math.pi * min(1, t * 1.15)) + 0.002
            a = bmf.verts.new(p + Vector((-w, 0, 0))); b = bmf.verts.new(p + Vector((w, 0, 0)))
            if prev: bmf.faces.new((prev[0], prev[1], b, a))
            prev = (a, b)
        fm = P.mat("Feather", (0.95, 0.93, 0.88), 0.7, sheen=1.0)
        fo = P.new_obj(ch["name"] + "_feather", bmf, fm, coll); fo.modifiers.new("t", 'SOLIDIFY').thickness = 0.002
        objs.append(fo)
    bpy.context.view_layer.update()                       # apply the jewel locations before tilting
    pivot = Vector((cx, cy + ry, base_z))
    R = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(-tilt), 4, 'X') @ Matrix.Translation(-pivot)
    for x in objs: x.matrix_world = R @ x.matrix_world
    bpy.context.view_layer.update()
    for x in objs: P.parent_to_bone(x, arm, hb.name)
    return objs


def necklace(ch, coll, surf_objs, n=30, r=0.0085, drop=0.12):
    """Gold bead necklace lying on the chest: a U-curve from one side of the neck to the other,
    each bead snapped to the nearest clothing/skin surface + its radius."""
    arm = ch["arm"]; nb = C.pb(arm, "Neck"); sp = C.pb(arm, "Spine2")
    bvh = P.bvh_union(surf_objs)
    n0 = P.wpos(arm, nb); L, F = P.body_frame(arm); Z = Vector((0, 0, 1))
    bm = bmesh.new()
    for k in range(n):
        a = math.pi * (k + 0.5) / n                     # 0 = left side, pi/2 = front, pi = right side
        g = n0 + L * (0.075 * math.cos(a)) + F * (0.09 * math.sin(a)) - Z * (0.02 + drop * math.sin(a) ** 2)
        loc, nor, _, _ = bvh.find_nearest(g)
        if loc is None: continue
        if nor.dot(g - n0 + Z * 0.05) < 0: nor = -nor
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r, matrix=Matrix.Translation(loc + nor * r * 1.05))
    o = P.new_obj(ch["name"] + "_necklace", bm, gold_mat("NeckGold"), coll)
    P.parent_to_bone(o, arm, sp.name)
    return [o]


def ring_around(objs, center, z, L, F, N=48, band=0.015, pad=0.006):
    """Ring hugging the outside of the given meshes at height z (max radial extent per direction)."""
    pts = np.concatenate([world_verts(o) for o in objs])
    sel = pts[np.abs(pts[:, 2] - z) < band]
    c = np.array([center.x, center.y])
    d = sel[:, :2] - c
    ang = np.arctan2(d[:, 1], d[:, 0]); rad = np.linalg.norm(d, axis=1)
    out = []
    for i in range(N):
        a = 2 * math.pi * i / N - math.pi
        m = np.abs((ang - a + math.pi) % (2 * math.pi) - math.pi) < math.radians(14)
        rr = rad[m].max() if m.any() else 0.15
        out.append(Vector((c[0] + (rr + pad) * math.cos(a), c[1] + (rr + pad) * math.sin(a), z)))
    return out


def sash(ch, coll, objs, material, z_rel=0.06, width=0.075, knot=True):
    """Waist sash (cummerbund) hugging the clothes, with a hanging knot end on one side."""
    arm = ch["arm"]; hb = C.pb(arm, "Hips")
    hp = P.wpos(arm, hb); L, F = P.body_frame(arm)
    bm = bmesh.new(); rows = []
    for z in (hp.z + z_rel, hp.z + z_rel + width):
        rows.append([bm.verts.new(p) for p in ring_around(objs, hp, z, L, F)])
    P.bridge(bm, rows[0], rows[1])
    if knot:   # hanging tail on the left hip, following the leg surface out-front
        base = hp + L * 0.12 + F * 0.10 + Vector((0, 0, z_rel))
        prev = None
        for i in range(6):
            t = i / 5; c = base - Vector((0, 0, 0.30 * t)) + F * (0.04 + 0.03 * t)
            a = bm.verts.new(c - L * 0.03); b = bm.verts.new(c + L * 0.03)
            if prev: bm.faces.new((prev[0], prev[1], b, a))
            prev = (a, b)
    o = P.new_obj(ch["name"] + "_sash", bm, material, coll)
    o.modifiers.new("t", 'SOLIDIFY').thickness = 0.004
    P.parent_to_bone(o, arm, hb.name)
    return [o]


# ------------------------------------------------------------------ eyelids
def eye_centers(ch, eye_objs=None, key=None):
    """Return [(center, radius)] of the two eyeballs."""
    out = []
    objs = eye_objs or []
    if key:
        o = mesh_by(ch, key); ws = np.array([list(w) for w in C.eval_verts(o)])
        # split left/right by x sign relative to mean
        mx = ws[:, 0].mean()
        for side in (ws[ws[:, 0] < mx], ws[ws[:, 0] >= mx]):
            c = side.mean(0); r = np.linalg.norm(side - c, axis=1).max()
            out.append((Vector(c), r))
    for o in objs:
        ws = np.array([list(w) for w in C.eval_verts(o)]); c = ws.mean(0)
        out.append((Vector(c), np.linalg.norm(ws - c, axis=1).max()))
    return out


def eyelids(ch, coll, eyes, skin_col):
    """Upper eyelids: skin-coloured caps around each eyeball, pivoting on the eye centre.
    Animate with set_lids(ch, frame, closed=0..1). Open = cap tucked up under the brow."""
    arm = ch["arm"]; hb = C.pb(arm, "Head")
    m = P.mat(ch["name"] + "_lid", skin_col, 0.6)
    lids = []
    L, F = P.body_frame(arm)
    for c, r in eyes:
        bm = bmesh.new()
        rr = r * 1.07
        N, M = 20, 8
        rows = []
        for j in range(M + 1):
            th = math.radians(5 + 100 * j / M)        # polar angle from straight up
            row = []
            for i in range(N + 1):
                ph = math.radians(-68 + 136 * i / N)  # azimuth around the front
                d = Vector((0, 0, math.cos(th))) + (F * math.cos(ph) + L * math.sin(ph)) * math.sin(th)
                row.append(bm.verts.new(c + d * rr))
            rows.append(row)
        for j in range(M):
            for i in range(N):
                bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
        o = P.new_obj(ch["name"] + "_lid", bm, m, coll)
        # pivot at the eye centre
        me = o.data
        for v in me.vertices: v.co -= c
        o.location = c
        o["axis"] = list(L)
        bpy.context.view_layer.update()
        P.parent_to_bone(o, arm, hb.name)
        o.rotation_mode = 'QUATERNION'
        o["q_closed"] = list(o.rotation_quaternion)
        lids.append(o)
    ch["lids"] = lids
    set_lids(ch, None, 0.0)          # open by default
    return lids


def set_lids(ch, frame, closed, open_deg=75):
    """closed: 0 = normal open, 1 = shut, negative = wide open (shock)."""
    from mathutils import Quaternion
    for o in ch.get("lids", []):
        base = Quaternion(o["q_closed"])
        ang = math.radians(-(1.0 - closed) * open_deg)      # rotate the cap up under the brow
        o.rotation_quaternion = base @ Quaternion(Vector(o["axis"]), ang)
        if frame is not None: o.keyframe_insert("rotation_quaternion", frame=frame)


def blink_track(ch, f0, f1, seed=1, every=(60, 150), wide=None):
    """Blinks every 2-5 s (4 frames each). wide: list of (fa, fb) frame ranges with wide-open eyes."""
    rnd = random.Random(seed); f = f0 + rnd.randint(10, 60)
    set_lids(ch, f0, 0.0)
    busy = [(a - 6, b + 6) for (a, b) in (wide or [])]
    while f < f1:
        if any(a <= f <= b for a, b in busy):
            f += rnd.randint(*every); continue
        set_lids(ch, f - 2, 0.0); set_lids(ch, f, 1.0); set_lids(ch, f + 2, 0.0)
        f += rnd.randint(*every)
    for (a, b) in (wide or []):
        set_lids(ch, a - 3, 0.0); set_lids(ch, a, -0.35); set_lids(ch, b, -0.35); set_lids(ch, b + 4, 0.0)


# ------------------------------------------------------------------ characters
def make_inventor(coll, name="Inventor"):
    ch = C.import_char(COOL, 1.78, name)
    C.clear_anim(ch["arm"])
    for k in ("Glasses",):
        g = mesh_by(ch, k); g.hide_render = True; g.hide_viewport = True
    top = mesh_by(ch, "Outfit_Top"); bot = mesh_by(ch, "Outfit_Bottom"); shoe = mesh_by(ch, "Footwear")
    hair = mesh_by(ch, "Hair"); skin = mesh_by(ch, "Skin")
    kurta = cloth("Kurta", (0.86, 0.80, 0.66), 0.85, sheen=0.4)
    set_material(top, kurta)
    set_material(bot, cloth("Churidar", (0.80, 0.74, 0.60), 0.9))
    set_material(shoe, cloth("Jutti", (0.30, 0.15, 0.06), 0.5, sheen=0.0))      # leather juttis
    P.recolor(hair, (0.02, 0.015, 0.01), sat=0, val=0.35, rough=0.4)
    bpy.context.view_layer.update()
    tp = world_verts(top); hem = tp[:, 2].min()
    ch["extras"] = []
    vest_region(ch, top, brocade("Vest", (0.03, 0.06, 0.05), (0.55, 0.45, 0.2), 140, 0.1, rough=0.7, obj_scale=top.matrix_world.to_scale()[0]))
    ch["eyes"] = eye_centers(ch, [o for o in ch["meshes"] if o.material_slots and "Eye" in o.material_slots[0].material.name])
    ch["extras"] += eyelids(ch, coll, ch["eyes"], (0.36, 0.20, 0.14))
    for o in [x for x in bpy.data.objects if x.name.startswith(name)]:
        if o.name in bpy.context.scene.collection.objects: P.link(o, coll)
    return ch


def make_king(coll, name="King"):
    ch = C.import_char(MRMAN, 1.76, name)
    C.clear_anim(ch["arm"])
    ew = mesh_by(ch, "Eyewear"); ew.hide_render = True; ew.hide_viewport = True
    top = mesh_by(ch, "Topmat"); bot = mesh_by(ch, "Bottommat"); shoe = mesh_by(ch, "Shoesmat")
    osc = top.matrix_world.to_scale()[0]
    robe = brocade("KingRobe", (0.30, 0.0, 0.015), (0.95, 0.66, 0.2), 70, 0.4, obj_scale=osc, dots=True)
    set_material(top, robe); set_material(bot, brocade("KingPants", (0.85, 0.75, 0.55), (0.9, 0.7, 0.3), 40, 0.2, obj_scale=osc))
    set_material(shoe, gold_mat("KingShoe", (0.9, 0.62, 0.22), 0.4))
    P.flatten_hair(mesh_by(ch, "Hairmat"), mesh_by(ch, "Bodymat_1"), 0.006)
    P.recolor(mesh_by(ch, "Beardmat"), (0.06, 0.05, 0.05), sat=0, val=0.5)
    P.recolor(mesh_by(ch, "Moustachemat"), (0.06, 0.05, 0.05), sat=0, val=0.5)
    bpy.context.view_layer.update()
    tp = world_verts(top); hem = tp[:, 2].min()
    ch["extras"] = []
    P.arms_down(ch["arm"]); bpy.context.view_layer.update()
    ch["extras"] += sash(ch, coll, [top, bot], brocade("Sash", (0.9, 0.62, 0.18), (1.0, 0.85, 0.45), 120, 0.6, rough=0.35))
    ch["extras"] += necklace(ch, coll, [top, mesh_by(ch, "Bodymat_1")])
    ch["extras"] += turban(ch, coll, brocade("KingTurban", (0.80, 0.25, 0.02), (1.0, 0.8, 0.35), 160, 0.35, wraps=True), height=0.12, bulge=1.25, jewel=(0.6, 0.02, 0.05), feather=True)
    C.clear_anim(ch["arm"]); bpy.context.view_layer.update()
    ch["eyes"] = eye_centers(ch, key="Bodymat_0")
    ch["extras"] += eyelids(ch, coll, ch["eyes"], (0.30, 0.16, 0.10))
    for o in [x for x in bpy.data.objects if x.name.startswith(name)]:
        if o.name in bpy.context.scene.collection.objects: P.link(o, coll)
    return ch


SERVANTS = [
    dict(name="ServantA", height=1.72, beard=True, moustache=True, turban=(0.92, 0.90, 0.85), skin=0.80, hair=0.05, sash=(0.45, 0.05, 0.05)),
    dict(name="ServantB", height=1.69, beard=False, moustache=True, turban=(0.88, 0.80, 0.62), skin=0.65, hair=0.03, sash=(0.05, 0.25, 0.12)),
    dict(name="ServantC", height=1.74, beard=False, moustache=False, turban=None, skin=0.92, hair=0.02, sash=(0.75, 0.42, 0.05)),
]


def make_servant(coll, k=0):
    d = SERVANTS[k]; name = d["name"]
    ch = C.import_char(MRMAN, d["height"], name)
    C.clear_anim(ch["arm"])
    ew = mesh_by(ch, "Eyewear"); ew.hide_render = True; ew.hide_viewport = True
    if not d["beard"]:
        b = mesh_by(ch, "Beardmat"); b.hide_render = True; b.hide_viewport = True
    if not d["moustache"]:
        m = mesh_by(ch, "Moustachemat"); m.hide_render = True; m.hide_viewport = True
    top = mesh_by(ch, "Topmat"); bot = mesh_by(ch, "Bottommat"); shoe = mesh_by(ch, "Shoesmat")
    white = cloth(name + "White", (0.88, 0.87, 0.83), 0.9, sheen=0.3)
    set_material(top, white); set_material(bot, cloth(name + "Dhoti", (0.86, 0.85, 0.80), 0.9))
    set_material(shoe, cloth(name + "Sandal", (0.32, 0.18, 0.08), 0.6, sheen=0.0))
    body = mesh_by(ch, "Bodymat_1")
    P.recolor(body, (1.0, 0.86, 0.75), sat=0.9, val=d["skin"])
    P.recolor(mesh_by(ch, "Hairmat"), (d["hair"],) * 3, sat=0, val=0.5)
    if d["turban"]: P.flatten_hair(mesh_by(ch, "Hairmat"), body, 0.006)
    bpy.context.view_layer.update()
    tp = world_verts(top); hem = tp[:, 2].min()
    ch["extras"] = []
    P.arms_down(ch["arm"]); bpy.context.view_layer.update()
    ch["extras"] += sash(ch, coll, [top, bot], cloth(name + "Sash", d["sash"], 0.8), width=0.06)
    C.clear_anim(ch["arm"]); bpy.context.view_layer.update()
    if d["turban"]:
        ch["extras"] += turban(ch, coll, cloth(name + "Turban", d["turban"], 0.85), height=0.085, bulge=1.1)
    ch["eyes"] = eye_centers(ch, key="Bodymat_0")
    ch["extras"] += eyelids(ch, coll, ch["eyes"], (0.32, 0.18, 0.12))
    for o in [x for x in bpy.data.objects if x.name.startswith(name)]:
        if o.name in bpy.context.scene.collection.objects: P.link(o, coll)
    return ch

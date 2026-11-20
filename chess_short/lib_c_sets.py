"""Sets for 'The King's Chessboard': throne room, Bellver castle restyled as an Indian palace,
chess table + board, lighting."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import lib_people as P

A = "/home/user/My-videos/assets/"
PH = "/home/user/chess_work/ph/"
THRONE_USD = A + "buildings/throne_room/Throne_room.usdz"
CASTLE_USD = A + "buildings/bellver_castle/Bellver_castle.usdz"
CHESS_FBX = A + "props/chess/chess.fbx"

ROOM = dict(floor=0.15, dais=0.687, dais_y=9.0, seat=Vector((0.0, 13.15, 1.14)), back_y=13.5)


def import_into(fn, coll, kind):
    before = set(bpy.data.objects)
    if kind == 'usd': bpy.ops.wm.usd_import(filepath=fn)
    elif kind == 'fbx': bpy.ops.import_scene.fbx(filepath=fn)
    else: bpy.ops.import_scene.gltf(filepath=fn)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        coll.objects.link(o)
    return new


def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs = []; fs = []
    for o in objs:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); me = e.to_mesh(); off = len(vs)
        vs += [e.matrix_world @ v.co for v in me.vertices]; fs += [tuple(i + off for i in p.vertices) for p in me.polygons]
        e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)


# ------------------------------------------------------------------ light
def world(sc, strength=0.8, sun_dir=(0.95, 0.0, 2.3), sun_energy=4.5, sun_col=(1.0, 0.83, 0.6), rot_z=0.0):
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(PH + "kloofendal_48d_partly_cloudy_puresky.hdr")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = rot_z
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    # warm the sky a little (golden afternoon)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 1
    mx.inputs[7].default_value = (1.0, 0.94, 0.86, 1)
    nt.links.new(env.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN')); sc.collection.objects.link(sun)
    sun.rotation_euler = sun_dir; sun.data.energy = sun_energy; sun.data.color = sun_col; sun.data.angle = math.radians(1.5)
    return sun


# ------------------------------------------------------------------ restyle helpers
def restyle_palace(mat, marble=True, gold_hue=(0.06, 0.17), keep_red=True, warm=(1.0, 0.95, 0.86), rough=0.35, floor_tex=None):
    """Recolour a textured material: yellow/orange -> metallic gold, pale/cream -> polished cream
    marble with faint veins, reds stay as rich red silk/lacquer."""
    nt = mat.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    inp = b.inputs["Base Color"]
    if not inp.links: return
    src = inp.links[0].from_socket
    hsv = nt.nodes.new("ShaderNodeSeparateColor"); hsv.mode = 'HSV'; nt.links.new(src, hsv.inputs["Color"])
    # gold mask: hue in gold range and saturated
    def band(x, lo, hi, soft=0.02):
        a = nt.nodes.new("ShaderNodeMapRange"); a.inputs["From Min"].default_value = lo - soft; a.inputs["From Max"].default_value = lo
        b2 = nt.nodes.new("ShaderNodeMapRange"); b2.inputs["From Min"].default_value = hi + soft; b2.inputs["From Max"].default_value = hi
        nt.links.new(x, a.inputs["Value"]); nt.links.new(x, b2.inputs["Value"])
        m = nt.nodes.new("ShaderNodeMath"); m.operation = 'MULTIPLY'
        nt.links.new(a.outputs[0], m.inputs[0]); nt.links.new(b2.outputs[0], m.inputs[1]); return m.outputs[0]
    hue_gold = band(hsv.outputs[0], *gold_hue)
    sat_hi = nt.nodes.new("ShaderNodeMapRange"); sat_hi.inputs["From Min"].default_value = 0.35; sat_hi.inputs["From Max"].default_value = 0.5
    nt.links.new(hsv.outputs[1], sat_hi.inputs["Value"])
    gm = nt.nodes.new("ShaderNodeMath"); gm.operation = 'MULTIPLY'; nt.links.new(hue_gold, gm.inputs[0]); nt.links.new(sat_hi.outputs[0], gm.inputs[1])
    # pale mask (cream walls)
    pale = nt.nodes.new("ShaderNodeMapRange"); pale.inputs["From Min"].default_value = 0.35; pale.inputs["From Max"].default_value = 0.15
    nt.links.new(hsv.outputs[1], pale.inputs["Value"])
    # marble colour = warm cream * veins
    cream = nt.nodes.new("ShaderNodeMix"); cream.data_type = 'RGBA'; cream.blend_type = 'MULTIPLY'; cream.inputs["Factor"].default_value = 1
    nt.links.new(src, cream.inputs[6]); cream.inputs[7].default_value = (*warm, 1)
    out_col = cream.outputs[2]
    if marble:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2; nz.inputs["Detail"].default_value = 10
        nz.inputs["Distortion"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        vr = nt.nodes.new("ShaderNodeValToRGB"); vr.color_ramp.elements[0].position = 0.45; vr.color_ramp.elements[0].color = (0.82, 0.78, 0.72, 1)
        vr.color_ramp.elements[1].position = 0.5; vr.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(nz.outputs["Fac"], vr.inputs["Fac"])
        mv = nt.nodes.new("ShaderNodeMix"); mv.data_type = 'RGBA'; mv.blend_type = 'MULTIPLY'
        nt.links.new(pale.outputs[0], mv.inputs["Factor"]); nt.links.new(cream.outputs[2], mv.inputs[6]); nt.links.new(vr.outputs["Color"], mv.inputs[7])
        out_col = mv.outputs[2]
    # deep crimson instead of bright red (hue near 0, saturated)
    redm = band(hsv.outputs[0], -0.2, 0.035)
    redm2 = nt.nodes.new("ShaderNodeMath"); redm2.operation = 'MULTIPLY'; nt.links.new(redm, redm2.inputs[0]); nt.links.new(sat_hi.outputs[0], redm2.inputs[1])
    dk = nt.nodes.new("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'
    nt.links.new(redm2.outputs[0], dk.inputs["Factor"]); nt.links.new(out_col, dk.inputs[6]); dk.inputs[7].default_value = (0.55, 0.42, 0.42, 1)
    out_col = dk.outputs[2]
    if floor_tex:
        # polished marble tiles on pale horizontal surfaces (floors, steps)
        geo = nt.nodes.new("ShaderNodeNewGeometry"); sn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sn.inputs["Vector"])
        up = nt.nodes.new("ShaderNodeMapRange"); up.inputs["From Min"].default_value = 0.85; up.inputs["From Max"].default_value = 0.95
        nt.links.new(sn.outputs["Z"], up.inputs["Value"])
        fm = nt.nodes.new("ShaderNodeMath"); fm.operation = 'MULTIPLY'; nt.links.new(up.outputs[0], fm.inputs[0]); nt.links.new(pale.outputs[0], fm.inputs[1])
        tc2 = nt.nodes.new("ShaderNodeTexCoord"); mp2 = nt.nodes.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (0.45, 0.45, 0.45)
        nt.links.new(tc2.outputs["Object"], mp2.inputs["Vector"])
        ft = nt.nodes.new("ShaderNodeTexImage"); ft.image = floor_tex; nt.links.new(mp2.outputs["Vector"], ft.inputs["Vector"])
        tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs["Factor"].default_value = 1
        nt.links.new(ft.outputs["Color"], tint.inputs[6]); tint.inputs[7].default_value = (1.05, 0.98, 0.88, 1)
        fmix = nt.nodes.new("ShaderNodeMix"); fmix.data_type = 'RGBA'
        nt.links.new(fm.outputs[0], fmix.inputs["Factor"]); nt.links.new(out_col, fmix.inputs[6]); nt.links.new(tint.outputs[2], fmix.inputs[7])
        out_col = fmix.outputs[2]
    # gold colour
    gmix = nt.nodes.new("ShaderNodeMix"); gmix.data_type = 'RGBA'
    nt.links.new(gm.outputs[0], gmix.inputs["Factor"]); nt.links.new(out_col, gmix.inputs[6]); gmix.inputs[7].default_value = (1.0, 0.70, 0.26, 1)
    nt.links.new(gmix.outputs[2], inp)
    for lk in list(b.inputs["Metallic"].links): nt.links.remove(lk)
    nt.links.new(gm.outputs[0], b.inputs["Metallic"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough; rr.inputs["To Max"].default_value = 0.22
    nt.links.new(gm.outputs[0], rr.inputs["Value"])
    for lk in list(b.inputs["Roughness"].links): nt.links.remove(lk)
    nt.links.new(rr.outputs[0], b.inputs["Roughness"])


# ------------------------------------------------------------------ drapes / banners
def drape(coll, name, top_center, width, height, facing, mat, folds=7, depth=0.08, gather=0.0, n=(40, 30)):
    """Hanging silk curtain: sinusoidal folds, slight swing-out at the bottom; facing = normal (Vector)."""
    f = Vector(facing).normalized(); s = Vector((0, 0, 1)).cross(f).normalized()
    bm = bmesh.new(); g = []
    for j in range(n[1] + 1):
        t = j / n[1]; row = []
        w = width * (1 - gather * t * (1 - t) * 2)
        for i in range(n[0] + 1):
            u = i / n[0] - 0.5
            p = top_center + s * (u * w) - Vector((0, 0, height * t)) + f * (depth * math.sin(2 * math.pi * folds * (u + 0.5)) * (0.6 + 0.4 * t))
            row.append(bm.verts.new(p))
        g.append(row)
    for j in range(n[1]):
        for i in range(n[0]): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    o = P.new_obj(name, bm, mat, coll)
    o.modifiers.new("t", 'SOLIDIFY').thickness = 0.01
    return o


def silk(name, col, gold_band=None):
    m = P.mat(name, col, 0.35, sheen=0.8)
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Coat Weight"].default_value = 0.2
    if gold_band:
        nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = gold_band; mr.inputs["From Max"].default_value = gold_band - 0.005
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (1.0, 0.72, 0.25, 1)
        # band near the bottom: Z(generated) < gold_band -> gold
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
        nt.links.new(mr.outputs[0], inv.inputs[1]); nt.links.new(inv.outputs[0], mx.inputs["Factor"])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        nt.links.new(inv.outputs[0], b.inputs["Metallic"])
    return m


def gltf_prop(coll, name, fn, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    new = import_into(fn, coll, 'gltf')
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z); root.scale = (scale,) * 3
    bpy.context.view_layer.update()
    return root, [o for o in new if o.type == 'MESH']


def cut_verts(o, pred):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    M = o.matrix_world
    kill = [v for v in bm.verts if pred(M @ v.co)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()
    return len(kill)


def pbr_mat(name, folder, scale=1.0, tint=(1, 1, 1), rough_mul=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(fn, non_color=False):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(PH + folder + "/" + fn)
        if non_color: t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    d = img("diff.jpg"); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 1
    nt.links.new(d.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    r = img("rough.jpg", True); mm = nt.nodes.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
    nt.links.new(r.outputs["Color"], mm.inputs[0]); nt.links.new(mm.outputs[0], b.inputs["Roughness"])
    n = img("nor.jpg", True); nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def room_lights(sc, coll):
    """Warm interior fill: big soft area lights under the roof + a warm glow behind the throne."""
    out = []
    for k, (x, y, z, e, size) in enumerate([(0, -8, 14, 2500, 10), (0, 3, 14, 2500, 10), (0, 11, 7.5, 600, 4), (-9, 0, 9, 900, 6), (9, 0, 9, 900, 6)]):
        L = bpy.data.lights.new(f"Fill{k}", 'AREA'); L.energy = e * 0.7; L.size = size; L.color = (1.0, 0.92, 0.8)
        o = bpy.data.objects.new(f"Fill{k}", L); coll.objects.link(o); o.location = (x, y, z)
        out.append(o)
    return out


# ------------------------------------------------------------------ throne room
PEOPLE = {f"Object_{i}" for i in range(0, 14)}      # royals, guests, guards


def throne_room(coll):
    new = import_into(THRONE_USD, coll, 'usd')
    meshes = []
    for o in new:
        if o.type != 'MESH': continue
        if o.name.split(".")[0] in PEOPLE:
            o.hide_render = True; o.hide_viewport = True; continue
        meshes.append(o)
        if o.name.split(".")[0] == "Object_20":       # a guard figure is merged into this mesh
            cut_verts(o, lambda w: w.x > 6.9 and w.y > 12.6)
        if o.name.split(".")[0] in ("Object_14", "Object_15", "Object_16", "Object_17"):   # decorative spear in front of the thrones
            cut_verts(o, lambda w: -2.2 < w.x < 1.2 and 11.4 < w.y < 12.75 and 0.74 < w.z < 4.0)
    done = set()
    for o in meshes:
        for s in o.material_slots:
            if s.material and s.material.name not in done:
                restyle_palace(s.material, floor_tex=bpy.data.images.load(PH + "floor_tiles_02/diff.jpg", check_existing=True)); done.add(s.material.name)
    # gold armrests on the central throne (the low-poly throne has none)
    gold = P.mat("ThroneGold", (1.0, 0.72, 0.28), 0.25, metal=1.0)
    arms = []
    sx = ROOM["seat"]
    for side in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        o = P.new_obj(f"Armrest{side}", bm, gold, coll, smooth=False)
        o.scale = (0.08, 0.46, 0.05); o.location = (sx.x + side * 0.36, sx.y - 0.02, sx.z + 0.21)
        bv = o.modifiers.new("bev", 'BEVEL'); bv.width = 0.02; bv.segments = 3
        bm2 = bmesh.new(); bmesh.ops.create_cube(bm2, size=1.0)
        post = P.new_obj(f"ArmPost{side}", bm2, gold, coll, smooth=False)
        post.scale = (0.05, 0.05, 0.21); post.location = (sx.x + side * 0.36, sx.y - 0.22, sx.z + 0.095)
        arms += [o, post]
    # silk curtains framing the dais and the arcade
    red = silk("SilkRed", (0.42, 0.02, 0.03), gold_band=0.07); gold_silk = silk("SilkGold", (0.9, 0.6, 0.15))
    cur = []
    for side in (-1, 1):
        cur.append(drape(coll, f"DaisCurtain{side}", Vector((side * 3.3, 9.6, 7.5)), 2.2, 7.3, (0, -1, 0), red, folds=6, gather=0.35))
        cur.append(drape(coll, f"DaisSash{side}", Vector((side * 2.5, 9.55, 7.5)), 0.5, 7.2, (0, -1, 0), gold_silk, folds=2, depth=0.04))
    for k, y in enumerate((-12.0, -6.0, 0.0, 4.5)):
        for side in (-1, 1):
            cur.append(drape(coll, f"ArcCurtain{k}_{side}", Vector((side * 8.6, y, 7.0)), 1.6, 6.8, (-side, 0, 0), red if k % 2 == 0 else gold_silk, folds=5, gather=0.3))
    return dict(meshes=meshes, armrests=arms, curtains=cur)


def treasure(coll, center, seed=3, n_coins=900, pile_r=0.7, pile_h=0.45):
    """Gold coin heap + brass vases/pots (Poly Haven CC0) + jewel chests made of gold boxes."""
    rnd = random.Random(seed)
    gold = P.mat("CoinGold", (1.0, 0.74, 0.3), 0.22, metal=1.0)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.012, radius2=0.012, depth=0.0025)
    coin_me = bpy.data.meshes.new("Coin"); bm.to_mesh(coin_me); bm.free(); coin_me.materials.append(gold)
    coins = []
    pts = bmesh.new()
    for i in range(n_coins):
        r = pile_r * math.sqrt(rnd.random()); a = rnd.random() * 2 * math.pi
        h = pile_h * max(0.0, 1 - r / pile_r) ** 1.3
        p = center + Vector((r * math.cos(a), r * math.sin(a), h + 0.002))
        v = pts.verts.new(p)
    # instance coins on vertices via geometry nodes-less approach: one mesh with many coins
    cm = bmesh.new()
    for v in pts.verts:
        M = Matrix.Translation(v.co) @ Matrix.Rotation(rnd.uniform(-0.6, 0.6), 4, 'X') @ Matrix.Rotation(rnd.uniform(-0.6, 0.6), 4, 'Y')
        bmesh.ops.create_cone(cm, cap_ends=True, segments=14, radius1=0.012, radius2=0.012, depth=0.0025, matrix=M)
    heap_core = bmesh.new()
    bmesh.ops.create_cone(heap_core, cap_ends=True, segments=32, radius1=pile_r * 0.98, radius2=0.02, depth=pile_h,
                          matrix=Matrix.Translation(center + Vector((0, 0, pile_h / 2 - 0.004))))
    core = P.new_obj("CoinHeapCore", heap_core, gold, coll)
    o = P.new_obj("CoinHeap", cm, gold, coll, smooth=False)
    pts.free()
    return [o, core]


# ------------------------------------------------------------------ castle
CASTLE_S = 3.4
COURT_R = 11.6
CASTLE_LIFT = 1.1
BANNER_TOP = 10.2
GALLERY_R = 13.9


def castle(coll, ground_z=0.0):
    new = import_into(CASTLE_USD, coll, 'usd')
    meshes = [o for o in new if o.type == 'MESH']
    root = [o for o in new if o.parent is None]
    piv = bpy.data.objects.new("CastleRoot", None); coll.objects.link(piv)
    for o in root: o.parent = piv
    # courtyard centre (scan coords) ~ (0.6, 2.8), ground ~19.4
    piv.scale = (CASTLE_S,) * 3
    piv.location = (-0.6 * CASTLE_S + 2.2, -2.8 * CASTLE_S - 1.54, ground_z - 19.4 * CASTLE_S + CASTLE_LIFT)
    bpy.context.view_layer.update()
    for o in meshes:      # remove the scan's blurry, sloped courtyard 'floor'
        cut_verts(o, lambda w: math.hypot(w.x, w.y) < COURT_R - 0.3 and w.z < ground_z + 2.6)
    for s_ in meshes[0].material_slots:
        restyle_palace(s_.material, marble=False, gold_hue=(0.07, 0.12), warm=(1.18, 1.0, 0.76), rough=0.75)
    # paved courtyard (the scan's courtyard floor is a blurry hole)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=COURT_R + 1.2)
    fl = P.new_obj("CourtFloor", bm, pbr_mat("CourtStone", "floor_pattern_02", 0.35, (1.05, 0.95, 0.82)), coll)
    fl.location = (0, 0, ground_z + 0.03)
    # red & gold silk banners hanging from the upper gallery, facing the centre
    red = silk("BannerRed", (0.45, 0.02, 0.03), gold_band=0.1); gold = silk("BannerGold", (0.9, 0.6, 0.15), gold_band=None)
    ban = []
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        p = Vector((math.cos(a), math.sin(a), 0)) * (GALLERY_R - 0.4) + Vector((0, 0, ground_z + BANNER_TOP))
        ban.append(drape(coll, f"CourtBanner{k}", p, 1.3, 4.2, -Vector((math.cos(a), math.sin(a), 0)), red if k % 2 else gold, folds=2, depth=0.05, n=(10, 20)))
    # surrounding land (the scan is a square tile): wide terrain plane slightly below the tile edges
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1200)
    land = P.new_obj("Land", bm, pbr_mat("Land", "aerial_grass_rock", 0.006, (0.75, 0.85, 0.6)), coll)
    land.location = (0, 0, ground_z - 26.0)
    return dict(meshes=meshes, root=piv, floor=fl, banners=ban, land=land)


# ------------------------------------------------------------------ chess
SQUARE = 0.06      # 6 cm squares -> a 48 cm playing field


def chess_set(coll, loc, rot_z=0.0, table=True):
    """Chinese tea table (Poly Haven CC0) with the Verfassen chess set on top. Returns square centres."""
    out = {}
    tz = 0.0
    if table:
        troot, tms = gltf_prop(coll, "TeaTable", PH + "chinese_tea_table/chinese_tea_table.gltf", loc, rot_z, 1.0)
        bpy.context.view_layer.update()
        tz = max((o.matrix_world @ Vector(c)).z for o in tms for c in o.bound_box)
        out["table"] = troot; out["table_meshes"] = tms
    new = import_into(CHESS_FBX, coll, 'fbx')
    board = [o for o in new if o.name.startswith("Plane")][0]
    pieces = [o for o in new if o is not board and o.type == 'MESH']
    # board square size in fbx units from a light square face
    me = board.data
    sq_faces = [p for p in me.polygons if p.material_index in (1, 2) and abs(p.normal.z) > 0.9]
    a = sq_faces[0]; size = math.sqrt(a.area)
    k = SQUARE / (size * board.matrix_world.to_scale()[0])
    piv = bpy.data.objects.new("ChessRoot", None); coll.objects.link(piv)
    for o in new:
        if o.parent is None: o.parent = piv
    piv.scale = (k,) * 3
    bpy.context.view_layer.update()
    bot = min((board.matrix_world @ Vector(c)).z for c in board.bound_box)
    piv.location = Vector((loc[0], loc[1], (tz if table else loc[2]) - bot + 0.0005)); piv.rotation_euler = (0, 0, rot_z)
    bpy.context.view_layer.update()
    # materials
    mats = {m.name: m for m in bpy.data.materials}
    def setc(n, col, rough=0.3, metal=0.0):
        m = mats.get(n)
        if not m: return
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    setc("light", (0.85, 0.80, 0.68), 0.25)          # ivory squares
    setc("dark", (0.05, 0.22, 0.13), 0.25)           # deep green squares
    setc("gold", (1.0, 0.72, 0.28), 0.25, 1.0)
    setc("Shedua", (0.30, 0.12, 0.05), 0.35)         # rosewood frame
    setc("white", (0.88, 0.84, 0.74), 0.3)           # ivory pieces
    setc("black", (0.03, 0.025, 0.02), 0.25)         # ebony pieces
    setc("Coppper", (0.95, 0.62, 0.3), 0.3, 1.0)
    # square centres in world space: board 8x8 grid from the square faces
    M = board.matrix_world
    cs = [M @ p.center for p in sq_faces]
    xs = sorted(set(round(c.x, 3) for c in cs)); ys = sorted(set(round(c.y, 3) for c in cs))
    top = max(c.z for c in cs)
    # build a local frame aligned with the board
    c0 = sum(cs, Vector()) / len(cs)
    R = Matrix.Rotation(rot_z, 3, 'Z')
    ex = R @ Vector((1, 0, 0)); ey = R @ Vector((0, 1, 0))
    def square(i):
        """i = 0..63, square 1 = a1 corner, row-major along the board's x, then y."""
        r, c = divmod(i, 8)
        return c0 + ex * ((c - 3.5) * SQUARE) + ey * ((r - 3.5) * SQUARE) + Vector((0, 0, top - c0.z))
    out.update(board=board, pieces=pieces, root=piv, square=square, top=top, ex=ex, ey=ey, center=c0)
    return out


def treasure2(coll, center, seed=3, radius=0.7, height=0.5, n_coins=2500, spill=60):
    """Rounded coin heap: gold heap surface (coin-cell texture) + instanced 3D coins on it + coins spilled
    flat on the floor around it."""
    import lib_c_props as PR
    rnd = random.Random(seed)
    h = PR.heap_mesh(f"Treasure{seed}", coll, center, radius, height, seed=seed, noise_amp=0.06)
    gold = bpy.data.materials.get("HeapGold")
    if gold is None:
        gold = P.mat("HeapGold", (1.0, 0.72, 0.28), 0.25, metal=1.0)
        nt = gold.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 55
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.004
        nt.links.new(vor.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    h.data.materials.clear(); h.data.materials.append(gold)
    ps = h.modifiers.new("coins", 'PARTICLE_SYSTEM').particle_system; st = ps.settings
    st.type = 'HAIR'; st.count = n_coins; st.hair_length = 1.0; st.render_type = 'OBJECT'
    cobj = bpy.data.objects.get("CoinInst")
    if cobj is None:
        cobj = bpy.data.objects.new("CoinInst", PR.coin_mesh()); bpy.context.scene.collection.objects.link(cobj)
        cobj.hide_render = True; cobj.hide_viewport = True; cobj.location = (0, 0, -100)
    st.instance_object = cobj; st.particle_size = 1.0; st.size_random = 0.15
    st.use_rotations = True; st.rotation_mode = 'NOR'; st.rotation_factor_random = 0.25; st.phase_factor_random = 2.0
    ps.seed = seed
    out = [h]
    for i in range(spill):
        r = radius * (1.02 + 0.5 * rnd.random() ** 2); a = rnd.random() * 2 * math.pi
        out.append(PR.coin(coll, f"Spill{seed}_{i}", center + Vector((r * math.cos(a), r * math.sin(a), 0.0015)), (0, 0, rnd.uniform(0, 6.3))))
    return out

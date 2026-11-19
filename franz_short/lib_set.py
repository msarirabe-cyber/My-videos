"""Eiffel Tower set: imported CC BY model (Johnson Martin), scaled, retextured,
plus PlatformFloor and a grippable 1912 railing at the jump spot."""
import bpy, bmesh, math
from mathutils import Vector

S = 1.0622            # raw units -> metres (deck top at jump spot -> 56.99 m)
RAW_BASE = 0.1286     # raw height of the leg bottoms
FLOOR_Z = 57.00       # top of PlatformFloor
RAIL_TOP = FLOOR_Z + 1.10   # 58.10, top surface of the flat top rail
RAIL_Y = -39.95       # railing line (front, -Y side, facing Champ de Mars)
FLOOR_Y0, FLOOR_Y1 = -35.75, -40.30   # PlatformFloor depth (inner -> outer)
FLOOR_X = 7.4
CUT_X = 4.25          # half-width of the cut in the edge panel


def raw_to_world(x, y, z):
    return Vector((x * S, -z * S, (y - RAW_BASE) * S))


def mat_iron():
    m = bpy.data.materials.new("Iron1912"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    bsdf = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.8; noise.inputs["Detail"].default_value = 8
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.035, 0.026, 0.019, 1)   # dark grime
    ramp.color_ramp.elements[1].color = (0.085, 0.06, 0.04, 1)    # ochre-brown paint
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    l.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    # frost on up-facing surfaces
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sep.inputs[0])
    fr = n.new("ShaderNodeMapRange"); fr.inputs["From Min"].default_value = 0.85; fr.inputs["From Max"].default_value = 1.0
    fr.inputs["To Max"].default_value = 0.55
    l.new(sep.outputs["Z"], fr.inputs["Value"])
    mix = n.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    l.new(fr.outputs["Result"], mix.inputs["Factor"])
    l.new(ramp.outputs["Color"], mix.inputs[6]); mix.inputs[7].default_value = (0.78, 0.8, 0.83, 1)
    l.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.72
    return m


def mat_simple(name, col, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def mat_planks():
    m = bpy.data.materials.new("Planks"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    brick = n.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 2.4; brick.inputs["Row Height"].default_value = 0.16
    brick.inputs["Mortar Size"].default_value = 0.006
    brick.inputs["Color1"].default_value = (0.10, 0.092, 0.082, 1); brick.inputs["Color2"].default_value = (0.075, 0.068, 0.06, 1)
    brick.inputs["Mortar"].default_value = (0.06, 0.04, 0.03, 1)
    brick.offset = 0.37
    l.new(tc.outputs["Object"], brick.inputs["Vector"])
    noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 9; noise.inputs["Detail"].default_value = 12
    frost = n.new("ShaderNodeMix"); frost.data_type = 'RGBA'
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.6; mr.inputs["From Max"].default_value = 0.8; mr.inputs["To Max"].default_value = 0.12
    l.new(tc.outputs["Object"], noise.inputs["Vector"]); l.new(noise.outputs["Fac"], mr.inputs["Value"])
    l.new(mr.outputs["Result"], frost.inputs["Factor"]); l.new(brick.outputs["Color"], frost.inputs[6])
    frost.inputs[7].default_value = (0.75, 0.78, 0.8, 1)
    l.new(frost.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    return m


def mat_ground():
    m = bpy.data.materials.new("FrostGround"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.15; noise.inputs["Detail"].default_value = 10
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.045, 0.055, 0.03, 1); ramp.color_ramp.elements[1].color = (0.30, 0.32, 0.34, 1)
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.85
    l.new(tc.outputs["Object"], noise.inputs["Vector"]); l.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    return m


def box(name, center, size, mat, coll):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = center; coll.objects.link(o)
    o.data.materials.append(mat)
    return o


def cyl_x(name, center, length, radius, mat, coll):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, location=center, rotation=(0, math.radians(90), 0), vertices=16)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    coll.objects.link(o); o.data.materials.append(mat)
    return o


def build_tower(coll):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath="/home/user/franz_work/assets/Eiffel_Tower.usdz")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        coll.objects.link(o)
    root = [o for o in new if o.parent is None][0]
    root.name = "EiffelTower_root"
    root.scale = (S, S, S)            # replaces the 0.01 cm->m import scale
    root.location = (0, 0, -RAW_BASE * S)
    bpy.context.view_layer.update()
    iron = mat_iron()
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        o.data.materials.clear(); o.data.materials.append(iron)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
        # cut the edge panel at the jump spot: split faces at x = +-CUT_X, then delete inside
        mw = o.matrix_world; inv = mw.inverted()
        bm = bmesh.new(); bm.from_mesh(o.data)
        def in_band(f):
            ws = [mw @ v.co for v in f.verts]
            return (min(w.y for w in ws) < -39.2 and max(w.y for w in ws) > -40.75 and
                    max(w.z for w in ws) > FLOOR_Z + 0.02 and min(w.z for w in ws) < 62.0 and
                    min(w.x for w in ws) < CUT_X and max(w.x for w in ws) > -CUT_X)
        band = [f for f in bm.faces if in_band(f)]
        if band:
            for sx in (-CUT_X, CUT_X):
                band = [f for f in bm.faces if f.is_valid and in_band(f)]
                geom = list(set([e for f in band for e in f.edges])) + band + list(set([v for f in band for v in f.verts]))
                co = inv @ Vector((sx, 0, 0)); no = (inv.to_3x3() @ Vector((1, 0, 0))).normalized()
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
            kill = []
            for f in bm.faces:
                c = mw @ f.calc_center_median()
                if abs(c.x) < CUT_X and -40.75 < c.y < -39.2 and FLOOR_Z + 0.02 < c.z < 62.0:
                    kill.append(f)
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(o.data); print("cut", len(kill), "faces from", o.name)
        bm.free()
        for p in o.data.polygons: p.use_smooth = False
    glass = mat_simple("PavilionGlass", (0.02, 0.022, 0.025), 0.12, 0.2)
    for o in meshes:
        mw = o.matrix_world; o.data.materials.append(glass); idx = len(o.data.materials) - 1
        for p in o.data.polygons:
            c = mw @ p.center
            if FLOOR_Z + 0.1 < c.z < 66.6 and pavilion_footprint(c):
                p.material_index = idx
    return root, meshes


def pavilion_footprint(c):
    """The three pavilions on the first platform (from the raw-file analysis), in world metres."""
    rx, rz = c.x / S, -c.y / S          # back to raw x / raw z
    return ((-10.5 < rx < 10.5 and 17.5 < abs(rz) < 33.8) or (-33.8 < rx < -17.5 and -10.5 < rz < 10.5) or
            (17.5 < rx < 33.8 and -10.5 < rz < 10.5))


def build_floor_and_railing(coll):
    planks = mat_planks()
    rail_m = mat_simple("RailIron", (0.03, 0.024, 0.018), 0.5, 0.6)
    yc = (FLOOR_Y0 + FLOOR_Y1) / 2; dy = abs(FLOOR_Y1 - FLOOR_Y0)
    floor = box("PlatformFloor", (0, yc, FLOOR_Z - 0.03), (2 * FLOOR_X, dy, 0.06), planks, coll)
    parts = [floor]
    # posts every 1.2 m; thick end posts hide the cut ends of the panel
    xs = [-CUT_X + 0.04 + i * (2 * CUT_X - 0.08) / 7 for i in range(8)]
    for i, x in enumerate(xs):
        w = 0.09 if i in (0, 7) else 0.05
        parts.append(box(f"RailPost{i}", (x, RAIL_Y, FLOOR_Z + 0.525), (w, w, 1.05), rail_m, coll))
    L = 2 * CUT_X
    parts.append(box("RailTop", (0, RAIL_Y, RAIL_TOP - 0.025), (L, 0.12, 0.05), rail_m, coll))   # flat, 12 cm wide
    parts.append(cyl_x("RailStep", (0, RAIL_Y, FLOOR_Z + 0.45), L, 0.022, rail_m, coll))        # foothold at 0.45 m
    parts.append(box("RailBottom", (0, RAIL_Y, FLOOR_Z + 0.06), (L, 0.05, 0.03), rail_m, coll))
    # balusters (slender vertical bars) between bottom rail and top rail
    n = int(L / 0.15)
    for i in range(n + 1):
        x = -CUT_X + 0.1 + i * (L - 0.2) / n
        parts.append(box(f"Baluster{i}", (x, RAIL_Y, FLOOR_Z + 0.575), (0.014, 0.014, 0.97), rail_m, coll))
    return floor, parts


def build_ground(coll):
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, 0))
    g = bpy.context.active_object; g.name = "ChampDeMars"
    for c in g.users_collection: c.objects.unlink(g)
    coll.objects.link(g); g.data.materials.append(mat_ground())
    return g


def build_paris(coll, seed=3):
    import random
    rnd = random.Random(seed)
    roof = mat_simple("Roofs", (0.05, 0.055, 0.065), 0.6, 0.3)
    wall = mat_simple("Stone", (0.30, 0.27, 0.22), 0.85)
    objs = []
    for i in range(260):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(350, 1400)
        x, y = r * math.cos(a), r * math.sin(a)
        if -300 < x < 300 and -1000 < y < -150:   # keep the Champ de Mars open in front
            continue
        w, d, h = rnd.uniform(25, 60), rnd.uniform(15, 40), rnd.uniform(16, 24)
        b = box(f"Bldg{i}", (x, y, h / 2), (w, d, h), wall, coll); b.rotation_euler.z = a
        rf = box(f"Roof{i}", (x, y, h + 3), (w, d * 0.8, 6), roof, coll); rf.rotation_euler.z = a
        objs += [b, rf]
    return objs


def setup_world(scene, sun_elev=22, sun_rot=200):
    w = bpy.data.worlds.new("Winter"); scene.world = w; w.use_nodes = True
    n = w.node_tree.nodes; l = w.node_tree.links
    sky = n.new("ShaderNodeTexSky")
    try:
        sky.sky_type = 'NISHITA'
    except TypeError:
        pass
    if hasattr(sky, "sun_disc"): sky.sun_disc = False
    for attr, v in (("sun_elevation", math.radians(sun_elev)), ("sun_rotation", math.radians(sun_rot)),
                    ("air_density", 3.0), ("dust_density", 6.0)):
        if hasattr(sky, attr): setattr(sky, attr, v)
    bg = n["Background"]; bg.inputs["Strength"].default_value = 1.0
    mixw = n.new("ShaderNodeMix"); mixw.data_type = 'RGBA'; mixw.inputs["Factor"].default_value = 0.85
    l.new(sky.outputs[0], mixw.inputs[6]); mixw.inputs[7].default_value = (0.50, 0.55, 0.62, 1)   # cold overcast gray
    l.new(mixw.outputs[2], bg.inputs[0])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 0.55; sun.data.color = (0.94, 0.96, 1.0); sun.data.angle = math.radians(12)
    sun.rotation_euler = (math.radians(90 - sun_elev), 0, math.radians(sun_rot - 90))
    scene.collection.objects.link(sun)
    return sun


def build_all(scene):
    coll = bpy.data.collections.new("Set"); scene.collection.children.link(coll)
    root, tower = build_tower(coll)
    floor, rail = build_floor_and_railing(coll)
    import lib_paris
    paris = lib_paris.build_paris(coll)          # 1912 Paris: streets, Champ de Mars, Seine, landmarks
    ground = [o for o in paris if o.name == "ChampDeMars"][0]
    setup_world(scene)
    return dict(root=root, tower=tower, floor=floor, rail=rail, ground=ground, paris=paris)

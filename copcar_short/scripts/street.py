"""Night suburban street for copcar_short.
Layout (metres): road along Y, 8 m wide (x -4..4), 15 cm curbs, 1.8 m sidewalks, lawns, houses ~15 m from the centre.
The GREY CAR is parked at the west curb (x = -2.6) facing -Y, its driver door (+X) toward the road.
    import street; S = street.build()
Assets: assets/buildings/suburban_house + suburban_shabby_house (CC BY), Poly Haven (CC0): asphalt_02,
concrete_pavement, grass_path_2, street_lamp_01, shrub_01/02, fire_hydrant, qwantani_night_puresky."""
import os, glob, math, bpy, bmesh
from mathutils import Vector, Matrix
import assets_load, car, sedan

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
PH = os.path.join(HERE, "..", "polyhaven")
ROAD = 3.2                                   # half width of the asphalt (6.4 m residential street)
CAR_AT = Vector((-2.2, 0.0, 0.0))
SEDAN_B_AT = (1.95, 0.3)                      # the locked car the idiot tries first, across the street
LAMP_AT = Vector((-ROAD - 0.85, 2.6, 0.15))        # streetlight just behind the grey car, on the sidewalk


def _img(path, colour=True):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    return im


def pbr(name, tex_dir, scale, tint=None, rough_add=0.0):
    """Poly Haven texture set -> material using object-space (world) box mapping so tiling is real-world"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1 / scale)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])

    def tex(pattern, colour):
        f = glob.glob(os.path.join(PH, tex_dir, pattern))
        if not f:
            return None
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(f[0], colour)
        t.projection = 'BOX'; t.projection_blend = 0.2
        nt.links.new(mp.outputs[0], t.inputs[0])
        return t
    d = tex("*diff*", True)
    if d:
        src = d.outputs[0]
        if tint:
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (*tint, 1)
            nt.links.new(src, mix.inputs[6]); src = mix.outputs[2]
        nt.links.new(src, bs.inputs['Base Color'])
    r = tex("*rough*", False)
    if r:
        if rough_add:
            ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.use_clamp = True
            ad.inputs[1].default_value = rough_add
            nt.links.new(r.outputs[0], ad.inputs[0]); nt.links.new(ad.outputs[0], bs.inputs['Roughness'])
        else:
            nt.links.new(r.outputs[0], bs.inputs['Roughness'])
    n = tex("*nor_gl*", False)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    return m


def _box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def _gltf(model, keep=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glob.glob(os.path.join(PH, model, "*.gltf"))[0])
    new = [o for o in bpy.data.objects if o not in before]
    if keep:
        for o in list(new):
            if o.type == 'MESH' and o.name not in keep:
                bpy.data.objects.remove(o); new.remove(o)
    return new


def _place(objs, at, rot_deg=0.0, centre=None):
    """move a set of imported objects (roots) to `at`, rotating about z"""
    roots = [o for o in objs if o.parent is None or o.parent not in objs]
    e = bpy.data.objects.new("grp", None); bpy.context.scene.collection.objects.link(e)
    for o in roots:
        mw = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw
        if centre is not None:
            o.location -= Vector(centre)
    e.location = at; e.rotation_euler = (0, 0, math.radians(rot_deg))
    return e


def world_night():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Night"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = _img(glob.glob(os.path.join(PH, "qwantani_night_puresky", "*.hdr"))[0])
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 0.22
    # tint toward moonlit blue
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (0.55, 0.7, 1.0, 1)
    nt.links.new(env.outputs[0], mix.inputs[6]); nt.links.new(mix.outputs[2], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    # moonlight
    L = bpy.data.lights.new("Moon", 'SUN'); L.energy = 0.12; L.color = (0.62, 0.74, 1.0); L.angle = math.radians(1.0)
    o = bpy.data.objects.new("Moon", L); sc.collection.objects.link(o)
    o.rotation_euler = (math.radians(55), 0, math.radians(-140))
    return w


def streetlight(at, rot=0.0):
    objs = _gltf("street_lamp_01")
    g = _place(objs, at, rot)
    # warm sodium-ish light under the lamp head (lamp is 3.87 m) + a glowing bulb material
    L = bpy.data.lights.new("StreetLight", 'SPOT'); L.energy = 1400; L.color = (1.0, 0.68, 0.38)
    L.spot_size = math.radians(140); L.spot_blend = 0.6; L.shadow_soft_size = 0.25
    o = bpy.data.objects.new("StreetLight", L); bpy.context.scene.collection.objects.link(o)
    o.location = Vector(at) + Vector((0, 0, 3.18)); o.rotation_euler = (0, 0, 0)
    glow = bpy.data.lights.new("StreetGlow", 'POINT'); glow.energy = 40; glow.color = (1.0, 0.75, 0.45)
    glow.shadow_soft_size = 0.15
    og = bpy.data.objects.new("StreetGlow", glow); bpy.context.scene.collection.objects.link(og)
    og.location = Vector(at) + Vector((0, 0, 3.6))
    for ob in objs:
        if ob.type == 'MESH':
            ob.visible_shadow = False          # the lantern must not block its own light
            for m in ob.data.materials:
                if m and ("glass" in m.name.lower() or "light" in m.name.lower() or "bulb" in m.name.lower()):
                    b = m.node_tree.nodes.get("Principled BSDF")
                    if b:
                        b.inputs['Emission Color'].default_value = (1.0, 0.75, 0.45, 1)
                        b.inputs['Emission Strength'].default_value = 6.0
    return g


def build(with_sedans=True):
    sc = bpy.context.scene
    world_night()
    asphalt = pbr("asphalt", "asphalt_02", 3.0, tint=(0.75, 0.75, 0.78))
    concrete = pbr("concrete", "concrete_pavement", 1.5)
    curbm = pbr("curb", "concrete_pavement", 1.0, tint=(0.85, 0.85, 0.85))
    grass = pbr("lawn", "grass_path_2", 2.0, tint=(0.55, 0.75, 0.45), rough_add=0.2)
    Y0, Y1 = -60, 60
    _box("Road", -ROAD, ROAD, Y0, Y1, -0.05, 0.0, asphalt)
    for s in (-1, 1):
        _box(f"Curb{s}", *sorted((s * ROAD, s * (ROAD + 0.2))), Y0, Y1, -0.05, 0.15, curbm, bevel=0.02)
        x0, x1 = sorted((s * (ROAD + 0.2), s * (ROAD + 2.0)))
        _box(f"Sidewalk{s}", x0, x1, Y0, Y1, -0.05, 0.15, concrete, bevel=0.01)
        x0, x1 = sorted((s * (ROAD + 2.0), s * 40.0))
        _box(f"Lawn{s}", x0, x1, Y0, Y1, -0.05, 0.13, grass)
    # houses (scaled to 7 m roof ridge), facing the road
    H = os.path.join(ROOT, "assets", "buildings")
    houses = [("suburban_house/Suburban_House.usdz", (-16.0, 6.0), -90), ("suburban_shabby_house/Suburban_shabby_house.usdz", (-15.0, -14.0), 180),
              ("suburban_shabby_house/Suburban_shabby_house.usdz", (15.0, 3.0), 0), ("suburban_house/Suburban_House.usdz", (16.0, -16.0), 90)]
    for i, (p, at, rot) in enumerate(houses):
        r, ms = assets_load.load_usdz(os.path.join(H, p), f"House{i}", height=7.0)
        r.matrix_world = Matrix.Translation((at[0], at[1], 0.13)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ r.matrix_world
    # the grey car
    C = car.build()
    C["root"].matrix_world = Matrix.Translation(CAR_AT) @ C["root"].matrix_world
    C["at"] = CAR_AT.copy()
    if with_sedans:
        sedan.build("maroon", at=(-2.2, -8.6), heading_deg=0, name="SedanA")
        S_B = sedan.build("beige", at=SEDAN_B_AT, heading_deg=180, name="SedanB")
    lamps = [streetlight(LAMP_AT), streetlight((-ROAD - 0.85, -26.0, 0.15)), streetlight((ROAD + 0.85, 16.0, 0.15), 180)]
    # shrubs along the lawns, a hydrant by the curb
    for at, rot in (((-7.5, 9.0, 0.13), 0), ((7.2, -6.0, 0.13), 90), ((-7.2, -7.0, 0.13), 30)):
        _place(_gltf("shrub_01"), at, rot)
    _place(_gltf("fire_hydrant", keep={"fire_hydrant", "fire_hydrant_cap_01", "fire_hydrant_chain"}), (-ROAD - 0.75, -8.0, 0.15), 90)
    return dict(car=C, lamps=lamps, sedanB=S_B if with_sedans else None)

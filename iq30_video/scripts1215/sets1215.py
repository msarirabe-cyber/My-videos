"""iq30 scenes 12-15 sets + looks.
Models (assets/, CC BY): power plant (Power_plant.blend), water treatment plant (OsmoV3.blend + Osso0.png),
air traffic control tower (USDZ), NYC Manhattan (glTF), living room (USDZ), street = scenes 10-11 street
(low_road surfaces + elbolillo Buildings both sides). Skies: Poly Haven CC0 HDRIs (fetch_ph.sh).
Looks: golden late afternoon (12), golden -> dusk -> dark (13), night (14: blue moon + warm glow sticks),
dawn -> morning daylight (15)."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE + '/../scripts'); sys.path.insert(0, HERE + '/../scripts1011')
REPO = os.path.abspath(HERE + '/../..'); A = REPO + '/assets/'
PH = os.path.expanduser('~/work/ph/')

def _new(fn):
    b = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in b]

def _holder(name, objs, scale, loc=(0, 0, 0), heading=0.0, ground=True):
    h = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(h)
    for o in objs:
        if o.parent is None: o.parent = h
    h.scale = (scale,) * 3; bpy.context.view_layer.update()
    if ground:
        ms = [o for o in objs if o.type == 'MESH']
        z = min((o.matrix_world @ Vector(c)).z for o in ms for c in o.bound_box)
        h.location.z -= z
    h.location = Vector(loc) + Vector((0, 0, h.location.z)); h.rotation_euler.z = math.radians(heading)
    bpy.context.view_layer.update()
    return h

def _closest(objs):
    for o in objs:
        for s in getattr(o, 'material_slots', []):
            m = s.material
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
                    if n.type == 'UVMAP' and o.type == 'MESH': n.uv_map = o.data.uv_layers[0].name if o.data.uv_layers else ''

def _append_blend(path, skip=('Camera', 'Hemi', 'Lamp', 'Light', 'Sun')):
    with bpy.data.libraries.load(path) as (a, b): b.objects = [n for n in a.objects if not n.startswith(skip)]
    objs = [o for o in b.objects if o is not None]
    for o in objs: bpy.context.scene.collection.objects.link(o)
    return objs

# ---------------------------------------------------------------- buildings
def load_power_plant(loc=(0, 0, 0), heading=0.0, scale=8.0):
    """toy-like low-poly plant (brick hall with windows, cooling tower, red chimney, parking): 8x -> parked cars ~4.8 m long, hall ~3 floors,
    cooling tower ~24 m."""
    objs = _append_blend(A + 'buildings/power_plant/source/Power_plant.blend'); _closest(objs)
    return _holder('SET_power_plant', objs, scale, loc, heading), [o for o in objs if o.type == 'MESH']

PP_SCALE = 14.0
def pp_booth(ms, glass_strength=0.0):
    """the plant's raised booth (material 'Security_cabin', floor ~4.2 m, roof 6.3 m at scale 14) is our CONTROL ROOM:
    its front window panes (material 'Windows', facing -Y, ~3.4 x 1.8 m) become clear glass so the camera can look in
    from outside, or out from inside. Cars of the toy diorama are hidden (wrong size). Returns booth info (world)."""
    for o in ms:
        if o.name.startswith('Car'): o.hide_render = True; o.hide_viewport = True
    o = [m for m in ms if m.name == 'DIV_T3_16_PERRONE_01'][0]
    g = bpy.data.materials.new('PP_glass'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.8, 0.9, 1.0, 1); b.inputs['Roughness'].default_value = 0.02
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.0
    o.data.materials.append(g); gi = len(o.data.materials) - 1
    wi = [i for i, sl in enumerate(o.material_slots) if sl.material and sl.material.name.startswith('Windows')][0]
    M = o.matrix_world; R = M.to_3x3(); win = []
    for p in o.data.polygons:
        c = M @ p.center
        if p.material_index == wi and 10.5 < c.x < 16.5 and -14 < c.y < -7 and 3.5 < c.z < 7:
            p.material_index = gi; win.append((c, (R @ p.normal).normalized()))
    return {'floor': 4.22, 'ceil': 6.3, 'x': (11.6, 14.8), 'y': (-11.15, -8.0), 'windows': win}

def load_water_plant(loc=(0, 0, 0), heading=0.0, scale=1.0):
    objs = _append_blend(A + 'buildings/water_treatment_plant/source/OsmoV3.blend')
    img = bpy.data.images.load(A + 'buildings/water_treatment_plant/textures/Osso0.png', check_existing=True)
    for o in objs:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            m = s.material
            if not m: continue
            m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
            ti = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
            if not ti and b and o.data.uv_layers:
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs[0], b.inputs['Base Color'])
            for t in [n for n in nt.nodes if n.type == 'TEX_IMAGE']:
                if t.image is None or not t.image.has_data: t.image = img
                t.interpolation = 'Closest'
    return _holder('SET_water_plant', objs, scale, loc, heading), [o for o in objs if o.type == 'MESH']

def load_tower(loc=(0, 0, 0), heading=0.0, height=42.0):
    objs = _new(lambda: bpy.ops.wm.usd_import(filepath=A + 'buildings/air_traffic_tower/Air_Traffic_Control_Tower.usdz', import_textures_mode='IMPORT_PACK'))
    _closest(objs)
    return _holder('SET_tower', objs, height / 300.0, loc, heading), [o for o in objs if o.type == 'MESH']

def tower_cab(ms):
    """the tower's glass cab is an empty shell (no floor, opaque window texture): the window band (object 'Windows',
    z 29.9-32.8 at height 42) becomes clear glass and a cab floor (r 3.7 m, linoleum) is added at z 29.0 -> sill 0.9 m.
    Returns {'floor': z, 'r': radius}."""
    import bmesh
    w = [o for o in ms if o.name.startswith('Windows_')][0]
    g = bpy.data.materials.get('TW_glass') or bpy.data.materials.new('TW_glass'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.92, 1.0, 1); b.inputs['Roughness'].default_value = 0.02
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.0
    for sl in w.material_slots: sl.link = 'OBJECT'; sl.material = g
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=3.7)
    me = bpy.data.meshes.new('CAB_FLOOR'); bm.to_mesh(me); bm.free()
    f = bpy.data.objects.new('CAB_FLOOR', me); bpy.context.scene.collection.objects.link(f); f.location = (0, 0, 29.0)
    sol = f.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.15
    m = bpy.data.materials.new('cab_lino'); m.use_nodes = True; bb = m.node_tree.nodes['Principled BSDF']
    bb.inputs['Base Color'].default_value = (0.32, 0.34, 0.36, 1); bb.inputs['Roughness'].default_value = 0.5; me.materials.append(m)
    return {'floor': 29.0, 'r': 3.7}

def load_nyc(loc=(0, 0, 0), heading=0.0, scale=300.0):
    """lower Manhattan; scale 300 -> tallest tower ~540 m, island ~2.4 x 3.6 km, grounded at z=0."""
    objs = _new(lambda: bpy.ops.import_scene.gltf(filepath=A + 'buildings/nyc_manhattan/scene.gltf'))
    _closest(objs)
    return _holder('SET_nyc', objs, scale, loc, heading), [o for o in objs if o.type == 'MESH']

def city_windows(ms, color=(1.0, 0.72, 0.38), strength=3.0, density=0.35, sweep=None):
    """lit windows on a textured city: emission = warm colour where a fine cell noise picks a 'lit' window and the
    texture is bright (facades). sweep=(axis, f0, f1, lo, hi): lights switch off as a line moves from lo to hi along
    axis between frames f0..f1 (scene 13 'cities go dark'). Returns the emission strength socket of each material."""
    out = []
    for m in {s.material for o in ms for s in o.material_slots if s.material}:
        nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        if b is None: continue
        tc = nt.nodes.new('ShaderNodeTexCoord'); vn = nt.nodes.new('ShaderNodeTexVoronoi'); vn.inputs['Scale'].default_value = 90.0
        vn.feature = 'F1'; nt.links.new(tc.outputs['Object'], vn.inputs['Vector'])
        gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'LESS_THAN'; gt.inputs[1].default_value = density
        nt.links.new(vn.outputs['Color'], gt.inputs[0])
        lit = gt.outputs[0]
        if sweep is not None:
            ax, f0, f1, lo, hi = sweep
            sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
            ln = nt.nodes.new('ShaderNodeValue'); ln.name = 'SWEEP'
            ln.outputs[0].default_value = lo; ln.outputs[0].keyframe_insert('default_value', frame=f0)
            ln.outputs[0].default_value = hi; ln.outputs[0].keyframe_insert('default_value', frame=f1)
            cmp = nt.nodes.new('ShaderNodeMath'); cmp.operation = 'GREATER_THAN'
            nt.links.new(sep.outputs['XYZ'.index(ax)], cmp.inputs[0]); nt.links.new(ln.outputs[0], cmp.inputs[1])
            mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(lit, mu.inputs[0]); nt.links.new(cmp.outputs[0], mu.inputs[1]); lit = mu.outputs[0]
        b.inputs['Emission Color'].default_value = (*color, 1)
        mu2 = nt.nodes.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = strength
        nt.links.new(lit, mu2.inputs[0]); nt.links.new(mu2.outputs[0], b.inputs['Emission Strength']); out.append(mu2)
    return out

def water_plane(size=20000, z=0.3, col=(0.03, 0.06, 0.09)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); w = bpy.context.object; w.name = 'WATER'
    m = bpy.data.materials.new('water'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.08; w.data.materials.append(m)
    return w

def load_living_room():
    objs = _new(lambda: bpy.ops.wm.usd_import(filepath=A + 'buildings/living_room/Living_Room.usdz', import_textures_mode='IMPORT_PACK'))
    _closest(objs)
    for o in objs:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            if s.material and s.material.node_tree:
                for l in list(s.material.node_tree.links):
                    if l.to_socket.name == 'Alpha': s.material.node_tree.links.remove(l)
    return _holder('SET_living', objs, 0.01, ground=False), [o for o in objs if o.type == 'MESH']

def load_yak(loc=(0, 0, 0), heading=0.0, length=36.0):
    """Yak42 airliner, converted from its VRML by wrl2blend.py (plain generic livery, no airline name)."""
    objs = _append_blend(A + 'vehicles/yak42/yak42_converted.blend'); _closest(objs); ms = [o for o in objs if o.type == 'MESH']
    P = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    L = max(max(p[i] for p in P) - min(p[i] for p in P) for i in range(3))
    return _holder('SET_yak', objs, length / L, loc, heading, ground=False), ms

# ---------------------------------------------------------------- skies / looks
def hdri(name, strength=1.0, rot=0.0, tint=None):
    """Poly Haven HDRI world (camera sees the sky)."""
    w = bpy.data.worlds.new('W_' + name); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(PH + name + '.hdr', check_existing=True)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs['Vector'])
    mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    out = env.outputs[0]
    if tint is not None:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        mx.inputs[7].default_value = (*tint, 1); nt.links.new(out, mx.inputs[6]); out = mx.outputs[2]
    nt.links.new(out, bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    return w, bg

def sky_fade(bg, frames_strengths):
    for f, s in frames_strengths:
        bg.inputs['Strength'].default_value = s; bg.inputs['Strength'].keyframe_insert('default_value', frame=f)

def sun_light(rot, energy, color, name='SUN'):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN')); bpy.context.scene.collection.objects.link(L)
    L.data.energy = energy; L.data.color = color; L.rotation_euler = [math.radians(a) for a in rot]; L.data.angle = math.radians(2)
    return L

def look_golden():           # scene 12: warm late afternoon
    w, bg = hdri('kloppenheim_06_puresky', 0.9, 120)
    return sun_light((68, 0, 140), 3.0, (1.0, 0.82, 0.6))

def look_dusk(strength=0.6):  # scene 13: sun down, orange sky fading to blue
    w, bg = hdri('belfast_sunset_puresky', strength, 200)
    return bg, sun_light((84, 0, 200), 1.2, (1.0, 0.55, 0.3))

def look_night():            # scene 14: blue moonlight + rim light, warm practicals added per shot
    w, bg = hdri('rogland_clear_night', 0.25, 0, tint=(0.6, 0.7, 1.0))
    moon = sun_light((55, 0, 210), 0.35, (0.55, 0.65, 1.0), 'MOON')
    rim = sun_light((70, 0, 20), 0.25, (0.6, 0.7, 1.0), 'RIM')
    return bg, moon, rim

def look_dawn():             # scene 15 start
    w, bg = hdri('kiara_1_dawn', 0.8, 90)
    return sun_light((86, 0, 90), 1.5, (1.0, 0.7, 0.5))

def look_morning():
    w, bg = hdri('evening_road_01_puresky', 0.9, 0)
    return sun_light((40, 0, 120), 3.4, (1.0, 0.96, 0.9))

# ---------------------------------------------------------------- PS1 low-poly Earth (scene 14 dive-in)
def make_earth(name='EARTH', radius=6.0, night=True):
    import bmesh
    tex = os.path.join(HERE, '..', 'textures1215', 'earth_day.png')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=radius)
    e = bpy.context.object; e.name = name
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex, check_existing=True); t.interpolation = 'Closest'
    nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.8; b.inputs['Specular IOR Level'].default_value = 0.2
    e.data.materials.append(m)
    for p in e.data.polygons: p.use_smooth = False
    # clouds shell
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=radius * 1.025)
    c = bpy.context.object; c.name = name + '_clouds'
    cm = bpy.data.materials.new(name + '_clouds_m'); cm.use_nodes = True; nt = cm.node_tree; b = nt.nodes['Principled BSDF']
    ct = nt.nodes.new('ShaderNodeTexImage'); ct.image = bpy.data.images.load(os.path.join(HERE, '..', 'textures1215', 'earth_clouds.png'), check_existing=True)
    ct.interpolation = 'Closest'; b.inputs['Base Color'].default_value = (0.9, 0.92, 0.95, 1)
    nt.links.new(ct.outputs[0], b.inputs['Alpha']); cm.blend_method = 'HASHED' if hasattr(cm, 'blend_method') else None
    c.data.materials.append(cm); c.parent = e
    for p in c.data.polygons: p.use_smooth = False
    return e

def starfield(name='STARS', n=1500, r=400.0, seed=4):
    """emissive star points on a big sphere (night sky / space)."""
    import bmesh
    rng = np.random.default_rng(seed); bm = bmesh.new()
    for _ in range(n):
        v = rng.normal(size=3); v /= np.linalg.norm(v); v *= r
        g = bmesh.ops.create_icosphere(bm, subdivisions=0, radius=rng.uniform(0.3, 0.8)); bmesh.ops.translate(bm, vec=v, verts=g['verts'])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('star_m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Color'].default_value = (0.9, 0.95, 1, 1); b.inputs['Emission Strength'].default_value = 6
    me.materials.append(m)
    return o

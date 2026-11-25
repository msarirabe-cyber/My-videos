"""Builds the whole Bag Short scene (sets, characters, mocap, props, lights, camera) and saves
/root/bag_scene.blend. Deterministic: a second session can rebuild the exact same scene.
    python build_scene.py
Needs: bpy 4.2 venv, EGL libs (see memory/CLAUDE), /root/ph (Poly Haven props) - fetched if missing."""
import sys, os, math, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, numpy as np
from mathutils import Vector, Matrix, Euler
import chars, look, toon, props, mocap
from chars import su

REPO = '/home/user/My-videos'; FPS = 30
END = 730                                   # 24.3 s
def F(t):
    return int(round(t * FPS)) + 1


# ------------------------------------------------------------------ assets on disk
def ensure_assets():
    if not os.path.exists('/root/gas/Gas_station/Gas_station.fbx'):
        from unrar.cffi import rarfile
        r = rarfile.RarFile(REPO + '/assets/buildings/gas_station/source/Gas_station.rar')
        for n in r.namelist():
            if n.endswith('/'):
                continue
            p = os.path.join('/root/gas', n)
            if os.path.isdir(p) or '.' not in os.path.basename(n):   # directory entries
                os.makedirs(p, exist_ok=True); continue
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(r.read(n))
    for a in ('CashRegister_01', 'security_camera_01', 'magnifying_glass_01', 'street_lamp_01'):
        if not os.path.isdir('/root/ph/' + a):
            os.makedirs('/root/ph/' + a, exist_ok=True)       # curl: Poly Haven refuses urllib's user agent
            d = json.loads(subprocess.run(['curl', '-s', f'https://api.polyhaven.com/files/{a}'], capture_output=True).stdout)['gltf']['1k']['gltf']
            subprocess.run(['curl', '-s', '-o', f'/root/ph/{a}/' + os.path.basename(d['url']), d['url']], check=True)
            for k, v in d.get('include', {}).items():
                os.makedirs(os.path.dirname(f'/root/ph/{a}/{k}'), exist_ok=True)
                subprocess.run(['curl', '-s', '-o', f'/root/ph/{a}/{k}', v['url']], check=True)


ensure_assets()
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = look.setup((720, 1280), 2)
scn.frame_start, scn.frame_end = 1, END
look.world_night(top=(0.02, 0.035, 0.11), bottom=(0.07, 0.09, 0.22), strength=1.0, ambient=0.3)

SET = chars.coll('SET'); BG = chars.coll('BACKGROUND')

# ------------------------------------------------------------------ gas station
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath='/root/gas/Gas_station/Gas_station.fbx')
station = [o for o in bpy.data.objects if o not in before]
chars.move_to(station, SET)
HIDE = ('6twelve_Logo', '6twelve_Sign', 'Backgrounds', 'Door_03', 'Chair', 'Bush', 'Toilets_Sing', 'Board')
HIDE_EXACT = ('Boxs', 'Boxs_005', 'Management_009', 'Management_003', 'Gadgets_01', 'Candy_003')   # + counter displays that blocked the robbery shots
for o in station:
    if o.type == 'MESH' and (any(o.name.startswith(h) for h in HIDE) or o.name in HIDE_EXACT):
        o.hide_render = True; o.hide_viewport = True; o.lineart.usage = 'EXCLUDE'
# brand / signage materials -> plain flat colours (no logos, no text)
def flat(m, col):
    toon.toonify(m, color=col, hatch=False); m['no_toon'] = True
seen = set()
for o in station:
    for s in getattr(o, 'material_slots', []):
        m = s.material
        if not m or m.name in seen:
            continue
        seen.add(m.name)
        imgs = [n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image] if m.use_nodes else []
        if any(('6twelve' in i or i.startswith('Sign') or 'Toilets' in i) for i in imgs) or m.name in ('Sign',) or m.name.startswith('6twelve'):
            flat(m, (0.12, 0.30, 0.22))          # plain dark-green fascia band
        if m.name == 'Glass':                    # windows: dark night glass with a soft sheen
            m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
            out = nt.nodes.new('ShaderNodeOutputMaterial'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.3
            em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.75, 0.85, 1.0, 1)
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
            mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; mm.inputs[1].default_value = 0.25; mm.inputs[2].default_value = 0.04
            nt.links.new(lw.outputs['Facing'], mm.inputs[0]); nt.links.new(mm.outputs[0], mx.inputs[0])
            nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
            m.surface_render_method = 'BLENDED'; m['no_toon'] = True; m.use_backface_culling = False
            try:
                m.lineart.mat_occlusion = 0
            except Exception:
                pass
        if m.name == 'Emissor_Verde':           # the counter's hanging screen: plain dark screen
            flat(m, (0.05, 0.07, 0.10))

def raycast_floor(x, y, z=3.0):
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, idx, ob, mw = scn.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)))
    return loc.z if hit else 0.0

bpy.context.view_layer.update()
FLOOR_IN = raycast_floor(6.0, 16.5, 2.0)
FLOOR_OUT = raycast_floor(6.2, 11.0, 3.0)
FLOOR_BACK = raycast_floor(7.6, 26.2, 2.0)
print('floors', FLOOR_IN, FLOOR_OUT, FLOOR_BACK)

# English street: brick terraces beside the station + street lamps along the road
def import_usd(path, h, loc, rot):
    b = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    objs = [o for o in bpy.data.objects if o not in b]
    root = bpy.data.objects.new('bld', None); scn.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    ms = [o for o in objs if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    s = h / (hi.z - lo.z); root.scale = (s, s, s)
    root.location = (-(lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s)
    par = bpy.data.objects.new('bldp', None); scn.collection.objects.link(par); root.parent = par
    par.location = loc; par.rotation_euler = (0, 0, math.radians(rot))
    chars.move_to(objs + [root, par], BG)
    return objs
for x in (-24.0, 34.0):
    import_usd(REPO + '/assets/buildings/old_apartment_building/Old_Apartment_Building.usdz', 3.0 * 4.2, (x, 4.0, 0), 0)
LAMPS = []
for x in (-14, 4, 22):
    g, objs = props.polyhaven('street_lamp_01', 'street_lamp', (x, -19.5, 0), 90)
    chars.move_to(objs + [g], BG); LAMPS.append(g)

# jail cell, moved to a clean spot far away (its own lighting)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=REPO + '/assets/buildings/jail_cell/scene.gltf')
jail = [o for o in bpy.data.objects if o not in before]
JROOT = [o for o in jail if o.parent is None][0]
JAIL = chars.coll('JAIL'); chars.move_to(jail, JAIL)
bpy.context.view_layer.update()
jm = [o for o in jail if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in jm for c in o.bound_box]
jlo = Vector([min(p[i] for p in pts) for i in range(3)]); jhi = Vector([max(p[i] for p in pts) for i in range(3)])
JOFF = Vector((100 - (jlo.x + jhi.x) / 2, 100 - (jlo.y + jhi.y) / 2, -jlo.z))
JROOT.location = JROOT.location + JOFF
bpy.context.view_layer.update()
FLOOR_JAIL = None
# bars line (Object_2): y of the bars in world
bars = [o for o in jail if o.type == 'MESH' and o.name.startswith('Object_2')][0]
bb = [bars.matrix_world @ Vector(c) for c in bars.bound_box]
JBARS_Y = sum(v.y for v in bb) / 8
print('jail floor', FLOOR_JAIL, 'bars y', JBARS_Y)

# ------------------------------------------------------------------ characters
COUNTER_X = 7.58
J_C = (7.0, 16.35)                 # Jamie at the counter (customer side), faces +X
CASH = (9.05, 17.0)                # cashier behind the counter (in line with the till), faces -X
WALK_END_Y = 12.35
J_W0 = (6.60, WALK_END_Y - 4.55)   # walk clip covers ~4.55 m
FR_W0 = (5.62, WALK_END_Y - 4.55 - 0.15)
DET = (9.30, 19.85)                # detective at the CCTV monitor, faces +X
MON = (10.17, 19.45, 2.05)         # CCTV monitor on its wall bracket
SCI = (7.12, 26.05)                # scientist behind the desk, faces -Y
DOME = (7.12, 25.12)
J_J = (100.0, JBARS_Y - 1.55)      # Jamie in the cell, facing the bars (+Y)
FLOOR_JAIL = raycast_floor(J_J[0], J_J[1], 1.6)
print('jail floor at Jamie', FLOOR_JAIL)

def dress(ch, top, bot, hair, glasses=False, val_bot=3.0):
    for key, col, val in (('Outfit_Top', top, 1.25), ('Outfit_Bottom', bot, val_bot), ('Hair', hair, 1.25)):
        if col is None:
            continue
        o, m = chars.mat_of(ch['meshes'], key)
        if m:
            chars.tint_material(m, col, sat=0.0, value=val)
    if not glasses:
        chars.hide_part(ch, 'Glasses')
    chars.clean_face(ch)

GREY = (0.62, 0.63, 0.66)
jc = chars.cool_man('jamie_counter', 1.78, (J_C[0], J_C[1], FLOOR_IN)); dress(jc, GREY, (0.5, 0.5, 0.54), None)
jw = chars.cool_man('jamie_walk', 1.78, (J_W0[0], J_W0[1], FLOOR_OUT)); dress(jw, GREY, (0.5, 0.5, 0.54), None)
jj = chars.cool_man('jamie_jail', 1.78, (J_J[0], J_J[1], FLOOR_JAIL)); dress(jj, GREY, (0.5, 0.5, 0.54), None)
fr = chars.cool_man('friend', 1.82, (FR_W0[0], FR_W0[1], FLOOR_OUT)); dress(fr, (0.13, 0.13, 0.16), (0.2, 0.22, 0.3), (0.25, 0.16, 0.10))
de = chars.cool_man('detective', 1.84, (DET[0], DET[1], FLOOR_IN)); dress(de, (0.62, 0.48, 0.30), (0.25, 0.25, 0.28), (0.35, 0.28, 0.22), glasses=True)
sc = chars.cool_man('scientist', 1.76, (SCI[0], SCI[1], FLOOR_BACK)); dress(sc, (0.92, 0.93, 0.95), (0.3, 0.3, 0.34), (0.75, 0.75, 0.78), glasses=True)
ca = chars.import_cashier('cashier', 1.66, (CASH[0], CASH[1], FLOOR_IN))
CHARS = [jc, jw, jj, fr, de, sc, ca]

def apply(ch, items, at, heading, floor, start=1):
    """mocap at heading 0 (the only heading mocap.apply poses correctly on these glTF rigs),
    then the whole character is turned about its start point. heading: 0 = faces -Y, 90 = +X, 180 = +Y."""
    seq = mocap.Sequence(FPS)
    for it in items:
        seq.add(**it)
    res = mocap.apply(ch['arm'], seq, start_frame=start, at=at, heading=0, floor_z=floor)
    ch['res'] = res
    if heading:
        top = ch['root']
        while top.parent is not None:
            top = top.parent
        piv = Matrix.Translation(Vector((at[0], at[1], 0)))
        top.matrix_world = piv @ Matrix.Rotation(math.radians(heading), 4, 'Z') @ piv.inverted() @ top.matrix_world
        bpy.context.view_layer.update()
    return res

# Jamie at the counter: points at the till (arm up by ~0.5 s), holds the point
apply(jc, [dict(clip='point', start=1.05, end=6.5)], J_C, 60, FLOOR_IN)   # the clip points to his left: turned so the point lands on the till
chars.head_turn(jc, 1, F(6.0), yaw=0, pitch=14, blend=1)
chars.finger_pose(jc, 'Right', 'point', F(0.25), F(5.0), blend=6)
# cashier: hands come up, she steps back from the counter
apply(ca, [dict(clip='idle_standing', start=0.2, end=1.0), dict(clip='scared', start=1.55, end=5.0, blend=0.35)], CASH, -90, FLOOR_IN)
# Jamie + friend walk up side by side and stop at the door, then calm idle
apply(jw, [dict(clip='walk', start=0.0, end=3.25), dict(clip='idle_standing', start=0.3, end=3.6, blend=0.45), dict(clip='idle_still', start=0.4, end=3.4, blend=0.45)],
      J_W0, 180, FLOOR_OUT, start=F(4.55))
apply(fr, [dict(clip='walk', start=0.0, end=3.25), dict(clip='idle_standing', start=0.6, end=3.6, blend=0.45), dict(clip='idle_still', start=0.8, end=3.8, blend=0.45)],
      FR_W0, 180, FLOOR_OUT, start=F(4.7))
# friend turns his head to Jamie (on his right) in disbelief during "But Jamie's mask..."
chars.head_turn(fr, F(10.75), F(13.3), yaw=-48, pitch=-4, blend=7)
# Jamie, totally unbothered, looks a little toward the camera side
chars.head_turn(jw, F(10.9), F(13.3), yaw=8, pitch=-2, blend=8)
# detective points at the CCTV monitor
apply(de, [dict(clip='point', start=1.2, end=9.0)], DET, 90, FLOOR_IN)
chars.finger_pose(de, 'Right', 'point', F(0.3), F(8.0), blend=6)
# scientist bends over the brain with a magnifier (look_at_device: hands at chest)
apply(sc, [dict(clip='look_at_device', start=1.1, end=8.0)], SCI, 0, FLOOR_BACK, start=F(15.3))   # magnifier up by ~15.8 s
chars.head_turn(sc, F(15.3), END, yaw=0, pitch=22, blend=12)
chars.finger_pose(sc, 'Right', 'grip', F(15.3), END, blend=1)
# Jamie in jail: calm standing idle, head down (sad), crumpled bag in his right hand
apply(jj, [dict(clip='idle_standing', start=0.3, end=3.6), dict(clip='idle_still', start=0.4, end=3.6, blend=0.45),
           dict(clip='idle_standing', start=0.5, end=3.6, blend=0.45), dict(clip='idle_still', start=0.4, end=2.5, blend=0.45)],
      J_J, 180, FLOOR_JAIL, start=F(14.2))
chars.head_turn(jj, F(14.2), END, yaw=0, pitch=24, blend=1)
chars.finger_pose(jj, 'Right', 'grip', F(14.2), END, blend=1)

# worn props
scn.frame_set(1)
chars.clear_bag(jc); chars.clear_bag(jw); chars.scarf(fr)

# hand props
scn.frame_set(F(16.0))
cb = props.crumpled_bag((0, 0, 0), size=0.16)
chars.attach_to_hand(jj, cb, 'Right', F(16.0), palm_offset=0.035)
scn.frame_set(F(16.0))
mg, mgo = props.polyhaven('magnifying_glass_01', 'magnifier', (0, 0, 0))
chars.attach_to_hand(sc, mg, 'Right', F(16.0), palm_offset=0.02, along=0.5)

# set props
till, tobj = props.till((COUNTER_X + 0.42, 16.45, 1.23), rot_z=90)
till.scale = (0.72,) * 3
mon, mono = props.cctv_monitor(REPO + '/bag_short/tex/cctv_face.png', (MON[0] - 0.2, MON[1], MON[2]), rot_z=90 + 180)
# wall bracket under the monitor
bpy.ops.mesh.primitive_cube_add(size=1, location=(MON[0] - 0.12, MON[1], MON[2] - 0.03))
br = bpy.context.object; br.scale = (0.22, 0.30, 0.03); br.data.materials.append(props.mat('bracket', (0.2, 0.2, 0.22), 0.4, 0.8))
# cable from the CCTV camera down to the monitor (line to follow)
cv = bpy.data.curves.new('cable', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.008
sp = cv.splines.new('POLY'); pts_ = [(10.27, 18.65, 3.36), (10.27, 18.9, 3.38), (10.27, 19.45, 3.38), (10.27, 19.45, 2.42)]
sp.points.add(len(pts_) - 1)
for p, c in zip(sp.points, pts_):
    p.co = (*c, 1)
cab = bpy.data.objects.new('cable', cv); scn.collection.objects.link(cab); cv.materials.append(props.mat('cable', (0.08, 0.08, 0.09), 0.5))
dome = props.brain_dome((DOME[0], DOME[1], 1.04))

# ------------------------------------------------------------------ visibility by time
def vis(ch, ranges):
    chars.park(ch, ranges)
vis(jc, [(1, F(3.97))]); vis(ca, [(1, F(3.97))])
for o in tobj + [till]:
    pass
vis(jw, [(F(3.5), F(13.7))]); vis(fr, [(F(3.5), F(13.7))])
vis(de, [(F(12.0), END)])

# ------------------------------------------------------------------ toon look
toon.toonify_objects([o for o in bpy.data.objects if o.type == 'MESH' and o.users_collection and o.users_collection[0] not in (BG,)])
toon.toonify_objects([o for o in bpy.data.objects if o.type == 'MESH' and o.users_collection and o.users_collection[0] == BG], background=True)
# wet road: add hard specular highlights of the lamps on the asphalt
for mname in ('AsphaltDamaged', 'Road', 'Asphalt'):
    m = bpy.data.materials.get(mname)
    if not m:
        continue
    nt = m.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    surf = out.inputs['Surface'].links[0].from_socket
    g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0.12
    s2r = nt.nodes.new('ShaderNodeShaderToRGB'); nt.links.new(g.outputs[0], s2r.inputs[0])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
    r.color_ramp.elements[1].position = 0.75; r.color_ramp.elements[1].color = (0.55, 0.45, 0.35, 1)
    nt.links.new(s2r.outputs[0], r.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(r.outputs[0], em.inputs[0]); em.inputs[1].default_value = 0.35
    add = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(surf, add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    for n in nt.nodes:                      # darker, wetter asphalt
        if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and n.inputs['Factor'].default_value == 1.0:
            pass

# Line Art: characters + props thick, set thinner, background thinnest; tiny shop items excluded
CH = chars.coll('CHARS_ALL')
for ch in CHARS:
    for o in chars.all_objs(ch):
        if CH not in o.users_collection:
            CH.objects.link(o)
for o in station + jail:
    if o.type == 'MESH' and max(o.dimensions) < 0.35:
        o.lineart.usage = 'EXCLUDE'
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(('wipe',)):
        o.lineart.usage = 'EXCLUDE'
for o in bpy.data.objects:
    if o.type == 'MESH' and o.hide_render:
        o.lineart.usage = 'EXCLUDE'
PR = chars.coll('PROPS')
for o in [cab, br] + tobj + mono + list(dome.values()) + [c for c in dome['brain'].children]:
    if o.type in ('MESH', 'CURVE') and PR not in o.users_collection:
        PR.objects.link(o)
# Ink is computed over the WHOLE scene in one pass (so everything occludes everything).
for o in bpy.data.objects:          # far background: no ink (cheaper, softer backdrop)
    if o.type == 'MESH' and (o.name.startswith(('Trees', 'Ground', 'Bush')) or BG in o.users_collection):
        o.lineart.usage = 'EXCLUDE'
for o in jail:                      # 650k-poly jail model: lighter (bars kept at full detail)
    if o.type == 'MESH' and len(o.data.polygons) > 20000 and not o.name.startswith('Object_2'):
        d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = 0.2
la_all = toon.lineart('ink', None, thickness=3, crease=145, intersection=False)

# ------------------------------------------------------------------ lights
L = look.light
L('SUN', (0, 0, 20), (6, 18, 0), 0.30, (0.45, 0.55, 1.0), name='moon')
for i, (x, y) in enumerate(((2, 17), (6.5, 17), (2, 21.5), (6.5, 21.5), (9.3, 18.5))):
    l = L('AREA', (x, y, 3.3), (x, y, 0), 260, (1.0, 0.86, 0.66), size=1.2, name=f'shop{i}')
    l.data.use_shadow = i in (1, 4)
L('AREA', (6.2, 13.6, 2.4), (6.1, 11.2, 1.5), 380, (1.0, 0.8, 0.55), size=2.2, name='doorglow')
L('AREA', (3.0, 14.0, 1.8), (4.0, 10.0, 0.5), 300, (1.0, 0.82, 0.6), size=3.0, name='windowglow')
for i, (x, y) in enumerate(((0, -3.5), (6, -3.5), (12, -3.5), (6, -9))):
    l = L('SPOT', (x, y, 6.4), (x, y, 0), 320, (0.85, 0.92, 1.0), size=0.2, name=f'canopy{i}')
    l.data.spot_blend = 0.9
    l.data.spot_size = math.radians(85); l.data.use_shadow = False
for i, g in enumerate(LAMPS):
    l = L('POINT', (g.location.x, g.location.y + 1.2, 6.5), (0, 0, 0), 900, (1.0, 0.62, 0.28), size=0.2, name=f'sodium{i}')
    l.data.use_shadow = False
L('AREA', (7.0, 27.2, 2.6), (7.1, 25.2, 1.0), 220, (1.0, 0.85, 0.65), size=1.0, name='backroom')
L('AREA', (5.5, 24.9, 2.0), (7.4, 25.6, 1.4), 120, (0.55, 0.7, 1.0), size=0.6, name='backroom_rim')
L('AREA', (100, JBARS_Y - 1.4, FLOOR_JAIL + 3.0), (100, JBARS_Y - 1.6, FLOOR_JAIL), 160, (0.75, 0.82, 1.0), size=0.8, name='jail_top')
L('AREA', (101.3, JBARS_Y - 3.0, FLOOR_JAIL + 2.0), (100, J_J[1], FLOOR_JAIL + 1.5), 140, (1.0, 0.7, 0.45), size=0.5, name='jail_rim')
L('AREA', (100.4, JBARS_Y + 1.2, FLOOR_JAIL + 2.2), (100, J_J[1], FLOOR_JAIL + 1.4), 260, (1.0, 0.85, 0.7), size=1.2, name='jail_front')
L('AREA', (6.1, 9.8, 2.6), (6.1, 12.3, 1.6), 90, (0.5, 0.65, 1.0), size=1.5, name='rim_door')
L('AREA', (6.4, 18.0, 2.6), (7.0, 16.3, 1.6), 120, (0.55, 0.7, 1.0), size=0.8, name='rim_counter')

look.compositor_grain()
for l in bpy.data.lights:            # only the moon casts shadows (render-time budget)
    l.use_shadow = (l.type == 'SUN')

# ------------------------------------------------------------------ camera
def face_tracks(chs):
    out = {c['name']: [] for c in chs}
    for f in range(1, END + 2):
        scn.frame_set(f)
        for c in chs:
            arm = c['arm']
            h = chars.bone(c, 'Head_'); ht = chars.bone(c, 'HeadTop_End')
            out[c['name']].append(tuple((arm.matrix_world @ h.head) * 0.55 + (arm.matrix_world @ ht.head) * 0.45))
    return {k: np.array(v) for k, v in out.items()}
TRACKS = face_tracks([jc, jw, fr, jj])
cam = look.camera()
import camera_path
camera_path.build(cam, dict(J_C=J_C, CASH=CASH, J_W0=J_W0, FR_W0=FR_W0, WALK_END_Y=WALK_END_Y, DET=DET, MON=MON,
                            DOME=DOME, SCI=SCI, J_J=J_J, JBARS_Y=JBARS_Y, FLOOR_IN=FLOOR_IN, FLOOR_OUT=FLOOR_OUT,
                            FLOOR_BACK=FLOOR_BACK, FLOOR_JAIL=FLOOR_JAIL, tracks=TRACKS), F)

# breathing crinkle on the bags: animate the crinkle texture offset
for ch in (jc, jw):
    d = ch['bag'].modifiers['crinkle']
    for f in range(1, END + 1, 4):
        d.strength = 0.006 + 0.0025 * math.sin(f / 30 * 2 * math.pi / 3.6) + 0.001 * math.sin(f * 0.9)
        d.keyframe_insert('strength', frame=f)

if os.environ.get('BAG_CHECK'):
    rep = {}
    obst = {'jamie_counter': [bpy.data.objects['Management']], 'cashier': [bpy.data.objects['Management']],
            'scientist': [bpy.data.objects['Desk']], 'detective': [], 'jamie_walk': [], 'friend': [], 'jamie_jail': []}
    for ch in CHARS:
        if ch['name'] == 'cashier':
            continue                      # FBX rig: checked visually on the contact sheets
        r = mocap.check(ch['arm'], ch['res'], obstacles=obst.get(ch['name'], []), every=3, verbose=False)
        rep[ch['name']] = {k: (v if isinstance(v, (int, float, str)) else str(v)[:400]) for k, v in r.items()}
        print('CHECK', ch['name'], rep[ch['name']], flush=True)
    json.dump(rep, open(REPO + '/bag_short/checks.json', 'w'), indent=1)
json.dump(dict(floors=[FLOOR_IN, FLOOR_OUT, FLOOR_BACK, FLOOR_JAIL], jbars=JBARS_Y), open('/root/bag_scene_info.json', 'w'))
bpy.ops.wm.save_as_mainfile(filepath='/root/bag_scene.blend')
print('BUILD OK')

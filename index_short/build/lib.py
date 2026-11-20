"""Index-fund Short: shared scene building blocks (Blender 4.2 / bpy)."""
import os, sys, math, random
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # index_short/
REPO = os.path.dirname(ROOT)
ASSETS = os.path.join(ROOT, 'assets')
sys.path.insert(0, os.path.join(REPO, 'mocap'))
sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import mocap                                                            # noqa: E402

FPS = 30
GOLD = (1.0, 0.72, 0.18)
NAVY = (0.012, 0.022, 0.07)


# ---------------------------------------------------------------- basics
def clear():
    _gallop_cache.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scn = bpy.context.scene
    scn.render.fps = FPS
    scn.render.use_motion_blur = False          # CLAUDE.md: no motion blur
    return scn


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [x.name for x in (parent or bpy.context.scene.collection).children]:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def link(ob, c=None):
    for u in list(ob.users_collection):
        u.objects.unlink(ob)
    (c or bpy.context.scene.collection).objects.link(ob)
    return ob


def mat(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    return m


def gold_mat():
    return mat('Gold', (0.95, 0.58, 0.10), 0.28, 1.0)


def box(name, size, loc=(0, 0, 0), m=None, c=None, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = [v / 2 for v in size]
    vs = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = rot
    if m: me.materials.append(m)
    return link(ob, c)


def cyl(name, r, h, loc=(0, 0, 0), m=None, c=None, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name
    if m: ob.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return link(ob, c)


def text(name, body, size=1.0, loc=(0, 0, 0), rot=(0, 0, 0), m=None, c=None, extrude=0.02, align='CENTER', bold=True):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = 'CENTER'
    f = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    cu.font = bpy.data.fonts.load(f, check_existing=True)
    ob = bpy.data.objects.new(name, cu); ob.location = loc; ob.rotation_euler = rot
    if m: cu.materials.append(m)
    return link(ob, c)


# ---------------------------------------------------------------- recolor
def _tex_lum(img):
    px = np.array(img.pixels[:]).reshape(-1, 4)[::97]
    lum = px[:, :3] @ [0.299, 0.587, 0.114]
    return float(np.median(lum[px[:, 3] > 0.5])) if (px[:, 3] > 0.5).any() else float(np.median(lum))


def tint(m, color, keep=0.0, contrast=1.0, rough=None):
    """recolor a textured material to `color`, keeping the texture's shading
    detail (luminance) - `keep` mixes some of the original colors back in"""
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    lk = [l for l in nt.links if l.to_node == bsdf and l.to_socket.name == 'Base Color']
    if not lk:
        bsdf.inputs['Base Color'].default_value = (*color, 1); return m
    tex = lk[0].from_node
    lum = max(_tex_lum(tex.image), 0.05) if tex.type == 'TEX_IMAGE' else 0.5
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = contrast
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1.0 / lum ** contrast
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    mix.inputs[7].default_value = (*color, 1)
    keepn = nt.nodes.new('ShaderNodeMix'); keepn.data_type = 'RGBA'; keepn.inputs['Factor'].default_value = keep
    nt.links.new(lk[0].from_socket, bw.inputs[0])
    nt.links.new(bw.outputs[0], pw.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], mix.inputs[6])
    nt.links.new(mix.outputs[2], keepn.inputs[6]); nt.links.new(lk[0].from_socket, keepn.inputs[7])
    nt.links.new(keepn.outputs[2], bsdf.inputs['Base Color'])
    if rough is not None:
        for l in [l for l in nt.links if l.to_node == bsdf and l.to_socket.name == 'Roughness']:
            nt.links.remove(l)
        bsdf.inputs['Roughness'].default_value = rough
    return m


def _own_materials(objs, tag):
    """give the character its own copies of its materials (so copies can differ)"""
    out = {}
    for o in objs:
        if o.type != 'MESH':
            continue
        for i, m in enumerate(o.data.materials):
            if m is None:
                continue
            base = m.name.split('.')[0]
            key = f'{tag}:{base}'
            if key not in out:
                out[key] = m.copy(); out[key].name = key
            o.data.materials[i] = out[key]
    return out


# ---------------------------------------------------------------- characters
def import_char(kind, tag, height=1.8, at=(0, 0, 0), heading=0.0, c=None):
    """kind 'cool' or 'mr'. Returns dict(root, arm, meshes, mats)."""
    path = os.path.join(ASSETS, 'cool_man' if kind == 'cool' else 'mr_man_walking', 'scene.gltf')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    root.name = tag
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
        if o.type == 'MESH' and not o.modifiers:
            o.hide_render = True; o.hide_viewport = True
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    lo, hi = _bounds(meshes)
    s = height / (hi[2] - lo[2])
    root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    lo, hi = _bounds(meshes)
    cxy = (lo + hi) / 2
    root.location = root.location + Vector((at[0] - cxy[0], at[1] - cxy[1], at[2] - lo[2]))
    bpy.context.view_layer.update()
    if heading:
        piv = Matrix.Translation(Vector(at))
        root.matrix_world = piv @ Matrix.Rotation(math.radians(heading), 4, 'Z') @ piv.inverted() @ root.matrix_world
        bpy.context.view_layer.update()
    if c is not None:
        for o in new:
            link(o, c)
    mats = _own_materials(meshes, tag)
    for o in meshes:
        o.data = o.data.copy()          # so per-character materials don't leak
    return dict(root=root, arm=arm, meshes=meshes, mats=mats, objs=new, tag=tag)


def _bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def M(ch, part):
    """character material by base name fragment"""
    for k, v in ch['mats'].items():
        if part.lower() in k.lower():
            return v
    raise KeyError(part)


def smart_guy(at=(0, 0, 0), heading=0.0, c=None):
    ch = import_char('cool', 'SmartGuy', 1.82, at, heading, c)
    tint(M(ch, 'Outfit_Top'), NAVY, contrast=0.8, rough=0.55)
    tint(M(ch, 'Outfit_Bottom'), NAVY, contrast=0.8, rough=0.55)
    tint(M(ch, 'Footwear'), (0.92, 0.92, 0.9), contrast=0.6, rough=0.4)
    return ch


RICH = [   # same model, clearly different faces: beard / moustache / hair / glasses / height
    dict(tag='RichA', suit=(0.45, 0.05, 0.07), pants=(0.12, 0.02, 0.03), hair=(0.05, 0.035, 0.03),
         beard=False, moustache=False, hairon=True, glasses='sun', cigar=True, h=1.88),
    dict(tag='RichB', suit=(0.06, 0.25, 0.12), pants=(0.03, 0.08, 0.04), hair=(0.42, 0.40, 0.38),
         beard=True, moustache=True, hairon=True, glasses=None, cigar=False, h=1.74),
    dict(tag='RichC', suit=(0.55, 0.50, 0.42), pants=(0.30, 0.27, 0.22), hair=(0.30, 0.16, 0.06),
         beard=False, moustache=True, hairon=False, glasses='sun', cigar=False, h=1.82),
    dict(tag='RichD', suit=(0.18, 0.08, 0.30), pants=(0.06, 0.04, 0.10), hair=(0.62, 0.48, 0.25),
         beard=True, moustache=False, hairon=True, glasses='clear', cigar=False, h=1.79),
]


def rich_dude(i, at=(0, 0, 0), heading=0.0, c=None):
    d = RICH[i]
    ch = import_char('mr', d['tag'], d['h'], at, heading, c)
    tint(M(ch, 'Topmat'), d['suit'], contrast=0.7, rough=0.5)
    tint(M(ch, 'Bottommat'), d['pants'], contrast=0.7)
    tint(M(ch, 'Shoesmat'), (0.03, 0.02, 0.02), rough=0.25)
    tint(M(ch, 'Hairmat'), d['hair'])
    tint(M(ch, 'Moustachemat'), d['hair']); tint(M(ch, 'Beardmat'), d['hair'])
    if d['glasses'] == 'sun':
        tint(M(ch, 'Eyewearmat'), (0.01, 0.01, 0.012), rough=0.1)
    elif d['glasses'] == 'clear':
        tint(M(ch, 'Eyewearmat'), (0.55, 0.42, 0.12), rough=0.3)     # gold frames
    show = {'Beardmat': d['beard'], 'Moustachemat': d['moustache'], 'Hairmat': d['hairon'],
            'Eyewearmat': d['glasses'] is not None}
    for o in ch['meshes']:
        base = o.data.materials[0].name.split(':')[-1] if o.data.materials else ''
        if base in show and not show[base]:
            o.hide_render = True; o.hide_viewport = True
    ch['meshes'] = [o for o in ch['meshes'] if not o.hide_render]
    ch['spec'] = d
    return ch


def jockey(silk, tag, c=None):
    ch = import_char('mr', tag, 1.58, (0, 0, 0), 0, c)
    tint(M(ch, 'Topmat'), silk, contrast=0.5, rough=0.35)
    tint(M(ch, 'Bottommat'), (0.92, 0.92, 0.9), contrast=0.5)
    tint(M(ch, 'Shoesmat'), (0.02, 0.02, 0.02))
    tint(M(ch, 'Eyewearmat'), (0.05, 0.05, 0.05))
    return ch


def bone_world(arm, name_frag):
    for pb in arm.pose.bones:
        if mocap.canonical(pb.name) == name_frag:
            return pb
    raise KeyError(name_frag)


def attach(ob, arm, canon, offset=Matrix()):
    """parent object to a bone keeping world transform"""
    pb = bone_world(arm, canon)
    ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = pb.name
    bpy.context.view_layer.update()
    ob.matrix_world = offset
    return ob


# ---------------------------------------------------------------- horse
HORSE_GLB = os.path.join(ASSETS, 'horse', 'source', 'horse.glb')
COATS = {'brown': (0.36, 0.17, 0.08), 'black': (0.035, 0.03, 0.03), 'white': (0.85, 0.83, 0.78),
         'gray': (0.42, 0.42, 0.43), 'chestnut': (0.55, 0.22, 0.07)}
GALLOP_24 = (808, 824)       # 24 fps frames of the gallop loop inside "Take 001"
GALLOP = tuple(round(f * FPS / 24) for f in GALLOP_24)   # the importer re-times keys to the scene fps
STRIDES_PER_S = 2.2
HORSE_SCALE = 1.12


def import_horse(tag, coat='brown', c=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=HORSE_GLB)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    root.name = tag
    root.scale = [v * HORSE_SCALE for v in root.scale]
    for o in new:
        if o.type == 'MESH' and not o.modifiers:
            o.hide_render = True; o.hide_viewport = True
    body = [o for o in new if o.type == 'MESH' and o.modifiers][0]
    body.data = body.data.copy()
    m = body.data.materials[0].copy(); m.name = f'{tag}:coat'
    body.data.materials[0] = m
    if coat != 'brown':
        tint(m, COATS[coat], keep=0.0, contrast=1.2 if coat in ('white', 'gray') else 1.0)
    if c is not None:
        for o in new:
            link(o, c)
    return dict(root=root, arm=arm, body=body, objs=new, tag=tag)


_gallop_cache = {}


def gallop_action(src_action):
    """new action holding only the gallop loop, rekeyed to start at frame 0
    (24 fps source frames). Cycles modifiers make it loop."""
    if 'gallop' in _gallop_cache:
        return _gallop_cache['gallop']
    a, b = GALLOP
    act = bpy.data.actions.new('HorseGallop')
    for fc in src_action.fcurves:
        n = act.fcurves.new(fc.data_path, index=fc.array_index, action_group=fc.group.name if fc.group else '')
        vals = [fc.evaluate(f) for f in range(a, b + 1)]
        n.keyframe_points.add(len(vals))
        n.keyframe_points.foreach_set('co', np.stack([np.arange(len(vals), dtype=float), vals], 1).ravel())
        for k in n.keyframe_points:
            k.interpolation = 'BEZIER'
        n.modifiers.new('CYCLES')
        n.update()
    _gallop_cache['gallop'] = act
    return act


def gallop_root_table(h, samples=64):
    """forward distance the body must travel during one loop so the planted
    hoof never slides: integrate the planted hoof's backward speed.
    Returns (table[samples+1] in meters, loop distance)."""
    arm = h['arm']
    act = arm.animation_data.action
    names = ['Bip01 L Hand_015', 'Bip01 R Hand_021', 'Bip01 L Foot_027', 'Bip01 R Foot_033']
    a, b = GALLOP
    ts = np.linspace(a, b, samples + 1)
    scn = bpy.context.scene
    old = scn.render.fps
    Y = []; Z = []
    for t in ts:
        scn.frame_set(int(t), subframe=float(t % 1))
        W = arm.matrix_world
        ps = [W @ arm.pose.bones[n].head for n in names]
        Y.append([p.y for p in ps]); Z.append([p.z for p in ps])
    Y, Z = np.array(Y), np.array(Z)
    floor = np.percentile(Z.min(1), 5)
    dy = np.diff(Y, axis=0)
    planted = Z[:-1] < floor + 0.06 * HORSE_SCALE
    step = np.zeros(len(dy))
    for k in range(len(dy)):
        if planted[k].any():
            step[k] = max(0.0, np.mean(dy[k][planted[k]]))     # hoof moves +Y (back) while body goes -Y
    # suspension: no hoof down - keep the average speed
    if (step == 0).any():
        step[step == 0] = step[step > 0].mean()
    table = np.concatenate([[0], np.cumsum(step)])
    return table, float(table[-1])


def setup_gallop(h, phase=0.0, path_fn=None, frames=(1, 900), table=None):
    """put the gallop loop on horse h with a phase offset (0..1) and keyframe
    the root along path_fn(distance)->(x, y, heading) so hooves don't slide"""
    arm = h['arm']
    if arm.animation_data is None:
        arm.animation_data_create()
    src = bpy.data.actions.get('Take 001_Skeleton') or arm.animation_data.action
    act = gallop_action(src)
    arm.animation_data.action = None
    for t in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(t)
    loop_src = GALLOP[1] - GALLOP[0]                  # 20 scene-fps source frames
    loop_scene = FPS / STRIDES_PER_S                  # 13.64 scene frames
    tr = arm.animation_data.nla_tracks.new()
    st = tr.strips.new('gallop', int(frames[0] - 40), act)
    st.action_frame_start, st.action_frame_end = 0, loop_src
    st.scale = loop_scene / loop_src
    st.repeat = (frames[1] - frames[0] + 80) / loop_scene
    st.frame_start = frames[0] - 40 - phase * loop_scene
    st.extrapolation = 'HOLD'
    if path_fn is not None and table is not None:
        tab, D = table
        root = h['root']
        for f in range(frames[0], frames[1] + 1):
            u = ((f - st.frame_start) / loop_scene)
            k = math.floor(u); r = u - k
            dist = (k * D + np.interp(r, np.linspace(0, 1, len(tab)), tab)) * HORSE_SCALE
            x, y, hd = path_fn(dist)
            root.location = (x, y, 0); root.rotation_euler = (0, 0, hd)
            root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
        for fc in root.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    return st


# ---------------------------------------------------------------- set
def sky(strength=1.0):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA'
    sk.sun_elevation = math.radians(48); sk.sun_rotation = math.radians(140)
    sk.altitude = 200; sk.air_density = 1.0; sk.dust_density = 0.6; sk.sun_disc = False
    nt.links.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.22 * strength
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(42), 0, math.radians(140 + 90)))
    sun = bpy.context.object; sun.name = 'Sun'; sun.data.energy = 3.6; sun.data.angle = math.radians(1.5)
    sun.data.color = (1.0, 0.96, 0.9)
    # rim light from behind characters (CLAUDE.md 7)
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(70), 0, math.radians(-40)))
    rim = bpy.context.object; rim.name = 'Rim'; rim.data.energy = 1.2; rim.data.color = (1.0, 0.92, 0.75)
    return sun


TRACK = dict(straight=260.0, radius=75.0, width=46.0)   # home straight along +X at y = 0


def track_path(lane_y=0.0, x0=-130.0):
    """horses run along the home straight towards +X (heading -90 deg turns
    a horse facing -Y to face +X)"""
    def fn(d):
        return (x0 + d, lane_y, math.radians(90))
    return fn


def racetrack(c=None):
    c = c or coll('Set')
    L, R, W = TRACK['straight'], TRACK['radius'], TRACK['width']
    grass = mat('Grass', (0.03, 0.22, 0.015), 0.9)
    dirt = mat('Dirt', (0.36, 0.17, 0.06), 0.95)
    white = mat('RailWhite', (0.93, 0.93, 0.92), 0.35)
    # ground
    g = box('Ground', (2000, 2000, 0.2), (0, 0, -0.112), grass, c)
    # dirt oval: two straights + two half rings (z = 0.0 top, slightly above grass)
    def ring_half(name, cx, sgn):
        bm_v, bm_f = [], []
        n = 48
        for i in range(n + 1):
            a = -math.pi / 2 + sgn * math.pi * i / n if sgn > 0 else math.pi / 2 + math.pi * i / n
            for rr in (R - W / 2, R + W / 2):
                bm_v.append((cx + rr * math.cos(a), (R) + rr * math.sin(a) - R + (-R if False else 0), 0.005))
        for i in range(n):
            bm_f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        me = bpy.data.meshes.new(name); me.from_pydata(bm_v, [], bm_f); me.update()
        ob = bpy.data.objects.new(name, me); me.materials.append(dirt)
        return link(ob, c)
    # oval centre line: home straight y=0 from x=-L/2..L/2, back straight y=2R
    box('TrackHome', (L, W, 0.01), (0, 0, -0.005), dirt, c)
    box('TrackBack', (L, W, 0.01), (0, 2 * R, -0.005), dirt, c)
    for name, cx, ang0 in (('TrackTurnE', L / 2, -math.pi / 2), ('TrackTurnW', -L / 2, math.pi / 2)):
        vs, fs = [], []
        n = 48
        for i in range(n + 1):
            a = ang0 + math.pi * i / n
            for rr in (R - W / 2, R + W / 2):
                vs.append((cx + rr * math.cos(a), R + rr * math.sin(a), -0.004))
        for i in range(n):
            fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
        ob = bpy.data.objects.new(name, me); me.materials.append(dirt); link(ob, c)
    # rails along the home straight (both sides) + inner rail around
    post = cyl('RailPost', 0.05, 1.1, (0, 0, 0.55), white, c, verts=8)
    rails = []
    for side in (-1, 1):
        y = side * (W / 2 + 0.6)
        for z in (1.05, 0.6):
            r = cyl(f'Rail_{side}_{z}', 0.045, L + 120, (0, y, z), white, c, rot=(0, math.radians(90), 0), verts=10)
            rails.append(r)
    # posts via instancing (array modifier)
    for side in (-1, 1):
        p = post.copy(); p.data = post.data; p.location = (-(L + 120) / 2, side * (W / 2 + 0.6), 0.55); link(p, c)
        am = p.modifiers.new('arr', 'ARRAY'); am.count = int((L + 120) / 3); am.relative_offset_displace = (0, 0, 0)
        am.use_relative_offset = False; am.use_constant_offset = True; am.constant_offset_displace = (3.0, 0, 0)
    bpy.data.objects.remove(post, do_unlink=True)
    return c


def finish_line(x=60.0, c=None):
    c = c or coll('Set')
    W = TRACK['width']
    white = mat('RailWhite', (0.93, 0.93, 0.92), 0.35)
    red = mat('FinishRed', (0.75, 0.05, 0.05), 0.4)
    box('FinishLine', (0.5, W, 0.004), (x, 0, 0.0), white, c)
    p = cyl('FinishPost', 0.12, 5.5, (x, -(W / 2 + 1.4), 2.75), white, c, verts=16)
    disc = cyl('FinishDisc', 0.9, 0.08, (x, -(W / 2 + 1.4), 5.6), red, c, rot=(math.radians(90), 0, 0), verts=32)
    return c


def grandstand(x0=0.0, length=120.0, c=None):
    """tiers facing the home straight from the -Y side (spectators look +Y)"""
    c = c or coll('Set')
    W = TRACK['width']
    y0 = -(W / 2 + 8)
    concrete = mat('Concrete', (0.78, 0.77, 0.74), 0.8)
    seat = mat('SeatGreen', (0.05, 0.32, 0.18), 0.5)
    roofm = mat('RoofWhite', (0.95, 0.95, 0.95), 0.4)
    goldm = gold_mat()
    for i in range(12):
        box(f'Tier{i}', (length, 1.2, 0.5 + 0.55 * i), (x0, y0 - 1.2 * i, (0.5 + 0.55 * i) / 2), concrete, c)
        box(f'Seats{i}', (length - 2, 0.5, 0.35), (x0, y0 - 1.2 * i + 0.2, 0.5 + 0.55 * i + 0.17), seat, c)
    back = box('StandBack', (length, 0.6, 14), (x0, y0 - 14.8, 7), concrete, c)
    roof = box('StandRoof', (length + 4, 18, 0.5), (x0, y0 - 7, 14.2), roofm, c, rot=(math.radians(-6), 0, 0))
    trim = box('RoofTrim', (length + 4, 0.25, 0.6), (x0, y0 + 2.0, 13.4), goldm, c)
    for k in range(7):
        cyl(f'Column{k}', 0.25, 13.5, (x0 - length / 2 + k * length / 6, y0 + 1.5, 6.75), roofm, c, verts=12)
    # apron in front of the stand (where the rich dudes stand) - paved
    box('Apron', (length, 6.6, 0.1), (x0, -(W / 2 + 4.7), -0.05), mat('Paving', (0.72, 0.70, 0.66), 0.8), c)
    return dict(apron_y=-(W / 2 + 4.0), apron_z=0.0)


def betting_window(loc=(-40, -38, 0.0), c=None):
    """booth: counter top at 1.05 m, glass window with a gap above the counter"""
    c = c or coll('Set')
    x, y, z = loc
    wood = mat('BoothGreen', (0.04, 0.22, 0.12), 0.45)
    goldm = gold_mat()
    counter = mat('CounterMarble', (0.92, 0.9, 0.86), 0.25)
    glass = mat('Glass', (0.85, 0.95, 1.0), 0.02); glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.95
    parts = {}
    parts['base'] = box('BoothBase', (4.0, 1.0, 1.0), (x, y, z + 0.5), wood, c)
    parts['counter'] = box('BoothCounter', (4.2, 1.4, 0.06), (x, y + 0.1, z + 1.03), counter, c)
    parts['back'] = box('BoothBack', (4.0, 0.2, 3.2), (x, y - 1.6, z + 1.6), wood, c)
    for s in (-1, 1):
        box(f'BoothSide{s}', (0.2, 1.8, 3.2), (x + s * 2.0, y - 0.7, z + 1.6), wood, c)
    parts['top'] = box('BoothTop', (4.4, 2.0, 0.5), (x, y - 0.7, z + 3.3), wood, c)
    parts['glass'] = box('BoothGlass', (3.8, 0.03, 1.5), (x, y + 0.05, z + 2.35), glass, c)
    box('BoothGlassFrame', (3.9, 0.06, 0.06), (x, y + 0.05, z + 1.6), goldm, c)
    text('BoothSign', 'BETS', 0.42, (x, y + 0.27, z + 3.3), (math.radians(90), 0, 0), goldm, c)
    parts['inner_floor'] = box('BoothFloor', (3.8, 1.6, 0.1), (x, y - 0.8, z + 0.05), wood, c)
    return parts


def scoreboard(loc=(30, 175, 0), c=None, lines=('RACE 7', '1st  #  ?', '2nd  #  ?', '3rd  #  ?')):
    c = c or coll('Set')
    x, y, z = loc
    dark = mat('BoardDark', (0.02, 0.05, 0.03), 0.6)
    goldm = gold_mat()
    led = mat('LED', (1, 0.85, 0.3), 0.5, emit=(1, 0.8, 0.25), emit_strength=6)
    for s in (-1, 1):
        cyl(f'BoardLeg{s}', 0.6, 14, (x + s * 12, y, z + 7), mat('Concrete', (0.78, 0.77, 0.74), 0.8), c, verts=12)
    board = box('Scoreboard', (30, 1.2, 12), (x, y, z + 20), dark, c)
    box('BoardTrim', (30.6, 1.0, 0.5), (x, y - 0.2, z + 26.2), goldm, c)
    txts = []
    for i, l in enumerate(lines):
        txts.append(text(f'BoardText{i}', l, 2.2, (x, y - 0.65, z + 24 - i * 2.8), (math.radians(90), 0, 0), led, c))
    return board, txts


def starting_gate(x=-125.0, n=14, c=None):
    c = c or coll('Set')
    W = TRACK['width']
    green = mat('GateGreen', (0.05, 0.30, 0.15), 0.5)
    white = mat('RailWhite', (0.93, 0.93, 0.92), 0.35)
    goldm = gold_mat()
    w = 1.25
    y0 = -n * w / 2
    stalls = []
    for i in range(n + 1):
        box(f'GateDiv{i}', (4.0, 0.12, 2.6), (x, y0 + i * w, 1.3), green, c)
    box('GateTop', (4.4, n * w + 0.5, 0.6), (x, 0, 2.9), green, c)
    for i in range(n):
        stalls.append((x, y0 + (i + 0.5) * w))
        text(f'GateNum{i}', str(i + 1), 0.4, (x + 2.21, y0 + (i + 0.5) * w, 2.9), (math.radians(90), 0, math.radians(90)), goldm, c)
    return stalls


# ---------------------------------------------------------------- props
def ticket(name, label='WIN #7', c=None, scale=1.0):
    paper = mat('Paper', (0.96, 0.94, 0.86), 0.7)
    inkm = mat('Ink', (0.05, 0.05, 0.05), 0.6)
    goldm = gold_mat()
    t = box(name, (0.085 * scale, 0.16 * scale, 0.0012), (0, 0, 0), paper, c)
    tx = text(name + '_txt', label, 0.026 * scale, (0, 0.015 * scale, 0.0007), (0, 0, math.radians(90)), inkm, c, extrude=0.0)
    tx.parent = t
    stripe = box(name + '_stripe', (0.085 * scale, 0.02 * scale, 0.0014), (0, -0.06 * scale, 0), goldm, c); stripe.parent = t
    return t


def ticket_stack(name, n=60, c=None):
    paper = mat('Paper', (0.96, 0.94, 0.86), 0.7)
    goldm = gold_mat()
    st = box(name, (0.09, 0.17, 0.0012 * n), (0, 0, 0), paper, c)
    for k in range(0, n, 6):
        b = box(f'{name}_band{k}', (0.091, 0.012, 0.0013), (0, -0.06, -0.0006 * n + 0.0012 * k), goldm, c); b.parent = st
    return st


def gold_tag(name, face_img=None, c=None, r=0.09):
    """gold disc tag, face image on its front (local -Y). Lay flat with
    rotation_euler = (-pi/2, 0, 0) (front faces up)."""
    goldm = gold_mat()
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=0.008, location=(0, 0, 0))
    tag = bpy.context.object; tag.name = name
    tag.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))      # axis along Y
    tag.data.materials.append(goldm); bpy.ops.object.shade_smooth()
    link(tag, c)
    if face_img:
        fm = bpy.data.materials.get('TagFace')
        if fm is None:
            fm = bpy.data.materials.new('TagFace'); fm.use_nodes = True
            n = fm.node_tree.nodes.new('ShaderNodeTexImage'); n.name = 'img'
            n.image = bpy.data.images.load(face_img, check_existing=True)
            fm.node_tree.links.new(n.outputs[0], fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
            fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.4
        n = 40; rr = r * 0.78
        vs = [(0, -0.0045, 0)] + [(rr * math.cos(2 * math.pi * k / n), -0.0045, rr * math.sin(2 * math.pi * k / n)) for k in range(n)]
        fs = [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)]
        me = bpy.data.meshes.new(name + '_face'); me.from_pydata(vs, [], fs); me.update()
        uvl = me.uv_layers.new(name='UV')
        for poly in me.polygons:
            for li in poly.loop_indices:
                v = vs[me.loops[li].vertex_index]
                uvl.data[li].uv = (0.5 + v[0] / (2 * rr) * 0.8, 0.5 + v[2] / (2 * rr) * 0.8)
        me.materials.append(fm)
        f = bpy.data.objects.new(name + '_face', me); link(f, c); f.parent = tag
    return tag


def gold_folder(name, c=None):
    goldm = gold_mat()
    darkm = mat('FolderInk', (0.05, 0.12, 0.08), 0.4)
    f = box(name, (0.36, 0.26, 0.03), (0, 0, 0), goldm, c)
    t = text(name + '_txt', 'INDEX FUND', 0.05, (0, -0.131, 0.0), (math.radians(90), 0, 0), darkm, c, extrude=0.002)
    t.parent = f
    return f


COMPANIES = ['TECH CO', 'BURGER CO', 'CAR CO', 'BANK CO', 'SODA CO', 'OIL CO', 'SHOE CO', 'PHONE CO', 'TOY CO', 'AIR CO']


def sign_cloth_material(label, color):
    """material for a saddle cloth with the company name on both flanks"""
    from PIL import Image, ImageDraw, ImageFont
    key = f'Sign_{label}'
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    W_, H_ = 1200, 600
    im = Image.new('RGB', (W_, H_), tuple(int(255 * min(1, v ** (1 / 2.2))) for v in color))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 120)
    gold = (240, 190, 60)
    d.rectangle([8, 8, W_ - 8, H_ - 8], outline=gold, width=14)
    for cx, rot in ((W_ * 0.18, 90), (W_ * 0.82, -90)):         # the two flanks
        t = Image.new('RGBA', (H_ - 60, 170), (0, 0, 0, 0))
        dt = ImageDraw.Draw(t)
        tw = dt.textlength(label, font=f)
        sc = min(1.0, (H_ - 90) / tw)
        f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(120 * sc))
        tw = dt.textlength(label, font=f2)
        dt.text(((H_ - 60 - tw) / 2, 20), label, font=f2, fill=(255, 255, 255))
        t = t.rotate(rot, expand=True)
        im.paste(t, (int(cx - t.width / 2), int(H_ / 2 - t.height / 2)), t)
    p = os.path.join(ROOT, 'build', 'tex'); os.makedirs(p, exist_ok=True)
    fn = os.path.join(p, f'sign_{label.replace(" ", "_")}.png'); im.save(fn)
    m = bpy.data.materials.new(key); m.use_nodes = True
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(fn)
    m.node_tree.links.new(n.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.5
    return m


def company_cloth(h, label, color, tag, c=None, frame=1):
    """big draped saddle cloth with the company name on both sides"""
    bpy.context.scene.frame_set(frame)
    harm = h['arm']
    sp = harm.matrix_world @ harm.pose.bones['Bip01 Spine1_04'].head
    nk = harm.matrix_world @ harm.pose.bones['Bip01 Neck1_05'].head
    fwd = np.array(nk - sp); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    pts = horse_surface(h, frame)
    rel = pts - np.array(sp)
    back_z = pts[(np.abs(rel @ fwd) < 0.25) & (np.abs(np.cross([0, 0, 1.0], fwd) @ rel.T) < 0.12), 2].max()
    yaw = math.atan2(fwd[1], fwd[0]) - math.pi / 2
    ctr = np.array([*(np.array(sp) - fwd * 0.12)[:2], back_z])
    return conform_patch(f'{tag}_sign', h, ctr, yaw, 1.25, 0.80, 0.012, 0.006,
                         sign_cloth_material(label, color), c, uv=True)


def saddle_cloth(name, label, color, c=None):
    """company sign worn on a horse's side (a saddle-cloth panel)"""
    clothm = mat(f'Cloth_{label}', color, 0.6)
    whitem = mat('ClothText', (0.98, 0.98, 0.98), 0.5)
    p = box(name, (0.012, 0.75, 0.5), (0, 0, 0), clothm, c)
    t = text(name + '_txt', label, 0.11, (0.008, 0, 0), (math.radians(90), 0, math.radians(90)), whitem, c, extrude=0.002)
    t.parent = p
    return p


def pie_chart(name, n=40, r=6.0, c=None):
    objs = []
    cols = [(0.95, 0.58, 0.10), (0.02, 0.30, 0.10), (0.92, 0.92, 0.90), (0.75, 0.40, 0.03), (0.05, 0.45, 0.18)]
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        vs = [(0, 0, 0), (0, 0, 0.3)]
        k = 4
        for j in range(k + 1):
            a = a0 + (a1 - a0) * j / k
            vs += [(r * math.cos(a), r * math.sin(a), 0), (r * math.cos(a), r * math.sin(a), 0.3)]
        fs = [(0, 2 * (k + 1), 2 * k + 2 - 2 + 2 if False else 2, 0)]
        fs = []
        for j in range(k):
            b = 2 + 2 * j
            fs += [(0, b, b + 2), (1, b + 3, b + 1), (b, b + 1, b + 3, b + 2)]
        fs += [(0, 1, 3, 2), (0, 2 + 2 * k, 3 + 2 * k, 1)]
        me = bpy.data.meshes.new(f'{name}{i}'); me.from_pydata(vs, [], fs); me.update()
        ob = bpy.data.objects.new(f'{name}{i}', me)
        me.materials.append(mat(f'Pie{i % 5}', cols[i % 5], 0.35, 0.6 if i % 5 == 0 else 0.0))
        objs.append(link(ob, c))
    return objs


# ---------------------------------------------------------------- render
def setup_render(engine='CYCLES', res=(720, 1280), samples=24):
    scn = bpy.context.scene
    scn.render.engine = engine
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.use_motion_blur = False
    if engine == 'CYCLES':
        scn.cycles.device = 'CPU'; scn.cycles.samples = samples; scn.cycles.use_denoising = True
        scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2
        scn.cycles.transmission_bounces = 4
    else:
        scn.eevee.taa_render_samples = samples
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Punchy'
    scn.view_settings.exposure = 0.15
    return scn


def camera(name='Cam', lens=35):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens; cam.data.clip_start = 0.05; cam.data.clip_end = 3000
    bpy.context.scene.camera = cam
    return cam


def look(cam, pos, target, lens=None, roll=0.0):
    cam.location = Vector(pos)
    q = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ Euler((0, 0, roll)).to_quaternion()).to_euler() if roll else q.to_euler()
    if lens:
        cam.data.lens = lens


# ---------------------------------------------------------------- rider
def leg_ik_pole(T, Mx, hips, side_name, ankle_tgt, knee_pole):
    """two-bone leg IK with an explicit knee direction (pole point)"""
    P = mocap.target_fk(T, Mx, hips)
    iu, il, ia = T.map[side_name + 'UpLeg'], T.map[side_name + 'Leg'], T.map[side_name + 'Foot']
    hp, kn, an = P[:, iu], P[:, il], P[:, ia]
    new_knee, new_ank = mocap.two_bone_ik(hp, kn, an, ankle_tgt, knee_pole)
    Mx = Mx.copy()
    R1 = mocap.swing(kn - hp, new_knee - hp)
    kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
    an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
    R2 = mocap.swing(an1 - kn1, new_ank - kn1)
    Mx[:, iu] = R1 @ Mx[:, iu]
    Mx[:, il] = R2 @ R1 @ Mx[:, il]
    return Mx



def conform_patch(name, h, center, yaw, sx, sy, offset, thick, m, c=None, radius=0.33, uv=False):
    """a cloth/saddle patch draped over the horse's back: a grid pre-bent into a
    half cylinder around the barrel, then snapped onto the (deforming) horse
    surface. sx = arc length across the back, sy = along the spine."""
    nx, ny = 24, 12
    vs, fs = [], []
    for j in range(ny + 1):
        yy = -sy / 2 + sy * j / ny
        for i in range(nx + 1):
            s_ = -sx / 2 + sx * i / nx
            th = s_ / (radius + 0.08)
            vs.append(((radius + 0.08) * math.sin(th), yy, (radius + 0.08) * math.cos(th) - radius))
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i
            fs.append((k, k + 1, k + nx + 2, k + nx + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    if uv:
        uvl = me.uv_layers.new(name='UV')
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                uvl.data[li].uv = ((vi % (nx + 1)) / nx, (vi // (nx + 1)) / ny)
    ob = bpy.data.objects.new(name, me)
    ob.location = (center[0], center[1], center[2]); ob.rotation_euler = (0, 0, yaw)
    link(ob, c)
    bpy.context.view_layer.update()
    # drape: snap every vertex to the horse surface (current frame) + offset along the normal
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    hb = h['body'].evaluated_get(dg)
    tree = BVHTree.FromObject(hb, dg)
    hw, hwi = hb.matrix_world, hb.matrix_world.inverted()
    mw = ob.matrix_world; mwi = mw.inverted()
    for v in me.vertices:
        p = hwi @ (mw @ v.co)
        loc, nrm, _, _ = tree.find_nearest(p)
        if loc is None:
            continue
        wn = (hw.to_3x3() @ nrm).normalized()
        v.co = mwi @ ((hw @ loc) + wn * offset)
    me.update()
    so = ob.modifiers.new('thick', 'SOLIDIFY'); so.thickness = thick; so.offset = 1.0
    me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    # rigidly follow the horse's back
    harm = h['arm']
    mw2 = ob.matrix_world.copy()
    ob.parent = harm; ob.parent_type = 'BONE'; ob.parent_bone = 'Bip01 Spine1_04'
    bpy.context.view_layer.update(); ob.matrix_world = mw2
    return ob


def leg_ik_pole(T, Mx, hips, side_name, ankle_tgt, knee_pole):
    """two-bone leg IK with an explicit knee direction (pole point)"""
    P = mocap.target_fk(T, Mx, hips)
    iu, il, ia = T.map[side_name + 'UpLeg'], T.map[side_name + 'Leg'], T.map[side_name + 'Foot']
    hp, kn, an = P[:, iu], P[:, il], P[:, ia]
    new_knee, new_ank = mocap.two_bone_ik(hp, kn, an, ankle_tgt, knee_pole)
    Mx = Mx.copy()
    R1 = mocap.swing(kn - hp, new_knee - hp)
    kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
    an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
    R2 = mocap.swing(an1 - kn1, new_ank - kn1)
    Mx[:, iu] = R1 @ Mx[:, iu]
    Mx[:, il] = R2 @ R1 @ Mx[:, il]
    return Mx



def horse_surface(h, frame):
    """world points of the horse mesh at a frame"""
    bpy.context.scene.frame_set(frame)
    return mocap._eval_points([h['body']], bpy.context.evaluated_depsgraph_get(), step=1)


def rider(h, silk, tag, c=None, frame=1, sweep=None, cfg=None):
    """jockey crouched over the horse's neck, feet in stirrups, hands on the
    reins, sitting ON a saddle. Built at the horse's pose at `frame`, then
    parented to the horse's spine so it rides along."""
    harm = h['arm']
    scn = bpy.context.scene
    scn.frame_set(frame)
    pts = horse_surface(h, frame)
    W = np.array(harm.matrix_world)
    sp = (harm.matrix_world @ harm.pose.bones['Bip01 Spine1_04'].head)
    nk = (harm.matrix_world @ harm.pose.bones['Bip01 Neck1_05'].head)
    fwd = np.array(nk - sp); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    side = np.cross([0, 0, 1.0], fwd)
    # back surface height around the saddle spot (a bit behind the withers)
    seat_c = np.array(sp) + fwd * 0.05
    rel = pts - seat_c
    near = (np.abs(rel @ fwd) < 0.25) & (np.abs(rel @ side) < 0.12)
    back_z = pts[near, 2].max()
    half_w = np.abs((pts[(np.abs(rel @ fwd) < 0.3) & (pts[:, 2] > back_z - 0.6)] - seat_c) @ side).max()
    j = jockey(silk, tag, c)
    heading = math.degrees(math.atan2(fwd[0], -fwd[1]))
    # crouch = the coil before a jump (CMU 143_05 @1.37 s): torso ~55 deg forward, knees ~80 deg
    seq = mocap.Sequence(FPS).add('jump_forward', 1.36, 1.40)
    res = mocap.apply(j['arm'], seq, start_frame=frame, at=(seat_c[0], seat_c[1]), heading=heading,
                      plant_feet=False, fix_arm_collisions=False)
    T = res.T
    M0, H0 = res.M.copy(), res.hips.copy()
    hips_up, wide = 0.14, 0.04
    if cfg: hips_up, wide = cfg
    def barrel_half(z, u):
        rel2 = pts - seat_c
        sel = (np.abs(rel2 @ fwd - u) < 0.15) & (np.abs(pts[:, 2] - z) < 0.06)
        return np.abs(rel2[sel] @ side).max() if sel.any() else half_w
    for attempt in range(8):
        P = mocap.target_fk(T, M0, H0)
        hips = H0.copy()
        hips[:, 2] += (back_z + hips_up) - P[:, T.map['Hips'], 2]
        hips[:, :2] += (seat_c[:2] - fwd[:2] * 0.12) - P[:, T.map['Hips'], :2]
        Mn = M0
        stirrups = {}
        for s, sg in (('Left', 1), ('Right', -1)):
            sz = back_z - 0.34
            tgt = seat_c + side * sg * (barrel_half(sz, 0.16) + wide) + fwd * 0.16
            tgt[2] = sz
            stirrups[s] = tgt.copy()
            kz = back_z - 0.02
            knee = seat_c + side * sg * (barrel_half(kz, 0.30) + wide + 0.10) + fwd * 0.30
            knee[2] = kz
            Mn = leg_ik_pole(T, Mn, hips, s, np.repeat(tgt[None], len(Mn), 0), np.repeat(knee[None], len(Mn), 0))
        hands = {}
        for s, sg in (('Left', 1), ('Right', -1)):
            tgt = seat_c + fwd * 0.62 + side * sg * 0.11
            tgt[2] = back_z + 0.20
            Mn = mocap.arm_ik(T, Mn, hips, s, np.repeat(tgt[None], len(Mn), 0))
        res.M, res.hips = Mn, hips
        mocap.write_action(T, Mn, hips, res.frames[0], res.action.name)
        bpy.context.view_layer.update()
        rep = mocap.check(j['arm'], res, obstacles=[h['body']], verbose=False)
        bad = rep['props'].get(f"{h['body'].name} <- thigh") or rep['props'].get(f"{h['body'].name} <- shin") \
            or rep['props'].get(f"{h['body'].name} <- hips") or rep['props'].get(f"{h['body'].name} <- foot")
        if sweep is not None:
            sweep.append((round(hips_up, 2), round(wide, 3), {k.split('<- ')[1]: max(d for _, d in v) for k, v in rep['props'].items()}))
        if not bad or cfg:
            break
        hips_up += 0.03; wide += 0.015
    j['fit'] = dict(wide=wide, hips_up=hips_up, attempts=attempt + 1)
    res.M, res.hips = Mn, hips
    mocap.write_action(T, Mn, hips, res.frames[0], res.action.name)
    # make the pose hold for the whole shot
    for fc in j['arm'].animation_data.action.fcurves:
        fc.extrapolation = 'CONSTANT'
    scn.frame_set(frame)
    P = mocap.target_fk(T, Mn, hips)
    # saddle cloth + saddle: grids shrink-wrapped onto the horse's back
    leather = mat('Saddle', (0.12, 0.06, 0.03), 0.5)
    yaw = math.atan2(fwd[1], fwd[0]) - math.pi / 2
    parts = []
    for nm, (sx, sy), off, thick, m_ in (('cloth', (0.95, 0.62), 0.006, 0.006, mat(f'Silk_{tag}', silk, 0.4)),
                                       ('saddle', (0.62, 0.36), 0.016, 0.03, leather)):
        parts.append(conform_patch(f'{tag}_{nm}', h, np.array([*(seat_c - fwd * 0.02)[:2], back_z]), yaw, sx, sy, off, thick, m_, c))
    steel = mat('Steel', (0.7, 0.7, 0.72), 0.3, 1.0)
    for s, p in stirrups.items():
        foot = P[0, T.map[s + 'Foot']]
        st = box(f'{tag}_stirrup{s}', (0.12, 0.10, 0.015), (foot[0], foot[1], foot[2] - 0.075), steel, c)
        top = seat_c + (foot - seat_c) * np.array([1, 1, 0]) * 0.75; top[2] = back_z + 0.02
        bot = np.array([foot[0], foot[1], foot[2] - 0.07])
        L = np.linalg.norm(top - bot)
        strap = box(f'{tag}_strap{s}', (0.025, 0.006, L), tuple((top + bot) / 2), leather, c)
        strap.rotation_mode = 'QUATERNION'
        strap.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(top - bot))
        parts += [st, strap]
    # reins: from each hand to the bit (head bone), stretch-to constraint
    hd = harm.matrix_world @ harm.pose.bones['Bip01 Head_06'].head
    for s in ('Left', 'Right'):
        hb = mocap.bone_world if False else None
        r = cyl(f'{tag}_rein{s}', 0.008, 1.0, (0, 0, 0), leather, c, verts=6)
        r.data.transform(Matrix.Translation((0, 0, 0.5)))       # origin at one end
        # Stretch To works along local Y: rotate mesh so it extends along +Y
        r.data.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))
        cl = r.constraints.new('COPY_LOCATION'); cl.target = j['arm']
        cl.subtarget = [pb.name for pb in j['arm'].pose.bones if mocap.canonical(pb.name) == s + 'Hand'][0]
        cl.head_tail = 0.6
        stc = r.constraints.new('STRETCH_TO'); stc.target = harm; stc.subtarget = 'Bip01 Head_06'
        stc.head_tail = 0.55; stc.volume = 'NO_VOLUME'; stc.rest_length = 1.0
        parts.append(r)
    # ride along: parent jockey + tack to the horse's spine bone
    bpy.context.view_layer.update()
    for ob in [j['root']] + [p for p in parts if not p.name.startswith(f'{tag}_rein') and not p.name.endswith(('_cloth', '_saddle'))]:
        mw = ob.matrix_world.copy()
        ob.parent = harm; ob.parent_type = 'BONE'; ob.parent_bone = 'Bip01 Spine1_04'
        bpy.context.view_layer.update()
        ob.matrix_world = mw
    j['res'] = res; j['parts'] = parts; j['back_z'] = back_z
    return j


# ---------------------------------------------------------------- props on people
def part_points(ch, groups, frame=None):
    """world vertices of a character whose dominant bone is in `groups`"""
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    meshes = mocap.body_meshes(ch['arm'])
    lab = mocap.vertex_parts(meshes, 1)
    pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), 1)
    sel = np.array([any(l == g or l.startswith(g) for g in groups) for l in lab])
    return pts[sel]


def bone_name(arm, canon):
    return [pb.name for pb in arm.pose.bones if mocap.canonical(pb.name) == canon][0]


def parent_to_bone(ob, arm, canon, raw=False):
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = canon if raw else bone_name(arm, canon)
    bpy.context.view_layer.update()
    ob.matrix_world = mw
    return ob


def top_hat(ch, c=None):
    p = part_points(ch, ['Head'])
    top = p[p[:, 2] > np.percentile(p[:, 2], 97)].mean(0)
    under = p[np.linalg.norm(p[:, :2] - top[:2], axis=1) < 0.095]
    top[2] = under[:, 2].max() - 0.05           # hat sits down over the crown, like a real hat
    blk = mat('HatBlack', (0.015, 0.015, 0.015), 0.35)
    band = gold_mat()
    hat = cyl(f"{ch['tag']}_hat", 0.105, 0.20, (top[0], top[1], top[2] + 0.09), blk, c, verts=32)
    brim = cyl(f"{ch['tag']}_brim", 0.17, 0.012, (top[0], top[1], top[2] - 0.005), blk, c, verts=32)
    bd = cyl(f"{ch['tag']}_hatband", 0.107, 0.035, (top[0], top[1], top[2] + 0.02), band, c, verts=32)
    for o in (hat, brim, bd):
        parent_to_bone(o, ch['arm'], 'Head')
    return [hat, brim, bd]


def helmet(ch, color, c=None):
    p = part_points(ch, ['Head'])
    ctr = p.mean(0); ctr[2] = np.percentile(p[:, 2], 55)
    r = (p[:, 2].max() - ctr[2]) + 0.015
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=12, location=tuple(ctr))
    o = bpy.context.object; o.name = f"{ch['tag']}_helmet"
    o.scale = (r * 0.98, r * 1.08, r * 0.95)
    bm_cut = [v for v in o.data.vertices if v.co.z < -0.05]
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.05], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    o.modifiers.new('s', 'SOLIDIFY').thickness = 0.01
    o.data.materials.append(mat(f'Helmet_{color}', color, 0.3))
    bpy.ops.object.shade_smooth()
    link(o, c)
    parent_to_bone(o, ch['arm'], 'Head')
    return o


def cigar(ch, c=None):
    p = part_points(ch, ['Head'])
    hd = np.array(ch['arm'].matrix_world @ ch['arm'].pose.bones[bone_name(ch['arm'], 'Head')].head)
    # mouth: front-most head vertices at ~ 35% of head height
    zlo, zhi = p[:, 2].min(), p[:, 2].max()
    band = p[np.abs(p[:, 2] - (zlo + 0.17 * (zhi - zlo))) < 0.012]
    fwd = band.mean(0) - hd; fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    tip = band[np.argmax((band - hd) @ fwd)]
    brown = mat('Cigar', (0.25, 0.12, 0.05), 0.7)
    o = cyl(f"{ch['tag']}_cigar", 0.009, 0.13, (0, 0, 0), brown, c, verts=10)
    d = Vector((fwd[0], fwd[1], -0.35)).normalized()
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    o.location = Vector(tip) + d * 0.06
    band_ = cyl(f"{ch['tag']}_cigarband", 0.0095, 0.012, (0, 0, 0), gold_mat(), c, verts=10)
    band_.rotation_mode = 'QUATERNION'; band_.rotation_quaternion = o.rotation_quaternion
    band_.location = Vector(tip) + d * 0.03
    parent_to_bone(o, ch['arm'], 'Head'); parent_to_bone(band_, ch['arm'], 'Head')
    return o


def in_hand(ch, ob, side='Right', frame=None, along=0.0):
    """place ob between the thumb and the index/middle fingers of a hand and
    parent it to the hand bone. The object's local Y follows the fingers."""
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    arm = ch['arm']; W = arm.matrix_world
    def bp(n):
        return np.array(W @ arm.pose.bones[bone_name(arm, side + n)].head)
    hand, mid1, idx2, th2 = bp('Hand'), bp('HandMiddle1'), bp('HandIndex2'), bp('HandThumb2')
    grip = (idx2 + th2) / 2
    fdir = mid1 - hand; fdir /= np.linalg.norm(fdir)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(Vector(fdir))
    ob.location = Vector(grip + fdir * along)
    parent_to_bone(ob, arm, side + 'Hand')
    return ob


def binoculars(name, c=None):
    blk = mat('BinoBlack', (0.02, 0.02, 0.02), 0.4)
    glassm = mat('BinoGlass', (0.2, 0.3, 0.5), 0.05, 0.5)
    root = box(name, (0.13, 0.02, 0.03), (0, 0, 0), blk, c)
    for s in (-1, 1):
        t = cyl(f'{name}_tube{s}', 0.028, 0.14, (s * 0.04, 0, 0), blk, c, rot=(math.radians(90), 0, 0), verts=16)
        l = cyl(f'{name}_lens{s}', 0.024, 0.004, (s * 0.04, 0.071, 0), glassm, c, rot=(math.radians(90), 0, 0), verts=16)
        t.parent = root; l.parent = root
    return root


def pose_idle(ch, start=0.5, clip='idle_standing', frame=1, seconds=1.0, heading=None):
    seq = mocap.Sequence(FPS).add(clip, start, start + seconds)
    res = mocap.apply(ch['arm'], seq, start_frame=frame, heading=heading)
    ch['res'] = res
    return res


# ---------------------------------------------------------------- the pack (500 horses)
SILKS = [(0.80, 0.05, 0.05), (0.05, 0.25, 0.75), (0.95, 0.75, 0.05), (0.05, 0.50, 0.20), (0.95, 0.95, 0.95),
         (0.55, 0.10, 0.60), (0.95, 0.40, 0.05), (0.05, 0.05, 0.05), (0.90, 0.30, 0.55), (0.10, 0.65, 0.70),
         (0.60, 0.35, 0.10), (0.30, 0.30, 0.85)]


def gallop_dist(f, strip_start, table):
    """distance travelled (m) by a horse whose gallop strip starts at strip_start"""
    tab, D = table
    loop_scene = FPS / STRIDES_PER_S
    u = (np.asarray(f, float) - strip_start) / loop_scene
    k = np.floor(u); r = u - k
    return (k * D + np.interp(r, np.linspace(0, 1, len(tab)), tab)) * HORSE_SCALE


def build_masters(n=12, frames=(1, 900), face_img=None, company=None, prefix='M'):
    """n galloping horse+jockey masters in place at the origin facing +X, each in
    its own collection (excluded from the view layer; used via instancing).
    company: optional list of (label, color) to put a company cloth on each."""
    masters = []
    table = None
    coats = list(COATS)
    for k in range(n):
        cl = coll(f'{prefix}aster{k}')
        h = import_horse(f'{prefix}H{k}', coats[(k + len(prefix)) % len(coats)], cl)
        if table is None:
            table = gallop_root_table(h)
        st = setup_gallop(h, k / n, None, frames)
        h['root'].rotation_euler = (0, 0, math.radians(90))      # face +X
        bpy.context.view_layer.update()
        silk = SILKS[k % len(SILKS)]
        if company:
            lab, col = company[k % len(company)]
            company_cloth(h, lab, col, f'{prefix}H{k}', cl, frame=frames[0])
        if face_img:
            horse_tags(h, face_img, f'{prefix}H{k}_tag', cl, frame=frames[0])
        j = rider(h, silk, f'{prefix}J{k}', cl, frame=frames[0])
        helmet(j, silk, cl)
        for o in list(bpy.data.objects):
            if o.name.startswith((f'{prefix}J{k}', f'{prefix}H{k}')) and cl not in o.users_collection:
                link(o, cl)
        masters.append(dict(coll=cl, horse=h, jockey=j, strip_start=st.frame_start))
        if face_img:   # remember where the tag sits relative to the horse root (for the camera)
            tg = bpy.data.objects[f'{prefix}H{k}_tag_-1']
            masters[-1]['tag_offset'] = np.array(tg.matrix_world.translation) - np.array(h['root'].matrix_world.translation)
    lc = bpy.context.view_layer.layer_collection
    for m in masters:
        lc.children[m['coll'].name].exclude = True
    return masters, table


def build_pack(masters, table, lanes=20, rows=25, front_x0=0.0, frame0=1, frames=(1, 900),
               lane_w=2.2, row_gap=5.2, seed=3, c=None, name='Pack', lane_y0=0.0):
    """instances of the masters in a pack running towards +X on the home straight.
    The leading row's nose is at front_x0 at frame0."""
    c = c or coll(name)
    rnd = random.Random(seed)
    W = lanes * lane_w
    fr = np.arange(frames[0], frames[1] + 1, dtype=float)
    empties = []
    for r in range(rows):
        for l in range(lanes):
            k = (r * 5 + l * 7 + rnd.randint(0, 3)) % len(masters)
            m = masters[k]
            e = bpy.data.objects.new(f'{name}_{r}_{l}', None)
            e.instance_type = 'COLLECTION'; e.instance_collection = m['coll']
            y = lane_y0 - W / 2 + (l + 0.5) * lane_w + rnd.uniform(-0.25, 0.25)
            x = front_x0 - r * row_gap + rnd.uniform(-0.6, 0.6)
            d = gallop_dist(fr, m['strip_start'], table) - gallop_dist(frame0, m['strip_start'], table)
            link(e, c)
            e.animation_data_create()
            act = bpy.data.actions.new(f'{name}A_{r}_{l}'); e.animation_data.action = act
            e['master'] = k
            for idx, vals in ((0, x + d), (1, np.full_like(d, y))):
                fc = act.fcurves.new('location', index=idx)
                fc.keyframe_points.add(len(fr))
                fc.keyframe_points.foreach_set('co', np.stack([fr, vals], 1).ravel())
                fc.keyframe_points.foreach_set('interpolation', [1] * len(fr))
                fc.update()
            empties.append(e)
    return empties


# ---------------------------------------------------------------- timing helpers
def show(objs, ranges, every_child=True):
    """objects visible only inside the given (first, last) frame ranges"""
    allo = []
    for o in objs:
        allo.append(o)
        if every_child:
            allo += list(o.children_recursive)
    for o in allo:
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=0)
        for a, b in ranges:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=a)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=b + 1)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == 'hide_render':
                    for k in fc.keyframe_points:
                        k.interpolation = 'CONSTANT'


def char_objs(ch, extra=()):
    return [ch['root']] + [o for o in ch['root'].children_recursive] + list(extra)


def pop_scale(ob, frame, dur=6, from_s=0.0, to_s=1.0, overshoot=1.15):
    """scale pop: from_s -> overshoot -> to_s over dur frames"""
    base = ob.scale.copy()
    for f, s in ((frame - 1, from_s), (frame, from_s), (frame + dur * 0.6, overshoot * to_s), (frame + dur, to_s)):
        ob.scale = base * max(s, 1e-4); ob.keyframe_insert('scale', frame=f)
    ob.scale = base


# ---------------------------------------------------------------- money & tickets
def cash_bundle(name, c=None):
    """generic play-money bundle (no real currency design)"""
    green = mat('PlayMoney', (0.30, 0.55, 0.30), 0.7)
    band = mat('MoneyBand', (0.95, 0.85, 0.55), 0.6)
    b = box(name, (0.16, 0.07, 0.025), (0, 0, 0), green, c)
    s = box(name + '_band', (0.03, 0.072, 0.027), (0, 0, 0), band, c); s.parent = b
    return b


def cash_pile(name, n=14, c=None):
    root = bpy.data.objects.new(name, None); link(root, c)
    rnd = random.Random(5)
    k = 0
    for layer in range(3):
        for i in range(n // 3):
            b = cash_bundle(f'{name}_{k}', c)
            b.location = ((i % 3) * 0.165 - 0.165 + rnd.uniform(-0.01, 0.01), (i // 3) * 0.075 - 0.075, 0.0125 + 0.026 * layer)
            b.rotation_euler = (0, 0, rnd.uniform(-0.05, 0.05))
            b.parent = root; k += 1
    return root


def huge_stack(name, c=None):
    """a HUGE stack of tiny tickets (block of paper with gold bands)"""
    paper = mat('Paper', (0.96, 0.94, 0.86), 0.7)
    goldm = gold_mat()
    st = box(name, (0.22, 0.16, 0.42), (0, 0, 0), paper, c)
    for k in range(7):
        b = box(f'{name}_band{k}', (0.222, 0.162, 0.012), (0, 0, -0.18 + k * 0.06), goldm, c); b.parent = st
    # loose top tickets
    for k in range(3):
        t = box(f'{name}_top{k}', (0.085, 0.16, 0.0012), (0.04 * (k - 1), 0, 0.211 + k * 0.0013), paper, c)
        t.rotation_euler = (0, 0, 0.15 * (k - 1)); t.parent = st
    return st


# ---------------------------------------------------------------- horses standing in the starting gate
def standing_horse(tag, coat, at, heading_deg, offset_frames=0, c=None):
    h = import_horse(tag, coat, c)
    h['root'].location = at; h['root'].rotation_euler = (0, 0, math.radians(heading_deg))
    arm = h['arm']
    src = bpy.data.actions.get('Take 001_Skeleton')
    arm.animation_data.action = None
    tr = arm.animation_data.nla_tracks.new()
    k = FPS / 24
    st = tr.strips.new('idle', 1, src)
    st.action_frame_start, st.action_frame_end = 100 * k, 650 * k       # calm standing idle
    st.frame_start = 1 - offset_frames
    st.repeat = 3
    return h


def horse_tags(h, face_img, name, c=None, frame=1):
    """gold face tags on both cheeks of the bridle, parented to the head bone"""
    bpy.context.scene.frame_set(frame)
    harm = h['arm']
    body = h['body']
    groups = {g.index: g.name for g in body.vertex_groups}
    pts = horse_surface(h, frame)
    lab = np.array([groups.get(max(v.groups, key=lambda e: e.weight).group, '') if v.groups else '' for v in body.data.vertices])
    head = pts[lab == 'Bip01 Head_06']
    hb = np.array(harm.matrix_world @ harm.pose.bones['Bip01 Head_06'].head)
    nk = np.array(harm.matrix_world @ harm.pose.bones['Bip01 Neck1_05'].head)
    fwd = hb - nk; fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    side = np.cross([0, 0, 1.0], fwd)
    tags = []
    for sg in (1, -1):
        rel = head - hb
        cand = head[(np.abs(rel @ fwd - 0.12) < 0.08) & (rel[:, 2] > -0.25) & (rel[:, 2] < 0.0)]
        if not len(cand):
            cand = head
        p = cand[np.argmax(cand @ side * sg)]
        t = gold_tag(f'{name}_{sg}', face_img, c, r=0.075)
        # tag front (-Y local) faces outward (side*sg)
        t.rotation_mode = 'QUATERNION'
        t.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(Vector(side * sg))
        t.location = Vector(p + side * sg * 0.006)
        bpy.context.view_layer.update()
        parent_to_bone(t, harm, 'Bip01 Head_06', raw=True)
        tags.append(t)
    return tags


# ---------------------------------------------------------------- USA map
USA = [(-124.7, 48.4), (-123.0, 46.2), (-124.1, 43.0), (-124.2, 40.3), (-122.4, 37.5), (-120.6, 34.6), (-117.1, 32.5),
       (-114.7, 32.7), (-111.1, 31.3), (-108.2, 31.3), (-106.5, 31.8), (-104.5, 29.6), (-103.0, 29.0), (-101.4, 29.8),
       (-99.5, 27.6), (-97.4, 25.9), (-97.4, 27.8), (-94.7, 29.4), (-91.8, 29.5), (-89.6, 30.2), (-88.0, 30.4),
       (-85.6, 30.1), (-84.0, 30.1), (-82.8, 28.0), (-81.8, 26.1), (-80.4, 25.2), (-80.1, 26.8), (-80.6, 28.6),
       (-81.4, 30.7), (-80.9, 32.1), (-79.0, 33.6), (-76.5, 34.8), (-75.5, 35.6), (-76.0, 37.2), (-75.2, 38.4),
       (-74.0, 40.5), (-71.9, 41.3), (-70.0, 41.7), (-70.6, 42.8), (-70.0, 43.8), (-67.0, 44.8), (-67.8, 47.1),
       (-69.2, 47.4), (-71.5, 45.0), (-75.0, 44.9), (-76.8, 43.6), (-79.1, 43.3), (-82.5, 41.7), (-83.5, 46.0),
       (-84.6, 46.5), (-88.4, 48.3), (-95.2, 49.0), (-104.0, 49.0), (-123.3, 49.0)]


def usa_map(name, center, width=180.0, c=None):
    """extruded USA outline (approximate), centred, `width` metres across"""
    lon = np.array([p[0] for p in USA]); lat = np.array([p[1] for p in USA])
    x = (lon - lon.mean()) * math.cos(math.radians(38)); y = lat - lat.mean()
    s = width / (x.max() - x.min())
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = 0.4; cu.bevel_depth = 0.25
    sp = cu.splines.new('POLY'); sp.points.add(len(x) - 1)
    for k, (a, b) in enumerate(zip(x * s, y * s)):
        sp.points[k].co = (a, b, 0, 1)
    sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu); ob.location = center
    m = mat('MapGreen', (0.05, 0.35, 0.15), 0.4, emit=(0.15, 0.55, 0.25), emit_strength=0.6)
    cu.materials.append(m)
    link(ob, c)
    edge = ob.copy(); edge.data = cu.copy(); edge.name = name + '_edge'
    edge.data.fill_mode = 'NONE'; edge.data.extrude = 0.0; edge.data.bevel_depth = 0.9
    edge.data.materials.clear(); edge.data.materials.append(mat('MapGoldGlow', (1, 0.7, 0.2), 0.3, 1.0, emit=(1, 0.65, 0.15), emit_strength=3.0))
    edge.location = (center[0], center[1], center[2] + 0.45)
    link(edge, c)
    return ob, edge, (x * s, y * s)


def company_icon(name, label, color, c=None, size=4.0):
    base = cyl(name, size * 0.5, size * 0.25, (0, 0, 0), mat(f'Icon_{label}', color, 0.4), c, verts=32)
    t = text(name + '_txt', label, size * 0.17, (0, 0, size * 0.126), (0, 0, 0), mat('ClothText', (0.98, 0.98, 0.98), 0.5), c, extrude=0.02)
    t.parent = base
    return base

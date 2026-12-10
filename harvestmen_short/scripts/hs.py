"""harvestmen_short - shared scene code (Blender 4.2 bpy).
Two cartoon PS1 harvestmen built in code (oval body, eye turret with googly eyes, 8 long 2-segment legs on IK),
forest floor from Poly Haven CC0 pieces.  Units: metres at 'macro x14' (body ~10 cm long = 7 mm real)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import ps1
VID = os.path.abspath(os.path.join(HERE, '..')); PH = os.path.join(VID, 'assets', 'ph')
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u

# ------------------------------------------------------------------ materials
def mat(name, color, rough=0.8, emit=0.0, img=None, scale=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = 0.2
    if emit: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    if img:
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(img, check_existing=True); ti.interpolation = 'Closest'
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, 1)
        nt.links.new(tc.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], ti.inputs[0]); nt.links.new(ti.outputs[0], b.inputs['Base Color'])
    return m

def obj_from_bm(bm, name, m, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    return o

def tube(name, a, b, r0, r1, m, sides=5):
    """faceted tapered tube from a to b (local coords), capped"""
    bm = bmesh.new(); d = (Vector(b) - Vector(a)); L = d.length; q = d.normalized().to_track_quat('Z', 'Y')
    rings = []
    for z, r in ((0, r0), (L, r1)):
        rings.append([bm.verts.new(Vector(a) + q @ Vector((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), z))) for k in range(sides)])
    for k in range(sides):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % sides], rings[1][(k + 1) % sides], rings[1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[1])
    return obj_from_bm(bm, name, m)

def ico(name, r, m, sub=1, scale=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return obj_from_bm(bm, name, m)

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.empty_display_size = 0.02
    e.parent = parent; e.location = loc; return e

# ------------------------------------------------------------------ harvestman (owner's Bunny Harvestman model)
# "Bunny Harvestman Spider" by MamickaBeeGames, CC BY 4.0 - parts rebuilt from the owner's (partly damaged) upload by bunny_prep.py
BUNNY = os.path.join(VID, 'assets', 'bunny_harvestman', 'bunny_parts.blend')
K = 0.013                       # model units -> metres (male)
RS = 1.35                       # leg thickness x1.35 so the legs read at PS1 resolution
BODY_O = Vector((1.5, 0.0, 0.0))    # model point used as the body origin
LEGS = {1: 36, 2: 70, 3: 112, 4: 150}          # foot direction (deg from forward)
FOOT_R = {1: 0.60, 2: 0.68, 3: 0.60, 4: 0.64}  # foot distance from the body centre (male)
SOCKET_SPH = {('R', 1): 'Sphere_016', ('R', 2): 'Sphere_015', ('R', 3): 'Sphere_013', ('R', 4): 'Sphere_014',
              ('L', 1): 'Sphere_018', ('L', 2): 'Sphere_017', ('L', 3): 'Sphere_019', ('L', 4): 'Sphere_020'}
BODY_H = 0.125
BOT_TILT = math.radians(32)    # last leg section leans out from vertical by this much
_TPL = {}

def _load_templates():
    if _TPL: return _TPL
    with bpy.data.libraries.load(BUNNY) as (src, dst): dst.objects = [n for n in src.objects]
    for o in dst.objects: _TPL[o.name[4:]] = o
    # canonical leg sections: start at origin, axis along +Y, unit length (radius stays in model units)
    for side in 'LR':
        for i in (1, 2, 3, 4):
            prev = None
            for sec in ('First', 'Mid', 'Bot'):
                o = _TPL[f'{i}{side}Leg{sec}Section']; me = o.data
                v = np.array([x.co[:] for x in me.vertices]); c = v.mean(0); _, _, vt = np.linalg.svd(v - c); ax = vt[0]; p = (v - c) @ ax
                span = p.max() - p.min(); e0 = v[p < p.min() + 0.04 * span].mean(0); e1 = v[p > p.max() - 0.04 * span].mean(0)
                ref = np.array([x.co[:] for x in _TPL[SOCKET_SPH[(side, i)]].data.vertices]).mean(0) if prev is None else prev
                if np.linalg.norm(e1 - ref) < np.linalg.norm(e0 - ref): e0, e1 = e1, e0
                L = float(np.linalg.norm(e1 - e0)); q = Vector((e1 - e0).tolist()).normalized().to_track_quat('Y', 'Z')
                Mi = (Matrix.Diagonal((1, 1 / L, 1, 1)) @ q.to_matrix().inverted().to_4x4() @ Matrix.Translation(-Vector(e0.tolist())))
                me = me.copy(); me.transform(Mi); o2 = bpy.data.objects.new('TPLC', me); _TPL[f'C_{i}{side}{sec}'] = o2
                t = np.array([x.co.y for x in me.vertices]); r = np.array([math.hypot(x.co.x, x.co.z) for x in me.vertices])
                prof = [float(r[(t >= k / 10 - 0.06) & (t <= k / 10 + 0.06)].max()) if ((t >= k / 10 - 0.06) & (t <= k / 10 + 0.06)).any() else 0.1 for k in range(11)]
                _TPL[f'P_{i}{side}{sec}'] = (L, prof); prev = e1
    return _TPL

def vc_mat(name, hue=0.5, sat=1.0, val=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.65; b.inputs['Specular IOR Level'].default_value = 0.25
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'; hs_ = nt.nodes.new('ShaderNodeHueSaturation')
    hs_.inputs['Hue'].default_value = hue; hs_.inputs['Saturation'].default_value = sat; hs_.inputs['Value'].default_value = val
    nt.links.new(ca.outputs[0], hs_.inputs['Color']); nt.links.new(hs_.outputs[0], b.inputs['Base Color']); return m

def tpl_obj(key, name, m, s, offset=Vector((0, 0, 0)), parent=None, canon=False):
    T = _load_templates()[key]; me = T.data.copy(); me.materials.clear(); me.materials.append(m)
    if not canon: me.transform(Matrix.Translation(-BODY_O)); me.transform(Matrix.Diagonal((K * s, K * s, K * s, 1)))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    for p in me.polygons: p.use_smooth = False
    return o

class Harvestman:
    def __init__(self, tag, s=1.0, hue=0.5, sat=1.0, val=1.0):
        self.tag = tag; self.s = s; T = _load_templates()
        self.root = empty(f'{tag}_ROOT')                      # body position + heading (+X = forward)
        self.body = empty(f'{tag}_BODY', parent=self.root)     # bob / tilt / shake on top of the root
        mv = vc_mat(f'{tag}_vc', hue, sat, val)
        mw = mat(f'{tag}_eyew', (0.95, 0.95, 0.92), 0.4, emit=0.15); mp = mat(f'{tag}_pupil', (0.02, 0.02, 0.02), 0.3)
        mlid = mat(f'{tag}_lidm', (0.16, 0.12, 0.10) if hue == 0.5 else (0.30, 0.10, 0.14), 0.6)
        self.body_meshes = []
        parts = ['BunnyBody', 'LowerBody'] + [n for n in T if n.startswith(('Fang_', 'Sphere_'))]
        for n in parts:
            o = tpl_obj(n, f'{tag}_{n}', mv, s, parent=self.body)
            if n.startswith('Sphere_'):      # leg socket balls x0.72 about their centre so neighbouring upper leg sections clear them
                c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
                o.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((0.72, 0.72, 0.72, 1)) @ Matrix.Translation(-c))
            self.body_meshes.append(o)
        # cartoon googly eyes on the bunny face (the model's own eyes were lost in the damaged upload)
        self.eyes = []; self.pupils = []; self.lids = []
        for sg in (1, -1):
            ep = empty(f'{tag}_eye{sg}', Vector((0.052, 0.020 * sg, 0.040)) * s, self.body)
            e = ico(f'{tag}_eyeball{sg}', 0.017 * s, mw, 2); e.parent = ep; self.body_meshes.append(e)
            pv = empty(f'{tag}_pupilpiv{sg}', (0, 0, 0), ep)
            p = ico(f'{tag}_pupilmesh{sg}', 0.009 * s, mp, 1, (0.45, 1, 1)); p.parent = pv; p.location = (0.0125 * s, 0, 0); self.body_meshes.append(p)
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.0183 * s)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.002 * s], context='VERTS')
            lid = obj_from_bm(bm, f'{tag}_lid{sg}', mlid); lp = empty(f'{tag}_lidpiv{sg}', (0, 0, 0), ep); lid.parent = lp; self.body_meshes.append(lid)
            self.eyes.append(ep); self.pupils.append(pv); self.lids.append(lp)
        self.legs = {}
        for side, sg in (('L', 1), ('R', -1)):
            for i, ang in LEGS.items(): self.legs[(side, i)] = self._leg(side, sg, i, ang, mv)
        self.meshes = self.body_meshes + [m for L in self.legs.values() for m in L['meshes']]

    def _leg(self, side, sg, i, ang, mv):
        s = self.s; tag = self.tag; T = _load_templates(); a = math.radians(ang) * sg; name = f'{tag}_leg{side}{i}'
        sph = T[SOCKET_SPH[(side, i)]].data.vertices; c = Vector([sum(v.co[k] for v in sph) / len(sph) for k in range(3)])
        sock = (c - BODY_O) * K * s
        so = empty(f'{name}_S', sock, self.body); tgt = empty(f'{name}_T')
        secs = {}; lens = {}; prof = {}
        for sec in ('First', 'Mid', 'Bot'):
            L0, pr = T[f'P_{i}{side}{sec}']; lens[sec] = L0 * K * s; prof[sec] = [r * K * s * RS for r in pr]
            o = tpl_obj(f'C_{i}{side}{sec}', f'{name}_{sec.lower()}', mv, s, canon=True); o.rotation_mode = 'QUATERNION'
            o.scale = (K * s * RS, lens[sec], K * s * RS); secs[sec] = o
        jt = []
        for k in (1, 2):
            j = tpl_obj('joint_027', f'{name}_k{k}', mv, s, canon=True); me = j.data
            cc = Vector([sum(v.co[q] for v in me.vertices) / len(me.vertices) for q in range(3)]); me.transform(Matrix.Translation(-cc))
            j.scale = (K * s * 0.75,) * 3; jt.append(j)
        tipy = max(v.co.y for v in secs['Bot'].data.vertices); over = max(0.0, tipy - 1.0) * lens['Bot']   # mesh tip pokes past the section end
        rad = FOOT_R[i] * s
        return dict(sock_o=so, tgt=tgt, first=secs['First'], mid=secs['Mid'], bot=secs['Bot'], k1=jt[0], k2=jt[1],
                    meshes=[secs['First'], secs['Mid'], secs['Bot'], jt[0], jt[1]], side=side, i=i, sock=sock, ang=a,
                    l1=lens['First'], l2=lens['Mid'], l3=lens['Bot'], prof=prof,
                    nominal=Vector((math.cos(a) * rad, math.sin(a) * rad, 0)), r_tip=0.0025 + over, free=None, pose_fn=None)

    def nominal_world(self, leg, root_loc, heading):
        """where this foot rests on the ground for a body at root_loc (xy) with heading (rad)"""
        n = Matrix.Rotation(heading, 3, 'Z') @ leg['nominal']
        return Vector((root_loc[0] + n.x, root_loc[1] + n.y, leg['r_tip']))

    def eye_look(self, f, yaw_deg=0, pitch_deg=0):
        for pv in self.pupils:
            pv.rotation_euler = (0, math.radians(-pitch_deg), math.radians(yaw_deg)); pv.keyframe_insert('rotation_euler', frame=f)

    def lid(self, f, close):
        """close 0 = open (lid folded up/back), 1 = shut"""
        for lp in self.lids:
            lp.rotation_euler = (0, math.radians(-95 + 95 * close), 0); lp.keyframe_insert('rotation_euler', frame=f)

    def eye_size(self, f, k):
        for ep in self.eyes: ep.scale = (k, k, k); ep.keyframe_insert('scale', frame=f)

def leg_radius(L, sec, t):
    """leg section radius (m) at fraction t (0 = start, 1 = end)"""
    pr = L['prof'][sec]; x = max(0, min(10, t * 10)); k = min(9, int(x)); return pr[k] + (pr[k + 1] - pr[k]) * (x - k)

# ------------------------------------------------------------------ gait
TRIPOD_A = {('L', 1), ('R', 2), ('L', 3), ('R', 4)}
def walk_feet(H, legs, path, f0, f1, cycle=10, lift=0.07, swing=0.45, phase0=0.0, init=None):
    """path(f) -> (x, y, heading). Alternating tetrapod gait: each foot planted in the world while in stance (no sliding),
    lifted in an arc to its next nominal spot while in swing. Keys foot targets for frames f0..f1."""
    for key in legs:
        L = H.legs[key]; off = 0.0 if key in TRIPOD_A else 0.5
        plant = init[key].copy() if init and key in init else None; plant_f = None
        for f in range(f0, f1 + 1):
            ph = ((f - f0) / cycle + off + phase0) % 1.0
            x, y, hd = path(f)
            if ph < swing:
                u = ph / swing
                # where the foot will land: nominal at the end of this swing, a bit ahead
                fe = f + int(round((swing - ph) * cycle + (1 - swing) * cycle / 2)); xe, ye, he = path(min(f1 + 40, fe)); land = H.nominal_world(L, (xe, ye), he)   # land where the leg points mid-stance
                if plant is None: plant = H.nominal_world(L, (x, y), hd)
                if plant_f is None or plant_f != 'swing':
                    start = plant.copy(); plant_f = 'swing'
                p = start.lerp(land, ss(u)); p.z = L['r_tip'] + lift * math.sin(math.pi * u)
                plant = land
            else:
                if plant is None: plant = H.nominal_world(L, (x, y), hd)
                plant_f = 'stance'; p = plant.copy()
            L['tgt'].location = p; L['tgt'].keyframe_insert('location', frame=f)

def hold_feet(H, legs, f0, f1, loc_heading):
    x, y, hd = loc_heading
    for key in legs:
        L = H.legs[key]; p = H.nominal_world(L, (x, y), hd)
        for f in (f0, f1):
            L['tgt'].location = p; L['tgt'].keyframe_insert('location', frame=f)

# ------------------------------------------------------------------ set
def load_gltf(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); return [o for o in bpy.data.objects if o not in before]

def forest_set():
    objs = []
    # floor: big flat plane with the forest-leaves texture (one 2 m tile = ~28 m at macro x14 -> 1.5 tiles over 20 m)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=20, y_segments=20, size=10)
    uv = bm.loops.layers.uv.new()
    for fc in bm.faces:
        for l in fc.loops: l[uv].uv = ((l.vert.co.x + 10) / 3.0, (l.vert.co.y + 10) / 3.0)
    fl = obj_from_bm(bm, 'FLOOR', mat('floor', (1, 1, 1), 0.9, img=f'{PH}/forest_leaves_02/forest_leaves_02_Diffuse.jpg')); objs.append(fl)
    def place(name, loc, rot, scale):
        os_ = load_gltf(f'{PH}/{name}/{name}.gltf'); r = empty(name.upper() + '_R'); r.location = loc; r.rotation_euler = [math.radians(v) for v in rot]; r.scale = (scale,) * 3
        for o in os_:
            if o.parent is None: o.parent = r
        bpy.context.view_layer.update(); objs.extend([o for o in os_ if o.type == 'MESH']); return os_
    place('fern_02', (-2.4, 4.0, 0), (0, 0, 30), 2.5)      # moved back: leaves clear of the legs
    place('fern_02', (3.6, 2.8, 0), (0, 0, -60), 2.2)
    place('boulder_01', (-1.5, -0.6, -0.02), (0, 0, 40), 0.35)      # a pebble
    place('dry_branches_medium_01', (1.6, 2.5, 0), (0, 0, 110), 2.0)      # behind them, clear of her walk
    return objs

def lights():
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.62, 0.72, 0.58, 1); bg.inputs[1].default_value = 0.75
    sun = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')); bpy.context.scene.collection.objects.link(sun)
    sun.data.energy = 3.2; sun.data.color = (1.0, 0.93, 0.8); sun.rotation_euler = [math.radians(v) for v in (48, 8, 150)]; sun.data.angle = math.radians(4)
    rim = bpy.data.objects.new('RIM', bpy.data.lights.new('RIM', 'AREA')); bpy.context.scene.collection.objects.link(rim)
    rim.data.energy = 60; rim.data.size = 2.0; rim.data.color = (0.95, 1.0, 0.85); rim.location = (0.3, 2.2, 1.2); rim.rotation_euler = (math.radians(-60), 0, 0)

def render(path, w, h, samples=8):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True; sc.eevee.use_gtao = not os.environ.get('FAST')
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def wpos(o): return o.matrix_world.translation.copy()

def ik_knee(H, T, a, b, up=Vector((0, 0, 1))):
    d = T - H; L = d.length; u = d.normalized()
    L = max(abs(a - b) + 1e-4, min(a + b - 1e-4, L)); T = H + u * L
    x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(0.0, a * a - x * x))
    w = (up - u * up.dot(u)); w = w.normalized() if w.length > 1e-6 else Vector((1, 0, 0))
    return H + u * x + w * h, T

def _aim(o, p0, p1):
    o.location = p0; o.rotation_quaternion = (p1 - p0).normalized().to_track_quat('Y', 'Z')

def knee_pole(L, out):
    """knees bend up and a little outward, away from the body (so the first section never swings back over the next socket ball)"""
    so = L['sock_o']; rad = (so.parent.matrix_world.to_3x3() @ Vector((math.cos(L['ang']), math.sin(L['ang']), 0))) if so.parent else out   # the leg's own rest direction
    rad = Vector((rad.x, rad.y, 0)); rad = rad.normalized() if rad.length > 1e-6 else out
    return (Vector((0, 0, 1)) + out * 0.25 + rad * (1.5 if L['first'].name.startswith('F_') else 0.6)).normalized()

def leg_pose(L, Hp, T, up=Vector((0, 0, 1))):
    """3-section harvestman leg: the last section leans down onto the foot from above-outside, the first two bend up (knee high).
    If the hip is too close/far for that lean (body crouched or fallen), the last section leans further out until the foot is reachable."""
    out = Vector((T.x - Hp.x, T.y - Hp.y, 0)); out = out.normalized() if out.length > 1e-6 else Vector((1, 0, 0))
    lo, hi = abs(L['l1'] - L['l2']) + 0.01, L['l1'] + L['l2'] - 0.005
    for tilt in [BOT_TILT + math.radians(d) for d in range(0, 61, 5)] + [-BOT_TILT]:
        K2 = T + (Vector((0, 0, 1)) * math.cos(tilt) - out * math.sin(tilt)) * L['l3']
        if lo <= (K2 - Hp).length <= hi: break
    K1, K2b = ik_knee(Hp, K2, L['l1'], L['l2'], knee_pole(L, out))
    return Hp, K1, K2b, T + (K2b - K2)

def solve_legs(Hs, frames):
    """after all body/target keys exist: key every leg section for every frame"""
    sc = bpy.context.scene
    for f in frames:
        sc.frame_set(f)
        for H in Hs:
            for L in H.legs.values():
                P = L['pose_fn'](f) if L.get('pose_fn') else None
                if P is None:
                    Hp = L['sock_o'].matrix_world.translation.copy(); T = L['tgt'].matrix_world.translation.copy()
                    P = leg_pose(L, Hp, T)
                Hp, K1, K2, T2 = P; L['last'] = P
                _aim(L['first'], Hp, K1); _aim(L['mid'], K1, K2); _aim(L['bot'], K2, T2)
                for o, l, p in ((L['first'], L['l1'], (Hp, K1)), (L['mid'], L['l2'], (K1, K2)), (L['bot'], L['l3'], (K2, T2))):
                    o.scale.y = (p[1] - p[0]).length
                    for dp in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(dp, frame=f)
                L['k1'].location = K1; L['k2'].location = K2
                for o in (L['k1'], L['k2']): o.keyframe_insert('location', frame=f)

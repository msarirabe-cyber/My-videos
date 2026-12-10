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

# ------------------------------------------------------------------ harvestman
# legs: (angle from forward in degrees, femur, shin, foot radius from body centre) for male scale 1
LEGS = {1: (36, 0.27, 0.32, 0.40), 2: (70, 0.36, 0.46, 0.55), 3: (112, 0.27, 0.33, 0.42), 4: (150, 0.33, 0.41, 0.50)}
SOCK_X = {1: 0.030, 2: 0.012, 3: -0.006, 4: -0.022}
BODY_H = 0.13          # body centre height when standing (scale 1)

class Harvestman:
    def __init__(self, tag, s=1.0, body_col=(0.35, 0.2, 0.09), saddle=(0.16, 0.09, 0.04), leg_col=(0.30, 0.18, 0.08), band=(0.1, 0.06, 0.03)):
        self.tag = tag; self.s = s
        self.root = empty(f'{tag}_ROOT')                      # body position + heading (+X = forward)
        self.body = empty(f'{tag}_BODY', parent=self.root)     # bob / tilt / shake on top of the root
        mb = mat(f'{tag}_body', body_col, 0.6); ms = mat(f'{tag}_saddle', saddle, 0.6); ml = mat(f'{tag}_leg', leg_col, 0.7); mk = mat(f'{tag}_band', band, 0.7)
        mw = mat(f'{tag}_eyew', (0.95, 0.95, 0.92), 0.4, emit=0.15); mp = mat(f'{tag}_pupil', (0.02, 0.02, 0.02), 0.3)
        self.meshes = []; self.body_meshes = []
        b = ico(f'{tag}_bodymesh', 0.058 * s, mb, 2, (1.15, 0.85, 0.62)); b.parent = self.body; self.body_meshes.append(b)
        sd = ico(f'{tag}_saddlemesh', 0.036 * s, ms, 1, (1.25, 0.8, 0.45)); sd.parent = self.body; sd.location = (-0.008 * s, 0, 0.016 * s); self.body_meshes.append(sd)
        tur = ico(f'{tag}_turret', 0.014 * s, mb, 1, (1, 0.9, 1.1)); tur.parent = self.body; tur.location = (0.032 * s, 0, 0.036 * s); self.body_meshes.append(tur)
        # cartoon googly eyes on the turret (sideways-facing like the real eye mound, but bigger)
        self.eyes = []; self.pupils = []; self.lids = []
        for sg in (1, -1):
            ep = empty(f'{tag}_eye{sg}', (0.036 * s, 0.017 * s * sg, 0.055 * s), self.body)
            e = ico(f'{tag}_eyeball{sg}', 0.02 * s, mw, 2); e.parent = ep; self.body_meshes.append(e)
            pv = empty(f'{tag}_pupilpiv{sg}', (0, 0, 0), ep)
            p = ico(f'{tag}_pupilmesh{sg}', 0.0105 * s, mp, 1, (0.45, 1, 1)); p.parent = pv; p.location = (0.0145 * s, 0, 0); self.body_meshes.append(p)
            # eyelid: a half shell above the eye that rotates down (squint / blink)
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.0215 * s)
            for v in [v for v in bm.verts if v.co.z < -1e-4]: bm.verts.remove(v) if False else None
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.002 * s], context='VERTS')
            lid = obj_from_bm(bm, f'{tag}_lid{sg}', mb); lp = empty(f'{tag}_lidpiv{sg}', (0, 0, 0), ep); lid.parent = lp; self.body_meshes.append(lid)
            self.eyes.append(ep); self.pupils.append(pv); self.lids.append(lp)
        # chelicerae + pedipalps (small, front, fixed)
        for sg in (1, -1):
            c = tube(f'{tag}_chel{sg}', (0.05 * s, 0.008 * s * sg, -0.005 * s), (0.068 * s, 0.009 * s * sg, -0.022 * s), 0.006 * s, 0.004 * s, ml); c.parent = self.body; self.body_meshes.append(c)
            p1 = tube(f'{tag}_palp{sg}', (0.048 * s, 0.018 * s * sg, -0.008 * s), (0.075 * s, 0.03 * s * sg, 0.004 * s), 0.004 * s, 0.0035 * s, ml); p1.parent = self.body; self.body_meshes.append(p1)
            p2 = tube(f'{tag}_palp2{sg}', (0.075 * s, 0.03 * s * sg, 0.004 * s), (0.092 * s, 0.032 * s * sg, -0.028 * s), 0.0035 * s, 0.003 * s, ml); p2.parent = self.body; self.body_meshes.append(p2)
        self.legs = {}  # (side, i) -> leg dict
        for side, sg in (('L', 1), ('R', -1)):
            for i, (ang, f_len, s_len, rad) in LEGS.items():
                self.legs[(side, i)] = self._leg(side, sg, i, ang, f_len * s, s_len * s, rad * s, ml, mk)
        self.meshes = self.body_meshes + [m for L in self.legs.values() for m in L['meshes']]

    def _leg(self, side, sg, i, ang, fl, sl, rad, ml, mk):
        """leg = world-space femur + shin meshes driven by solve_legs() (analytic 2-bone IK, knee always up)"""
        s = self.s; tag = self.tag; a = math.radians(ang) * sg; name = f'{tag}_leg{side}{i}'
        sock = Vector((SOCK_X[i] * s, 0.034 * s * sg, -0.012 * s))
        so = empty(f'{name}_S', sock, self.body)
        tgt = empty(f'{name}_T')
        r0, r1, r2 = 0.0095 * s, 0.0072 * s, 0.0048 * s
        fe = tube(f'{name}_femur', (0, 0, 0), (0, fl, 0), r0, r1, ml); sh = tube(f'{name}_shin', (0, 0, 0), (0, sl, 0), r1, r2, ml)
        for o in (fe, sh): o.rotation_mode = 'QUATERNION'
        k = ico(f'{name}_knee', r0 * 1.3, mk, 1); k.parent = sh
        tip = ico(f'{name}_tip', r2 * 1.1, mk, 1); tip.parent = sh; tip.location = (0, sl, 0)
        cx = ico(f'{name}_coxa', 0.012 * s, mk, 1); cx.parent = so
        return dict(sock_o=so, tgt=tgt, femur=fe, shin=sh, meshes=[fe, sh, k, tip, cx], side=side, i=i, sock=sock, ang=a, fl=fl, sl=sl,
                    nominal=Vector((math.cos(a) * rad, math.sin(a) * rad, 0)) + Vector((SOCK_X[i] * s, 0, 0)), r_tip=r2 * 1.1, free=None)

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
                fe = f + int(round((swing - ph) * cycle)); xe, ye, he = path(min(f1 + 40, fe)); land = H.nominal_world(L, (xe, ye), he)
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
        for l in fc.loops: l[uv].uv = ((l.vert.co.x + 10) / 7.0, (l.vert.co.y + 10) / 7.0)
    fl = obj_from_bm(bm, 'FLOOR', mat('floor', (1, 1, 1), 0.9, img=f'{PH}/forest_leaves_02/forest_leaves_02_Diffuse.jpg')); objs.append(fl)
    def place(name, loc, rot, scale):
        os_ = load_gltf(f'{PH}/{name}/{name}.gltf'); r = empty(name.upper() + '_R'); r.location = loc; r.rotation_euler = [math.radians(v) for v in rot]; r.scale = (scale,) * 3
        for o in os_:
            if o.parent is None: o.parent = r
        bpy.context.view_layer.update(); objs.extend([o for o in os_ if o.type == 'MESH']); return os_
    place('dead_tree_trunk', (0.4, 3.2, -0.05), (0, 0, 8), 1.6)       # a huge fallen trunk behind them (macro)
    place('fern_02', (-2.2, 2.6, 0), (0, 0, 30), 2.5)
    place('fern_02', (2.9, 1.9, 0), (0, 0, -60), 2.2)
    place('boulder_01', (-1.5, -0.6, -0.02), (0, 0, 40), 0.35)      # a pebble
    place('dry_branches_medium_01', (1.6, 0.9, 0), (0, 0, 110), 2.0)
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

def _aim(o, p0, p1, up=Vector((0, 0, 1))):
    o.location = p0; o.rotation_quaternion = (p1 - p0).normalized().to_track_quat('Y', 'Z')

def solve_legs(Hs, frames):
    """after all body/target keys exist: key every leg's femur/shin for every frame"""
    sc = bpy.context.scene
    for f in frames:
        sc.frame_set(f)
        for H in Hs:
            for L in H.legs.values():
                Hp = L['sock_o'].matrix_world.translation.copy(); T = L['tgt'].matrix_world.translation.copy()
                up = L.get('up_fn', lambda f: Vector((0, 0, 1)))(f)
                kn, T2 = ik_knee(Hp, T, L['fl'], L['sl'], up)
                _aim(L['femur'], Hp, kn); _aim(L['shin'], kn, T2)
                for o in (L['femur'], L['shin']):
                    o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)

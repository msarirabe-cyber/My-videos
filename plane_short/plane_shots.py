"""Shots of the plane Short (global frame numbers, 24 fps). build(shot) returns the scene; sound events go to
build/plane/events_<shot>.json."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, Euler
import kit, lib
from kit import fwd, left, smooth
import plane_sets as ps, plane_chars as pc
from plane_timing import SHOTS, TOTAL_FRAMES, FPS
EVENTS = {}
def ev(kind, frame): EVENTS.setdefault(kind, []).append(int(frame))

def base_scene(f0, f1, shutter=0.5):
    s = kit.setup_render(True, shutter=shutter)
    s.frame_start, s.frame_end = f0, f1
    return s

def shot_camera(lens=35):
    c = lib.camera('Cam', lens); c.data.clip_end = 40000; c.data.clip_start = 0.05
    return c

# ---------------------------------------------------------------- plane motion helpers
def split_props(P):
    """Split the propeller meshes into one object per engine with its origin at the hub, so they can spin."""
    out = []
    for o in list(P.props):
        bpy.context.view_layer.update()
        mw = o.matrix_world.copy()
        me = o.data; me.transform(mw); o.parent = None; o.matrix_world = Matrix()
        for side in (-1, 1):
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y * side < 0], context='VERTS')
            if not bm.verts: bm.free(); continue
            vs = [v.co for v in bm.verts]
            c = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2,
                        (min(v.z for v in vs) + max(v.z for v in vs)) / 2))
            bmesh.ops.translate(bm, verts=bm.verts, vec=-c)
            nm = bpy.data.meshes.new(o.name + f'_{side}'); bm.to_mesh(nm); bm.free()
            for m in me.materials: nm.materials.append(m)
            no = bpy.data.objects.new(o.name + f'_{side}', nm); lib.link(no)
            no.location = c
            lib.parent_keep(no, P.root)
            out.append(no)
        P.meshes.remove(o); bpy.data.objects.remove(o)
    P.meshes += out
    return out

def spin_props(props, f0, f1, rate=1.25):
    for o in props:
        o.rotation_mode = 'XYZ'
        base = o.rotation_euler.copy()
        for f in (f0 - 1, f1 + 1):
            o.rotation_euler = (base.x + rate * (f - f0), base.y, base.z); o.keyframe_insert('rotation_euler', frame=f)
        lib.linear_keys(o)

def smoke_puff(name, at, f, life=30, r0=0.25, r1=1.6, drift=Vector((3.0, 0, 0.6))):
    """Tyre smoke: a soft volumetric puff that grows, drifts back and fades."""
    o = lib.sphere(name, 1.0, at, None, seg=16)
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (0.75, 0.74, 0.72, 1)
    oi = nt.nodes.new('ShaderNodeObjectInfo'); mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    grad = nt.nodes.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'; nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
    nt.links.new(nz.outputs['Fac'], m2.inputs[0]); nt.links.new(grad.outputs['Fac'], m2.inputs[1])
    nt.links.new(m2.outputs[0], mul.inputs[0]); nt.links.new(oi.outputs['Alpha'], mul.inputs[1])
    m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 22.0
    nt.links.new(mul.outputs[0], m3.inputs[0]); nt.links.new(m3.outputs[0], vol.inputs['Density'])
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m)
    o.color = (1, 1, 1, 0)
    for ff, sc, al, dp in ((f - 1, 0.05, 0.0, 0), (f, r0, 0.9, 0), (f + life // 3, (r0 + r1) / 2, 0.6, 0.4), (f + life, r1, 0.0, 1.0)):
        o.scale = (sc, sc, sc * 0.6); o.keyframe_insert('scale', frame=ff)
        o.location = Vector(at) + drift * dp; o.keyframe_insert('location', frame=ff)
        kit.key_alpha(o, ff, al)
    kit.keyed_visibility(o, [(f, f + life)])          # volumes cost a lot even when faded: render only while alive
    return o

def main_wheel_points(P):
    """World contact points under the two main wheels (lowest points of the gear meshes, |y| > 1 m)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in P.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        pts += [o.matrix_world @ v.co for v in me.vertices if (o.matrix_world @ v.co).z < 0.05]
        oe.to_mesh_clear()
    L = [p for p in pts if p.y < -1.0]; R = [p for p in pts if p.y > 1.0]
    return (sum(L, Vector()) / len(L) if L else None), (sum(R, Vector()) / len(R) if R else None)

# ---------------------------------------------------------------- A: 1989 touchdown at dusk
def build_A():
    f0, f1 = SHOTS['A']
    s = base_scene(f0, f1, 0.6)
    lib.world_hdr(kit.SKY_EVENING, 1.0, rot_z=math.radians(200))
    sun = lib.light('Sun', 'SUN', (0, 0, 10), 2.2, col=(1.0, 0.72, 0.45)); sun.rotation_euler = (math.radians(78), 0, math.radians(-60))
    ap, T = ps.airport()
    P = ps.Plane('old')
    props = split_props(P)
    wl, wr = main_wheel_points(P)
    axle_x = (wl.x + wr.x) / 2
    # pivot at the main-wheel contact line: the plane rolls on its mains, bounces once, then the tail settles
    piv = lib.empty('plane_pivot', (axle_x, 0, 0))
    lib.parent_keep(P.root, piv)
    tail_up = math.radians(-9.5)          # tail-up (level) attitude on the mains; 0 = three-point attitude
    x0 = 220.0
    def X(f):
        t = (f - f0) / FPS
        return x0 - (40.0 * t - 2.4 * t * t)      # 40 m/s braking to ~20 m/s
    for f in range(f0 - 2, f1 + 2):
        t = f - f0
        z = 0.0
        if t < 5: z = 0.45 * (5 - t) / 5.0                         # last half metre of the descent
        elif 9 <= t <= 19: z = 0.12 * math.sin(math.pi * (t - 9) / 10)   # one small bounce
        pitch = tail_up * (1 - smooth((t - 45) / 40.0))
        piv.location = (X(f), 0, z); piv.keyframe_insert('location', frame=f)
        piv.rotation_euler = (0, -pitch, 0); piv.keyframe_insert('rotation_euler', frame=f)
    spin_props(props, f0, f1, 1.3)
    for i, (t, side) in enumerate(((5, wl), (5, wr), (19, wl), (19, wr))):
        p = Vector((X(f0 + t) - axle_x + side.x, side.y, 0.25))
        smoke_puff(f'smoke{i}', p, f0 + t, life=34, drift=Vector((14, 0, 0.8)))
        smoke_puff(f'smoke{i}b', p + Vector((2.5, 0, 0)), f0 + t + 3, life=30, r0=0.4, r1=2.2, drift=Vector((10, 0, 1.0)))
    cam = shot_camera(28)
    def PL(f): return Vector((X(f) - 1.0, 0, 2.2))
    # camera stays clear of the wings: below them, above them, or outside the wingtips
    rel = [(0, (-16, -7.0, -0.9), -4, 24), (12, (-8, -5.5, -1.2), 8, 22), (24, (-1, -18.5, -1.0), -14, 26), (36, (6, -9.0, 3.2), 6, 24),
           (48, (4, 2.0, 4.8), 22, 20), (60, (-4, 7.0, 3.4), -10, 22), (72, (-13, 4.0, -1.0), 12, 24), (84, (-7, -1.2, 5.2), -20, 20),
           (92, (1, -10.0, 1.6), 0, 28)]
    keys = [(f0 + fr, PL(f0 + fr) + Vector(off), PL(f0 + fr) + Vector((-3.0, 0, 0)), roll, lens) for fr, off, roll, lens in rel]
    # ends in a zoom up onto the fuselage lettering (matches the zoom out at the start of 1954)
    LIV = lambda f: Vector((X(f) - axle_x - 1.4, -1.35, 3.9))
    keys += [(f0 + 98, LIV(f0 + 98) + Vector((0.3, -8.5, -0.4)), LIV(f0 + 98), 0, 45), (f1, LIV(f1) + Vector((0.0, -7.5, -0.2)), LIV(f1), 0, 85)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(f0 + 5, 1.0), (f0 + 19, 0.6)], amp=0.06, decay=5), seed=11)
    ev('engine', f0); ev('screech', f0 + 5); ev('screech', f0 + 19); ev('thump', f0 + 5)
    return s

# ---------------------------------------------------------------- B1: 1954 take-off on a bright day
def build_B1():
    """1954, bright day: the shiny new plane stands parked on the runway (not moving, propellers still);
    only the camera moves around it."""
    f0, f1 = SHOTS['B1']
    s = base_scene(f0, f1, 0.5)
    kit.sun_sky(elev=48, rot=150, strength=0.12, sun_energy=4.2)
    ap, T = ps.airport()
    for o in ap:
        if o.name.startswith(('tower', 'terminal', 'term_win')): o.hide_render = True
    P = ps.Plane('new')
    cam = shot_camera(26)
    C = Vector((-1.0, 0, 2.2))
    LIV = Vector((-1.4, -1.35, 3.9))             # the SANTIAGO 513 lettering
    # starts tight on the lettering, zooms out to reveal the new plane
    keys = [(f0, LIV + Vector((0.0, -7.5, -0.2)), LIV, 0, 85), (f0 + 12, LIV + Vector((0.4, -9.0, -0.4)), LIV, 0, 50),
            (f0 + 28, C + Vector((-4, -15, 3.0)), C + Vector((-1.5, 0, 0.6)), 0, 28), (f1, C + Vector((-12, -16, 2.6)), C, 0, 24)]
    kit.cam_keys(cam, f0, f1, keys, seed=12)
    ev('wind', f0)
    return s

def plane_rig(state, props=True):
    P = ps.Plane(state)
    pr = split_props(P) if props else []
    wl, wr = main_wheel_points(P)
    axle_x = (wl.x + wr.x) / 2
    piv = lib.empty('plane_pivot', (axle_x, 0, 0)); lib.parent_keep(P.root, piv)
    return P, pr, piv

def key_path(piv, f0, f1, fn):
    """fn(f) -> (location, pitch, roll, yaw)"""
    for f in range(f0 - 2, f1 + 2):
        loc, pitch, roll, yaw = fn(f)
        piv.location = loc; piv.rotation_euler = (roll, -pitch, yaw)
        piv.keyframe_insert('location', frame=f); piv.keyframe_insert('rotation_euler', frame=f)

def follow_keys(center_fn, f0, rel, look_ahead=Vector((-4.0, 0, 0))):
    return [(f0 + fr, center_fn(f0 + fr) + Vector(off), center_fn(f0 + fr) + look_ahead, roll, lens) for fr, off, roll, lens in rel]

# ---------------------------------------------------------------- B2: above the clouds, 1954
def build_B2():
    f0, f1 = SHOTS['B2']
    s = base_scene(f0, f1, 0.5)
    ps.cloud_deck(z=-160)
    kit.sun_sky(elev=35, rot=120, strength=0.22, sun_energy=4.0, below=(5.0, 5.1, 5.4))
    P, pr, piv = plane_rig('new')
    v = 70.0
    def fn(f):
        t = (f - f0) / FPS
        return Vector((-v * t, 0, 20 + 4 * t)), math.radians(3), math.radians(6 * math.sin(t * 1.3)), 0.0
    key_path(piv, f0, f1, fn)
    spin_props(pr, f0, f1, 1.4)
    cam = shot_camera(26)
    C = lambda f: fn(f)[0] + Vector((-1.0, 0, 2.2))
    rel = [(0, (6, -6, -14.0), 14, 22), (10, (-4, -18, -3), -10, 24), (22, (-14, -9, 5), 12, 22), (34, (-10, 12, 9), -14, 22),
           (46, (-4, 21, 2), 8, 24), (56, (-14, 19, 6), -6, 22), (64, (-18, 16, 6), 0, 22)]
    kit.cam_keys(cam, f0, f1, follow_keys(C, f0, rel), seed=13)
    ev('engine', f0); ev('wind', f0); ev('whoosh_fast', f0)
    return s

# ---------------------------------------------------------------- C: over the dark ocean, it vanishes
def build_C():
    f0, f1 = SHOTS['C']
    s = base_scene(f0, f1, 0.5)
    ps.ocean(dark=True)
    ps.cloud_deck(z=420, dark=True, name='overcast')
    w = lib.world_color((0.14, 0.18, 0.26), 1.0)
    moon = lib.light('moon', 'SUN', (0, 0, 10), 3.0, col=(0.75, 0.85, 1.0)); moon.rotation_euler = (math.radians(60), 0, math.radians(30))
    P, pr, piv = plane_rig('new')
    vanish = f0 + 54                      # 'vanished' ~11.66 s
    v = 70.0
    def fn(f):
        t = (f - f0) / FPS
        return Vector((-v * t, 0, 180)), math.radians(2), math.radians(-5 * math.sin(t)), 0.0
    key_path(piv, f0, f1, fn)
    spin_props(pr, f0, f1, 1.4)
    # flicker, then gone (every mesh of the plane)
    allp = [o for o in bpy.data.objects if o.type == 'MESH' and (o.parent is not None)]
    flick = [(vanish - 8, True), (vanish - 6, False), (vanish - 5, True), (vanish - 3, False), (vanish - 2, True), (vanish, False)]
    for o in allp:
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
        for ff, vis in flick:
            o.hide_render = not vis; o.keyframe_insert('hide_render', frame=ff)
        if o.animation_data and o.animation_data.action:
            for fc in lib.all_fcurves(o.animation_data.action):
                if fc.data_path == 'hide_render':
                    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    # ripple: refractive expanding ring of distorted air where it was
    rp = lib.sphere('ripple', 1.0, fn(vanish)[0] + Vector((-2, 0, 2.2)), None, seg=32)
    g = bpy.data.materials.new('ripple_m'); g.use_nodes = True
    bb = g.node_tree.nodes['Principled BSDF']; bb.inputs['Transmission Weight'].default_value = 1.0; bb.inputs['IOR'].default_value = 1.08
    bb.inputs['Roughness'].default_value = 0.0; bb.inputs['Base Color'].default_value = (1, 1, 1, 1); bb.inputs['IOR'].default_value = 1.02
    rp.data.materials.append(g)
    kit.keyed_visibility(rp, [(-1000, -999)])           # ripple removed after review (it swallowed the camera)
    for ff, sc in ((vanish - 1, 3.0), (vanish + 8, 22.0)):
        rp.scale = (sc, sc, sc * 0.5); rp.keyframe_insert('scale', frame=ff)
    cam = shot_camera(24)
    C = lambda f: fn(min(f, vanish))[0] + Vector((-1.0, 0, 2.2)) + (Vector((-v * (f - vanish) / FPS * 0.3, 0, 0)) if f > vanish else Vector())
    rel = [(0, (14, -22, 3), -12, 22), (12, (-8, -26, -2), 10, 24), (24, (-24, -6, 5), -14, 22), (36, (-17, 20, 1), 12, 22),
           (48, (2, 27, -3), -8, 24), (60, (17, 15, 4), 6, 22), (76, (22, -12, 2), -4, 22)]
    kit.cam_keys(cam, f0, f1, follow_keys(C, f0, rel), seed=14)
    ev('engine', f0); ev('wind', f0); ev('vanish', vanish - 6)
    return s

# ---------------------------------------------------------------- D: nothing - the camera dives to the empty ocean
def build_D():
    f0, f1 = SHOTS['D']
    s = base_scene(f0, f1, 0.5)
    ps.ocean(dark=True)
    lib.world_color((0.16, 0.2, 0.28), 1.0)
    moon = lib.light('moon', 'SUN', (0, 0, 10), 3.0, col=(0.75, 0.85, 1.0)); moon.rotation_euler = (math.radians(65), 0, math.radians(200))
    cam = shot_camera(24)
    keys = [(f0, Vector((0, 0, 160)), Vector((40, 60, 120)), -10, 22), (f0 + 18, Vector((10, 20, 90)), Vector((60, 120, 20)), 15, 22),
            (f0 + 36, Vector((25, 50, 40)), Vector((60, 140, 0)), -20, 20), (f0 + 54, Vector((35, 70, 8)), Vector((45, 120, 0)), 8, 18),
            (f1, Vector((38, 80, 2.2)), Vector((40, 100, 0.5)), 0, 18)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(f0 + 7, 0.5), (f0 + 31, 0.5), (f0 + 54, 0.5)], amp=0.4, decay=4), seed=15)
    ev('whoosh_fast', f0 + 7); ev('whoosh_fast', f0 + 31); ev('beep', f0 + 50); ev('beep', f0 + 62); ev('wind', f0)
    return s

# ---------------------------------------------------------------- E1: control tower, radar
def radar_scope(center, name='scope'):
    """Round radar screen: dark green glass, rotating sweep line, rings; returns (scope, sweep, blip)."""
    disc = lib.cyl(name, 0.3, 0.01, center, lib.emission_mat(name + '_m', (0.02, 0.18, 0.05), 1.2), seg=48)
    rings = []
    for i, r in enumerate((0.1, 0.2, 0.29)):
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, radius=r, segments=64)
        o = lib.mesh_obj(f'{name}_ring{i}', bm, lib.emission_mat(f'{name}_rm{i}', (0.2, 1.0, 0.35), 3.0))
        wf = o.modifiers.new('w', 'WIREFRAME'); wf.thickness = 0.003; o.location = center + Vector((0, 0, 0.011)); rings.append(o)
    sweep = lib.box(f'{name}_sweep', (0.29, 0.006, 0.002), center + Vector((0.145, 0, 0.012)), lib.emission_mat(f'{name}_sw', (0.4, 1.0, 0.5), 8.0))
    piv = lib.empty(f'{name}_pivot', center + Vector((0, 0, 0.012))); lib.parent_keep(sweep, piv)
    blip = lib.sphere(f'{name}_blip', 0.012, center + Vector((0.16, 0.12, 0.013)), lib.emission_mat(f'{name}_bl', (0.7, 1.0, 0.6), 25.0), seg=12)
    return disc, piv, blip

def build_E1():
    f0, f1 = SHOTS['E1']
    s = base_scene(f0, f1, 0.4)
    lib.world_hdr(kit.SKY_EVENING, 0.8, rot_z=math.radians(200))
    ap, T = ps.airport()
    cab, scope_c = ps.tower_interior(T)
    disc, piv, blip = radar_scope(scope_c)
    for f in (f0 - 1, f1 + 1):
        piv.rotation_euler = (0, 0, -0.25 * (f - f0)); piv.keyframe_insert('rotation_euler', frame=f)
    lib.linear_keys(piv)
    beep0 = f0 + 8
    kit.keyed_visibility(blip, [(beep0, f1 + 5)])
    lib.light('cab_light', 'AREA', T + Vector((0, -2.5, 29.3)), 320, col=(1.0, 0.92, 0.8), size=2.5)
    c = pc.make_controller()
    console_front = scope_c + Vector((0, -0.85, 0)); console_front.z = T.z + 26.6
    yw = 0.0            # facing +Y? he faces the console (toward +Y): fwd(yaw) = (sin, -cos) -> +Y for yaw = pi
    yw = math.pi
    F, Lt = fwd(yw), left(yw)
    for f in range(f0, f1 + 1):
        u = smooth((f - (beep0 + 4)) / 8.0)
        kit.stand(c, console_front, yw, stance=0.13, pitch=0.05 + 0.32 * u)
        top = scope_c + Vector((0, 0, -0.06))
        for sd, sg in (('L', 1), ('R', -1)):
            hang = c.P('hips') + Lt * sg * 0.24
            edge = top + Lt * sg * 0.36 - F * 0.42 + Vector((0, 0, 0.05))      # hands flat on the console edge
            c.arm_ik(sd, hang.lerp(edge, u), Lt * sg + Vector((0, 0, -0.5)))
            c.hand(sd, (F + Vector((0, 0, -0.04))).normalized() if u > 0.5 else Vector((0, 0, -1)), Vector((0, 0, -1)) if u > 0.5 else -Lt * sg)
            c.curl(sd, 0.08 if u > 0.5 else 0.35, thumb=0.1)
        c.look((scope_c - c.P('head')).normalized() if u > 0.3 else F + Vector((0, 0, -0.2)))
        c.commit(f)
    c.finalize()
    c.shape(beep0 + 4, eyeWideLeft=0, eyeWideRight=0, jawOpen=0, browInnerUp=0)
    c.shape(beep0 + 12, eyeWideLeft=1, eyeWideRight=1, jawOpen=0.55, browInnerUp=1, browOuterUpLeft=0.8, browOuterUpRight=0.8)
    for k in range(4): ev('beep', beep0 + k * 10)
    cam = shot_camera(24)
    head = console_front + Vector((0, 0, 1.6))
    keys = [(f0, scope_c + Vector((0.9, -1.4, 0.7)), scope_c, -12, 24), (f0 + 10, scope_c + Vector((0.25, 0.35, 0.45)), scope_c, 8, 30),
            (f0 + 22, head + Vector((-1.0, 1.0, 0.75)), head + Vector((0, 0.3, -0.25)), -10, 30), (f0 + 34, head + Vector((0.6, 1.1, 0.65)), head + Vector((0, 0.3, -0.25)), 6, 34),
            (f1, head + Vector((1.4, 0.2, 0.6)), T + Vector((40, -60, 40)), 25, 22)]        # whip out of the window
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(beep0 + 10, 0.8)], amp=0.02, decay=5), seed=16)
    return s

# ---------------------------------------------------------------- E2: bursts out of the clouds and lands
def build_E2():
    f0, f1 = SHOTS['E2']
    s = base_scene(f0, f1, 0.5)
    lib.world_hdr(kit.SKY_EVENING, 1.0, rot_z=math.radians(200))
    sun = lib.light('Sun', 'SUN', (0, 0, 10), 2.0, col=(1.0, 0.72, 0.45)); sun.rotation_euler = (math.radians(78), 0, math.radians(-60))
    ap, T = ps.airport()
    ps.cloud_deck(z=260, name='lowcloud')
    P, pr, piv = plane_rig('old')
    td = 490                                  # touchdown ~20.4 s
    def fn(f):
        t = (f - td) / FPS                      # negative before touchdown
        if t < 0:
            x = 260 - 45 * t * 1.0; z = max(0.0, -t * 60 * min(1.0, -t / 1.2) + 0.0)
            z = 0.4 * (-t) ** 1.0 * 0 + (300 * ((-t) / 2.9) ** 2 if -t > 0 else 0)
            pitch = math.radians(-2 + 4 * smooth(1 - (-t) / 1.0))
            return Vector((x, 0, z)), pitch, 0.0, 0.0
        return Vector((260 - 45 * t, 0, 0)), math.radians(-9.5) * 0 + 0, 0.0, 0.0
    key_path(piv, f0, f1, fn)
    spin_props(pr, f0, f1, 1.3)
    for i, side in enumerate((-2.5, 2.5)):
        smoke_puff(f'tds{i}', Vector((fn(td)[0].x - 1, side, 0.25)), td, life=18, drift=Vector((10, 0, 0.6)))
    cam = shot_camera(30)
    C = lambda f: fn(f)[0] + Vector((-1.0, 0, 2.2))
    keys = [(f0, T + Vector((0, -10, 29)), C(f0), 20, 60),
            (f0 + 14, T + Vector((15, -30, 26)), C(f0 + 14), -6, 70),
            (f0 + 30, C(f0 + 30) + Vector((-30, -40, -20)), C(f0 + 30), 8, 32),
            (f0 + 46, C(f0 + 46) + Vector((-20, -26, -12)), C(f0 + 46), -10, 30),
            (f0 + 58, C(f0 + 58) + Vector((-14, -16, -6)), C(f0 + 58), 6, 28),
            (td, C(td) + Vector((-12, -9, -1.2)), C(td), -8, 26),
            (f1, C(f1) + Vector((-6, -10, -1.0)), C(f1) + Vector((-4, 0, 0)), 4, 24)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(td, 1.0)], amp=0.06, decay=5), seed=17)
    ev('engine', f0); ev('whoosh_fast', f0 + 2); ev('screech', td); ev('thump', td)
    return s

# ---------------------------------------------------------------- F: workers run up to the doors
DOOR = Vector((3.25, -1.2, 3.45))          # cabin door on the port side, aft of the wing (world, plane parked at the origin)
DOOR_W, DOOR_H = 0.8, 1.4
STEP_Y = (-2.35, -1.95)                    # boarding stand: two steps (y centres), tops at 0.35 m and 0.7 m

def run_plants(start, end, n, f_start, f_step, stance=0.1):
    d = (end - start); return kit.steps_line(start, d, n, d.length / (n - 0.5), f_start, f_step, stance=stance)

def build_F():
    f0, f1 = SHOTS['F']
    s = base_scene(f0, f1, 0.5)
    lib.world_hdr(kit.SKY_EVENING, 1.0, rot_z=math.radians(200))
    sun = lib.light('Sun', 'SUN', (0, 0, 10), 2.0, col=(1.0, 0.72, 0.45)); sun.rotation_euler = (math.radians(78), 0, math.radians(-60))
    ap, T = ps.airport()
    P = ps.Plane('old')
    door = door_panel(P)
    workers = [pc.make_worker(1, 'man'), pc.make_worker(2, 'man'), pc.make_worker(3, 'man')]
    stand = boarding_stand()
    ends = [Vector((DOOR.x + 0.05, STEP_Y[0] - 0.55, 0)), Vector((DOOR.x + 1.4, -3.0, 0)), Vector((DOOR.x - 1.1, -3.1, 0))]
    dirs = [Vector((-0.55, 0.83, 0)), Vector((-0.6, 0.8, 0)), Vector((-0.45, 0.89, 0))]
    starts = [e - d.normalized() * 13.8 for e, d in zip(ends, dirs)]          # 12 running strides of ~1.2 m
    steps = []
    for i, (a, st, en) in enumerate(zip(workers, starts, ends)):
        n = 12
        pl = run_plants(st, en, n, f0 - 3 + i, 4, stance=0.09)
        if i == 0:      # up the boarding stand: two steps, then reach for the handle
            fl = max(p_[2] for p_ in pl)
            pl += [('L', Vector((DOOR.x + 0.12, STEP_Y[0], 0.35)), fl + 6), ('R', Vector((DOOR.x - 0.08, STEP_Y[1], 0.7)), fl + 12),
                   ('L', Vector((DOOR.x + 0.12, STEP_Y[1] + 0.05, 0.7)), fl + 18)]
        yw = math.atan2((en - st).normalized().x, -(en - st).normalized().y)
        arrive = f0 - 3 + i + 4 * (n + 1) + (18 if i == 0 else 0)
        def upper(a_, f, yaw, sw, arrive=arrive, i=i):
            F, Lt = fwd(yaw), left(yaw)
            if i == 0 and f > arrive - 2:
                # first worker grabs the door handle
                u = smooth((f - (arrive - 2)) / 6.0)
                handle = Vector(door['handle']) + Vector((0, -0.04, 0))
                a_.arm_ik('R', (a_.P('hips') - Lt * 0.25).lerp(handle - Vector((0, -0.05, 0)), u), -Lt + Vector((0, 0, -0.6)))
                a_.hand('R', Vector((0, 1, 0)), Vector((0, 0, -1)) if False else Vector((-1, 0, 0)))
                a_.curl('R', 1.3 * u, thumb=0.9 * u)
                kit.arms_hang(a_, yaw, swingL=-sw, swingR=0, curl=0.6, elbow=1.2) if False else None
                a_.aim('Larm', 'Lfore', Vector((0, 0, -1)) - F * sw * 0.8 + Lt * 0.1); a_.aim('Lfore', 'Lhand', Vector((0, 0, -1)) * 0.3 + F * 0.9)
                a_.curl('L', 1.0, thumb=0.6)
                return
            # sprinting arms: elbows bent ~90 degrees, pumping opposite to the legs
            for sd, sg, swg in (('L', 1, -sw), ('R', -1, sw)):
                a_.aim(sd + 'arm', sd + 'fore', Vector((0, 0, -1)) * math.cos(swg * 1.4) + F * math.sin(swg * 1.4) + Lt * sg * 0.1)
                e = swg * 1.4 + 1.5
                a_.aim(sd + 'fore', sd + 'hand', Vector((0, 0, -1)) * math.cos(e) + F * math.sin(e))
                a_.curl(sd, 1.1, thumb=0.7)
        kit.gait(a, pl, f0, f1, swing=4, lift=0.16, yaw_fn=lambda f, yw=yw: yw, pitch=0.28, bob=0.04, arm_amp=0.75, upper=upper, sound=steps,
                 look=lambda f, yw=yw, i=i: fwd(yw) + Vector((0, 0, 0.1)) + (left(yw) * (0.5 * math.sin(f * 0.3 + i)) if (f % 20) < 6 else Vector()))
        a.finalize()
    for f in steps: ev('run_step', f)
    cam = shot_camera(24)
    def W0(f):
        workers[0].sync(f); return workers[0].P('chest')
    keys = [(f0, W0(f0) + Vector((-3.0, -3.4, 0.9)), W0(f0), -10, 22), (f0 + 12, W0(f0 + 12) + Vector((-3.4, 0.6, 0.6)), W0(f0 + 12), 8, 24),
            (f0 + 18, W0(f0 + 18) + Vector((-2.4, -2.6, 1.0)), W0(f0 + 18), 0, 24),
            (f0 + 24, W0(f0 + 24) + Vector((1.6, -3.2, 0.9)), W0(f0 + 24), -12, 22), (f0 + 38, W0(f0 + 38) + Vector((-1.8, -2.8, 0.2)), DOOR, 6, 22),
            (f1, DOOR + Vector((-1.2, -2.6, 0.5)), DOOR + Vector((0.3, 0, -0.5)), -4, 26)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(f0, 0.5)], amp=0.03, decay=8), seed=18)
    return s

def door_panel(P):
    """Cabin door on the port side, curved to the fuselage (vertices placed on the skin by ray casts), hinged
    at its front edge, with a dark seam; behind it a dim cabin glow shows once it swings open."""
    alu = [m for m in bpy.data.materials if m.name.startswith('alu_')][0]
    seam = lib.mat('seam', (0.03, 0.03, 0.03), 0.6)
    skin = [o for o in P.meshes if o.name not in ('Object_1', 'Object_86') and o.data.materials and 'glass' not in o.data.materials[0].name]
    env, _ = pc.world_bvh(skin)
    w, h = DOOR_W, DOOR_H; nx, nz = 6, 14
    def surf(x, z):
        hit = env.ray_cast(Vector((x, -4.0, z)), Vector((0, 1, 0)), 4.0)
        return hit[0].y if hit[0] is not None else DOOR.y
    def build(name, off, mat_, inset=0.0):
        bm = bmesh.new(); rows = []
        for j in range(nz + 1):
            z = DOOR.z - h / 2 + inset + (h - 2 * inset) * j / nz
            row = []
            for i in range(nx + 1):
                x = DOOR.x - w / 2 + inset + (w - 2 * inset) * i / nx
                row.append(bm.verts.new((x - (DOOR.x - w / 2), surf(x, z) - off, z - DOOR.z)))
            rows.append(row)
        for j in range(nz):
            for i in range(nx):
                f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                if j in (0, nz - 1) or i in (0, nx - 1): f.material_index = 1
        o = lib.mesh_obj(name, bm, mat_); o.data.materials.append(seam)
        o.location = Vector((DOOR.x - w / 2, 0, DOOR.z))
        return o
    glow = build('door_opening', 0.005, lib.emission_mat('cabin_dark', (0.03, 0.022, 0.016), 1.0))
    for p_ in glow.data.polygons: p_.material_index = 0
    o = build('cabin_door', 0.012, alu)
    sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.03; sol.offset = 1.0
    hz = DOOR.z - h / 2 + 0.16
    handle = lib.box('door_handle', (0.16, 0.04, 0.03), Vector((DOOR.x + 0.25, surf(DOOR.x + 0.25, hz) - 0.035, hz)),
                     lib.mat('handle_m', (0.15, 0.15, 0.15), 0.4, metal=0.8))
    lib.parent_keep(handle, o)
    o['handle'] = tuple(handle.location)
    return o

def boarding_stand():
    m = lib.mat('stand_metal', (0.35, 0.36, 0.38), 0.5, metal=0.6)
    out = []
    for i, (y, top) in enumerate(zip(STEP_Y, (0.35, 0.7))):
        out.append(lib.box_mm(f'stand_step{i}', (DOOR.x - 0.45, y - 0.2, 0.0), (DOOR.x + 0.45, y + 0.2, top), m))
    return out

# ---------------------------------------------------------------- G1: the door swings open
def build_G1():
    f0, f1 = SHOTS['G1']
    s = base_scene(f0, f1, 0.5)
    lib.world_hdr(kit.SKY_EVENING, 1.0, rot_z=math.radians(200))
    ap, T = ps.airport()
    P = ps.Plane('old'); P.cabin_lights(0.6)
    door = door_panel(P)
    for ff, ang in ((f0, 0.0), (f0 + 10, math.radians(-95))):
        door.rotation_euler = (0, 0, ang); door.keyframe_insert('rotation_euler', frame=ff)
    cam = shot_camera(24)
    keys = [(f0, DOOR + Vector((1.6, -3.0, -0.3)), DOOR, 10, 24), (f0 + 8, DOOR + Vector((0.2, -1.8, 0.05)), DOOR, -6, 26),
            (f1, DOOR + Vector((-0.05, -0.95, 0.05)), DOOR + Vector((-0.3, 1.0, 0.0)), 0, 24)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(f0 + 2, 1.0)], amp=0.04, decay=5), seed=19)
    ev('door', f0); ev('whoosh_fast', f1 - 4)
    return s

# ---------------------------------------------------------------- G2: down the aisle, the reveal
def build_G2():
    f0, f1 = SHOTS['G2']
    s = base_scene(f0, f1, 0.5)
    lib.world_hdr(kit.SKY_EVENING, 0.8, rot_z=math.radians(200))
    P = ps.Plane('old'); P.cabin_lights(0.85, col=(1.0, 0.86, 0.7))
    pax, floor_z = pc.fill_cabin(P)
    reveal = f0 + 80                           # 'as skeletons' ~27.7 s
    eye = floor_z + 1.15
    cam = shot_camera(20)
    keys = [(f0, Vector((3.7, -0.15, eye + 0.1)), Vector((-6, -0.1, eye - 0.35)), -6, 18),
            (f0 + 22, Vector((2.0, -0.2, eye)), Vector((-6, -0.5, eye - 0.4)), 5, 20),
            (f0 + 44, Vector((0.4, -0.1, eye - 0.05)), Vector((-6, 0.4, eye - 0.4)), -5, 20),
            (f0 + 66, Vector((-1.4, -0.2, eye)), Vector((-6, -0.2, eye - 0.35)), 4, 20),
            (reveal - 4, Vector((-2.6, -0.1, eye)), Vector((-5.5, -0.3, eye - 0.3)), 0, 20),
            (reveal + 6, Vector((-4.0, 0.1, eye + 0.05)), Vector((1.0, -0.4, eye - 0.35)), 18, 20),      # whip around
            (f1, Vector((-4.6, -0.05, eye + 0.1)), Vector((1.5, -0.6, eye - 0.4)), 0, 22)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(reveal + 4, 1.0)], amp=0.03, decay=5), seed=20)
    ev('wind', f0); ev('whoosh_fast', reveal - 2); ev('sting', reveal + 2)
    return s

# ---------------------------------------------------------------- H: the captain
def build_H():
    f0, f1 = SHOTS['H']
    s = base_scene(f0, f1, 0.5)
    lib.world_hdr(kit.SKY_EVENING, 1.0, rot_z=math.radians(200))
    P = ps.Plane('old'); P.cabin_lights(1.2, col=(1.0, 0.86, 0.7))
    capt, visor = pc.make_captain(P)
    hands = pc.YOKE_L['center']
    cam = shot_camera(20)
    keys = [(f0, Vector((-5.6, -0.35, 3.9)), Vector((-8.0, -0.4, 3.7)), -8, 20),          # through the cockpit doorway
            (f0 + 12, Vector((-6.9, -0.2, 3.85)), Vector((-8.0, -0.45, 3.7)), 6, 20),
            (f0 + 26, Vector((-8.42, 0.12, 3.86)), Vector((-8.0, -0.48, 3.62)), -6, 18),
            (f0 + 44, Vector((-8.4, 0.02, 3.72)), hands, 4, 26),
            (f1, Vector((-8.33, -0.12, 3.66)), hands, 0, 34)]                                   # push in on the bony hands
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(f0 + 2, 1.0)], amp=0.03, decay=5), seed=21)
    ev('whoosh_fast', f0); ev('sting', f0 + 26)
    return s

# ---------------------------------------------------------------- I: the newspaper, FAKE
def build_I():
    f0, f1 = SHOTS['I']
    s = base_scene(f0, f1, 0.4)
    kit.sun_sky(elev=30, rot=200, strength=0.1, sun_energy=3.0)
    lib.box('street', (60, 60, 0.02), (0, 0, -0.01), lib.mat('pavement', (0.35, 0.34, 0.33), 0.9))
    lib.box('wall_bg', (30, 0.3, 8), (0, 4.0, 4), lib.mat('brickwall', (0.4, 0.22, 0.16), 0.9))
    tex = ps.newspaper_texture(os.path.join(REPO, 'build', 'plane', 'tabloid.png'))
    objs, paper = ps.newsstand(tex=tex)
    bpy.context.view_layer.update()
    # FAKE stamp decal slamming onto the front page at ~32.5 s
    stamp_f = 780
    sm = bpy.data.materials.new('stamp'); sm.use_nodes = True
    from PIL import Image, ImageDraw, ImageFont
    sp = os.path.join(REPO, 'build', 'plane', 'stamp.png')
    if not os.path.exists(sp):
        im = Image.new('RGBA', (900, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((20, 20, 880, 360), radius=40, outline=(210, 20, 25, 255), width=34)
        d.text((450, 195), 'FAKE', font=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 250), fill=(210, 20, 25, 255), anchor='mm')
        im.save(sp)
    nt = sm.node_tree; b = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(sp)
    nt.links.new(ti.outputs[0], b.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'], b.inputs['Alpha'])
    try: sm.surface_render_method = 'BLENDED'
    except Exception: pass
    st = ps.uv_plane('fake_stamp', 0.5, 0.21, (0, 0, 0), sm)
    st.parent = paper; st.location = (0.0, -0.02, 0.004); st.rotation_euler = (0, 0, math.radians(-12))
    for ff, sc in ((stamp_f - 3, 2.6), (stamp_f, 1.0), (stamp_f + 2, 0.92), (stamp_f + 5, 1.0)):
        st.scale = (sc, sc, sc); st.keyframe_insert('scale', frame=ff)
    kit.keyed_visibility(st, [(stamp_f - 3, f1 + 5)])
    cam = shot_camera(45)
    P0 = paper.matrix_world.to_translation()
    N = (paper.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()      # front-page normal
    keys = []
    # slow spin around the stand, the front page always readable; closest at the FAKE stamp
    for k, fr in enumerate(range(f0, f1 + 1, 16)):
        u = (fr - f0) / (f1 - f0)
        ang = math.radians(-28 + 56 * u)
        dist = 1.5 if abs(fr - stamp_f) < 24 else 1.75 + 0.35 * u
        d = Vector((math.sin(ang), -math.cos(ang), 0.12)).normalized()
        keys.append((fr, P0 + d * dist, P0 + Vector((0, 0, -0.03)), 4 * math.sin(k * 1.3), 45))
    keys.append((f1, keys[-1][1] + Vector((0.15, 0, 0)), P0, 0, 45))
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(stamp_f, 1.0)], amp=0.02, decay=5), seed=22)
    ev('whoosh_fast', f0); ev('stamp', stamp_f); ev('pop', 840)
    return s

BUILDERS = {'A': build_A, 'B1': build_B1, 'B2': build_B2, 'C': build_C, 'D': build_D, 'E1': build_E1, 'E2': build_E2,
            'F': build_F, 'G1': build_G1, 'G2': build_G2, 'H': build_H, 'I': build_I}


def build(shot):
    EVENTS.clear()
    s = BUILDERS[shot]()
    os.makedirs(os.path.join(REPO, 'build', 'plane'), exist_ok=True)
    json.dump(EVENTS, open(os.path.join(REPO, 'build', 'plane', f'events_{shot}.json'), 'w'))
    return s


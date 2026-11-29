"""phone_short: How to Build a Smartphone - the whole scene, animation and camera.
/opt/bvenv/bin/python scene.py --still 0.5,3.0,...      -> stills (phone_short/stills/test_*.png)
/opt/bvenv/bin/python scene.py --render S E [W H SPP]   -> PNG frames S..E into phone_short/frames/
/opt/bvenv/bin/python scene.py --save out.blend
"""
import bpy, sys, os, math, random
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
from lib import *
import parts, micro, hand as handmod
from micro import M1, M2, M3
from parts import W, L, TH

TOP = 0.7875                               # desk top
ROOT0 = Vector((0.0, -0.40, TOP))          # phone bottom edge (back) on the bench
HERO0 = Vector((0.0, -0.22, TOP))          # the finished phone standing upright (beat 1)
TANK = Vector((0.205, -0.385, TOP))        # salt tank (base centre)
TANK_TOP = TOP + 0.004 + 0.0061 + 0.075     # molten salt surface


def W_(local):                              # phone-local -> world (while the root is unrotated)
    return ROOT0 + Vector(local)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 32; sc.cycles.transmission_bounces = 6
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.use_motion_blur = False
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.film_transparent = False
    sc.render.use_persistent_data = True
    sc.view_settings.exposure = -0.6
    return sc


# ------------------------------------------------------------------ set
def build_set(sc):
    w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes
    env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(PH, 'university_workshop_2k.hdr'))
    mp = N.new('ShaderNodeMapping'); tc = N.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(200))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], N['Background'].inputs['Color']); N['Background'].inputs['Strength'].default_value = 0.45
    # desk + lamp (Poly Haven CC0)
    desk = import_gltf(os.path.join(PH, 'metal_office_desk/metal_office_desk.gltf'))
    for m in {s.material for o in desk if o.type == 'MESH' for s in o.material_slots if s.material}:
        nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        if not b or not b.inputs['Base Color'].links: continue
        src = b.inputs['Base Color'].links[0].from_socket
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        mx.inputs['B'].default_value = (0.30, 0.31, 0.33, 1)
        nt.links.new(src, mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    lamp = import_gltf(os.path.join(PH, 'desk_lamp_arm_01/desk_lamp_arm_01.gltf'))
    for o in lamp:
        if o.parent is None: o.location = (-0.55, 0.22, TOP + 0.088); o.rotation_euler.z = math.radians(-35)
    vice = import_gltf(os.path.join(PH, 'bench_vice_01/bench_vice_01.gltf'))
    for o in vice:
        if o.type == 'MESH' and o.name == 'Icosphere': bpy.data.objects.remove(o, do_unlink=True)
    vice = [o for o in bpy.data.objects if o.name.startswith(('bench_vice', 'rig_bench'))]
    for o in vice:
        if o.parent is None: o.location = (0.70, 0.15, TOP); o.scale = (0.12, 0.12, 0.12); o.rotation_euler.z = math.radians(-20)
    # floor
    fm = tex_mat('Floor', 'concrete_floor_02', scale=0.6, rough_mul=1.0, tint=(0.92, 0.92, 0.95))
    fl = rbox('Floor', 12, 12, 0.02, 0.1, fm, z0=-0.02)
    # lights: soft key from front-left above, rim from behind-right
    key_ = bpy.data.lights.new('Key', 'AREA'); key_.energy = 30; key_.size = 0.9; key_.color = (1.0, 0.97, 0.92)
    k = link(bpy.data.objects.new('Key', key_)); k.location = (-0.55, -0.95, TOP + 0.85)
    k.rotation_euler = (Vector((0, -0.3, TOP)) - k.location).to_track_quat('-Z', 'Y').to_euler()
    rim_ = bpy.data.lights.new('Rim', 'AREA'); rim_.energy = 30; rim_.size = 0.6; rim_.color = (0.85, 0.92, 1.0)
    r = link(bpy.data.objects.new('Rim', rim_)); r.location = (0.45, 0.35, TOP + 0.45)
    r.rotation_euler = (Vector((0, -0.3, TOP)) - r.location).to_track_quat('-Z', 'Y').to_euler()
    fill_ = bpy.data.lights.new('Fill', 'AREA'); fill_.energy = 8; fill_.size = 1.0
    f = link(bpy.data.objects.new('Fill', fill_)); f.location = (0.8, -0.8, TOP + 0.3)
    f.rotation_euler = (Vector((0, -0.3, TOP)) - f.location).to_track_quat('-Z', 'Y').to_euler()
    # floor light for the shards / bounce shots
    fl_ = bpy.data.lights.new('FloorKey', 'AREA'); fl_.energy = 30; fl_.size = 1.2
    fk = link(bpy.data.objects.new('FloorKey', fl_)); fk.location = (-0.4, -1.3, 0.9)
    fk.rotation_euler = (Vector((0.1, -0.6, 0)) - fk.location).to_track_quat('-Z', 'Y').to_euler()
    return dict(key=k, rim=r)


def build_tank(M):
    """hot liquid-salt tank: steel tub, glowing orange liquid, small bubbles"""
    steel = mat('TankSteel', (0.30, 0.31, 0.33), rough=0.30, metal=1.0)
    ow, ol, oh = 0.12, 0.07, 0.11
    tub = rbox('Tank', ow, ol, oh, 0.008, steel, bevel=0.002)
    apply_mods(tub)
    cav = rbox('TankCav', ow - 0.008, ol - 0.008, oh, 0.005, None, z0=0.006)
    boolean(tub, cav); bpy.data.objects.remove(cav, do_unlink=True)
    smooth_by_angle(tub, 30)
    tub.location = TANK
    # feet (it rests on 4 rubber feet)
    rub = mat('Rubber', (0.03, 0.03, 0.03), rough=0.8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ft = cylinder('TankFoot', 0.006, 0.004, rub, 16); ft.location = TANK + Vector((sx * 0.048, sy * 0.025, 0.002))
    tub.location.z += 0.004
    salt = bpy.data.materials.new('MoltenSalt'); salt.use_nodes = True; nt = salt.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (1.0, 0.3, 0.05, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Emission Color'].default_value = (1.0, 0.22, 0.02, 1)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; tv = node_val(salt, 'SaltT', 0.0)
    tc = N.new('ShaderNodeTexCoord'); cb = N.new('ShaderNodeCombineXYZ'); sp = N.new('ShaderNodeSeparateXYZ')
    Lk.new(tc.outputs['Object'], sp.inputs['Vector']); Lk.new(sp.outputs['X'], cb.inputs['X']); Lk.new(sp.outputs['Y'], cb.inputs['Y'])
    Lk.new(tv.outputs[0], cb.inputs['Z']); nz.noise_dimensions = '3D'; Lk.new(cb.outputs[0], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 5.0; mr.inputs['To Max'].default_value = 12.0
    Lk.new(nz.outputs['Fac'], mr.inputs['Value']); Lk.new(mr.outputs['Result'], b.inputs['Emission Strength'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3; Lk.new(nz.outputs['Fac'], bp.inputs['Height'])
    Lk.new(bp.outputs['Normal'], b.inputs['Normal'])
    liq = rbox('Salt', ow - 0.0082, ol - 0.0082, 0.075, 0.005, salt, z0=0.0061)
    liq.location = tub.location.copy()
    keyv(tv.outputs[0], [(0, 0.0), (END, END * 0.25)], 'LINEAR')
    glow = bpy.data.lights.new('SaltGlow', 'POINT'); glow.energy = 4.0; glow.color = (1.0, 0.45, 0.12); glow.shadow_soft_size = 0.03
    g = link(bpy.data.objects.new('SaltGlow', glow)); g.location = TANK + Vector((0, 0, 0.12))
    return dict(tub=tub, liq=liq, top=tub.location.z + 0.0061 + 0.075)


# ------------------------------------------------------------------ hero phone (beat 1)
def build_hero(P, M):
    root = link(bpy.data.objects.new('HeroRoot', None)); root.location = HERO0; root.rotation_euler.x = math.radians(90)
    objs = []
    fades = []
    for k in ('tray', 'disp', 'glass2'):
        src = P[k]
        o = bpy.data.objects.new('Hero_' + k, src.data.copy()); link(o)
        o.parent = root; o.location = src.location.copy()
        for md in src.modifiers:
            if md.type == 'BEVEL':
                nm = o.modifiers.new('bev', 'BEVEL'); nm.width = md.width; nm.segments = md.segments
                nm.limit_method = md.limit_method; nm.angle_limit = md.angle_limit
        for i, m in enumerate(o.data.materials):
            mc = m.copy(); mc.name = m.name + '_hero'
            fades.append(add_fade(mc)); o.data.materials[i] = mc
        objs.append(o)
    hero_disp = [o for o in objs if 'disp' in o.name][0]
    dm = hero_disp.data.materials[0].node_tree.nodes
    dm['ScreenOn'].outputs[0].default_value = 1.0
    keyv(dm['ScreenT'].outputs[0], [(0, 0.0), (3, 0.25)], 'LINEAR')
    # soft glow outline (inverted hull) around the hero phone
    ol = rbox('HeroOutline', W + 0.0014, L + 0.0014, TH + 0.0014, parts.R + 0.0007, None, z0=-0.0007)
    om = bpy.data.materials.new('Outline'); om.use_nodes = True; nt = om.node_tree; N = nt.nodes; Lk = nt.links
    N.remove(N['Principled BSDF']); geo = N.new('ShaderNodeNewGeometry'); e = N.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (0.35, 0.7, 1.0, 1); e.inputs['Strength'].default_value = 2.5
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    Lk.new(geo.outputs['Backfacing'], mx.inputs['Fac']); Lk.new(tr.outputs[0], mx.inputs[1]); Lk.new(e.outputs[0], mx.inputs[2])
    Lk.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    fades.append(add_fade(om)); ol.data.materials.append(om); ol.parent = root; ol.location = (0, L / 2, 0)
    ol.visible_shadow = False; ol.visible_diffuse = False; ol.visible_glossy = False
    objs.append(ol)
    for v in fades:
        keyv(v.outputs[0], [(T['so_you'], 1.0), (T['so_you'] + 0.35, 0.0)])
    vis(objs, [(0, T['so_you'] + 0.4)])
    return root


def outline_for(obj, color=(0.55, 0.8, 1.0), grow=0.0012, strength=4.0):
    """glow outline copy of a mesh object (inverted hull by Backfacing)"""
    o = bpy.data.objects.new(obj.name + '_Outline', obj.data.copy()); link(o)
    o.parent = obj.parent; o.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
    dis = o.modifiers.new('dis', 'DISPLACE'); dis.strength = grow; dis.mid_level = 0
    om = bpy.data.materials.new('Outline_' + obj.name); om.use_nodes = True; nt = om.node_tree; N = nt.nodes; Lk = nt.links
    N.remove(N['Principled BSDF']); geo = N.new('ShaderNodeNewGeometry'); e = N.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    Lk.new(geo.outputs['Backfacing'], mx.inputs['Fac']); Lk.new(tr.outputs[0], mx.inputs[1]); Lk.new(e.outputs[0], mx.inputs[2])
    Lk.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    o.data.materials.clear(); o.data.materials.append(om)
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    for i in range(len(o.data.polygons)): o.data.polygons[i].material_index = 0
    return o, add_fade(om)


# ------------------------------------------------------------------ hand (fingertip)
def tap_rot(d, up=(0, 0, 1)):
    d = Vector(d).normalized(); up = Vector(up)
    z = (up - d * up.dot(d)).normalized(); y = z.cross(d)
    return Matrix((d, y, z)).transposed()


def contact_offset(hand, R3):
    """vector from the hand origin to its lowest point for rotation R3"""
    best = None
    for v in hand.data.vertices:
        p = R3 @ v.co
        if best is None or p.z < best.z: best = p
    return best


def animate_hand(hand, nail, chip, P, root):
    """all the hand's appearances; returns per-frame contact log for the checks"""
    frames = {}
    # --- beat 2: chip on the fingernail, then it drops into the tray
    Rn = tap_rot((-1, 0, -0.10))                # finger pointing left (enters from the right), nail up
    hand.matrix_world = Matrix.Translation((0, 0, 0)) @ Rn.to_4x4()
    bpy.context.view_layer.update()
    npt_w, nnor_w = handmod.nail_point(hand, back=0.0072)
    npt = Rn.inverted() @ npt_w; nnor = (Rn.inverted() @ nnor_w).normalized()      # hand-local
    rest = W_(P['chip_rest'])                   # chip's place on the board (bottom centre)
    nail_world = rest + Vector((0.0, 0.0, 0.075))
    loc_hold = nail_world - npt_w               # hand location so that the nail point is above the chip's place
    out = loc_hold + Vector((0.16, 0.03, 0.03))
    tilt_ax = Vector((0, 1, 0))
    seq = [(1.90, out, 0), (2.60, loc_hold, 0), (3.90, loc_hold + Vector((0.001, 0, 0)), 0),
           (4.12, loc_hold + Vector((0.003, 0, 0.002)), -16), (4.35, loc_hold + Vector((0.02, 0, 0.012)), -8), (4.75, out, 0)]

    def hand_at(t):
        for (t0, p0, a0), (t1, p1, a1) in zip(seq, seq[1:]):
            if t0 <= t <= t1:
                u = ease((t - t0) / (t1 - t0)); return p0.lerp(p1, u), a0 + (a1 - a0) * u
        return (seq[0][1], 0) if t < seq[0][0] else (seq[-1][1], 0)

    # the hand pivots about the fingertip when it tilts (chip slides off the tip)
    tipw = lambda loc: loc.copy()
    chip_rot = Matrix.Rotation(0, 4, 'Z')
    nail_up = (Rn @ Vector((0, 0, 1)))
    # chip orientation on the nail: square with the finger, its bottom on the nail surface
    Rc_nail = (nnor.to_track_quat('Z', 'X')).to_matrix().to_4x4()
    frame_mats = []; chip_mats = []
    t_slide0, t_drop0, t_land = 3.95, 4.10, 4.27
    for f in range(F(1.85), F(4.9) + 1):
        t = (f - 1) / FPS
        loc, ang = hand_at(t)
        Rtl = Matrix.Rotation(math.radians(ang), 3, tilt_ax) @ Rn
        M = Matrix.Translation(loc) @ Rtl.to_4x4(); Rt = Rtl
        frame_mats.append((f, M))
        # chip
        if t < t_slide0:
            p = M @ npt; nrm = (Rt @ nnor).normalized()
            Mc = Matrix.Translation(p + nrm * 0.0001) @ (nrm.to_track_quat('Z', 'X').to_matrix().to_4x4())
        elif t < t_drop0:
            u = (t - t_slide0) / (t_drop0 - t_slide0)
            q = npt + Vector((-0.0075 * u * u, 0, 0))            # slides toward the tip along the tilting nail
            p = M @ q; nrm = (Rt @ nnor).normalized()
            Mc = Matrix.Translation(p + nrm * (0.0001 + 0.0009 * min(1, u * 3))) @ (nrm.to_track_quat('Z', 'X').to_matrix().to_4x4())
            last_drop = Mc.copy()
        elif t < t_land:
            u = (t - t_drop0) / (t_land - t_drop0)
            p0 = last_drop.to_translation(); p1 = rest + Vector((0, 0, 0))
            p = p0.lerp(p1, u); p.z = p0.z + (p1.z - p0.z) * u * u
            q0 = last_drop.to_quaternion(); q = q0.slerp(Quaternion(), ease(u))
            Mc = Matrix.Translation(p) @ q.to_matrix().to_4x4()
        else:
            # tiny settle bounce (0.6 mm) then rest
            u = (t - t_land)
            hb = 0.0006 * abs(math.sin(min(u, 0.12) / 0.12 * math.pi)) if u < 0.12 else 0.0
            Mc = Matrix.Translation(rest + Vector((0, 0, hb)))
        chip_mats.append((f, Mc))
    key_frames(hand, frame_mats)
    # chip is a child of the root: convert to local
    Ri = root.matrix_world.inverted()
    key_frames(chip, chip_mats)
    # make sure the chip stays at rest afterwards
    chip.matrix_world = Matrix.Translation(rest)
    chip.matrix_parent_inverse = Matrix(); chip.location = P['chip_rest']; chip.rotation_euler = (0, 0, 0)
    chip.keyframe_insert('location', frame=F(4.9) + 1); chip.keyframe_insert('rotation_euler', frame=F(4.9) + 1)
    frames['nail'] = (F(2.95), F(3.95))

    # --- taps on the screen (subscribe, dark tap, grid touch)
    Rt = tap_rot((-0.55, 0.28, -0.78))
    c = contact_offset(hand, Rt)
    glass_top = TOP + parts.GLASS_Z[1]
    def tap_seq(pt_local, t_in, t_touch, t_up, t_out, z_top):
        P_ = W_(pt_local); P_.z = z_top
        hold = P_ - c + Vector((0, 0, 0.0003))
        above = hold + Vector((0.004, -0.002, 0.012))
        away = hold + Vector((0.13, -0.06, 0.10))
        return [(t_in - 0.6, away), (t_in, above), (t_touch, hold), (t_up, hold + Vector((0, 0, 0.00005))),
                (t_up + 0.28, above), (t_out, away)]
    taps = [tap_seq((0.0, 0.050, 0), 13.95, 14.28, 14.55, 15.15, TOP + parts.DISP_Z[1]),
            tap_seq((0.006, 0.082, 0), 27.75, 28.12, 28.42, 29.25, glass_top),
            tap_seq((-0.002, 0.075, 0), 31.25, 31.62, 32.75, 33.45, glass_top)]
    mats = []
    for sq in taps:
        for f in range(F(sq[0][0]), F(sq[-1][0]) + 1):
            t = (f - 1) / FPS
            for (t0, p0), (t1, p1) in zip(sq, sq[1:]):
                if t0 <= t <= t1:
                    u = ease((t - t0) / (t1 - t0)); p = p0.lerp(p1, u); break
            mats.append((f, Matrix.Translation(p) @ Rt.to_4x4()))
    key_frames(hand, mats)
    frames['taps'] = [(F(sq[2][0]), F(sq[3][0])) for sq in taps]
    vis([hand, nail], [(1.85, 4.85), (13.42, 15.2), (27.1, 29.3), (30.6, 33.5)])
    return frames


# ------------------------------------------------------------------ main animation
def animate(sc, P, M, S1, S2, S3, tank, root):
    rest = {}
    # --- display panel (beats 5-7, returns in beat 10)
    D = P['disp']; dn = M['disp'].node_tree.nodes
    d0 = P['disp_rest'].copy()
    key(D, 'location', [(0, d0 + Vector((0, 0, 0.30))), (11.15, d0 + Vector((0, 0, 0.09))), (11.62, d0),
                        (T['b7'], d0), (T['b7'] + 0.15, d0 + Vector((0, 0, 0.012))), (T['b7'] + 0.45, d0 + Vector((0.13, 0, 0.03))),
                        (26.85, d0 + Vector((0, 0, 0.12))), (27.30, d0),
                        (T['b12'], d0), (T['b12'] + 0.40, d0 + Vector((0, 0, 0.11))),
                        (41.65, d0 + Vector((0, 0, 0.11))), (42.20, d0)])
    vis([D], [(11.0, T['b7'] + 0.45), (26.8, 34.2), (41.6, END)])
    keyv(dn['XRay'].outputs[0], [(11.0, 0.62), (T['b6'], 0.62), (T['b6'] + 0.30, 0.0)])
    keyv(dn['ScreenOn'].outputs[0], [(11.0, 0.0), (11.45, 0.9), (T['b6'], 0.9), (T['b6'] + 0.3, 1.0), (T['b7'] + 0.2, 1.0),
                                    (T['b7'] + 0.45, 0.0), (31.80, 0.0), (31.95, 1.0), (T['b12'], 1.0), (T['b12'] + 0.3, 0.0),
                                    (T['smartphone'] - 0.1, 0.0), (T['smartphone'] + 0.25, 1.0)])
    keyv(dn['LitR'].outputs[0], [(0, 5.0), (31.85, 0.0), (31.95, 0.004), (32.9, 0.2), (33.0, 5.0)])
    keyv(dn['LitX'].outputs[0], [(0, -0.002)]); keyv(dn['LitY'].outputs[0], [(0, 0.075)])
    # screen animation: runs smoothly, then stutters / freezes when the chip gets too hot
    st = dn['ScreenT'].outputs[0]
    pts = [(11.4, 0.0), (11.78, 0.12), (12.05, 0.12), (12.10, 0.20), (12.55, 0.20), (12.62, 0.27), (13.30, 0.27),
           (13.6, 0.35), (15.4, 0.80), (32.0, 0.80), (33.7, 1.3), (49.7, 1.3), (END, 1.8)]
    keyv(st, pts, 'LINEAR')
    for fc in M['disp'].node_tree.animation_data.action.fcurves:
        if 'ScreenT' in fc.data_path:
            for kp in fc.keyframe_points:
                if 11.9 < (kp.co.x - 1) / FPS < 13.35: kp.interpolation = 'CONSTANT'
    # --- chip heat
    heat = M['chip'].node_tree.nodes['Heat'].outputs[0]
    keyv(heat, [(0, 0.0), (T['chip2'], 0.0), (T['hot'], 0.85), (T['b7'], 0.9), (16.5, 0.9), (18.2, 0.0)])
    # --- copper plate slides down onto the chip
    pl = P['plate']; p0 = P['plate_rest']
    key(pl, 'location', [(0, p0 + Vector((0, 0, 0.25))), (15.55, p0 + Vector((0, 0, 0.05))), (16.05, p0)])
    vis([pl], [(15.5, END)])
    # --- cutter (side-on cut-open view): removes the x<0 half of the phone
    cut = rbox('Cutter', 0.30, 0.50, 0.30, 0.01, None, z0=-0.15)
    cut.parent = root; cut.hide_render = True; cut.display_type = 'WIRE'
    cin = Vector((-0.15, L / 2, 0)); cout = Vector((-0.15 - 0.40, L / 2, 0))
    key(cut, 'location', [(0, cout), (15.45, cout), (15.80, cin), (18.92, cin), (19.25, cout),
                          (36.95, cout), (37.25, cin), (41.45, cin), (41.75, cout)])
    cut2 = cut.copy(); cut2.data = cut.data.copy(); link(cut2); cut2.name = 'CutterBattery'
    cut2.data.materials.append(battery_layers_mat())
    cutables = [P['tray'], P['board'], P['chip'], pl, P['battery'], D, P['glass2']] + P['comps'] + P['bms']
    for o in cutables:
        md = o.modifiers.new('cut', 'BOOLEAN'); md.object = cut2 if o is P['battery'] else cut;
        if o is P['battery']: md.material_mode = 'TRANSFER'
        md.solver = 'EXACT'
        md = o.modifiers['cut']; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
        for (t0, t1) in [(0, 15.40), (15.44, 19.26), (19.30, 36.93), (36.94, 41.77), (41.8, END + 1)]:
            pass
        md.show_render = False; md.show_viewport = False
        o.keyframe_insert('modifiers["cut"].show_render', frame=0)
        for t0, t1 in [(15.42, 19.27), (36.93, 41.77)]:
            md.show_render = True; md.show_viewport = True
            o.keyframe_insert('modifiers["cut"].show_render', frame=F(t0)); o.keyframe_insert('modifiers["cut"].show_viewport', frame=F(t0))
            md.show_render = False; md.show_viewport = False
            o.keyframe_insert('modifiers["cut"].show_render', frame=F(t1) + 1); o.keyframe_insert('modifiers["cut"].show_viewport', frame=F(t1) + 1)
    # --- vapor chamber particles (beat 7): loop out along the top (vapor), back along the bottom (liquid)
    vap = bpy.data.materials.new('VaporWater'); vap.use_nodes = True; nt = vap.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']; geo = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ')
    Lk.new(geo.outputs['Position'], sp.inputs['Vector'])
    zc = TOP + p0.z + parts.PLATE_H / 2
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = zc; Lk.new(sp.outputs['Z'], gt.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (0.05, 0.35, 1.0, 1); mx.inputs['B'].default_value = (0.92, 0.96, 1.0, 1)
    Lk.new(gt.outputs[0], mx.inputs['Factor']); Lk.new(mx.outputs['Result'], b.inputs['Base Color']); Lk.new(mx.outputs['Result'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.2; b.inputs['Roughness'].default_value = 0.1
    parts_ = []
    zlo = p0.z + 0.0003 + 0.00022; zhi = p0.z + parts.PLATE_H - 0.0003 - 0.00022
    ymax = 0.0215
    n_p = 34
    rnd = random.Random(9)
    for i in range(n_p):
        s = uv_sphere(f'Vap{i}', 0.00019 if i % 2 else 0.00016, (0, 0, 0), vap, 10, 6)
        s.parent = root; parts_.append((s, rnd.random(), 1 if i % 2 else -1, rnd.uniform(0.0005, 0.0040)))
    period = 1.6
    for s, ph, side, xo in parts_:
        mats = []
        for f in range(F(16.2), F(18.95) + 1):
            t = (f - 1) / FPS; u = ((t - 16.2) / period + ph) % 1.0
            # loop: up at the chip (0-0.1), out along the top (0.1-0.5), down at the edge (0.5-0.6), back along the bottom (0.6-1)
            if u < 0.1:   y, z = 0.0, zlo + (zhi - zlo) * (u / 0.1)
            elif u < 0.5: y, z = ymax * (u - 0.1) / 0.4, zhi
            elif u < 0.6: y, z = ymax, zhi - (zhi - zlo) * (u - 0.5) / 0.1
            else:         y, z = ymax * (1 - (u - 0.6) / 0.4), zlo
            mats.append((f, Matrix.Translation(Vector((xo, p0.y + side * y, z)))))
        for f, Mx in mats:
            s.location = Mx.to_translation(); s.keyframe_insert('location', frame=f)
        set_interp(s, 'LINEAR')
    vis([s for s, *_ in parts_], [(16.3, 18.95)])
    # --- heat shimmer above the hot chip (beat 5)
    shm = bpy.data.materials.new('Shimmer'); shm.use_nodes = True; nt = shm.node_tree; N = nt.nodes; Lk = nt.links
    N.remove(N['Principled BSDF']); rf = N.new('ShaderNodeBsdfRefraction'); rf.inputs['IOR'].default_value = 1.02
    rf.inputs['Roughness'].default_value = 0.0
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400; nz.noise_dimensions = '4D'
    shv = node_val(shm, 'ShT', 0.0); Lk.new(shv.outputs[0], nz.inputs['W'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; Lk.new(nz.outputs['Fac'], bp.inputs['Height'])
    Lk.new(bp.outputs['Normal'], rf.inputs['Normal'])
    tr = N.new('ShaderNodeBsdfTransparent'); mxs = N.new('ShaderNodeMixShader'); mxs.inputs['Fac'].default_value = 0.85
    Lk.new(tr.outputs[0], mxs.inputs[1]); Lk.new(rf.outputs[0], mxs.inputs[2]); Lk.new(mxs.outputs[0], N['Material Output'].inputs['Surface'])
    keyv(shv.outputs[0], [(0, 0.0), (END, END * 3.0)], 'LINEAR')
    shims = []
    for i, (dx, dy) in enumerate([(0.0, -0.002), (0.002, 0.003)]):
        sh = rbox(f'Shimmer{i}', 0.018, 0.0004, 0.030, 0.0001, shm, z0=0)
        sh.parent = root; sh.location = (dx, P['chip_rest'].y + dy, parts.DISP_Z[1] + 0.0008)
        sh.visible_shadow = False; shims.append(sh)
    vis(shims, [(T['hot'] - 0.1, T['b6'])])
    # --- cover glass 1: glides on, slips off the bench and shatters on the floor
    g1 = P['glass1']; g1_rest = W_(P['glass_rest'] if False else Vector((0, L / 2, parts.GLASS_Z[0])))
    edge_y = -0.478
    hthk = parts.GLASS_Z[1] - parts.GLASS_Z[0]
    def g1_at(t):
        """world matrix of glass 1 (its origin = centre of its back face)"""
        if t < 19.30:  return Matrix.Translation(g1_rest + Vector((0, 0, 0.20)))
        if t < 19.85:
            u = ease_out((t - 19.30) / 0.55); return Matrix.Translation(g1_rest + Vector((0, 0, 0.20 * (1 - u))))
        if t < 19.95:  return Matrix.Translation(g1_rest)
        # slides toward the front edge, tilting down past the phone's edge onto the bench, then over the bench edge
        if t < 20.17:
            u = (t - 19.95) / 0.22; u2 = u * u
            y = g1_rest.y + (edge_y - g1_rest.y - 0.09) * u2
            z = g1_rest.z - (g1_rest.z - (TOP + 0.0002)) * min(1, max(0, (u - 0.25) / 0.5))
            return Matrix.Translation(Vector((0, y, z))) @ Matrix.Rotation(math.radians(-4 * math.sin(math.pi * min(1, u * 1.3))), 4, 'X')
        # falls 0.79 m, tumbling forward, lands flat at T['shatter']
        u = min(1.0, (t - 20.17) / (T['shatter'] - 20.17))
        y0 = edge_y - 0.09; y = y0 - 0.06 * u
        z = (TOP + 0.0002) - (TOP + 0.0002 - 0.0) * u * u
        ang = math.radians(-180 * ease(u)) if u < 1 else math.radians(-180)
        # rotate about the glass centre
        Mr = Matrix.Translation(Vector((0, 0, hthk / 2))) @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Translation(Vector((0, 0, -hthk / 2)))
        z = max(z, 0.0001)      # flipped over: lands flat (back face up) on the floor
        return Matrix.Translation(Vector((0, y, z))) @ Mr
    global G1_AT, G2_AT
    G1_AT = g1_at
    Ri = root.matrix_world.inverted()
    g1.parent = root
    key_frames(g1, [(f, g1_at((f - 1) / FPS)) for f in range(F(19.2), F(T['shatter']) + 1)])
    vis([g1], [(19.25, T['shatter'] - 1 / FPS)])
    g1.visible_shadow = False; P['glass2'].visible_shadow = False
    shards = parts.shatter_pieces(g1, 24, seed=5)
    land = g1_at(T['shatter'])
    rnd = random.Random(11)
    shard_info = []
    for s in shards:
        c = Vector(s['c'])
        lp = land.to_translation() + Vector((c.x, c.y, 0))        # where this piece was in the landed panel
        base = Matrix.Translation(Vector((lp.x, lp.y, hthk / 2 + 0.0001)))
        c = Vector((lp.x - land.to_translation().x, lp.y - land.to_translation().y, 0))
        dirv = Vector((c.x, c.y, 0)).normalized() if c.length > 1e-4 else Vector((1, 0, 0))
        dist = 1.6 * c.length + rnd.uniform(0.0, 0.01); spin = rnd.uniform(-35, 35)
        mats = []
        for f in range(F(T['shatter']), F(T['shatter'] + 0.9) + 1):
            t = (f - 1) / FPS; u = ease_out((t - T['shatter']) / 0.85)
            hop = 0.012 * math.sin(math.pi * min(1, u * 2.2)) if u < 0.45 else 0.0
            off = Vector((dirv.x * dist * u, dirv.y * dist * u, hop))
            Rz = Matrix.Rotation(math.radians(spin * u), 4, 'Z')
            mats.append((f, Matrix.Translation(base.to_translation() + off) @ Rz @ base.to_quaternion().to_matrix().to_4x4()))
        key_frames(s, mats)
        shard_info.append(s)
    vis(shards, [(T['shatter'], 26.0)])
    for o in shards: o.visible_shadow = False
    # --- glass 2: lowered into the hot salt, comes out, is dropped, bounces, then flies onto the phone
    g2 = P['glass2']; g2_rest = W_(P['glass_rest'])
    tank_top = tank['top']
    up = Matrix.Rotation(math.radians(90), 4, 'X')     # panel standing on its long edge (bottom edge down)
    def at_vertical(cx, cy, zbot):
        # glass local: x across, y along (centred), z thickness; stand it so its local -y edge points down
        return Matrix.Translation(Vector((cx, cy, zbot + L / 2 - 0.0003))) @ up @ Matrix.Translation(Vector((0, 0, -hthk / 2)))
    floor2 = Vector((0.20, -0.60, 0))
    def g2_at(t):
        if t < 22.55: return at_vertical(TANK.x, TANK.y, tank_top + 0.20)
        if t < 23.35:
            u = ease((t - 22.55) / 0.8); return at_vertical(TANK.x, TANK.y, tank_top + 0.20 - (0.20 + 0.05) * u)
        if t < 25.55: return at_vertical(TANK.x, TANK.y, tank_top - 0.05)
        if t < 25.85:
            u = ease((t - 25.55) / 0.30); return at_vertical(TANK.x, TANK.y, tank_top - 0.05 + 0.08 * u)
        if t < 26.00:   # glides out over the bench edge
            u = ease((t - 25.85) / 0.15); return at_vertical(TANK.x, TANK.y + (edge_y - 0.05 - TANK.y) * u, tank_top + 0.03)
        y1 = edge_y - 0.05
        if t < T['tough']:   # dropped: falls, turning from vertical to flat
            u = (t - 26.00) / (T['tough'] - 26.00)
            zb = (tank_top + 0.03 + L / 2) * (1 - u * u)
            ang = 90 * (1 - ease(u))
            M_ = Matrix.Translation(Vector((TANK.x, y1 + (floor2.y - y1) * u, max(zb, hthk / 2)))) @ Matrix.Rotation(math.radians(ang), 4, 'X') @ Matrix.Translation(Vector((0, 0, -hthk / 2)))
            return M_
        # bounces (no crack): up 5 cm, then 1 cm, then rests flat
        tt = t - T['tough']
        if tt < 0.20: h = 0.05 * math.sin(math.pi * tt / 0.20)
        elif tt < 0.30: h = 0.010 * math.sin(math.pi * (tt - 0.20) / 0.10)
        else: h = 0.0
        rest_flat = Matrix.Translation(Vector((TANK.x, floor2.y, hthk / 2 + h))) @ Matrix.Translation(Vector((0, 0, -hthk / 2)))
        if t < 26.85: return rest_flat
        # flies up onto the phone (beat 10)
        u = ease((t - 26.85) / 0.75)
        p0_ = rest_flat.to_translation(); p1_ = g2_rest
        mid = p0_.lerp(p1_, u); mid.z += 0.10 * math.sin(math.pi * u); mid.y -= 0.22 * math.sin(math.pi * min(1, u * 1.15))
        return Matrix.Translation(mid)
    G2_AT = g2_at
    g2.parent = root
    key_frames(g2, [(f, g2_at((f - 1) / FPS)) for f in range(F(22.4), F(27.60) + 1)])
    gl = g2.location.copy()
    key(g2, 'location', [(27.60, gl), (T['b12'], gl), (T['b12'] + 0.40, gl + Vector((0, 0, 0.11))),
                         (41.65, gl + Vector((0, 0, 0.11))), (42.20, gl)])
    vis([g2], [(22.4, END)])
    gn = g2.data.materials[0].node_tree.nodes
    keyv(gn['Grid'].outputs[0], [(T['grid'] - 0.05, 0.0), (T['grid'] + 0.45, 1.0), (33.2, 1.0), (33.7, 0.0)])
    keyv(gn['ZapX'].outputs[0], [(0, -0.002)]); keyv(gn['ZapY'].outputs[0], [(0, 0.075 - L / 2)])
    keyv(gn['Zap'].outputs[0], [(31.80, 0.0), (31.92, 1.0), (32.4, 0.35), (33.2, 0.0)])
    # ZapY is in the glass's object space (centred) -> the display's lit point is in its own space (also centred)
    keyv(dn['LitY'].outputs[0], [(0, 0.075 - L / 2)])
    # spark from the fingertip into the grid
    spk = uv_sphere('Spark', 0.0009, W_((-0.002, 0.075, parts.GLASS_Z[1] + 0.0002)), emission_mat('SparkMat', (0.5, 0.85, 1.0), 40.0), 16, 8)
    key(spk, 'scale', [(31.80, Vector((0.01, 0.01, 0.01))), (31.90, Vector((1.6, 1.6, 0.5))), (32.15, Vector((0.6, 0.6, 0.2))), (32.4, Vector((0.01, 0.01, 0.01)))])
    vis([spk], [(31.80, 32.4)])
    sl = bpy.data.lights.new('SparkLight', 'POINT'); sl.energy = 0; sl.color = (0.5, 0.85, 1.0); sl.shadow_soft_size = 0.002
    slo = link(bpy.data.objects.new('SparkLight', sl)); slo.location = spk.location + Vector((0, 0, 0.003))
    for t, e in [(31.80, 0), (31.92, 0.6), (32.4, 0.1), (32.7, 0)]:
        sl.energy = e; sl.keyframe_insert('energy', frame=F(t))
    # --- battery: drops into the body, swells, small flame; then fixed
    bt = P['battery']; b0 = P['bat_rest']
    key(bt, 'location', [(0, b0 + Vector((0, 0, 0.30))), (34.05, b0 + Vector((0, 0, 0.12))), (34.62, b0)])
    key(bt, 'scale', [(35.3, Vector((1, 1, 1))), (36.0, Vector((1.0, 1.0, 1.16))), (36.86, Vector((1.0, 1.0, 1.16))), (37.3, Vector((1, 1, 1)))])
    vis([bt], [(34.0, END)])
    for o in P['bms']:
        key(o, 'location', [(0, o.location + Vector((0, 0, 0.30))), (34.05, o.location + Vector((0, 0, 0.12))), (34.62, o.location.copy())])
        vis([o], [(34.0, END)])
    led_e = M['led'].node_tree.nodes['Emission'].inputs['Strength']
    blink = [(0, 0.0), (T['computer'] - 0.05, 0.0)]
    t = T['computer']
    while t < END:
        blink += [(t, 25.0), (t + 0.18, 25.0), (t + 0.2, 0.0), (t + 0.55, 0.0)]; t += 0.75
    keyv(led_e, blink, 'CONSTANT')
    # flame at the battery edge
    fm = bpy.data.materials.new('Flame'); fm.use_nodes = True; nt = fm.node_tree; N = nt.nodes; Lk = nt.links
    N.remove(N['Principled BSDF'])
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Generated'], sp.inputs['Vector'])
    rp = N.new('ShaderNodeValToRGB'); cr = rp.color_ramp
    cr.elements[0].color = (1.0, 0.55, 0.08, 1); cr.elements[1].color = (0.9, 0.08, 0.01, 1); cr.elements[1].position = 0.7
    Lk.new(sp.outputs['Z'], rp.inputs['Fac'])
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 3.5; Lk.new(rp.outputs['Color'], em.inputs['Color'])
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 4.0
    fv = node_val(fm, 'FlameT', 0.0); Lk.new(fv.outputs[0], nz.inputs['W']); Lk.new(tc.outputs['Generated'], nz.inputs['Vector'])
    a = N.new('ShaderNodeMath'); a.operation = 'SUBTRACT'; Lk.new(nz.outputs['Fac'], a.inputs[0]); Lk.new(sp.outputs['Z'], a.inputs[1])
    a2 = N.new('ShaderNodeMapRange'); a2.inputs['From Min'].default_value = -0.05; a2.inputs['From Max'].default_value = 0.25
    Lk.new(a.outputs[0], a2.inputs['Value'])
    tr = N.new('ShaderNodeBsdfTransparent'); mxs = N.new('ShaderNodeMixShader')
    Lk.new(a2.outputs['Result'], mxs.inputs['Fac']); Lk.new(tr.outputs[0], mxs.inputs[1]); Lk.new(em.outputs[0], mxs.inputs[2])
    Lk.new(mxs.outputs[0], N['Material Output'].inputs['Surface'])
    keyv(fv.outputs[0], [(0, 0.0), (END, END * 6.0)], 'LINEAR')
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.005, radius2=0.0, depth=0.020)
    flame = bpy.context.object; flame.name = 'Flame'; flame.data.materials.append(fm)
    flame.data.transform(Matrix.Translation((0, 0, 0.010)))
    flame.parent = root; flame.location = (b0.x + parts.BAT[0] / 2 - 0.006, b0.y - parts.BAT[1] / 2 + 0.008, b0.z + parts.BAT[2] * 1.16)
    flame.visible_shadow = False
    key(flame, 'scale', [(36.0, Vector((0.05, 0.05, 0.05))), (36.20, Vector((1, 1, 1))), (36.7, Vector((1.1, 1.1, 1.2))), (36.98, Vector((0.02, 0.02, 0.02)))])
    vis([flame], [(36.0, 37.0)])
    fl_ = bpy.data.lights.new('FlameLight', 'POINT'); fl_.color = (1.0, 0.45, 0.12); fl_.shadow_soft_size = 0.004
    flo = link(bpy.data.objects.new('FlameLight', fl_)); flo.location = W_(flame.location) + Vector((0, 0, 0.008))
    rnd = random.Random(5)
    for i, t in enumerate([x / FPS + 36.0 for x in range(0, 30, 2)]):
        fl_.energy = 0.25 * rnd.uniform(0.7, 1.2) if t < 36.9 else 0.0; fl_.keyframe_insert('energy', frame=F(t))
    fl_.energy = 0; fl_.keyframe_insert('energy', frame=F(35.95)); fl_.keyframe_insert('energy', frame=F(37.0))
    # --- antenna bands (cuts in the frame) + glow
    for bd in P['bands']:
        key(bd, 'scale', [(0, Vector((1, 0.0, 1))), (T['cut'], Vector((1, 0.0, 1))), (T['cut'] + 0.30, Vector((1, 1, 1)))])
        vis([bd], [(T['cut'], END)])
    pb = M['plastic'].node_tree.nodes['Principled BSDF']
    pb.inputs['Emission Color'].default_value = (0.4, 0.8, 1.0, 1)
    keyv(pb.inputs['Emission Strength'], [(0, 0.0), (T['cut'], 0.0), (T['cut'] + 0.3, 2.0), (46.9, 2.0), (47.35, 6.0), (48.6, 6.0), (49.2, 0.0)])
    # --- signal waves
    build_waves(root)
    # --- the finished phone rises upright on its own (beat 16)
    key(root, 'rotation_euler', [(0, Euler((0, 0, 0))), (T['b16'] + 0.15, Euler((0, 0, 0))), (T['b16'] + 1.25, Euler((math.radians(90), 0, 0)))])
    # --- micro sets
    animate_micro(S1, S2, S3)


def battery_layers_mat():
    """cut face of the battery: thin stacked layers (copper, black anode, white separator, purple-grey cathode, aluminium)"""
    m = bpy.data.materials.new('BatteryLayers'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.45
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sp.inputs['Vector'])
    mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 1 / 0.00055
    Lk.new(sp.outputs['Z'], mm.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; Lk.new(mm.outputs[0], fr.inputs[0])
    rp = N.new('ShaderNodeValToRGB'); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
    cols = [(0.0, (0.95, 0.52, 0.33)), (0.12, (0.09, 0.09, 0.10)), (0.42, (0.95, 0.96, 1.0)), (0.52, (0.30, 0.20, 0.38)), (0.86, (0.80, 0.81, 0.83))]
    cr.elements[0].position = cols[0][0]; cr.elements[0].color = (*cols[0][1], 1)
    cr.elements[1].position = cols[-1][0]; cr.elements[1].color = (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        e = cr.elements.new(p); e.color = (*c, 1)
    Lk.new(fr.outputs[0], rp.inputs['Fac']); Lk.new(rp.outputs['Color'], b.inputs['Base Color'])
    return m


def arc_mesh(name, r, ang, tube, m):
    import bmesh
    bm = bmesh.new()
    n = 40; k = 10
    rings = []
    for i in range(n + 1):
        a = -ang / 2 + ang * i / n
        c = Vector((r * math.cos(a), r * math.sin(a), 0)); t = Vector((-math.sin(a), math.cos(a), 0))
        nr = Vector((math.cos(a), math.sin(a), 0))
        ring = []
        for j in range(k):
            b = 2 * math.pi * j / k
            ring.append(bm.verts.new(c + tube * (math.cos(b) * nr + math.sin(b) * Vector((0, 0, 1)))))
        rings.append(ring)
    for i in range(n):
        for j in range(k):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % k], rings[i + 1][(j + 1) % k], rings[i + 1][j]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new(name, me)); me.materials.append(m); o.visible_shadow = False
    return o


def build_waves(root):
    wm = emission_mat('Wave', (0.10, 0.50, 1.0), 7.0, alpha=0.9)
    fade = add_fade(wm, 'WaveFade')
    keyv(fade.outputs[0], [(0, 0.0), (42.55, 0.0), (42.8, 1.0), (43.75, 1.0), (44.2, 0.0), (47.1, 0.0), (47.35, 1.0), (49.4, 1.0), (50.0, 0.0)])
    cy = ROOT0.y + L / 2; cz = TOP + 0.062
    cz_ring = TOP + 0.004
    # incoming arcs from the left (centre of curvature far left), bounce off the left frame side at 43.2
    for i in range(3):
        a = arc_mesh(f'WaveIn{i}', 0.16, math.radians(40), 0.0011, wm)
        a.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        # arc in the XY plane, bulging toward +x: centre of curvature at -0.16 from the arc
        hit = Vector((-W / 2 - 0.0012, cy, cz))
        d0 = 0.10 + i * 0.025
        tl = 43.2 + i * 0.13
        pts = []
        for f in range(F(42.5), F(44.3) + 1):
            t = (f - 1) / FPS
            if t < tl: s = -(d0 * max(0, (tl - t)) / (tl - 42.5))      # moving right toward the frame
            else: s = -(t - tl) * 0.16                                      # bounces back left
            x = hit.x + s
            flip = t >= tl
            Mx = Matrix.Translation(Vector((x - 0.16 if not flip else x + 0.16, cy, cz)))
            if flip: Mx = Mx @ Matrix.Rotation(math.pi, 4, 'Z')
            pts.append((f, Mx))
        key_frames(a, pts)
        vis([a], [(42.5, 44.3)])
    # beat 15: waves flow in and out of the antennas - rings expanding from the phone + arcs flowing in
    for i in range(3):
        rg = arc_mesh(f'WaveOut{i}', 0.05, math.radians(359), 0.0008, wm)
        t0 = 47.36 + i * 0.35
        sc = [(t0 - 0.01, Vector((0.2, 0.2, 0.2)))]
        for k in range(0, 31, 3):
            t = t0 + k / FPS * 2.2
            if t > END: break
            sc.append((t, Vector([1.0 + 3.0 * (k / 30)] * 3)))
        rg.location = (0, cy, cz_ring)
        key(rg, 'scale', sc, 'LINEAR')
        vis([rg], [(t0, min(END, t0 + 2.2))])
    for i in range(3):
        a = arc_mesh(f'WaveIn2_{i}', 0.16, math.radians(40), 0.0011, wm)
        a.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        tl = 47.30 + i * 0.30
        hit = Vector((-W / 2, cy, cz))
        pts = []
        for f in range(F(46.6), F(tl) + 1):
            t = (f - 1) / FPS
            s = -0.12 * (tl - t) / 0.7
            pts.append((f, Matrix.Translation(Vector((hit.x + s - 0.16, cy, cz)))))
        key_frames(a, pts)
        vis([a], [(tl - 0.7, tl)])


def animate_micro(S1, S2, S3):
    # M1 switch rows light up
    sm = S1['switch_mat'].node_tree.nodes
    keyv(sm['RowT'].outputs[0], [(4.4, 0.0), (10.9, 26.0)], 'LINEAR')
    keyv(sm['RowsOn'].outputs[0], [(4.9, 0.0), (5.2, 0.6), (T['switches'], 0.6), (T['switches'] + 0.3, 1.0)])
    st = S1['stencil']; s0 = st.location.copy()
    key(st, 'location', [(0, s0 + Vector((0, 0, 60))), (7.05, s0 + Vector((0, 0, 45))), (7.75, s0)])
    vis([st], [(7.0, 10.9)])
    bm = S1['beam_mat'].node_tree.nodes['Emission'].inputs['Strength']
    keyv(bm, [(0, 0.0), (T['light'] - 0.05, 0.0), (T['light'] + 0.10, 3.0), (8.65, 3.0), (8.80, 0.0)])
    vis(S1['beams'], [(T['light'] - 0.05, 8.85)])
    bl = S1['beam_light'].data
    for t, e in [(0, 0), (T['light'] - 0.05, 0), (T['light'] + 0.1, 3.0e4), (8.65, 3.0e4), (8.8, 0)]:
        bl.energy = e; bl.keyframe_insert('energy', frame=F(t))
    ee = S1['etch_mat'].node_tree.nodes['Emission'].inputs['Strength']
    keyv(ee, [(0, 0.0), (T['light'] + 0.05, 0.0), (T['light'] + 0.4, 6.0), (8.8, 4.0), (10.0, 1.2)])
    vis(S1['etch'], [(T['light'], 10.9)])
    # giant hair rolls across, resting on the block tops (axis along y)
    h = S1['hair']; r = 6.0
    h.scale = (1, r / 9.0, r / 9.0)
    pts = []
    for f in range(F(8.6), F(10.95) + 1):
        t = (f - 1) / FPS; x = 70 - 85 * (t - 8.6) / (10.95 - 8.6)
        ang = -(x - 70) / r
        Mx = Matrix.Translation(M1 + Vector((x, 30, 0.97 + r))) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Diagonal((1, r / 9.0, r / 9.0, 1))
        pts.append((f, Mx))
    key_frames(h, pts)
    vis([h], [(8.6, 10.95)])
    # M2: potassium in, sodium out
    for (na, p) in S2['na']:
        pass
    rnd = random.Random(4)
    for idx, ((na, p), (kk, pk, k0, dl)) in enumerate(zip(S2['na'], S2['k'])):
        t0 = 24.05 + dl * 1.6
        na_up = p + Vector((rnd.uniform(-2, 2), rnd.uniform(-2, 2), 7.0))
        key(na, 'location', [(t0, p), (t0 + 0.35, p + Vector((0, 0, 1.2))), (t0 + 1.4, na_up)])
        key(kk, 'location', [(23.9, k0), (t0 + 0.2, p + Vector((0, 0, 1.6))), (t0 + 0.75, p)])
    # M3: separator slides in, the upper layers settle onto it; hair passes in front
    sp = S3['sep']; s1 = S3['sep_rest']
    key(sp, 'location', [(37.7, sp.location.copy()), (T['plastic'], sp.location.copy()), (T['plastic'] + 0.75, s1)])
    for o in S3['layers'][2:]:
        z0 = o.location.copy()
        key(o, 'location', [(37.7, z0), (T['plastic'] + 0.75, z0), (T['plastic'] + 1.05, z0 - Vector((0, 0, 0.20)))])
    h = S3['hair']
    key(h, 'location', [(38.9, M3 + Vector((105, -6.9, S3['gap_z'] + 0.35))), (40.4, M3 + Vector((20, -6.9, S3['gap_z'] + 0.35)))], 'LINEAR')
    vis([h], [(38.9, 40.4)])


# ------------------------------------------------------------------ camera
def sph(target, az, el, dist):
    a, e = math.radians(az), math.radians(el)
    return Vector(target) + dist * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def camera(sc, P):
    cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.clip_start = 0.002; cd.clip_end = 3000
    cam = link(bpy.data.objects.new('Cam', cd)); sc.camera = cam
    PC = W_((0, L / 2, 0.006))                          # phone centre (top)
    CH = W_(P['chip_rest'] + Vector((0, 0, parts.CHIP_H)))   # chip top
    NAIL = CH + Vector((0, 0, 0.075))
    HERO = HERO0 + Vector((0, -0.004, L / 2))
    BAT = W_(P['bat_rest'] + Vector((0, 0, 0.003)))
    BMS = W_((0, 0.0036, 0.0015))
    CUT_CH = W_((0, P['chip_rest'].y + 0.004, parts.BOARD_Z[1] + 0.0016))
    TOUCH = W_((-0.002, 0.075, parts.GLASS_Z[1]))
    TANKP = TANK + Vector((0, 0, 0.09))
    FL = Vector((0.0, -0.62, 0.0)); FL2 = Vector((TANK.x, -0.60, 0.0))
    LEFT = W_((-W / 2, L / 2, 0.004))
    # segments: list of keys (t, pos, target, lens, roll); a new segment = matched jump (macro dive)
    segs = []
    segs.append([
        (0.00, sph(HERO, -16, 6, 0.36), HERO, 40, -4),
        (1.00, sph(HERO, -11, 9, 0.31), HERO + Vector((0, 0, -0.004)), 40, -2),
        (1.78, sph(HERO, -8, 12, 0.285), HERO + Vector((0, 0, -0.010)), 40, 0),
        (2.25, sph(NAIL + Vector((0.010, 0, -0.030)), -8, 22, 0.17), NAIL + Vector((0.010, 0, -0.030)), 50, 0),
        (2.70, sph(NAIL + Vector((0.004, 0, -0.008)), -6, 16, 0.125), NAIL + Vector((0.004, 0, -0.008)), 55, 0),
        (3.20, sph(NAIL, -4, 14, 0.105), NAIL, 60, 0),
        (3.66, sph(NAIL, -2, 13, 0.090), NAIL + Vector((0, 0, -0.001)), 60, 0),
        (3.98, sph(NAIL, 0, 15, 0.072), NAIL + Vector((0, 0, -0.002)), 60, 0),
        (4.22, sph(CH, 0, 42, 0.065), CH, 60, 0),
        (4.42, sph(CH, 0, 70, 0.030), CH, 60, 0),
        (4.60, sph(CH, 0, 86, 0.010), CH, 60, 0),
    ])
    C1 = M1 + Vector((0, 0, 0.9))
    segs.append([
        (4.60, C1 + Vector((0, -0.5, 95)), C1, 60, 0),
        (5.20, C1 + Vector((0, -18, 40)), C1 + Vector((0, 6, 0)), 40, 0),
        (6.10, C1 + Vector((-2, -38, 9)), C1 + Vector((0, 0, 1)), 30, 2),
        (7.04, C1 + Vector((-3, -30, 7.5)), C1 + Vector((0, 8, 2)), 30, 2),
        (8.00, C1 + Vector((-2, -42, 16)), C1 + Vector((0, 18, 6)), 30, 0),
        (8.80, C1 + Vector((-1, -46, 14)), C1 + Vector((0, 16, 4)), 30, 0),
        (9.80, C1 + Vector((0, -44, 18)), C1 + Vector((-4, 12, 4)), 30, 0),
        (10.45, C1 + Vector((0, -12, 80)), C1 + Vector((0, 6, 0)), 45, 0),
        (10.92, C1 + Vector((0, -0.6, 120)), C1, 60, 0),
    ])
    segs.append([
        (10.92, sph(CH, 0, 86, 0.0125), CH, 60, 0),
        (11.45, sph(CH, -10, 48, 0.12), CH + Vector((0, 0, 0.002)), 45, 0),
        (12.30, sph(CH, -12, 44, 0.095), CH + Vector((0, 0, 0.004)), 45, 0),
        (13.30, sph(CH, -12, 44, 0.075), CH + Vector((0, 0, 0.004)), 45, 0),
        (13.80, sph(PC + Vector((0, -0.020, 0)), -6, 52, 0.21), PC + Vector((0, -0.018, 0)), 45, 0),
        (14.60, sph(PC + Vector((0.006, -0.022, 0)), 2, 52, 0.20), PC + Vector((0.004, -0.020, 0)), 45, 0),
        (15.40, sph(PC + Vector((0.010, -0.010, 0)), 8, 50, 0.19), PC + Vector((0.006, -0.010, 0)), 45, 0),
        (15.80, sph(CUT_CH, -55, 32, 0.13), CUT_CH, 60, 0),
        (16.15, sph(CUT_CH, -88, 7, 0.070), CUT_CH, 95, 0),
        (17.50, sph(CUT_CH, -86, 8, 0.080), CUT_CH, 95, 0),
        (18.92, sph(CUT_CH, -84, 9, 0.095), CUT_CH, 95, 0),
        (19.60, sph(PC, -18, 38, 0.34), PC, 40, 0),
        (19.95, sph(PC + Vector((0, -0.04, 0)), -16, 34, 0.36), PC + Vector((0, -0.04, -0.01)), 40, 0),
    ] + follow(G1_AT, 20.05, 20.50, -20, 18, 0.34, 35, Vector((0, 0, 0.0))) + [
        (20.85, sph(FL + Vector((0, 0, 0.0)), -16, 40, 0.48), FL, 35, 0),
        (21.40, sph(FL + Vector((0, 0, 0.02)), -10, 50, 0.46), FL, 35, 0),
        (22.40, sph(FL + Vector((0.02, 0, 0.02)), -4, 54, 0.42), FL + Vector((0.02, 0, 0)), 35, 0),
        (22.75, Vector((0.12, -1.15, 0.62)), TANKP + Vector((0, 0, -0.05)), 38, 0),
        (23.10, sph(TANKP + Vector((0, 0, 0.02)), -12, 28, 0.40), TANKP + Vector((0, 0, 0.02)), 40, 0),
        (23.55, sph(Vector((TANK.x + 0.022, TANK.y - 0.006, TANK_TOP)), -5, 62, 0.16), Vector((TANK.x + 0.022, TANK.y - 0.006, TANK_TOP)), 45, 0),
        (23.95, sph(Vector((TANK.x + 0.022, TANK.y - 0.006, TANK_TOP)), -2, 86, 0.006), Vector((TANK.x + 0.022, TANK.y - 0.006, TANK_TOP)), 45, 0),
    ])
    C2 = M2 + Vector((0, 0, -0.3))
    segs.append([
        (23.95, C2 + Vector((0, -0.6, 40)), C2, 45, 0),
        (24.40, C2 + Vector((-1, -13, 9)), C2 + Vector((0, 0, 0.5)), 35, 0),
        (25.10, C2 + Vector((3, -12, 7)), C2 + Vector((0, 0, 0.2)), 35, 0),
        (25.55, C2 + Vector((2, -4, 38)), C2, 45, 0),
    ])
    segs.append([
        (25.55, sph(Vector((TANK.x + 0.022, TANK.y - 0.006, TANK_TOP)), -2, 86, 0.008), Vector((TANK.x + 0.022, TANK.y - 0.006, TANK_TOP)), 45, 0),
        (25.85, sph(TANKP + Vector((0, 0, 0.03)), -8, 40, 0.28), TANKP + Vector((0, -0.03, 0.03)), 40, 0),
    ] + follow(G2_AT, 26.05, 26.45, -12, 20, 0.36, 35, Vector((0, 0, 0.0))) + [
    ] + follow(G2_AT, 26.85, 27.45, -10, 14, 0.42, 35, Vector((0, 0, 0))) + [
        (27.70, sph(PC, -8, 46, 0.24), PC, 42, 0),
        (28.60, sph(PC, -4, 50, 0.22), PC + Vector((0.002, 0.004, 0)), 42, 0),
        (29.80, sph(PC, 4, 54, 0.21), PC + Vector((0.002, 0.004, 0)), 42, 0),
        (30.60, sph(TOUCH, -30, 50, 0.16), TOUCH, 50, 0),
        (31.90, sph(TOUCH, -36, 52, 0.14), TOUCH, 50, 0),
        (32.80, sph(TOUCH, -40, 54, 0.16), TOUCH + Vector((0, 0, 0)), 50, 0),
        (33.72, sph(PC, -6, 44, 0.24), PC, 42, 0),
        (34.60, sph(BAT, -10, 48, 0.20), BAT, 42, 0),
        (35.60, sph(BAT, -14, 44, 0.16), BAT, 45, 0),
        (36.30, sph(BAT + Vector((0.02, -0.025, 0)), -18, 38, 0.11), BAT + Vector((0.02, -0.025, 0.004)), 45, 0),
        (36.86, sph(BAT + Vector((0.02, -0.025, 0)), -18, 38, 0.105), BAT + Vector((0.02, -0.025, 0.004)), 45, 0),
        (37.10, sph(W_((0, P['bat_rest'].y, 0.0032)), -60, 30, 0.12), W_((0, P['bat_rest'].y, 0.0032)), 60, 0),
        (37.35, sph(W_((0, P['bat_rest'].y, 0.0032)), -88, 6, 0.070), W_((0, P['bat_rest'].y, 0.0032)), 95, 0),
        (37.75, sph(W_((0, P['bat_rest'].y, 0.0032)), -89, 2, 0.010), W_((0, P['bat_rest'].y, 0.0032)), 95, 0),
    ])
    C3 = M3 + Vector((0, 0, 2.0))
    segs.append([
        (37.75, C3 + Vector((0, -8.2, 0.3)), C3, 50, 0),
        (38.40, C3 + Vector((-2, -10, 0.8)), C3 + Vector((-2, 0, 0)), 40, 0),
        (39.30, C3 + Vector((2, -11, 1.0)), C3 + Vector((0, 0, 0)), 40, 0),
        (40.30, C3 + Vector((0, -8.2, 0.3)), C3, 50, 0),
    ])
    segs.append([
        (40.30, sph(W_((0, P['bat_rest'].y, 0.0032)), -89, 2, 0.012), W_((0, P['bat_rest'].y, 0.0032)), 95, 0),
        (40.75, sph(BMS, -75, 22, 0.065), BMS, 80, 0),
        (41.50, sph(BMS, -65, 28, 0.08), BMS, 80, 0),
        (42.40, sph(LEFT + Vector((-0.05, 0, 0.03)), -40, 24, 0.30), LEFT + Vector((-0.05, 0, 0.03)), 35, 0),
        (43.20, sph(LEFT + Vector((-0.04, 0, 0.03)), -44, 22, 0.27), LEFT + Vector((-0.04, 0, 0.03)), 35, 0),
        (44.56, sph(LEFT + Vector((-0.02, 0, 0.02)), -52, 14, 0.24), LEFT + Vector((-0.02, 0, 0.02)), 38, 0),
        (45.40, sph(LEFT, -60, 18, 0.14), LEFT, 42, 0),
        (46.60, sph(LEFT, -40, 22, 0.15), LEFT, 42, 0),
        (47.60, sph(PC, -30, 18, 0.30), PC, 40, 0),
        (48.42, sph(PC, -25, 18, 0.32), PC, 40, 0),
        (49.40, sph(W_((0, -0.0, L / 2)) if False else ROOT0 + Vector((0, -0.004, L / 2)), -10, 14, 0.34), ROOT0 + Vector((0, -0.004, L / 2 - 0.005)), 40, 0),
        (END + 0.2, sph(ROOT0 + Vector((0, -0.004, L / 2)), -4, 16, 0.42), ROOT0 + Vector((0, -0.004, L / 2 - 0.005)), 40, 0),
    ])
    bake_camera(cam, segs)
    return cam


G1_AT = G2_AT = None


def follow(path, t0, t1, az, el, dist, lens, off):
    """camera keys that keep a moving object (world-matrix path) centred"""
    out = []; n = max(2, int(round((t1 - t0) / 0.1)))
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        M = path(t); c = M @ Vector((0, 0, 0.0004)) + off
        c = M @ Vector((0, 0, 0)) + off
        out.append((t, sph(c, az, el, dist), c, lens, 0))
    return out


def bake_camera(cam, segs):
    def interp(keys, t):
        ts = [k[0] for k in keys]
        if t <= ts[0]: i = 0
        elif t >= ts[-1]: i = len(ts) - 2
        else: i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
        def val(j, idx):
            v = keys[j][idx]; return Vector(v) if not isinstance(v, (int, float)) else Vector((v, 0.0))
        def tang(j, idx):
            if j == 0: return (val(1, idx) - val(0, idx)) / (ts[1] - ts[0]) * 0.5
            if j == len(ts) - 1: return (val(j, idx) - val(j - 1, idx)) / (ts[j] - ts[j - 1]) * 0.5
            return (val(j + 1, idx) - val(j - 1, idx)) / (ts[j + 1] - ts[j - 1])
        t0, t1 = ts[i], ts[i + 1]; h = t1 - t0; u = min(1, max(0, (t - t0) / h))
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
        out = []
        for idx in (1, 2, 3, 4):
            p = val(i, idx) * h00 + tang(i, idx) * h * h10 + val(i + 1, idx) * h01 + tang(i + 1, idx) * h * h11
            out.append(p)
        return out
    bounds = [s[0][0] for s in segs[1:]]
    for f in range(1, NF + 1):
        t = (f - 1) / FPS
        si = sum(1 for b in bounds if t >= b)
        pos, tgt, lens, roll = interp(segs[si], t)
        d = (tgt - pos).normalized()
        q = d.to_track_quat('-Z', 'Y')
        q = q @ Quaternion((0, 0, 1), math.radians(roll[0]))
        # never inside the bench top
        if -1.0 < pos.x < 1.0 and -0.48 < pos.y < 0.47 and 0.6 < pos.z < TOP + 0.006:
            pos.z = TOP + 0.006; q = (tgt - pos).normalized().to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(roll[0]))
        cam.location = pos; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
        cam.data.lens = lens[0]
        # macro shots need a near clip
        dist = (tgt - pos).length
        cam.data.clip_start = max(0.0004, min(0.05, dist * 0.02)) if dist < 5 else 0.1
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        cam.data.keyframe_insert('lens', frame=f); cam.data.keyframe_insert('clip_start', frame=f)
    set_interp(cam, 'LINEAR'); set_interp(cam.data, 'LINEAR')


def hide_world(objs, ranges):
    """hide the workshop objects while the camera is inside a micro set (keeps their own visibility keys)"""
    for o in objs:
        fc = None
        if o.animation_data and o.animation_data.action:
            fc = next((c for c in o.animation_data.action.fcurves if c.data_path == 'hide_render'), None)
        if fc is None:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=0)
            for t0, t1 in ranges:
                o.hide_render = True; o.keyframe_insert('hide_render', frame=F(t0))
                o.hide_render = False; o.keyframe_insert('hide_render', frame=F(t1) + 1)
            continue
        # merge: sample the existing visibility, then force hidden inside the ranges
        vals = {f: fc.evaluate(f) for f in range(0, NF + 2)}
        o.animation_data.action.fcurves.remove(fc)
        for f in range(0, NF + 2):
            t = (f - 1) / FPS
            v = 1.0 if any(t0 <= t <= t1 for t0, t1 in ranges) else vals[f]
            if f == 0 or v != prev:
                o.hide_render = bool(v > 0.5); o.keyframe_insert('hide_render', frame=f)
            prev = v
        for c in o.animation_data.action.fcurves:
            if c.data_path == 'hide_render':
                for kp in c.keyframe_points: kp.interpolation = 'CONSTANT'


# ------------------------------------------------------------------ build
def build():
    sc = reset()
    build_set(sc)
    M = parts.materials()
    root = link(bpy.data.objects.new('PhoneRoot', None)); root.location = ROOT0
    P = parts.build(root, M)
    bpy.context.view_layer.update()
    build_hero(P, M)
    tank = build_tank(M)
    hand = handmod.build_hand('Hand'); nail = handmod.add_nail(hand)
    b0 = set(bpy.data.objects); S1 = micro.build_m1(); b1 = set(bpy.data.objects); S2 = micro.build_m2()
    b2 = set(bpy.data.objects); S3 = micro.build_m3(); b3 = set(bpy.data.objects)
    world_objs = [o for o in b0 if o.type in ('MESH', 'LIGHT') and o.name != 'Cutter']
    bpy.context.view_layer.update()
    # chip outline glow (key object) during beat 2
    ol, fv = outline_for(P['chip'], color=(0.3, 0.7, 1.0), grow=0.00025, strength=3.0)
    keyv(fv.outputs[0], [(2.6, 0.0), (2.9, 1.0), (4.0, 1.0), (4.3, 0.0)])
    ol.parent = P['chip']; ol.matrix_parent_inverse = Matrix(); ol.location = (0, 0, 0)
    vis([ol], [(2.6, 4.3)])
    animate_hand(hand, nail, P['chip'], P, root)
    animate(sc, P, M, S1, S2, S3, tank, root)
    vis([P['chip']], [(1.85, END)])
    # each micro set only exists while the camera is inside it; the workshop is hidden then
    WIN = {1: (4.55, 10.97), 2: (23.90, 25.60), 3: (37.70, 40.35)}
    for k, objs in ((1, b1 - b0), (2, b2 - b1), (3, b3 - b2)):
        t0, t1 = WIN[k]
        for o in objs:
            if o.animation_data and o.animation_data.action and any(fc.data_path == 'hide_render' for fc in o.animation_data.action.fcurves):
                # already has its own window: clamp it to the set's window
                for fc in o.animation_data.action.fcurves:
                    if fc.data_path == 'hide_render':
                        for kp in fc.keyframe_points:
                            if (kp.co.x - 1) / FPS < t0 or (kp.co.x - 1) / FPS > t1: kp.co.y = 1.0
                continue
            vis([o], [(t0, t1)])
    hide_world(world_objs, [(4.62, 10.92), (23.97, 25.53), (37.77, 40.28)])
    camera(sc, P)
    for o in sc.objects:
        if o.type == 'LIGHT': o.visible_camera = False; o.visible_glossy = o.data.type == 'AREA'
    sc.frame_set(1)
    return sc


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    sc = build()
    if '--save' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[argv.index('--save') + 1]))
    if '--still' in argv:
        outd = os.path.join(REPO, 'phone_short', 'stills'); os.makedirs(outd, exist_ok=True)
        pct = int(argv[argv.index('--pct') + 1]) if '--pct' in argv else 50
        sc.render.resolution_percentage = pct; sc.cycles.samples = 10
        ts = [float(x) for x in argv[argv.index('--still') + 1].split(',')]
        for t in ts:
            sc.frame_set(F(t)); sc.render.filepath = os.path.join(outd, f'test_{t:05.2f}.png')
            bpy.ops.render.render(write_still=True)
    if '--grip' in argv:     # close-ups of the fingertip on the glass and the chip on the nail, 3 angles each
        outd = os.path.join(REPO, 'phone_short', 'stills'); os.makedirs(outd, exist_ok=True)
        sc.render.resolution_percentage = 50; sc.cycles.samples = 16
        cam = sc.camera; cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.lens = 60; cam.data.clip_start = 0.002
        TOUCH = W_((0.006, 0.082, parts.GLASS_Z[1]))
        NAIL = W_(Vector((0, parts.CHIP_Y, parts.BOARD_Z[1] + 0.075)))
        jobs = [(28.3, TOUCH, a) for a in ((-45, 25, 0.09), (40, 15, 0.09), (-100, 8, 0.08))] + \
               [(3.5, NAIL, a) for a in ((-30, 30, 0.07), (20, 10, 0.07), (-90, 5, 0.06))]
        for k, (t, tg, (az, el, d)) in enumerate(jobs):
            sc.frame_set(F(t)); cam.rotation_mode = 'QUATERNION'
            cam.location = sph(tg, az, el, d); cam.rotation_quaternion = (tg - cam.location).to_track_quat('-Z', 'Y')
            sc.render.filepath = os.path.join(outd, f'grip_{k}.png'); bpy.ops.render.render(write_still=True)
    if '--render' in argv:
        i = argv.index('--render'); s, e = int(argv[i + 1]), int(argv[i + 2])
        rx = int(argv[i + 3]) if len(argv) > i + 3 else 720
        ry = int(argv[i + 4]) if len(argv) > i + 4 else 1280
        spp = int(argv[i + 5]) if len(argv) > i + 5 else 12
        sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.cycles.samples = spp
        outd = os.environ.get('FRAMES', os.path.join(REPO, 'phone_short', 'frames')); os.makedirs(outd, exist_ok=True)
        for f in range(s, e + 1):
            p = os.path.join(outd, f'{f:04d}.png')
            if os.path.exists(p) and os.environ.get('SKIP_EXISTING'): continue
            sc.frame_set(f); sc.render.filepath = p
            bpy.ops.render.render(write_still=True)

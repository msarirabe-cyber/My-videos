"""Tipi parts built in code (real sizes) + their 'move into place on their own' animation.
World: tipi centre at the origin, door faces EAST = +X, west = -X, camera side = -Y."""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from common import *

R = 2.35            # pole-foot circle radius (4.7 m floor, a 16-ft lodge)
H = 4.45            # pole crossing height
L = 6.4             # pole length
RF, RT = 0.048, 0.024   # pole radius at foot / tip
C0 = np.array([0.0, 0.0, H])
C1 = np.array([-0.38, 0.0, H - 0.04])      # after the tilt: crossing moved west (back steeper)
ANG = [math.radians(a) for a in np.linspace(14, 346, 20)]  # door gap between +-14 deg (east)
TRI = [int(np.argmin([abs(math.degrees(a) - d) for a in ANG])) for d in (171, 63, 297)]   # tripod
FLAP_FEET = [math.radians(200), math.radians(160)]        # flap-pole feet behind the lodge (north, south)
DOOR_HALF = 0.45
DOOR_S = 0.42
TILT = (40.6, 42.5)


def rad_at(s):              # pole radius at fraction s of its length
    return RF + (RT - RF) * s


# ---------------------------------------------------------------- materials
def pole_mat():
    m, nt, out = new_mat("peeled_pine")
    bs = node(nt, 'ShaderNodeBsdfPrincipled', (300, 0)); nt.links.new(bs.outputs[0], out.inputs[0])
    tc = node(nt, 'ShaderNodeTexCoord', (-900, 0))
    mp = node(nt, 'ShaderNodeMapping', (-700, 0)); mp.inputs['Scale'].default_value = (14, 14, 0.6)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    wv = node(nt, 'ShaderNodeTexWave', (-500, 100), wave_type='BANDS', bands_direction='Z')
    wv.inputs['Scale'].default_value = 3.0; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 3
    nt.links.new(mp.outputs[0], wv.inputs[0])
    vo = node(nt, 'ShaderNodeTexVoronoi', (-500, -150)); vo.inputs['Scale'].default_value = 1.6
    mp2 = node(nt, 'ShaderNodeMapping', (-700, -200)); mp2.inputs['Scale'].default_value = (30, 30, 2.5)
    nt.links.new(tc.outputs['Object'], mp2.inputs[0]); nt.links.new(mp2.outputs[0], vo.inputs[0])
    knot = node(nt, 'ShaderNodeMapRange', (-300, -150)); knot.inputs['From Min'].default_value = 0.0; knot.inputs['From Max'].default_value = 0.12
    knot.inputs['To Min'].default_value = 1.0; knot.inputs['To Max'].default_value = 0.0
    nt.links.new(vo.outputs['Distance'], knot.inputs[0])
    cr = node(nt, 'ShaderNodeValToRGB', (-300, 100))
    cr.color_ramp.elements[0].color = (0.50, 0.37, 0.22, 1); cr.color_ramp.elements[1].color = (0.80, 0.67, 0.47, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs[0])
    mx = node(nt, 'ShaderNodeMix', (0, 50), data_type='RGBA'); mx.blend_type = 'MIX'
    mx.inputs[7].default_value = (0.25, 0.15, 0.08, 1)
    nt.links.new(knot.outputs[0], mx.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[6])
    nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.62
    bump = node(nt, 'ShaderNodeBump', (0, -250)); bump.inputs['Strength'].default_value = 0.25
    nt.links.new(wv.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs[0], bs.inputs['Normal'])
    return m


def hide_mat(name="buffalo_hide", cut=True, wrap=True):
    """smoked buffalo-hide cover: tan base, panel variation, darker sewn seams, smoke-darkened top.
    UV: u = angle from the back (0 back .. 1 door seam), v = height fraction (0 ground .. 1 crossing).
    Inputs keyed later: 'wrap' (0..1 reveal from the back around both sides), 'cut_y' (world y below which
    the cover is cut away for the side-on cut-open view), 'fade' (dissolve)."""
    m, nt, out = new_mat(name)
    bs = node(nt, 'ShaderNodeBsdfPrincipled', (500, 200)); bs.inputs['Roughness'].default_value = 0.85
    bs.inputs['Sheen Weight'].default_value = 0.08
    uv = node(nt, 'ShaderNodeUVMap', (-1400, 0)); uv.uv_map = "UVMap"
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-1200, 0)); nt.links.new(uv.outputs[0], sep.inputs[0])
    # sewn hides: offset rows of hide panels (brick layout, wavy edges), darker sinew seams
    ns = node(nt, 'ShaderNodeTexNoise', (-1100, 400)); ns.inputs['Scale'].default_value = 6.0; ns.inputs['Detail'].default_value = 3
    nt.links.new(uv.outputs[0], ns.inputs['Vector'])
    dis = node(nt, 'ShaderNodeVectorMath', (-900, 300), operation='MULTIPLY_ADD')
    dis.inputs[1].default_value = (0.05, 0.03, 0)
    nt.links.new(ns.outputs['Color'], dis.inputs[0]); nt.links.new(uv.outputs[0], dis.inputs[2])
    scl = node(nt, 'ShaderNodeVectorMath', (-750, 300), operation='MULTIPLY'); scl.inputs[1].default_value = (6.5, 3.2, 1)
    nt.links.new(dis.outputs[0], scl.inputs[0])
    br = node(nt, 'ShaderNodeTexBrick', (-550, 250)); br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.022; br.inputs['Mortar Smooth'].default_value = 0.3
    br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (0.47, 0.34, 0.21, 1); br.inputs['Color2'].default_value = (0.60, 0.46, 0.30, 1)
    br.inputs['Mortar'].default_value = (0.24, 0.16, 0.10, 1)
    nt.links.new(scl.outputs[0], br.inputs['Vector'])
    seam_o = node(nt, 'ShaderNodeMath', (-350, 350), operation='SUBTRACT'); seam_o.inputs[0].default_value = 1.0
    nt.links.new(br.outputs['Fac'], seam_o.inputs[1])
    fine = node(nt, 'ShaderNodeTexNoise', (-550, -50)); fine.inputs['Scale'].default_value = 60.0; fine.inputs['Detail'].default_value = 8
    nt.links.new(uv.outputs[0], fine.inputs['Vector'])
    m2 = node(nt, 'ShaderNodeMix', (-150, 150), data_type='RGBA'); m2.blend_type = 'OVERLAY'; m2.inputs[0].default_value = 0.35
    nt.links.new(br.outputs['Color'], m2.inputs[6]); nt.links.new(fine.outputs['Color'], m2.inputs[7])
    seam = br.outputs['Fac']
    smoke = node(nt, 'ShaderNodeMapRange', (-350, -100)); smoke.inputs['From Min'].default_value = 0.62
    smoke.inputs['From Max'].default_value = 1.0; smoke.inputs['To Max'].default_value = 0.75
    nt.links.new(sep.outputs[1], smoke.inputs[0])
    m3 = node(nt, 'ShaderNodeMix', (50, 150), data_type='RGBA'); m3.inputs[7].default_value = (0.12, 0.08, 0.05, 1)
    nt.links.new(smoke.outputs[0], m3.inputs[0]); nt.links.new(m2.outputs[2], m3.inputs[6])
    hsv = node(nt, 'ShaderNodeHueSaturation', (250, 250)); hsv.inputs['Saturation'].default_value = 1.7
    hsv.inputs['Value'].default_value = 0.72; hsv.inputs['Hue'].default_value = 0.49
    nt.links.new(m3.outputs[2], hsv.inputs['Color']); nt.links.new(hsv.outputs[0], bs.inputs['Base Color'])
    bump = node(nt, 'ShaderNodeBump', (200, -200)); bump.inputs['Strength'].default_value = 0.35
    nt.links.new(seam, bump.inputs['Height']); nt.links.new(bump.outputs[0], bs.inputs['Normal'])
    # --- visibility mask = wrap * cut * fade
    vis_ = None
    if wrap:
        wv = node(nt, 'ShaderNodeValue', (-600, -450)); wv.label = wv.name = 'wrap'; wv.outputs[0].default_value = 1.0
        lt = node(nt, 'ShaderNodeMath', (-400, -450), operation='LESS_THAN')
        nt.links.new(sep.outputs[0], lt.inputs[0]); nt.links.new(wv.outputs[0], lt.inputs[1])
        vis_ = lt.outputs[0]
    if cut:
        geo = node(nt, 'ShaderNodeNewGeometry', (-800, -650))
        sp = node(nt, 'ShaderNodeSeparateXYZ', (-600, -650)); nt.links.new(geo.outputs['Position'], sp.inputs[0])
        cv = node(nt, 'ShaderNodeValue', (-600, -800)); cv.label = cv.name = 'cut_y'; cv.outputs[0].default_value = -50.0
        gt = node(nt, 'ShaderNodeMath', (-400, -650), operation='GREATER_THAN')
        nt.links.new(sp.outputs[1], gt.inputs[0]); nt.links.new(cv.outputs[0], gt.inputs[1])
        if vis_ is None:
            vis_ = gt.outputs[0]
        else:
            mm = node(nt, 'ShaderNodeMath', (-200, -550), operation='MULTIPLY')
            nt.links.new(vis_, mm.inputs[0]); nt.links.new(gt.outputs[0], mm.inputs[1]); vis_ = mm.outputs[0]
    fv = node(nt, 'ShaderNodeValue', (-200, -800)); fv.label = fv.name = 'fade'; fv.outputs[0].default_value = 1.0
    mm = node(nt, 'ShaderNodeMath', (0, -600), operation='MULTIPLY')
    if vis_ is not None:
        nt.links.new(vis_, mm.inputs[0])
    else:
        mm.inputs[0].default_value = 1.0
    nt.links.new(fv.outputs[0], mm.inputs[1])
    tr = node(nt, 'ShaderNodeBsdfTransparent', (500, -300))
    ms = node(nt, 'ShaderNodeMixShader', (800, 0))
    nt.links.new(mm.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(bs.outputs[0], ms.inputs[2])
    out.location = (1000, 0); nt.links.new(ms.outputs[0], out.inputs[0])
    m.blend_method = 'HASHED'
    return m


def add_fade(m):
    """wrap a material's surface in a 'fade' (1 visible .. 0 gone) + 'cut_y' world cut mix"""
    nt = m.node_tree
    out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
    src = out.inputs[0].links[0].from_socket
    geo = node(nt, 'ShaderNodeNewGeometry', (-400, -600))
    sp = node(nt, 'ShaderNodeSeparateXYZ', (-200, -600)); nt.links.new(geo.outputs['Position'], sp.inputs[0])
    cv = node(nt, 'ShaderNodeValue', (-200, -750)); cv.name = cv.label = 'cut_y'; cv.outputs[0].default_value = -50.0
    gt = node(nt, 'ShaderNodeMath', (0, -600), operation='GREATER_THAN')
    nt.links.new(sp.outputs[1], gt.inputs[0]); nt.links.new(cv.outputs[0], gt.inputs[1])
    fv = node(nt, 'ShaderNodeValue', (0, -800)); fv.name = fv.label = 'fade'; fv.outputs[0].default_value = 1.0
    mm = node(nt, 'ShaderNodeMath', (200, -650), operation='MULTIPLY')
    nt.links.new(gt.outputs[0], mm.inputs[0]); nt.links.new(fv.outputs[0], mm.inputs[1])
    tr = node(nt, 'ShaderNodeBsdfTransparent', (200, -350)); ms = node(nt, 'ShaderNodeMixShader', (450, -200))
    nt.links.new(mm.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(src, ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs[0]); m.blend_method = 'HASHED'
    return m


# ---------------------------------------------------------------- meshes
def pole_mesh(name, mat, length=L, rf=RF, rt=RT, sides=12, segs=10):
    vs, fs = [], []
    rng = np.random.default_rng(abs(hash(name)) % 2**32)
    bend = np.zeros(2)          # straight (the clearance solve assumes straight poles)
    for i in range(segs + 1):
        s = i / segs; z = s * length; r = rf + (rt - rf) * s
        off = bend * math.sin(math.pi * s)
        for k in range(sides):
            a = 2 * math.pi * k / sides
            vs.append((off[0] + r * math.cos(a), off[1] + r * math.sin(a), z))
    for i in range(segs):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            fs.append((a, b, b + sides, a + sides))
    vs.append((0, 0, 0)); vs.append((bend[0] * 0, 0, length))
    nb, nt_ = len(vs) - 2, len(vs) - 1
    for k in range(sides):
        fs.append((nb, (k + 1) % sides, k))
        fs.append((nt_, segs * sides + k, segs * sides + (k + 1) % sides))
    o = mesh_obj(name, vs, fs, mat)
    return o


def cover_geometry(C, R_=R, off=0.065, s_lo=0.03, s_hi=0.93, nu=72, nv=22, door=True):
    """points of the hide cover: s along each pole (foot..crossing C), pushed outward by `off`.
    returns verts, faces, uvs (u = angle from back 0..1, v = s)"""
    vs, uvs = [], []
    us = np.linspace(-1, 1, nu + 1)          # -1 .. 1 : angle from +X(door) through back
    for j in range(nv + 1):
        s = s_lo + (s_hi - s_lo) * j / nv
        for i, u in enumerate(us):
            a = math.pi * (1 + u)                # u=-1 -> 0 (door) ... u=0 -> pi (back) ... u=1 -> 2pi (door)
            foot = np.array([R_ * math.cos(a), R_ * math.sin(a), 0.0])
            p = foot + (C - foot) * s
            radial = np.array([math.cos(a), math.sin(a), 0.0])
            d = (C - foot); d /= np.linalg.norm(d)
            n = radial - d * np.dot(radial, d); n /= np.linalg.norm(n)
            r_here = rad_at(s * np.linalg.norm(C - foot) / L)
            p = p + n * (off + r_here)
            vs.append(p); uvs.append((abs(u), s / s_hi if s_hi else s))
    faces = []
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            a = j * W + i
            if door:
                u0, s0 = us[i], s_lo + (s_hi - s_lo) * j / nv
                ang = math.pi * (1 + (us[i] + us[i + 1]) / 2)
                ycen = R * math.sin(ang)
                if math.cos(ang) > 0.8 and s0 < DOOR_S and abs(ycen) < DOOR_HALF * math.sqrt(max(0.0, 1 - (s0 / DOOR_S) ** 2)):
                    continue
            faces.append((a, a + 1, a + W + 1, a + W))
    return vs, faces, uvs


def set_uv(o, uvs):
    me = o.data
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uvl.data[li].uv = uvs[vi]


# ---------------------------------------------------------------- pole placement solve
def seg_dist(p1, q1, p2, q2):
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    c, b = d1 @ r, d1 @ d2
    den = a * e - b * b
    s = np.clip((b * f - c * e) / den, 0, 1) if den > 1e-12 else 0.0
    t = np.clip((b * s + f) / e, 0, 1)
    s = np.clip((b * t - c) / a, 0, 1)
    return np.linalg.norm((p1 + d1 * s) - (p2 + d2 * t)), s, t


_FIN_CACHE = {}


def final_poles(C):
    """cached; the tilted lodge (C != C0) keeps every pole's resting point, shifted with the crossing"""
    key = tuple(np.round(C, 4))
    if key not in _FIN_CACHE:
        if np.allclose(C, C0):
            _FIN_CACHE[key] = _solve_poles(C0)
        else:
            base = final_poles(C0); out = {}
            for k, (f, d) in base.items():
                t = (C0[2] - f[2]) / d[2]; cross = f + d * t + (np.asarray(C) - C0)
                dd = cross - f; out[k] = (f, dd / np.linalg.norm(dd))
            _FIN_CACHE[key] = out
    return _FIN_CACHE[key]


def _solve_poles(C):
    """foot + unit direction of all 20 poles leaning on the crossing C; each pole after the tripod rests
    on the ones already placed (its crossing point pushed outward until it clears them by 3 mm)."""
    out = {}
    order = TRI + [k for k in range(20) if k not in TRI]
    for n, k in enumerate(order):
        a = ANG[k]
        foot = np.array([R * math.cos(a), R * math.sin(a), 0.0])
        radial = np.array([math.cos(a), math.sin(a), 0.0])
        tang = np.array([-math.sin(a), math.cos(a), 0.0])
        base = C + 0.045 * radial + 0.03 * tang if n < 3 else C + 0.02 * radial

        def clear(cross):
            d = cross - foot; d /= np.linalg.norm(d)
            tip = foot + d * L
            for k2, (f2, d2) in out.items():
                dist, s1, s2 = seg_dist(foot, tip, f2, f2 + d2 * L)
                if dist < rad_at(s1) + rad_at(s2) + 0.008:
                    return None
            return d
        # smallest offset (up the crotch, sideways, outward) that rests clear of every pole already placed
        cands = []
        for dz in np.arange(0, 1.51, 0.03):
            for dt in np.arange(-0.18, 0.181, 0.03):
                for dr in (0.0, 0.04, 0.08, 0.13, 0.2, 0.28, 0.38):
                    cands.append((dz + abs(dt) * 1.5 + dr * 2, dz, dt, dr))
        cands.sort()
        d = None
        for _, dz, dt, dr in cands:
            d = clear(base + np.array([0, 0, dz]) + dt * tang + dr * radial)
            if d is not None:
                break
        assert d is not None, ("no clear rest for pole", k)
        out[k] = (foot, d)
    return out


def tie_point(C):
    return C + np.array([0, 0, 0.02])


# ================================================================ ANIMATION
def slerp_dir(a, b, w):
    a = np.asarray(a, float) / np.linalg.norm(a); b = np.asarray(b, float) / np.linalg.norm(b)
    dot = np.clip(a @ b, -1, 1); om = math.acos(dot)
    if om < 1e-5:
        return a
    return (math.sin((1 - w) * om) * a + math.sin(w * om) * b) / math.sin(om)


def lerp(a, b, w):
    return np.asarray(a, float) * (1 - w) + np.asarray(b, float) * w


class Plan:
    """all part timings (seconds) in one place, from PLAN.txt word times"""
    walk_in = (1.1, 2.7)
    three_out = (3.0, 4.0)        # three poles slide out of the bundle ('three' 3.5)
    lean = (4.35, 5.05)           # they rise and lean loosely together
    topple = (5.7, 6.25)          # gust -> fall ('fall over' 5.7)
    settle = 6.5
    gather = (6.6, 7.15)          # slide together, tops overlapping
    rope = (7.35, 7.85)           # rope winds itself ('tie' 7.5)
    rise = (8.3, 8.95)            # tripod rises ('top' 8.4)
    spread = (9.0, 9.5)           # feet spread
    fly0, fly_step, fly_dur = 9.95, 0.12, 0.9
    sew = (14.9, 16.5)
    hide_lift = (16.6, 17.45)
    wrap = (17.5, 18.8)
    flap_poles = (18.3, 19.1)
    cut1 = (19.5, 22.95)
    fire = 20.1
    smoke_fill = (20.4, 21.9)
    hole = 24.5
    flaps = (25.6, 26.1)
    steer = (27.2, 28.1)
    cut2 = (28.9, 37.5)
    cold = (29.6, 31.0)
    liner = (31.5, 32.3)
    flow_up = (33.4, 37.4)
    faster = 36.5
    wind_w = (37.5, 40.2)
    tilt = (40.6, 42.5)
    sunrise = (43.9, 45.4)
    cover_off = (46.0, 46.7)
    poles_down = (46.7, 48.2)
    walk_away = 49.2


P = Plan


class Bundle:
    """bundle of the 22 lying poles; its front end follows `front_x(t)` along the line y = by"""
    def __init__(self, front_x, by):
        self.front_x, self.by = front_x, by
        self.slots = []
        layers = [6, 6, 5, 4, 1]
        for li, n in enumerate(layers):
            for i in range(n):
                y = (i - (n - 1) / 2) * 2.2 * RF + (0.55 * RF if li % 2 else 0)
                self.slots.append((y, RF + li * RF * 2.0))

    def pose(self, slot, t):
        y, z = self.slots[slot]
        fx = self.front_x(t) - L
        return np.array([fx, self.by + y, z]), np.array([1.0, 0, 0.0])


def tripod_states(C):
    fin = final_poles(C)
    lie = {}
    tie_l = np.array([1.2, 0.0, 0.0])
    for n, k in enumerate(TRI):
        foot = np.array([-3.1, (n - 1) * 0.85, RF])
        tip_cross = tie_l + np.array([0, 0, RF + n * 2 * RF * 1.15])
        d = tip_cross - foot; d /= np.linalg.norm(d)
        lie[k] = (foot, d)
    return fin, lie, tie_l


def pole_state_fn(k, slot, bundle, C_of_t, hip_of_t):
    """returns state(t) -> (foot xyz, unit dir) for pole k (0..19)"""
    fin0 = final_poles(C0); fin1 = final_poles(C1)

    def final(t):
        w = ramp(t, *P.tilt)
        f0, d0 = fin0[k]; f1, d1 = fin1[k]
        return lerp(f0, f1, w), slerp_dir(d0, d1, w)

    _, lie, tie_l = tripod_states(C0)
    a = ANG[k]
    radial = np.array([math.cos(a), math.sin(a), 0.0])
    side_y = (TRI.index(k) - 1) * 0.55 if k in TRI else 0

    def down_state(t):                    # pack-up: from final -> lying radial -> bundle
        order = sorted(range(20), key=lambda q: -abs(math.cos(ANG[q])))     # far ones first
        i = order.index(k)
        t0 = P.poles_down[0] + i * 0.06
        f_fin, d_fin = final(P.poles_down[0])
        if t < t0:
            return f_fin, d_fin
        w1 = ramp(t, t0, t0 + 0.45, lambda x: x * x)      # topples outward about the foot (gravity)
        out_dir = slerp_dir(d_fin, np.array([0, 0, 1.0]), 1.0)
        # rotate in the radial plane outward-down to lie flat pointing away from the centre
        fall = radial.copy()
        if math.cos(ANG[k]) > 0.3:                       # door side: fall sideways, away from her by the door
            sgn = 1 if math.sin(ANG[k]) >= 0 else -1
            fall = np.array([math.cos(ANG[k] + sgn * 1.3), math.sin(ANG[k] + sgn * 1.3), 0.0])
        radial_ = fall
        flat = fall.copy(); flat[2] = 0
        dd = slerp_dir(d_fin, np.array([radial_[0], radial_[1], 0.6]), min(w1 * 1.6, 1.0)) if w1 < 0.62 else \
            slerp_dir(np.array([radial_[0], radial_[1], 0.6]), flat, (w1 - 0.62) / 0.38)
        foot = f_fin + np.array([0, 0, RF * w1])
        if t < t0 + 0.45:
            return foot, dd
        w2 = ramp(t, t0 + 0.45, t0 + 1.0)
        fb, db = bundle.pose(i, t)                      # arrival order fills the bundle from the bottom
        mid = lerp(foot, fb, w2) + np.array([0, 0, (0.5 + 0.04 * i) * math.sin(math.pi * w2)])
        return mid, slerp_dir(flat, db, w2)

    if k in TRI:
        n = TRI.index(k)
        lie_f, lie_d = lie[k]
        site_f = np.array([-3.1, side_y, RF]); site_d = np.array([1.0, 0, 0])

        def lean_pose():
            ang = ANG[k]; ft = np.array([1.5 * math.cos(ang), 1.5 * math.sin(ang), 0.0])
            cr = np.array([0.0, 0.0, 4.9]) + 0.16 * np.array([-math.sin(ang), math.cos(ang), 0]) + 0.06 * np.array([math.cos(ang), math.sin(ang), 0])
            d = cr - ft; return ft, d / np.linalg.norm(d)

        def fallen_pose():
            ft, d = lean_pose()
            hd = np.array([1.0, 0.10 * (n - 1), 0.0]); hd /= np.linalg.norm(hd)
            return ft + np.array([0, 0, RF]), hd

        def state(t):
            if t < 1.25:
                return final(t)
            if t < P.three_out[0]:
                return bundle.pose(slot, t)
            if t < P.three_out[1] + 0.001:
                a0 = P.three_out[0] + 0.12 * n; w = ramp(t, a0, P.three_out[1] - 0.24 + 0.12 * n)
                fb, db = bundle.pose(slot, P.three_out[0])
                f = lerp(fb, site_f, w) + np.array([0, 0, (0.5 + 0.35 * (2 - n)) * math.sin(math.pi * w)])
                return f, slerp_dir(db, site_d, w)
            if t < P.lean[0]:
                return site_f, site_d
            if t < P.topple[0]:
                w = ramp(t, P.lean[0] + 0.1 * n, P.lean[1] - 0.2 + 0.1 * n)
                ft, d = lean_pose()
                return lerp(site_f, ft, w) + np.array([0, 0, RF * (1 - w)]), slerp_dir(site_d, d, w)
            if t < P.settle:
                w = ramp(t, P.topple[0], P.settle, lambda x: x * x)          # accelerating fall
                ft, d = lean_pose(); ff, fd = fallen_pose()
                return lerp(ft, ff, w), slerp_dir(d, fd, w)
            if t < P.gather[0]:
                return fallen_pose()
            if t < P.rise[0]:
                w = ramp(t, P.gather[0] + 0.08 * n, P.gather[1] - 0.16 + 0.08 * n)
                ff, fd = fallen_pose()
                return lerp(ff, lie_f, w) + np.array([0, 0, (0.15 + 0.25 * n) * math.sin(math.pi * w)]), slerp_dir(fd, lie_d, w)
            if t < P.spread[1]:
                # tie point rises from the ground to above the crossing, feet slide in; then feet spread
                fF, dF = final(P.spread[1])
                tang_k = np.array([-math.sin(ANG[k]), math.cos(ANG[k]), 0.0]) * 0.09
                tie_lift = lerp(lie_f + lie_d * np.linalg.norm(tie_l - lie_f), C0 + np.array([0, 0, 0.35]) + tang_k,
                                ramp(t, *P.rise))
                wr = ramp(t, P.rise[0] + 0.06 * n, P.rise[1])
                tie_lift = lerp(lie_f + lie_d * np.linalg.norm(tie_l - lie_f), C0 + np.array([0, 0, 0.35]) + tang_k, wr)
                foot_mid = lerp(lie_f, fF * 0.55 + np.array([0, 0, 0]), wr)
                foot_mid[2] = max(RF * (1 - wr), 0.0)
                w2 = ramp(t, *P.spread)
                tie = lerp(tie_lift, fF + dF * np.linalg.norm(C0 + np.array([0, 0, 0.0]) - fF), w2)
                foot = lerp(foot_mid, fF, w2)
                d = tie - foot; d /= np.linalg.norm(d)
                return foot, d
            if t < P.poles_down[0]:
                return final(t)
            return down_state(t)
        return state

    # --- the 17 other poles: rise at the bundle, glide round an outside arc (farthest first), lean in
    others = [q for q in range(20) if q not in TRI]
    south = sorted([q for q in others if math.sin(ANG[q]) < 0 or ANG[q] > math.pi * 1.05], key=lambda q: ANG[q] % (2 * math.pi))
    south = [q for q in others if ANG[q] > math.pi]           # 189..351 deg (camera side)
    north = [q for q in others if ANG[q] < math.pi]           # 9..171 deg
    # farthest from the start angle (200 deg, west) first
    south.sort(key=lambda q: -abs(ANG[q] - math.radians(200)))
    north.sort(key=lambda q: -abs(ANG[q] - math.radians(200)))
    group = south if k in south else north
    i = group.index(k)
    t0 = P.fly0 + i * P.fly_step
    a_start = math.radians(200) if k in south else math.radians(190)
    RS = R + 1.0

    def state(t):
        if t < 1.25:
            return final(t)
        if t < t0:
            return bundle.pose(slot, t)
        if t < P.poles_down[0] and t >= t0 + P.fly_dur:
            return final(t)
        if t >= P.poles_down[0]:
            return down_state(t)
        u = (t - t0) / P.fly_dur
        fb, db = bundle.pose(slot, t0)
        up = np.array([0.0, 0.0, 1.0])
        arc_start = np.array([RS * math.cos(a_start), RS * math.sin(a_start), 0.25])
        if u < 0.25:                                  # lift out of the bundle, then rise to vertical about the foot
            w = ss(u / 0.25)
            return fb + np.array([0, 0, 0.25 * min(1.0, w * 3)]), slerp_dir(db, up, max(0.0, (w - 0.33) / 0.67))
        if u < 0.45:                                  # glide to the arc start
            w = ss((u - 0.25) / 0.2)
            return lerp(fb + np.array([0, 0, 0.25]), arc_start, w), up
        if u < 0.78:                                  # round the outside arc to its own angle
            w = ss((u - 0.45) / 0.33)
            aa = a_start + (a - a_start) * w
            return np.array([RS * math.cos(aa), RS * math.sin(aa), 0.25]), up
        w = ss((u - 0.78) / 0.22)                     # step in to the foot and lean onto the crossing
        fF, dF = final(t)
        st = np.array([RS * math.cos(a), RS * math.sin(a), 0.25])
        return lerp(st, fF, w), slerp_dir(up, dF, w)
    return state


def key_pole(obj, state, frames):
    obj.rotation_mode = 'QUATERNION'
    prev = None
    for f in frames:
        foot, d = state(T(f))
        q = quat_from_z(d)
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        prev = q
        obj.location = Vector(foot); obj.rotation_quaternion = q
        obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_quaternion", frame=f)
    linearize(obj)


# ---------------------------------------------------------------- cover from the real pole envelope
def _hull_radius(pts, thetas):
    """radius of the 2D convex hull of `pts` along each direction theta (rays from the origin)"""
    from scipy.spatial import ConvexHull
    h = ConvexHull(pts); poly = pts[h.vertices]
    out = []
    for th in thetas:
        d = np.array([math.cos(th), math.sin(th)])
        best = 0.0
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            e = b - a; M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            t, u = np.linalg.solve(M, a)
            if t > 0 and -1e-6 <= u <= 1 + 1e-6:
                best = max(best, t)
        out.append(best)
    return np.array(out)


def envelope_geometry(C, off=0.045, z_lo=0.06, z_hi=4.05, nu=72, nv=24, door=True, inner=False):
    """cover (or liner with inner=True, off<0) vertices on the pole envelope at each height:
    u = angle from the back (0) .. door (1), v = height fraction"""
    fin = final_poles(C)
    us = np.linspace(-1, 1, nu + 1); thetas = [math.pi * (1 + u) for u in us]
    vs, uvs = [], []
    for j in range(nv + 1):
        z = z_lo + (z_hi - z_lo) * j / nv
        pts, rads = [], []
        for k, (f, d) in fin.items():
            t = (z - f[2]) / d[2]; p = f + d * t; pts.append(p[:2]); rads.append(rad_at(t / L))
        pts = np.array(pts); rmax = max(rads)
        if inner:
            rr = np.array([min(np.hypot(*p) for p in pts)] * len(thetas)) - rmax + off
        else:
            rr = _hull_radius(pts, thetas) + rmax + off + 0.08 * (z / z_hi) ** 2
        for th, r, u in zip(thetas, rr, us):
            vs.append((r * math.cos(th), r * math.sin(th), z)); uvs.append((abs(u), z / z_hi))
    faces = []; W = nu + 1
    for j in range(nv):
        z0 = z_lo + (z_hi - z_lo) * j / nv
        for i in range(nu):
            a = j * W + i
            if door:
                ang = math.pi * (1 + (us[i] + us[i + 1]) / 2)
                ycen = 2.4 * math.sin(ang); zd = 1.85
                if math.cos(ang) > 0.8 and z0 < zd and abs(ycen) < DOOR_HALF * math.sqrt(max(0.0, 1 - (z0 / zd) ** 2)):
                    continue
            faces.append((a, a + 1, a + W + 1, a + W))
    return vs, faces, uvs


def cover_point(theta, z, C=C0, off=0.045):
    """point on the cover (pole envelope + offset) at angle theta and height z, with its outward horizontal normal"""
    fin = final_poles(C)
    pts, rads = [], []
    for k, (f, d) in fin.items():
        t = (z - f[2]) / d[2]; p = f + d * t; pts.append(p[:2]); rads.append(rad_at(t / L))
    r = _hull_radius(np.array(pts), [theta])[0] + max(rads) + off + 0.08 * (z / 4.05) ** 2 + 0.012
    n = np.array([math.cos(theta), math.sin(theta), 0.0])
    return np.array([r * math.cos(theta), r * math.sin(theta), z]), n


def bundle_slot(k):
    """walk-in bundle: tripod poles on top, then the 17 others stacked so that the earliest to fly in is highest"""
    if k in TRI:
        return 21 - TRI.index(k)
    others = [q for q in range(20) if q not in TRI]
    south = [q for q in others if ANG[q] > math.pi]; north = [q for q in others if ANG[q] < math.pi]
    south.sort(key=lambda q: -abs(ANG[q] - math.radians(200))); north.sort(key=lambda q: -abs(ANG[q] - math.radians(200)))
    start = {q: P.fly0 + i * P.fly_step for grp in (south, north) for i, q in enumerate(grp)}
    order = sorted(others, key=lambda q: (start[q], q))          # earliest first
    return 18 - order.index(k)

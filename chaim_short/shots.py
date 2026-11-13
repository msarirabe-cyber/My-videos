"""Per-shot scene setup. Every shot is built from scratch in its own Blender session
and keeps the global frame numbers of the final edit (24 fps)."""
import bpy, bmesh, math, random, json, os
from mathutils import Vector, Matrix, Quaternion
from lib import *
import sets

# frame ranges in the final edit (start, end inclusive) – cut points sit in the voice pauses
SHOTS = {
    's1': (0, 58),      # "The boy didn't show up for prayers"
    's2': (59, 121),    # "So the dorm counselor went to wake him up."
    's3': (122, 207),   # "He found him dead, with severe injuries to his head."
    's4': (208, 295),   # "His feet were on the bed... while his head was on the floor."
    's5a': (296, 365),  # "The student was Chaim Weiss, a top student at a"
    's5b': (366, 410),  # "Talmudic school in New York."
    's6': (411, 525),   # "Sometime after midnight, the killer came in... and killed him without a struggle."
    's7': (526, 666),   # "Police searched for clues... found almost nothing... except a candle burning next to him."
    's8': (667, 721),   # "They never figured out why it happened."
    's9': (722, 820),   # "And it remains a mystery... to this day." + 1.5 s tail
}
EVENTS = {}  # sound events written for the mixer

def fwd(yaw): return Vector((math.sin(yaw), -math.cos(yaw), 0))
def left(yaw): return Vector((math.cos(yaw), math.sin(yaw), 0))

# ---------------------------------------------------------------- generic poses
def arms_hang(a, yaw, swingL=0.0, swingR=0.0, curl=0.35, elbow=0.3, spread=0.12):
    F, Lt = fwd(yaw), left(yaw)
    for s, sg, sw in (('L', 1, swingL), ('R', -1, swingR)):
        d = Vector((0, 0, -1)) * math.cos(sw) + F * math.sin(sw) + Lt * sg * spread
        a.aim(s + 'arm', s + 'fore', d)
        e = sw + elbow
        d2 = Vector((0, 0, -1)) * math.cos(e) + F * math.sin(e) + Lt * sg * 0.05
        a.aim(s + 'fore', s + 'hand', d2)
        a.hand(s, d2, -Lt * sg + F * 0.2)
        a.curl(s, curl, thumb=curl * 0.8)

def stand(a, pos, yaw, stance=0.11, pitch=0.0, hip_drop=0.02, foot_fwd=(0.0, 0.0)):
    a.reset()
    F, Lt = fwd(yaw), left(yaw)
    a.place(Vector(pos) + Vector((0, 0, a.hip_h - hip_drop)), yaw, pitch)
    for s, sg, ff in (('L', 1, foot_fwd[0]), ('R', -1, foot_fwd[1])):
        ank = Vector(pos) + Lt * sg * stance + F * ff
        ank.z = Vector(pos).z + a.ankle_h[s]
        a.leg(s, ank, F)

def gait(a, plants, f0, f1, swing=7, lift=0.09, yaw_fn=None, pitch=0.12, bob=0.025, arm_amp=0.45,
         hip_extra=None, upper=None, sound=None):
    """Footstep-driven walk. plants: list of (side, ankle_xy_z Vector(on surface), frame_landed).
    The first two entries are the starting plants. Feet never slide: a foot is either planted or in
    swing toward its next plant. Hips are kept low enough for both legs to reach (no floating feet)."""
    by = {'L': [], 'R': []}
    for s, p, fl in plants: by[s].append((fl, Vector(p)))
    for s in by: by[s].sort(key=lambda x: x[0])
    def foot_at(s, f):
        lst = by[s]
        prev = lst[0]
        for k, (fl, p) in enumerate(lst):
            if fl <= f: prev = (fl, p); continue
            nxt = (fl, p)
            lo = fl - swing
            if f <= lo: return prev[1].copy(), 0.0
            u = (f - lo) / swing
            q = prev[1].lerp(nxt[1], smooth(u))
            dz = nxt[1].z - prev[1].z
            q.z = prev[1].z + dz * smooth(min(1.0, u * 1.7)) + lift * math.sin(math.pi * u) + (0.05 if dz > 0.05 else 0) * math.sin(math.pi * u)
            return q, u
        return prev[1].copy(), 0.0
    steps = []
    for f in range(f0, f1 + 1):
        fl_, ul = foot_at('L', f); fr_, ur = foot_at('R', f)
        yaw = yaw_fn(f) if yaw_fn else 0.0
        F, Lt = fwd(yaw), left(yaw)
        mid = (fl_ + fr_) / 2
        hx = mid + F * 0.03
        stance_z = min(fl_.z, fr_.z) if (ul > 0 or ur > 0) else (fl_.z + fr_.z) / 2
        want = (fl_.z + fr_.z) / 2 + a.hip_h * 0.965 - bob * (0.5 - 0.5 * math.cos(2 * math.pi * (ul + ur)))
        # reach limit for both legs
        lim = 1e9
        for s, sg, fp in (('L', 1, fl_), ('R', -1, fr_)):
            hipj = hx + Lt * sg * 0.09
            dxy = (Vector((fp.x, fp.y, 0)) - Vector((hipj.x, hipj.y, 0))).length
            L = a.leg_len[s] * 0.985
            lim = min(lim, fp.z + a.ankle_h[s] - 0.0 + math.sqrt(max(0.0, L * L - dxy * dxy)) + (a.hip_h - a.P('Lthigh').z if False else 0))
        hz = min(want, lim - 0.01)
        hips = Vector((hx.x, hx.y, hz))
        if hip_extra: hips += hip_extra(f)
        a.reset()
        a.place(hips, yaw, pitch)
        for s, fp in (('L', fl_), ('R', fr_)):
            ank = fp.copy(); ank.z += a.ankle_h[s]
            a.leg(s, ank, F)
        rel = (fl_ - fr_).dot(F)
        sw = max(-1, min(1, rel / 0.5)) * arm_amp
        if upper: upper(a, f, yaw, sw)
        else: arms_hang(a, yaw, swingL=-sw, swingR=sw, curl=0.4)
        a.look(F + Vector((0, 0, -0.1)))
        a.commit(f)
        for s, u in (('L', ul), ('R', ur)):
            pass
    if sound is not None:
        for s in by:
            for fl, p in by[s][1:]:
                if f0 <= fl <= f1: sound.append(fl)

# ---------------------------------------------------------------- shul (S1)
def tallit(a, name):
    """White tallit with black stripes draped over shoulders and back, parented to the chest bone."""
    sh_l, sh_r = a.P('Larm'), a.P('Rarm')
    neck = a.P('neck')
    c = (sh_l + sh_r) / 2
    half = (sh_l - sh_r).length / 2
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
    nseg, nring = 28, 9
    a0, a1 = math.radians(-128), math.radians(128)   # around the back; front left open
    top = neck.z + 0.02; bot = a.P('hips').z - 0.28
    rows = []
    for j in range(nring + 1):
        t = j / nring
        z = top + (bot - top) * t
        # shoulder bump: narrow at the top, widening to the body below
        rx = (half * 0.55 + 0.03) + (half + 0.11 - (half * 0.55 + 0.03)) * min(1, t * 3.2) + 0.03 * t
        ry = 0.10 + 0.07 * min(1, t * 3.2) + 0.03 * t
        zz = z - 0.05 * (1 - min(1, t * 3.2))
        row = []
        for i in range(nseg + 1):
            ang = a0 + (a1 - a0) * i / nseg
            x = c.x + rx * math.sin(ang)
            y = c.y + 0.02 + ry * math.cos(ang)   # +y is the back (character faces -y)
            row.append(bm.verts.new((x, y, zz)))
        rows.append(row)
    for j in range(nring):
        for i in range(nseg):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            for lp, (u, vv) in zip(f.loops, ((i / nseg, j / nring), ((i + 1) / nseg, j / nring), ((i + 1) / nseg, (j + 1) / nring), (i / nseg, (j + 1) / nring))):
                lp[uvl].uv = (u, vv)
    corners = [rows[nring][0].co.copy(), rows[nring][nseg].co.copy()]
    o = mesh_obj(name + '_tallit', bm, tallit_mat(), smooth=True)
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.006
    o.matrix_world = a.root.matrix_world @ o.matrix_world
    # tzitzit at the four lower corners
    m_w = mat('tzitzit', (0.95, 0.95, 0.92), 0.8)
    for i, cc in enumerate(corners):
        p = a.root.matrix_world @ cc
        for k in range(3):
            t = cyl(f'{name}_tz{i}{k}', 0.0025, 0.22, p + Vector((0.006 * k, 0, -0.22)), m_w, seg=5)
            parent_keep(t, o)
    bone_parent(o, a.arm, a.B('chest'))
    return o

_tm = None
def tallit_mat():
    global _tm
    if _tm and _tm.name in bpy.data.materials: return _tm
    m = bpy.data.materials.new('tallit'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    uv = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs[0], sep.inputs[0])
    # stripes near the bottom: v in [0.80,0.84], [0.87,0.885], [0.91,0.95]
    acc = None
    for lo, hi in ((0.78, 0.82), (0.85, 0.865), (0.89, 0.93)):
        g1 = nt.nodes.new('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; g1.inputs[1].default_value = lo
        l1 = nt.nodes.new('ShaderNodeMath'); l1.operation = 'LESS_THAN'; l1.inputs[1].default_value = hi
        nt.links.new(sep.outputs[1], g1.inputs[0]); nt.links.new(sep.outputs[1], l1.inputs[0])
        mlt = nt.nodes.new('ShaderNodeMath'); mlt.operation = 'MULTIPLY'
        nt.links.new(g1.outputs[0], mlt.inputs[0]); nt.links.new(l1.outputs[0], mlt.inputs[1])
        if acc is None: acc = mlt
        else:
            ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
            nt.links.new(acc.outputs[0], ad.inputs[0]); nt.links.new(mlt.outputs[0], ad.inputs[1]); acc = ad
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = (0.93, 0.92, 0.88, 1); mx.inputs[7].default_value = (0.03, 0.03, 0.05, 1)
    nt.links.new(acc.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    try: b.inputs['Sheen Weight'].default_value = 0.3
    except Exception: pass
    _tm = m
    return m

def siddur(name):
    m_c = mat('siddur_cover', (0.08, 0.06, 0.05), 0.5); m_p = mat('siddur_pages', (0.9, 0.86, 0.76), 0.8)
    root = empty(name)
    for side in (-1, 1):
        b = box_mm(f'{name}_half{side}', (0 if side > 0 else -0.085, -0.065, 0), (0.085 if side > 0 else 0, 0.065, 0.012), m_p)
        b.parent = root
        cv = box_mm(f'{name}_cov{side}', (0 if side > 0 else -0.088, -0.068, -0.003), (0.088 if side > 0 else 0, 0.068, 0.0), m_c)
        cv.parent = root
    return root

def shul_man(idx, kind, pos, yaw, phase, f0, f1, rnd):
    if kind == 'dave':
        a = make_dave(f'w{idx}', 'shul', height=rnd.uniform(1.74, 1.84))
    else:
        a = make_man(f'w{idx}', 'shul', height=rnd.uniform(1.72, 1.82))
    # neutral pose: standing, siddur held open in both hands at chest height
    def neutral():
        stand(a, (0, 0, 0), 0.0, stance=0.1)
        chest = a.P('chest')
        book = Vector((0, chest.y - 0.36, chest.z - 0.12))
        for s, sg in (('L', 1), ('R', -1)):
            wrist = book + Vector((sg * 0.13, 0.05, -0.03))
            a.arm_ik(s, wrist, Vector((sg * 0.6, 0.3, -1)))
            a.hand(s, Vector((-sg * 0.7, -0.6, 0.1)), Vector((0, 0.2, 1)))
            a.curl(s, 0.45, thumb=0.2)
        return book
    book = neutral()
    a.commit(f0 - 5)
    # sway (shuckling): bow from the hips/spine, period ~0.9 s
    for f in range(f0, f1 + 1, 2):
        book = neutral()
        ph = 2 * math.pi * (f / (FPS * 0.9)) + phase
        ang = 0.10 + 0.10 * math.sin(ph)
        a.bend('spine', ang * 0.6, Vector((1, 0, 0)))
        a.bend('chest', ang * 0.4, Vector((1, 0, 0)))
        a.look(Vector((0, -1, -0.55)))
        a.commit(f)
    a.root.location = pos; a.root.rotation_euler.z = yaw
    a.finalize()
    bpy.context.scene.frame_set(f0 - 5)
    bpy.context.view_layer.update()
    # book between the hands (neutral pose), parented to the chest bone so it follows the sway
    sb = siddur(f'w{idx}_siddur')
    sb.matrix_world = a.root.matrix_world @ Matrix.Translation(book) @ Matrix.Rotation(-0.6, 4, 'X')
    bone_parent(sb, a.arm, a.B('chest'))
    tallit(a, f'w{idx}')
    kippah(a, col=(0.02, 0.02, 0.025) if rnd.random() < 0.7 else (0.9, 0.9, 0.9))
    return a

def build_s1():
    s = bpy.context.scene
    f0, f1 = SHOTS['s1']
    sets.build_synagogue()
    rnd = random.Random(5)
    idx = 0
    actors = []
    for r, y in enumerate(sets.SHUL_ROWS):
        for side in (1, -1):
            for k, x in enumerate(sets.SHUL_SEATS_R):
                if side == 1 and (r, k) == sets.EMPTY_SEAT: continue
                if k == 3 and rnd.random() < 0.5: continue
                kind = 'dave' if (idx % 2 == 0) else 'man'
                pos = Vector((side * x + rnd.uniform(-0.05, 0.05), y + 0.5, 0.0))
                yaw = math.pi + rnd.uniform(-0.12, 0.12)   # facing +y (the aron)
                actors.append(shul_man(idx, kind, pos, yaw, rnd.uniform(0, 6.28), f0, f1, rnd))
                idx += 1
    # the empty seat: an open siddur left on the bench, tallit bag on the ledge
    ey = sets.SHUL_ROWS[sets.EMPTY_SEAT[0]]; ex = sets.SHUL_SEATS_R[sets.EMPTY_SEAT[1]]
    sb = siddur('empty_siddur'); sb.location = (ex, ey - 0.22, 0.47)  # left on the empty bench
    cam = camera('Cam', 20)
    # rush down the aisle, then swing right onto the gap in row 4 (his place, empty)
    gap = Vector((ex, ey + 0.5, 0.0))
    P0 = Vector((0.0, -2.8, 1.72)); P1 = Vector((-0.05, 1.6, 1.68)); P2 = Vector((0.12, ey + 0.2, 1.62)); P3 = Vector((0.3, ey + 0.5, 1.58))
    T_far = Vector((0.3, 14.0, 1.7)); T_end = Vector((ex + 1.3, ey + 0.52, 0.8))
    def eye(u, f):
        if u < 0.74: p = catmull([P0, P1, P2], ease_out(u / 0.74) * 0.999)
        else: p = P2.lerp(P3, smooth((u - 0.74) / 0.26))
        return p + handheld(f, 0.01, 1)
    def tgt(u, f):
        return T_far.lerp(T_end, smooth((u - 0.5) / 0.42))
    animate_camera(cam, f0, f1, eye, tgt, lens_fn=lambda u, f: 20 + 6 * smooth((u - 0.5) / 0.5))
    return cam

# ---------------------------------------------------------------- dorm helpers
def stair_plant(i, side):
    xa, xb = sets.stair_x(i)
    y = (sets.STAIR['y0'] + sets.STAIR['y1']) / 2 + (0.1 if side == 'L' else -0.1)
    return Vector(((xa + xb) / 2 - 0.02, y, sets.stair_top_z(i)))

def counselor_s2(cn, f0, f1, room):
    """Counselor hurries up the last steps, along the hallway and opens the door (right hand on knob)."""
    p = []
    p.append(('R', stair_plant(11, 'R'), f0 - 20))
    p.append(('L', stair_plant(12, 'L'), f0 - 10))
    p.append(('R', stair_plant(13, 'R'), f0 + 3))
    p.append(('L', stair_plant(14, 'L'), f0 + 11))
    p.append(('R', stair_plant(15, 'R'), f0 + 19))
    p.append(('L', stair_plant(16, 'L'), f0 + 27))
    p.append(('R', Vector((-0.55, -1.38, 0)), f0 + 35))
    p.append(('L', Vector((0.05, -1.05, 0)), f0 + 43))
    p.append(('R', Vector((0.62, -0.86, 0)), f0 + 51))
    p.append(('L', Vector((0.78, -0.55, 0)), f0 + 58))
    def yaw_fn(f):
        t = (f - (f0 + 27)) / 26.0
        return math.pi / 2 + (math.pi / 2) * smooth(t)   # +x on the stairs, turning to face the door (+y)
    door = room['door']; W = room['door_w']
    def door_angle(f):
        return math.radians(55) * smooth((f - (f1 - 6)) / 14.0)
    def knob_world(f):
        ang = door_angle(f)
        hinge = door.location
        local = Vector((W - 0.08, -0.065, 0.98))
        return hinge + Matrix.Rotation(ang, 3, 'Z') @ local
    reach0 = f1 - 16
    def upper(a, f, yaw, sw):
        arms_hang(a, yaw, swingL=-sw, swingR=sw, curl=0.4)
        if f >= reach0:
            u = smooth((f - reach0) / 9.0)
            k = knob_world(f)
            Fw, Lw = fwd(yaw), left(yaw)
            wrist_grip = k + Vector((0.075, -0.05, 0.02))
            cur = a.P('Rhand')
            a.arm_ik('R', cur.lerp(wrist_grip, u), Vector((0.6, -0.4, -1)))
            a.hand('R', Vector((-1, 0.35, -0.15)), Vector((0, 1, 0)))
            a.curl('R', 0.4 + 1.0 * u, thumb=0.3 + 0.6 * u)
    sound = []
    gait(cn, p, f0, f1, swing=7, lift=0.1, yaw_fn=yaw_fn, pitch=0.16, upper=upper, sound=sound)
    EVENTS.setdefault('steps', []).extend(sound)
    for f in range(f1 - 8, f1 + 1):
        door.rotation_euler.z = door_angle(f); door.keyframe_insert('rotation_euler', frame=f)
    EVENTS.setdefault('creak', []).append(f1 - 5)

BODY_Y = 2.55
CANDLE_POS = (1.36, 2.2, 0.0)
STAIN_POS = (1.12, 2.82, 0.0015)

def boy_lying(a, head_pos, bed_top):
    """Feet on the bed, body sloping down, head on the floor, face turned away (+y side)."""
    a.reset()
    U = Vector((-1, 0, -0.07)).normalized()
    Fc = Vector((0, -0.25, 1)); Fc = (Fc - U * Fc.dot(U)).normalized()
    L = U.cross(Fc)
    q = Matrix((L, -Fc, U)).transposed().to_quaternion()
    a.rot('hips', q)
    hips = Vector((1.92, BODY_Y, 0.16))
    a.move('hips', hips - a.P('hips'))
    a.bend('spine', -0.05, Vector((0, 1, 0)))
    for s, dy in (('L', 0.1), ('R', -0.1)):
        ank = Vector((2.5, BODY_Y + dy * 1.4, bed_top + 0.065))
        a.ik2(s + 'thigh', s + 'shin', s + 'foot', ank, Vector((0.3, dy, 1)))
        a.aim(s + 'foot', s + 'toe', Vector((0.25, dy * 2, 1)))
    for s, dy in (('L', 1), ('R', -1)):
        sh = a.P(s + 'arm')
        wrist = Vector((sh.x + 0.42, sh.y + dy * 0.2, 0.05))
        a.arm_ik(s, wrist, Vector((0, dy, -0.4)))
        a.hand(s, Vector((1, dy * 0.3, 0)), Vector((0, 0, -1)))
        a.curl(s, 0.45, thumb=0.3)
    a.look(Vector((-0.15, 1.0, 0.12)), w_neck=0.5)

def drape(name, region, targets, m, res=0.035, lift=0.018, hang=None, floor=0.0, smooth_it=2):
    """A cloth-like sheet: grid over region (x0,y0,x1,y1) projected down onto target objects."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    x0, y0, x1, y1 = region
    nx = int((x1 - x0) / res); ny = int((y1 - y0) / res)
    tgt = [(o.evaluated_get(dg), o.matrix_world.inverted(), o.matrix_world) for o in targets]
    Z = [[floor + lift for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            best = floor
            for oe, mi, mw in tgt:
                org = mi @ Vector((x, y, 4.0)); dr = (mi.to_3x3() @ Vector((0, 0, -1))).normalized()
                ok, loc, nor, idx = oe.ray_cast(org, dr)
                if ok:
                    zz = (mw @ loc).z
                    if zz > best: best = zz
            Z[j][i] = best + lift
    # cloth spans gaps: soften, but never go below the surface underneath
    base = [row[:] for row in Z]
    for it in range(smooth_it):
        Z2 = [row[:] for row in Z]
        for j in range(1, ny):
            for i in range(1, nx):
                avg = (Z[j][i - 1] + Z[j][i + 1] + Z[j - 1][i] + Z[j + 1][i]) / 4
                Z2[j][i] = max(base[j][i], 0.5 * Z[j][i] + 0.5 * max(avg, base[j][i]))
        Z = Z2
    bm = bmesh.new()
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, Z[j][i])) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    o = mesh_obj(name, bm, m, smooth=True)
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.004
    return o

def bedding(room, with_blanket=True):
    top = room['bed_top']
    m_sheet = mat('sheet', (0.82, 0.82, 0.8), 0.9)
    m_pillow = mat('pillow', (0.85, 0.85, 0.82), 0.9)
    m_blanket = mat('blanket', (0.2, 0.24, 0.32), 0.95)
    b = sets.BED
    box_mm('bed_sheet', (b['x0'] + 0.04, b['y0'] + 0.04, top), (b['x1'] - 0.04, b['y1'] - 0.08, top + 0.008), m_sheet)
    p = box_mm('pillow', (b['x0'] + 0.12, b['y1'] - 0.5, top + 0.008), (b['x1'] - 0.12, b['y1'] - 0.12, top + 0.13), m_pillow, bevel=0.05)
    return p

def stain(name, loc, r=0.2):
    rnd = random.Random(4)
    bm = bmesh.new(); n = 28
    c = bm.verts.new((0, 0, 0)); ring = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rr = r * (0.75 + 0.35 * math.sin(3 * a + 1) * 0.5 + rnd.uniform(-0.08, 0.08))
        ring.append(bm.verts.new((rr * math.cos(a) * 1.3, rr * math.sin(a), 0)))
    for k in range(n): bm.faces.new((c, ring[k], ring[(k + 1) % n]))
    o = mesh_obj(name, bm, mat('stain', (0.035, 0.012, 0.01), 0.25), smooth=True)
    o.location = loc
    return o

def room_body(room, hidden=False):
    """Chaim as found (used in s3, s4 and – hidden under a sheet – s7)."""
    a = make_boy('chaim')
    boy_lying(a, None, room['bed_top'])
    a.commit(0); a.finalize()
    bpy.context.scene.frame_set(0)
    # snap: lowest point of the upper body exactly onto the floor (no floating, no sinking)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zmin = 1e9; heel = 1e9
    for o in a.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for vv in me.vertices:
            w = o.matrix_world @ vv.co
            if w.x < 1.75: zmin = min(zmin, w.z)
            if w.x > 2.25: heel = min(heel, w.z)
        oe.to_mesh_clear()
    a.root.location.z -= zmin - 0.002
    a.stats = dict(floor_contact=zmin, heel=heel)
    if hidden:
        for o in a.meshes: o.hide_render = True
    return a

def dorm_lights(kind):
    if kind == 'day_dim':     # s3/s4: morning, curtains drawn, hallway spill
        world_color((0.02, 0.02, 0.025), 1)
        hl = light('hall_spill', 'SPOT', (0.8, -1.3, 2.3), 260, (1.0, 0.9, 0.75), spot=math.radians(70), blend=0.6, size=0.3)
        aim_obj(hl, (1.6, 2.2, 0.0))
        light('hall_amb', 'AREA', (0.5, -1.0, 2.6), 60, (1.0, 0.92, 0.8), size=1.2, rot=(0, 0, 0))
        w = light('window_glow', 'AREA', (1.3, 3.25, 1.6), 40, (0.75, 0.82, 1.0), size=1.0, rot=(math.radians(90), 0, 0))
        w.rotation_euler = (math.radians(-90), 0, 0)
    elif kind == 'night':
        world_color((0.005, 0.006, 0.012), 1)
        m = light('moon', 'AREA', (1.3, 3.3, 1.7), 25, (0.45, 0.55, 1.0), size=1.0)
        m.rotation_euler = (math.radians(-80), 0, 0)
        light('night_amb', 'POINT', (1.5, 1.7, 2.4), 3, (0.4, 0.5, 0.9), size=1.0)

# ---------------------------------------------------------------- S2
def build_s2():
    f0, f1 = SHOTS['s2']
    room = sets.build_dorm('day')
    world_color((0.02, 0.02, 0.025), 1)
    for k, x in enumerate((-3.5, 0.8, 3.2)):
        light(f'hallL{k}', 'AREA', (x, -1.0, 2.6), 90, (1.0, 0.95, 0.85), size=0.8)
    light('stair_fill', 'POINT', (-3.5, -1.3, 0.5), 40, (1.0, 0.9, 0.8), size=0.5)
    light('cam_fill', 'POINT', (0.3, -1.8, 1.8), 15, (1.0, 0.92, 0.85), size=0.6)
    cn = make_dave('counselor', 'counselor')
    counselor_s2(cn, f0, f1, room)
    cn.finalize()
    bpy.context.scene.frame_set(f0)
    kippah(cn)
    cam = camera('Cam', 18)
    pts = [Vector((-0.95, -1.74, 0.95)), Vector((-0.45, -1.76, 1.3)), Vector((-0.05, -1.76, 1.55)), Vector((0.2, -1.62, 1.62))]
    def eye(u, f): return catmull(pts, u) + handheld(f, 0.012, 2)
    def tgt(u, f):
        bpy.context.scene.frame_set(f)
        h = cn.root.matrix_world @ cn.P('chest')
        return h.lerp(Vector((1.0, -0.1, 1.05)), smooth((u - 0.65) / 0.35))
    # target from the committed pose (frame-accurate)
    frames = {}
    for f in range(f0, f1 + 1):
        M = cn.frames[f]
        n = cn.map['chest']
        frames[f] = cn.root.matrix_world @ (cn.C @ (M[n] @ cn.base[n].translation))
    animate_camera(cam, f0, f1, eye, lambda u, f: frames[f].lerp(Vector((1.0, -0.1, 1.05)), smooth((u - 0.62) / 0.38)) + Vector((0, 0, 0.1)))
    return cam

# ---------------------------------------------------------------- S3
def build_s3():
    f0, f1 = SHOTS['s3']
    room = sets.build_dorm('day', door_open=math.radians(82))
    dorm_lights('day_dim')
    bedding(room)
    body = room_body(room)
    stain('stain', STAIN_POS, r=0.15)
    sets.candle('candle', CANDLE_POS)
    g = sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
    cn = make_dave('counselor', 'counselor')
    for f in range(f0, f1 + 1, 2):
        u = (f - f0) / (f1 - f0)
        stand(cn, (0.82, -0.02, 0), math.pi, stance=0.12, pitch=-0.05 - 0.05 * smooth(u * 3), foot_fwd=(0.06, -0.08))
        Fw, Lw = fwd(math.pi), left(math.pi)
        ch = cn.P('chest')
        for s, sg in (('L', 1), ('R', -1)):
            wrist = ch + Fw * (0.22 + 0.04 * smooth(u * 3)) + Lw * sg * 0.2 + Vector((0, 0, -0.12 + 0.05 * smooth(u * 3)))
            cn.arm_ik(s, wrist, Vector((sg * 0.5, 0.2, -1)) if False else (Lw * sg + Vector((0, 0, -1))))
            cn.hand(s, Fw * 0.4 + Vector((0, 0, 1)), Fw)
            cn.curl(s, 0.2, thumb=0.15)
        cn.look(Fw + Vector((0.25, 0, -0.35)) + Vector((0.02 * math.sin(f * 0.4), 0, 0)))
        cn.commit(f)
    cn.finalize()
    bpy.context.scene.frame_set(f0)
    kippah(cn)
    cn.shape(f0, eyeWideLeft=1.0, eyeWideRight=1.0, browInnerUp=1.0, browOuterUpLeft=0.9, browOuterUpRight=0.9, jawOpen=0.5, mouthOpen=0.35, mouthFunnel=0.2)
    face_l = light('face_key', 'AREA', (1.2, 1.0, 1.9), 22, (0.85, 0.9, 1.0), size=0.6)
    aim_obj(face_l, (0.82, 0.0, 1.65))
    cam = camera('Cam', 30)
    head = cn.root.matrix_world @ cn.P('head')
    E0 = Vector((1.02, 0.78, 1.7)); E1 = Vector((1.45, 0.95, 1.55)); E2 = Vector((1.72, 1.3, 1.35))
    T0 = head + Vector((0, 0, 0.05)); T1 = Vector((2.1, 2.6, 0.45)); T2 = Vector((1.9, 2.6, 0.3))
    def eye(u, f): return catmull([E0, E0.lerp(E1, 0.4), E1, E2], smooth(u)) + handheld(f, 0.006, 3)
    def tgt(u, f):
        if u < 0.3: return T0
        return T0.lerp(T1, smooth((u - 0.3) / 0.4)).lerp(T2, smooth((u - 0.7) / 0.3))
    animate_camera(cam, f0, f1, eye, tgt, lens_fn=lambda u, f: 32 - 10 * smooth((u - 0.25) / 0.5))
    return cam

# ---------------------------------------------------------------- S4
def build_s4():
    f0, f1 = SHOTS['s4']
    room = sets.build_dorm('day', door_open=math.radians(82))
    dorm_lights('day_dim')
    bedding(room)
    body = room_body(room)
    stain('stain', STAIN_POS, r=0.15)
    c, fl, lt = sets.candle('candle', CANDLE_POS)
    sets.flicker(lt, fl, f0, f1, 3.0, seed=2)
    sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
    cam = camera('Cam', 26)
    E = [Vector((2.85, 1.55, 1.15)), Vector((2.3, 1.5, 0.95)), Vector((1.8, 1.45, 0.78)), Vector((1.45, 1.5, 0.62))]
    T = [Vector((2.55, BODY_Y, 0.55)), Vector((2.05, BODY_Y, 0.35)), Vector((1.6, BODY_Y, 0.15)), Vector((1.2, BODY_Y + 0.05, 0.08))]
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, 0.04 + 0.96 * u) + handheld(f, 0.004, 4), lambda u, f: catmull(T, 0.04 + 0.96 * u))
    return cam

# ---------------------------------------------------------------- S5a (flashback)
def sit(a, chair_xy, seat_z, yaw, lean=0.25, feet_fwd=0.45):
    a.reset()
    F, Lt = fwd(yaw), left(yaw)
    hips = Vector((chair_xy[0], chair_xy[1], seat_z)) + F * 0.02
    hips.z = seat_z + (a.hip_h - a.P('Lthigh').z) + 0.07
    a.place(hips, yaw, lean)
    for s, sg in (('L', 1), ('R', -1)):
        ank = hips + F * feet_fwd + Lt * sg * 0.12
        ank.z = a.ankle_h[s]
        a.leg(s, ank, F, knee_dir=F + Vector((0, 0, 0.6)))

def build_s5a():
    f0, f1 = SHOTS['s5a']
    room = sets.build_dorm('night')
    world_color((0.004, 0.004, 0.008), 1)
    tt = room['table_top']
    # shtender (slanted book stand) holding the Gemara between the two boys
    m_w = wood_mat('shtender', (0.35, 0.2, 0.09), 5, 0.45)
    cx, cy = sets.TABLE['cx'], sets.TABLE['cy']
    st_base = box_mm('shtender_base', (cx - 0.2, cy - 0.16, tt), (cx + 0.2, cy + 0.06, tt + 0.02), m_w)
    slope = math.radians(28)
    board = box('shtender_board', (0.44, 0.3, 0.015), (cx, cy - 0.04, tt + 0.02 + 0.15 * math.sin(slope) + 0.01), m_w, rot=(slope, 0, 0))
    back = box_mm('shtender_back', (cx - 0.2, cy + 0.04, tt + 0.02), (cx + 0.2, cy + 0.06, tt + 0.16), m_w)
    lip = box_mm('shtender_lip', (cx - 0.22, cy - 0.19, tt + 0.02), (cx + 0.22, cy - 0.16, tt + 0.05), m_w)
    bpy.context.view_layer.update()
    # gemara lies on the slanted board, facing Chaim (south side)
    g = sets.gemara('gemara', (0, 0, 0), scale=0.75)
    g.matrix_world = Matrix.Translation(board.matrix_world @ Vector((0, 0, 0.0075))) @ Matrix.Rotation(slope, 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z')
    bpy.context.view_layer.update()
    gm = g.matrix_world
    # people
    ch = make_boy('chaim', pajamas=False)
    pt = make_man('partner', 'partner', height=1.7)
    seats = []
    for c in room['chairs']:
        mn, mx = bbox_world(c)
        seats.append(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, sets._top_z_at(c, Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)))))
    for f in range(f0, f1 + 1, 2):
        ph = 2 * math.pi * f / (FPS * 1.1)
        # Chaim: leaning in, left hand holding the Gemara's side edge, right hand on the page
        sit(ch, seats[0][:2], seats[0][2], math.pi, lean=0.32 + 0.06 * math.sin(ph))
        Fw, Lw = fwd(math.pi), left(math.pi)
        bn = (gm.to_3x3() @ Vector((0, 0, 1))).normalized()
        # left hand (his left = -x when facing +y) grips the book edge at world -x side
        e = gm @ Vector((0.232, -0.02, 0.0))   # gemara local +x is world -x (rotated 180)
        ch.arm_ik('L', e + Vector((-0.05, -0.06, 0.02)), Vector((-0.6, -0.2, -1)))
        ch.hand('L', Vector((0.55, 0.75, -0.1)), Vector((0.9, 0, 0.3)))
        ch.curl('L', 1.05, thumb=0.5)
        e2 = gm @ Vector((-0.12, -0.08, 0.03))
        ch.arm_ik('R', e2 + bn * 0.05 + Vector((0.03, -0.07, 0.0)), Vector((0.6, -0.3, -1)))
        ch.hand('R', Vector((-0.25, 1, -0.45)), -bn)
        ch.curl('R', 0.35, thumb=0.3)
        ch.look(Vector((0, 1, -0.75)))
        ch.commit(f)
        # partner: facing -y, pointing at the text with his right index finger, left hand on the table
        sit(pt, seats[1][:2], seats[1][2], 0.0, lean=0.3 + 0.05 * math.sin(ph + 2))
        F2, L2 = fwd(0.0), left(0.0)
        tip = gm @ Vector((0.05, 0.05, 0.02))
        pt.arm_ik('R', tip + Vector((0.02, 0.17, 0.06)), Vector((-0.6, 0.3, -1)))
        pt.hand('R', (tip - pt.P('Rhand')).normalized(), Vector((0.3, 0, -1)))
        pt.curl('R', [0.08, 1.45, 1.45, 1.45], thumb=0.9)
        pt.arm_ik('L', Vector((cx + 0.28, cy + 0.22, tt + 0.045)), Vector((0.6, 0.3, -1)))
        pt.hand('L', Vector((-0.4, -1, 0)), Vector((0, 0, -1)))
        pt.curl('L', 0.3, thumb=0.2)
        pt.look(Vector((0, -1, -0.8)))
        pt.commit(f)
    ch.finalize(); pt.finalize()
    bpy.context.scene.frame_set(f0)
    kippah(ch); kippah(pt)
    ch.shape(f0, eyesLookDown=0.5)
    # warm lamp light
    lamp = light('desk_lamp', 'SPOT', (0.28, 2.33, tt + 0.3), 60, (1.0, 0.68, 0.36), spot=math.radians(110), blend=0.8, size=0.06)
    aim_obj(lamp, (0.65, 1.95, tt))
    bulb = sphere('lamp_bulb', 0.03, (0.28, 2.33, tt + 0.33), emission_mat('bulbw', (1.0, 0.75, 0.45), 20.0), seg=12)
    light('lamp_bounce', 'POINT', (0.9, 1.9, 1.7), 12, (1.0, 0.7, 0.4), size=0.8)
    light('moon_s5', 'AREA', (1.3, 3.3, 1.7), 8, (0.45, 0.55, 1.0), size=1.0, rot=(math.radians(-80), 0, 0))
    cam = camera('Cam', 17)
    E = [Vector((1.85, 1.2, 1.45)), Vector((1.85, 1.75, 1.38)), Vector((1.7, 2.35, 1.3))]
    T = [Vector((0.6, 1.85, 0.98)), Vector((0.6, 2.0, 0.95)), Vector((0.6, 1.9, 0.98))]
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, u) + handheld(f, 0.006, 5), lambda u, f: catmull(T, u))
    return cam

# ---------------------------------------------------------------- S5b exterior night
def build_s5b():
    f0, f1 = SHOTS['s5b']
    world_hdr(SKY_NIGHT, 0.6, rot_z=1.0)
    objs = sets.build_exterior('night')
    light_windows(objs, lit_frac=0.35, his_lit=True)
    light('moonL', 'SUN', (0, 0, 20), 0.25, (0.6, 0.7, 1.0), rot=(math.radians(55), 0, math.radians(30)))
    w = sets.HIS_WINDOW
    cam = camera('Cam', 24)
    E = [Vector((-1.5, -24.0, 1.7)), Vector((-2.6, -19.0, 3.6)), Vector((-3.4, -15.0, 5.4))]
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, ease_out(u)) + handheld(f, 0.02, 6), lambda u, f: Vector((w.x + 1.0, w.y, w.z - 1.6)).lerp(Vector((w.x, w.y, w.z)), smooth(u)))
    return cam

def light_windows(objs, lit_frac=0.3, his_lit=True, dawn=False):
    rnd = random.Random(9)
    m_lit = emission_mat('win_lit', (1.0, 0.7, 0.38), 3.0)
    m_dark = mat('win_dark', (0.02, 0.025, 0.03), 0.1, metal=0.4)
    for o in objs:
        if o.type != 'MESH' or not o.data.materials or not o.data.materials[0].name.startswith('glass'): continue
        me = o.data
        me.materials.clear(); me.materials.append(m_dark); me.materials.append(m_lit)
        mw = o.matrix_world
        bm = bmesh.new(); bm.from_mesh(me)
        groups = {}
        for f in bm.faces:
            c = mw @ f.calc_center_median()
            key = (round(c.x, 0), round(c.y, 0), round(c.z / 3.2))
            groups.setdefault(key, []).append(f)
        for key, fs in groups.items():
            c = mw @ fs[0].calc_center_median()
            lit = rnd.random() < lit_frac
            if his_lit and (c - sets.HIS_WINDOW).length < 1.2: lit = True
            for f in fs: f.material_index = 1 if lit else 0
        bm.to_mesh(me); bm.free()

# ---------------------------------------------------------------- S6
def build_s6():
    f0, f1 = SHOTS['s6']
    room = sets.build_dorm('night')
    dorm_lights('night')
    top = room['bed_top']
    pil = bedding(room)
    ch = make_boy('chaim')
    # asleep on his back, head on the pillow
    for f in range(f0, f1 + 1, 4):
        ch.reset()
        U = Vector((0, 1, 0.06)).normalized(); Fc = Vector((0.15, 0, 1)); Fc = (Fc - U * Fc.dot(U)).normalized()
        q = Matrix((U.cross(Fc), -Fc, U)).transposed().to_quaternion()
        ch.rot('hips', q)
        hips = Vector((2.5, 2.25, top + 0.12 + 0.004 * math.sin(f * 0.25)))
        ch.move('hips', hips - ch.P('hips'))
        for s, dx in (('L', -0.1), ('R', 0.1)):
            ch.ik2(s + 'thigh', s + 'shin', s + 'foot', Vector((2.5 + dx, 1.55, top + 0.07)), Vector((dx, 0.2, 1)))
            ch.aim(s + 'foot', s + 'toe', Vector((dx, -0.4, 1)))
        for s, dx in (('L', -1), ('R', 1)):
            sh = ch.P(s + 'arm')
            ch.arm_ik(s, Vector((sh.x + dx * 0.12, sh.y - 0.45, top + 0.07)), Vector((dx, 0, -0.3)))
            ch.hand(s, Vector((0, -1, 0)), Vector((0, 0, -1)))
            ch.curl(s, 0.5, thumb=0.3)
        ch.look(Vector((-0.25, -0.1, 1)))
        ch.commit(f)
    ch.finalize()
    ch.shape(None, eyesClosed=1.0)
    bpy.context.scene.frame_set(f0)
    bpy.context.view_layer.update()
    # snap the body down onto the mattress/pillow
    dg = bpy.context.evaluated_depsgraph_get(); zmin = 1e9
    for o in ch.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for vv in me.vertices:
            w = o.matrix_world @ vv.co
            if w.y < 2.7: zmin = min(zmin, w.z)
        oe.to_mesh_clear()
    ch.root.location.z -= zmin - (top + 0.01)
    bpy.context.view_layer.update()
    # blanket draped over him (chest down), hanging over the bed's open side
    blank = drape('blanket', (sets.BED['x0'] + 0.02, sets.BED['y0'] + 0.08, sets.BED['x1'] - 0.03, 2.62), [ch.meshes[i] for i in range(len(ch.meshes))] + [room['bed']], mat('blanket', (0.2, 0.24, 0.33), 0.95), lift=0.025, floor=top)
    clock = room['clock']
    for f in range(f0, f1 + 1):
        t = 11 * 3600 + 59 * 60 + 52 + (f - f0) / FPS
        sets.set_clock(clock, f, t)
    for c in clock.values():
        if c.animation_data:
            for fc in all_fcurves(c.animation_data.action):
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    # door slowly opens, silhouette in the doorway, hallway light throws its shadow across the bed
    door = room['door']
    fd0, fd1 = f0 + 30, f0 + 58
    for f in range(f0, f1 + 1, 2):
        door.rotation_euler.z = math.radians(75) * smooth((f - fd0) / (fd1 - fd0)); door.keyframe_insert('rotation_euler', frame=f)
    EVENTS.setdefault('creak_slow', []).append(fd0)
    k = make_dave('figure', 'black', height=1.82)
    for f in range(f0, f1 + 1, 2):
        u = smooth((f - (fd0 + 8)) / 22.0)
        stand(k, (0.8, -0.55 + 0.4 * u, 0), math.pi, stance=0.12, foot_fwd=(0.05 * u, -0.03))
        arms_hang(k, math.pi, curl=0.5)
        k.commit(f)
    k.finalize()
    hall = light('hall_back', 'SPOT', (0.85, -1.75, 1.95), 0, (1.0, 0.88, 0.7), spot=math.radians(60), blend=0.4, size=0.05)
    aim_obj(hall, (2.3, 2.2, 0.55))
    for f, e in ((fd0 - 2, 0), (fd0 + 6, 0), (fd1, 900)):
        hall.data.energy = e; hall.data.keyframe_insert('energy', frame=f)
    light('hall_glow', 'AREA', (0.8, -1.2, 2.6), 0, (1.0, 0.9, 0.75), size=1.0)
    EVENTS['black'] = 478
    cam = camera('Cam', 40)
    E = [Vector((2.25, 2.2, 2.0)), Vector((2.5, 2.8, 1.95)), Vector((2.7, 3.12, 1.85)), Vector((2.72, 3.18, 1.8))]
    clock_p = Vector(sets.CLOCK) + Vector((0, 0.05, 0))
    door_p = Vector((0.75, 0.0, 1.05))
    def tgt(u, f):
        w = smooth((f - (f0 + 26)) / 24.0)
        return clock_p.lerp(door_p, w)
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, min(1.0, (f - f0) / 70.0)) + Vector((0, 0.002 * (f - f0), 0)) + handheld(f, 0.006, 7), tgt,
                   lens_fn=lambda u, f: 42 - 18 * smooth((f - (f0 + 20)) / 30.0))
    return cam

# ---------------------------------------------------------------- S7
def flashlight(a, s, name):
    """Flashlight gripped in hand s: barrel across the palm, fingers wrapped around it."""
    m_b = mat('flashlight', (0.03, 0.03, 0.035), 0.35, metal=0.6)
    bpy.context.view_layer.update()
    hw = a.root.matrix_world
    h = a.P(s + 'hand'); mid = a.P(s + 'middle1'); idx = a.P(s + 'index1'); pk = a.P(s + 'pinky1')
    palm = a.cur_palm(s)
    fdir = (mid - h).normalized()
    axis = (idx - pk).normalized()          # barrel points out of the thumb/index side
    c = h + fdir * 0.075 + palm * 0.028
    root = empty(name)
    q = Vector((0, 0, 1)).rotation_difference(hw.to_3x3() @ axis)
    root.matrix_world = Matrix.Translation(hw @ c) @ q.to_matrix().to_4x4()
    body = cyl(name + '_body', 0.017, 0.24, (0, 0, -0.1), m_b, seg=16); body.parent = root
    head = cyl(name + '_head', 0.027, 0.05, (0, 0, 0.14), m_b, seg=16, r2=0.027); head.parent = root
    lens = cyl(name + '_lens', 0.022, 0.002, (0, 0, 0.19), emission_mat('fl_lens', (1, 0.97, 0.9), 40), seg=16); lens.parent = root
    sp = light(name + '_spot', 'SPOT', (0, 0, 0.2), 120, (1.0, 0.97, 0.9), spot=math.radians(28), blend=0.35, size=0.01)
    sp.parent = root; sp.rotation_euler = (math.pi, 0, 0)   # spot looks down its -z: flip to +z
    # visible beam (soft cone)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=0.02, radius2=0.65, depth=2.6)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 1.3 + 0.19))
    beam = mesh_obj(name + '_beam', bm, beam_mat(), smooth=True); beam.parent = root
    beam.visible_shadow = False
    bone_parent(root, a.arm, a.B(s + 'hand'))
    return root

_bm = None
def beam_mat():
    global _bm
    if _bm: return _bm
    m = bpy.data.materials.new('beam'); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, 0.96, 0.88, 1); em.inputs[1].default_value = 0.6
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    gc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(gc.outputs['Generated'], sep.inputs[0])
    fade = nt.nodes.new('ShaderNodeMath'); fade.operation = 'SUBTRACT'; fade.inputs[0].default_value = 1.0
    nt.links.new(sep.outputs[2], fade.inputs[1])
    fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    nt.links.new(inv.outputs[0], fac.inputs[0]); nt.links.new(fade.outputs[0], fac.inputs[1])
    sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 0.22
    nt.links.new(fac.outputs[0], sc.inputs[0])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(sc.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    _bm = m
    return m

def build_s7():
    f0, f1 = SHOTS['s7']
    room = sets.build_dorm('day', door_open=math.radians(82))
    world_color((0.008, 0.008, 0.01), 1)
    hl = light('hall_spill', 'SPOT', (0.8, -1.3, 2.3), 120, (1.0, 0.9, 0.75), spot=math.radians(70), blend=0.6, size=0.3)
    aim_obj(hl, (1.6, 2.2, 0.0))
    bedding(room)
    body = room_body(room, hidden=True)
    sheet = drape('sheet_cover', (0.72, BODY_Y - 0.42, 2.75, BODY_Y + 0.42), body.meshes + [room['bed']], mat('cover_sheet', (0.86, 0.86, 0.84), 0.9), lift=0.02, smooth_it=4)
    c, fl, lt = sets.candle('candle', CANDLE_POS)
    sets.flicker(lt, fl, f0, f1, 3.0, seed=3)
    sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
    # two officers with flashlights
    p1 = make_dave('cop1', 'police', height=1.82)
    p2 = make_man('cop2', 'police', height=1.8)
    for a, pos, yaw, tgt_fn in ((p1, (0.95, 0.85, 0), math.pi * 0.92, lambda f: Vector((0.45 + 0.3 * math.sin(f * 0.05), 2.1, 0.8))),
                                (p2, (1.75, 0.75, 0), math.pi * 1.12, lambda f: Vector((2.4 + 0.35 * math.sin(f * 0.04 + 1), 2.6, 0.4)))):
        for f in range(f0, f1 + 1, 2):
            stand(a, pos, yaw, stance=0.13, pitch=0.08)
            Fw, Lw = fwd(yaw), left(yaw)
            t = tgt_fn(f) - a.root.matrix_world.translation   # root is identity: world == char space
            sh = a.P('Rarm')
            d = (tgt_fn(f) - sh).normalized()
            wrist = sh + d * 0.46 + Lw * 0.06 + Vector((0, 0, -0.05))
            a.arm_ik('R', wrist, Vector((0, 0, -1)) - Lw * 0.5)
            a.hand('R', d, -Lw + Vector((0, 0, -0.3)))
            a.curl('R', 1.45, thumb=1.0)
            a.arms_left = True
            sw = 0.1 * math.sin(f * 0.05)
            dL = Vector((0, 0, -1)) + Lw * 0.15 + Fw * sw
            a.aim('Larm', 'Lfore', dL)
            a.aim('Lfore', 'Lhand', Vector((0, 0, -1)) + Fw * 0.35 + Lw * 0.05)
            a.hand('L', Vector((0, 0, -1)) + Fw * 0.3, -Lw)
            a.curl('L', 0.45, thumb=0.3)
            a.look(d + Vector((0, 0, 0.1)))
            a.commit(f)
        a.finalize()
    bpy.context.scene.frame_set(f0)
    for a, nm in ((p1, 'fl1'), (p2, 'fl2')):
        a.sync(f0)
        flashlight(a, 'R', nm)
        police_cap(a)
    EVENTS['radio'] = [f0 + 10, f0 + 70]
    cam = camera('Cam', 24)
    cand = Vector(CANDLE_POS) + Vector((0, 0, 0.2))
    E = [Vector((0.6, 0.25, 1.65)), Vector((1.0, 0.55, 1.5)), Vector((1.25, 0.95, 1.1)), Vector((1.3, 1.25, 0.55)), Vector((1.31, 1.42, 0.3))]
    T = [Vector((1.4, 1.6, 1.2)), Vector((1.6, 2.0, 0.7)), Vector((1.35, 1.7, 0.25)), cand, cand]
    fpush = 607
    def eye(u, f):
        if f < fpush: return catmull(E[:3], (f - f0) / (fpush - f0)) + handheld(f, 0.008, 8)
        return catmull(E[2:], (f - fpush) / (f1 - fpush)) + handheld(f, 0.003, 8)
    def tgt(u, f):
        if f < fpush: return catmull(T[:3], (f - f0) / (fpush - f0))
        return catmull(T[2:], (f - fpush) / (f1 - fpush))
    animate_camera(cam, f0, f1, eye, tgt, lens_fn=lambda u, f: 24 + 16 * smooth((f - fpush) / (f1 - fpush)))
    return cam

def police_cap(a):
    bpy.context.view_layer.update()
    hit = head_surface_point(a, offset_xy=(0, 0.0))
    if not hit: return
    p, n = hit
    m_cap = mat('cap', (0.03, 0.04, 0.09), 0.6); m_peak = mat('peak', (0.01, 0.01, 0.01), 0.2)
    m_badge = mat('badge', (0.85, 0.7, 0.25), 0.3, metal=1)
    hw = a.root.matrix_world
    up = (hw.to_3x3() @ (a.P('head_end') - a.P('head'))).normalized()
    F = (hw.to_3x3() @ a.face_dir()).normalized()
    root = empty(a.name + '_cap')
    Lx = F.cross(up).normalized()
    M = Matrix((Lx, -F, up)).transposed().to_4x4()
    root.matrix_world = Matrix.Translation(p - up * 0.075) @ M
    band = cyl(a.name + '_capband', 0.105, 0.075, (0, 0.0, 0), m_cap, seg=28); band.parent = root
    crown = cyl(a.name + '_capcrown', 0.12, 0.035, (0, 0.012, 0.075), m_cap, seg=28, r2=0.13); crown.parent = root
    crown.scale = (1, 1.08, 1)
    pk = sphere(a.name + '_peak', 0.11, (0, -0.075, 0.012), m_peak, seg=20, scale=(0.9, 0.55, 0.12)); pk.parent = root
    bd = cyl(a.name + '_badge', 0.018, 0.006, (0, -0.104, 0.05), m_badge, seg=12, rot=(math.pi / 2, 0, 0)); bd.parent = root
    bone_parent(root, a.arm, a.B('head'))

# ---------------------------------------------------------------- S8
def build_s8():
    f0, f1 = SHOTS['s8']
    room = sets.build_dorm('day', door_open=math.radians(82))
    world_color((0.01, 0.01, 0.012), 1)
    for k, x in enumerate((-3.5, 0.8, 3.2)):
        light(f'hallL{k}', 'AREA', (x, -1.0, 2.6), 70, (1.0, 0.95, 0.85), size=0.8)
    d0, d1 = sets.ROOM['door']
    y = -0.15
    sets.police_tape('tape1', (d0 - 0.06, y, 1.62), (d1 + 0.06, y, 0.95), sag=0.02)
    sets.police_tape('tape2', (d0 - 0.06, y - 0.01, 0.9), (d1 + 0.06, y - 0.01, 1.55), sag=0.02)
    sets.police_tape('tape3', (d0 - 0.06, y - 0.02, 1.2), (d1 + 0.06, y - 0.02, 1.25), sag=0.05)
    # tape ends fixed with small staples on the casing
    for (x, z) in ((d0 - 0.06, 1.62), (d1 + 0.06, 0.95), (d0 - 0.06, 0.9), (d1 + 0.06, 1.55), (d0 - 0.06, 1.2), (d1 + 0.06, 1.25)):
        box(f'tack{x}{z}', (0.012, 0.03, 0.03), (x, -0.135, z), mat('tack', (0.6, 0.6, 0.6), 0.3, metal=1))
    cam = camera('Cam', 26)
    E = [Vector((-0.9, -1.55, 1.45)), Vector((-0.1, -1.45, 1.4)), Vector((0.55, -1.25, 1.35))]
    T = [Vector((0.6, 0.0, 1.25)), Vector((0.8, 0.0, 1.25)), Vector((0.85, 0.2, 1.2))]
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, u) + handheld(f, 0.006, 9), lambda u, f: catmull(T, u))
    return cam

# ---------------------------------------------------------------- S9 exterior dawn
def build_s9():
    f0, f1 = SHOTS['s9']
    world_hdr(SKY_DAWN, 0.9, rot_z=2.4)
    objs = sets.build_exterior('dawn')
    light_windows(objs, lit_frac=0.08, his_lit=False)
    sets.remove_glass_at(objs, sets.HIS_WINDOW, radius=1.0)
    sun = light('dawn_sun', 'SUN', (0, 0, 20), 2.2, (1.0, 0.7, 0.45), rot=(math.radians(78), 0, math.radians(-35)))
    w = sets.HIS_WINDOW; ww, wh = sets.HIS_WIN_SIZE
    # dark room behind the open window
    box_mm('his_room_void', (w.x - 1.2, w.y + 0.15, w.z - 1.4), (w.x + 1.2, w.y + 2.5, w.z + 1.4), mat('void', (0.01, 0.01, 0.012), 1.0))
    # open casement sash hinged on the left edge, swung outward
    hinge = empty('sash_hinge', (w.x - ww / 2, w.y - 0.02, w.z - wh / 2))
    m_fr = mat('sash', (0.85, 0.84, 0.8), 0.5)
    for nm, a, b in (('l', (0, -0.02, 0), (0.05, 0.02, wh)), ('r', (ww - 0.05, -0.02, 0), (ww, 0.02, wh)), ('t', (0, -0.02, wh - 0.05), (ww, 0.02, wh)), ('b', (0, -0.02, 0), (ww, 0.02, 0.05))):
        box_mm('sash_' + nm, a, b, m_fr).parent = hinge
    gl = box_mm('sash_glass', (0.05, -0.004, 0.05), (ww - 0.05, 0.004, wh - 0.05), mat('glass2', (0.5, 0.55, 0.6), 0.05, alpha=0.25)); gl.parent = hinge
    hinge.rotation_euler.z = math.radians(-70)
    # curtain blowing out of the window
    bm = bmesh.new(); nx, nz = 14, 22
    vs = [[bm.verts.new((w.x - ww / 2 + 0.08 + (ww - 0.16) * i / nx, w.y + 0.12, w.z + wh / 2 - 0.06 - (wh * 0.95) * j / nz)) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    cur = mesh_obj('his_curtain', bm, mat('curtain_out', (0.85, 0.82, 0.74), 0.9), smooth=True)
    cur.modifiers.new('sol', 'SOLIDIFY').thickness = 0.006
    # shape keys: billowing out through the opening, animated
    cur.shape_key_add(name='Basis')
    base = [vv.co.copy() for vv in cur.data.vertices]
    top = max(c.z for c in base)
    for k in range(3):
        sk = cur.shape_key_add(name=f'blow{k}')
        for i, c in enumerate(base):
            d = (top - c.z) / wh                       # 0 at the rod, 1 at the hem
            out = (0.55 + 0.25 * k) * d ** 1.5
            wave = 0.06 * math.sin(c.x * 9 + k * 2.1 + d * 5)
            sk.data[i].co = c + Vector((0.12 * d * math.sin(k + d * 3), -(out + 0.12) * d - wave * d, 0.32 * d * d * (0.6 + 0.2 * k)))
    for f in range(f0, f1 + 1, 3):
        t = f / FPS
        vals = [0.5 + 0.5 * math.sin(t * 2.2 + k * 2.1) for k in range(3)]
        sm = sum(vals) or 1
        for k in range(3):
            kb = cur.data.shape_keys.key_blocks[f'blow{k}']; kb.value = vals[k] / sm; kb.keyframe_insert('value', frame=f)
    cam = camera('Cam', 30)
    E = [Vector((w.x + 0.8, -8.8, w.z + 0.3)), Vector((w.x + 1.6, -13.5, w.z - 0.9)), Vector((w.x + 2.4, -20.0, w.z - 2.8)), Vector((w.x + 3.0, -26.0, w.z - 4.2))]
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, u) + handheld(f, 0.015, 10), lambda u, f: Vector((w.x, w.y, w.z)).lerp(Vector((w.x + 2.0, w.y, w.z - 2.0)), smooth(u)),
                   lens_fn=lambda u, f: 34 - 10 * u)
    return cam

BUILDERS = {k: globals()['build_' + k] for k in SHOTS}

def build(shot):
    s = reset_scene()
    f0, f1 = SHOTS[shot]
    s.frame_start, s.frame_end = f0, f1
    cam = BUILDERS[shot]()
    s.camera = cam
    os.makedirs(os.path.join(REPO, 'build'), exist_ok=True)
    with open(os.path.join(REPO, 'build', f'events_{shot}.json'), 'w') as fh:
        json.dump(EVENTS, fh)
    check_all_kippot(f0, f1)
    return s

def check_all_kippot(f0, f1, step=6):
    """Scripted check of every kippah over the whole shot: rim on the hair (<= 5 mm), nothing through it."""
    import lib
    frames = list(range(f0, f1 + 1, step)) + [f1]
    bad = 0
    for k, a in lib.KIPPOT:
        gap, clr = lib.check_kippah(k, a, frames)
        ok = gap <= 0.005 and clr >= 0.0
        bad += not ok
        print(f'KIPPAH_CHECK {a.name}: rim gap {gap*1000:.1f} mm, min clearance {clr*1000:.1f} mm -> {"OK" if ok else "FAIL"}', flush=True)
    bpy.context.scene.frame_set(f0)
    return bad

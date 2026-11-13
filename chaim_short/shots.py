"""Per-shot scene setup. Every shot is built from scratch in its own Blender session
and keeps the global frame numbers of the final edit (24 fps)."""
import bpy, bmesh, math, random, json, os
from mathutils import Vector, Matrix, Quaternion
from lib import *
import sets

from shots_timing import SHOTS, TOTAL_FRAMES, POPUPS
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
    a.place(Vector(pos) + Vector((0, 0, a.hip_h - hip_drop + 0.012)), yaw, pitch)
    for s, sg, ff in (('L', 1, foot_fwd[0]), ('R', -1, foot_fwd[1])):
        ank = Vector(pos) + Lt * sg * stance + F * ff
        ank.z = Vector(pos).z + a.ankle_h[s] + 0.012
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
            dz = nxt[1].z - prev[1].z
            # going up a step: lift first, then move forward (toes clear the step nose)
            uh = smooth((u - 0.25) / 0.75) if dz > 0.05 else smooth(u)
            q = prev[1].lerp(nxt[1], uh)
            q.z = prev[1].z + dz * smooth(min(1.0, u * 2.2)) + lift * math.sin(math.pi * u) + (0.06 if dz > 0.05 else 0) * math.sin(math.pi * min(1.0, u * 1.2))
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
            ank = fp.copy(); ank.z += a.ankle_h[s] + 0.012   # sole thickness: rests on, not in, the floor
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
def tallit(a, name, neutral_frame, sway_frames=()):
    """White tallit with black stripes, FITTED to this man's body at the neutral pose:
    an upper part (neck to waist, moves with the chest) and a lower part (waist to thighs, moves with
    the hips). Each ring's radius per direction = body extent there + margin, so it never cuts into him."""
    bpy.context.scene.frame_set(neutral_frame); bpy.context.view_layer.update()
    a.sync(neutral_frame)
    dg = bpy.context.evaluated_depsgraph_get()
    ri = a.root.matrix_world.inverted()
    pts = []
    for o in a.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        pts += [ri @ (o.matrix_world @ vv.co) for vv in me.vertices]
        oe.to_mesh_clear()
    neck = a.P('neck'); hips = a.P('hips'); chest = a.P('chest')
    cx, cy = 0.0, chest.y
    nseg = 32
    def ring_r(z, dz, margin, a0, a1):
        rr = []
        for i in range(nseg + 1):
            ang = a0 + (a1 - a0) * i / nseg
            best = 0.0
            for p in pts:
                if abs(p.z - z) > dz or p.z > neck.z + 0.03: continue
                dx, dy = p.x - cx, p.y - cy
                pa = math.atan2(dx, dy)            # 0 = back (+y)
                if abs(((pa - ang + math.pi) % (2 * math.pi)) - math.pi) < math.radians(8):
                    best = max(best, math.hypot(dx, dy))
            rr.append(best)
        # fill empty sectors, smooth a little (radius never below the measured extent)
        for i in range(len(rr)):
            if rr[i] == 0.0: rr[i] = max(rr) * 0.7
        sm = [max(rr[max(0, i - 1):i + 2]) for i in range(len(rr))]
        return [x + margin for x in sm]
    m_t = tallit_mat()
    parts = []
    z_w = hips.z + 0.06
    for part, (ztop, zbot, margin, bone, a0, a1) in (('upper', (neck.z - 0.01, hips.z - 0.02, 0.024, 'chest', math.radians(-128), math.radians(128))),):
        nring = 7
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
        rows = []; prev = None
        for j in range(nring + 1):
            t = j / nring
            z = ztop + (zbot - ztop) * t
            rr = ring_r(z, 0.04, margin, a0, a1)
            if prev is not None:                    # cloth hangs: never narrower than the ring above (upper part)
                if part == 'upper': rr = [max(x, y_ * 0.97) for x, y_ in zip(rr, prev)]
            prev = rr
            row = []
            for i in range(nseg + 1):
                ang = a0 + (a1 - a0) * i / nseg
                row.append(bm.verts.new((cx + rr[i] * math.sin(ang), cy + rr[i] * math.cos(ang), z)))
            rows.append(row)
        vbase = 0.0 if part == 'upper' else 0.45
        for j in range(nring):
            for i in range(nseg):
                f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                for lp, (u, vv) in zip(f.loops, ((i / nseg, j / nring), ((i + 1) / nseg, j / nring), ((i + 1) / nseg, (j + 1) / nring), (i / nseg, (j + 1) / nring))):
                    lp[uvl].uv = (u, vv)
        corners = [rows[nring][0].co.copy(), rows[nring][nseg].co.copy()]
        for f_ in bm.faces:   # normals outward (away from the body) so the cloth thickness goes outward
            c_ = f_.calc_center_median()
            if f_.normal.dot(Vector((c_.x - cx, c_.y - cy, 0))) < 0: f_.normal_flip()
        o = mesh_obj(f'{name}_tallit_{part}', bm, m_t, smooth=True)
        sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.005; sol.offset = 1.0
        o.matrix_world = a.root.matrix_world @ o.matrix_world
        if part == 'upper':
            m_w = mat('tzitzit', (0.95, 0.95, 0.92), 0.8)
            for ci, cc in enumerate(corners):
                rad = Vector((cc.x - cx, cc.y - cy, 0)).normalized()
                p = a.root.matrix_world @ (cc + rad * 0.035)
                for kk in range(3):
                    tz = cyl(f'{name}_tallit_tz{ci}{kk}', 0.0025, 0.13, p + Vector((0.006 * kk, 0, -0.13)), m_w, seg=5)
                    parent_keep(tz, o)
        bone_parent(o, a.arm, a.B(bone))
        parts.append(o)
    refit_tallit(a, parts, cx, cy, sway_frames)
    return parts

def refit_tallit(a, parts, cx, cy, frames, margin=0.014):
    """Push every tallit vertex outward (from the body axis, in the part's own space) until it clears
    the body by `margin` in every sampled pose (the parts follow chest / hips bones)."""
    import numpy as np
    need = {o.name: np.zeros(len(o.data.vertices)) for o in parts}
    for f in frames:
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        W = []
        for o in a.meshes:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            mw = np.array(o.matrix_world)
            co = np.array([vv.co[:] for vv in me.vertices]); oe.to_mesh_clear()
            W.append(co @ mw[:3, :3].T + mw[:3, 3])
        W = np.concatenate(W)
        for o in parts:
            mi = np.array(o.matrix_world.inverted())
            P = W @ mi[:3, :3].T + mi[:3, 3]              # body points in the part's local space
            pr = np.hypot(P[:, 0] - cx, P[:, 1] - cy); pa = np.arctan2(P[:, 0] - cx, P[:, 1] - cy)
            V = np.array([vv.co[:] for vv in o.data.vertices])
            va = np.arctan2(V[:, 0] - cx, V[:, 1] - cy)
            for i in range(len(V)):
                m = (np.abs(P[:, 2] - V[i, 2]) < 0.03) & (np.abs((pa - va[i] + np.pi) % (2 * np.pi) - np.pi) < np.radians(7))
                if m.any(): need[o.name][i] = max(need[o.name][i], pr[m].max() + margin)
    for o in parts:
        for i, vv in enumerate(o.data.vertices):
            dx, dy = vv.co.x - cx, vv.co.y - cy
            r = math.hypot(dx, dy)
            if r < need[o.name][i] and r > 1e-6:
                k = need[o.name][i] / r
                vv.co.x = cx + dx * k; vv.co.y = cy + dy * k
        o.data.update()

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
        Bm = Matrix.Translation(book + Vector((0, 0, 0.012))) @ Matrix.Rotation(-0.6, 4, 'X')
        B3 = Bm.to_3x3()
        for s, sg in (('L', 1), ('R', -1)):
            # palm under each half of the open book (tilted toward him), fingers toward the spine, thumb on the page edge
            w3d = a.kind == 'w3d'   # Dave's hands are thicker: hold slightly lower, thumb looser
            wrist = Bm @ Vector((sg * (0.152 if w3d else 0.142), 0.0, -0.034 if w3d else -0.03))
            a.arm_ik(s, wrist, Vector((sg * 0.6, 0.3, -1)))
            a.hand(s, B3 @ Vector((-sg, 0, 0)), B3 @ Vector((0, 0, 1)))
            a.curl(s, 0.0, thumb=0.62 if w3d else 0.35)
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
    sb.matrix_world = a.root.matrix_world @ Matrix.Translation(book + Vector((0, 0, 0.012))) @ Matrix.Rotation(-0.6, 4, 'X')
    bone_parent(sb, a.arm, a.B('chest'))
    tallit(a, f'w{idx}', f0 - 5, sway_frames=[f0 - 5] + list(range(f0, f1 + 1, 4)))
    bpy.context.scene.frame_set(f0 - 5)
    kippah(a, col=(0.02, 0.02, 0.025) if rnd.random() < 0.7 else (0.9, 0.9, 0.9), frames=list(range(f0, f1 + 1, 2)))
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
                if os.environ.get('SHUL_MAX') and idx >= int(os.environ['SHUL_MAX']): continue   # quick tests only
                kind = 'dave' if (idx % 2 == 0) else 'man'
                pos = Vector((side * x + rnd.uniform(-0.04, 0.04), y + 0.24, 0.0))
                yaw = math.pi + rnd.uniform(-0.12, 0.12)   # facing +y (the aron)
                actors.append(shul_man(idx, kind, pos, yaw, rnd.uniform(0, 6.28), f0, f1, rnd))
                idx += 1
    # the empty seat: an open siddur left on the bench, tallit bag on the ledge
    ey = sets.SHUL_ROWS[sets.EMPTY_SEAT[0]]; ex = sets.SHUL_SEATS_R[sets.EMPTY_SEAT[1]]
    sb = siddur('empty_siddur'); sb.location = (ex, ey - 0.22, 0.47)  # left on the empty bench
    cam = camera('Cam', 20)
    # rush down the aisle, then swing right onto the gap in row 4 (his place, empty)
    gap = Vector((ex, ey + 0.24, 0.0))
    P0 = Vector((0.35, -2.8, 1.72)); P1 = Vector((0.42, 1.6, 1.66)); P2 = Vector((0.3, ey - 0.1, 1.6)); P3 = Vector((0.3, ey + 0.24, 1.58))
    T_far = Vector((1.6, 12.0, 1.35)); T_end = Vector((ex + 1.3, ey + 0.26, 0.8))
    def eye(u, f):
        if u < 0.74: p = catmull([P0, P1, P2], ease_out(u / 0.74) * 0.999)
        else: p = P2.lerp(P3, smooth((u - 0.74) / 0.26))
        return p + handheld(f, 0.01, 1)
    def tgt(u, f):
        return T_far.lerp(T_end, smooth((u - 0.5) / 0.42))
    animate_camera(cam, f0, f1, eye, tgt, lens_fn=lambda u, f: 16 + 8 * smooth((u - 0.5) / 0.5))
    return cam

# ---------------------------------------------------------------- dorm helpers
def stair_plant(i, side):
    xa, xb = sets.stair_x(i)
    y = (sets.STAIR['y0'] + sets.STAIR['y1']) / 2 + (0.1 if side == 'L' else -0.1)
    return Vector(((xa + xb) / 2 - 0.07, y, sets.stair_top_z(i)))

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
        return math.radians(70) * smooth((f - (f1 - 11)) / 16.0)   # swings open smoothly under his hand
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
    EVENTS.setdefault('creak', []).append(f1 - 10)

BODY_Y = 2.55
LIE = dict(hx=1.80, ax=2.36, az=0.092, kx=1.95, kz=0.63)
CANDLE_POS = (1.3, 2.04, 0.0)
STAIN_POS = (1.0, 2.6, 0.0015)

def boy_lying(a, head_pos, bed_top):
    """Feet on the bed, body sloping down, head on the floor, face turned away (+y side)."""
    a.reset()
    U = Vector((-1, 0, -0.07)).normalized()
    Fc = Vector((0, -0.25, 1)); Fc = (Fc - U * Fc.dot(U)).normalized()
    L = U.cross(Fc)
    q = Matrix((L, -Fc, U)).transposed().to_quaternion()
    a.rot('hips', q)
    hips = Vector((LIE['hx'], BODY_Y, 0.16))
    a.move('hips', hips - a.P('hips'))
    a.bend('spine', -0.05, Vector((0, 1, 0)))
    for s, dy in (('L', 0.1), ('R', -0.1)):
        ank = Vector((LIE['ax'], BODY_Y + dy * 1.4, bed_top + LIE['az']))
        # thigh rises steeply to a knee just outside the bed edge, calf lies over the mattress to the heel
        knee = Vector((LIE['kx'], BODY_Y + dy * 1.25, LIE['kz']))
        a.aim(s + 'thigh', s + 'shin', knee - a.P(s + 'thigh'))
        a.aim(s + 'shin', s + 'foot', ank - a.P(s + 'shin'))
        a.aim(s + 'foot', s + 'toe', Vector((0.25, dy * 2, 1)))
    for s, dy in (('L', 1), ('R', -1)):
        sh = a.P(s + 'arm')
        wrist = Vector((sh.x + 0.38, sh.y + dy * (0.05 if dy > 0 else 0.2), 0.05))
        a.arm_ik(s, wrist, Vector((0, dy, -0.4)))
        a.hand(s, Vector((1, dy * 0.3, 0)), Vector((0, 0, -1)))
        a.curl(s, 0.45, thumb=0.3)
    a.look(Vector((-0.15, 1.0, 0.12)), w_neck=0.5)

def drape(name, region, targets, m, res=0.035, lift=0.018, hang=None, floor=0.0, smooth_it=2, avoid=None):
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
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 1.0   # thickness goes upward
    # correction: lift any part of the cloth that still intersects what it lies on, until nothing crosses
    from mathutils.bvhtree import BVHTree
    for it in range(40):
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        cb = BVHTree.FromPolygons([o.matrix_world @ vv.co for vv in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
        lift_idx = set()
        for t in (avoid if avoid is not None else targets):
            te = t.evaluated_get(dg); tm = te.to_mesh()
            tb = BVHTree.FromPolygons([t.matrix_world @ vv.co for vv in tm.vertices], [tuple(p.vertices) for p in tm.polygons]); te.to_mesh_clear()
            for a_, b_ in cb.overlap(tb):
                lift_idx.update(o.data.polygons[a_].vertices)
        if not lift_idx: break
        for i in lift_idx: o.data.vertices[i].co.z += 0.004
        # cloth tents smoothly over what pushed it up (raise-only smoothing: cannot create new intersections)
        W_ = nx + 1
        zs = [vv.co.z for vv in o.data.vertices]
        for _ in range(3):
            z2 = zs[:]
            for j in range(1, ny):
                for i in range(1, nx):
                    k_ = j * W_ + i
                    avg = (zs[k_ - 1] + zs[k_ + 1] + zs[k_ - W_] + zs[k_ + W_]) / 4
                    z2[k_] = max(zs[k_], 0.5 * zs[k_] + 0.5 * avg)
            zs = z2
        for k_, vv in enumerate(o.data.vertices): vv.co.z = zs[k_]
        o.data.update()
    return o

def bedding(room, with_blanket=True):
    top = room['bed_top']
    m_sheet = mat('sheet', (0.5, 0.55, 0.62), 0.9)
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
    if kind == 'day_bright':  # s2-s4: bright morning room (matches the doorway in s2)
        world_color((0.02, 0.02, 0.025), 1)
        wg = light('window_glow', 'AREA', (1.3, 3.25, 1.6), 260, (0.95, 0.95, 1.0), size=1.2)
        wg.rotation_euler = (math.radians(-90), 0, 0)
        light('room_fill', 'AREA', (1.5, 1.7, 2.62), 190, (1.0, 0.95, 0.88), size=2.0)
        hl = light('hall_spill', 'SPOT', (0.8, -1.3, 2.3), 150, (1.0, 0.9, 0.75), spot=math.radians(70), blend=0.6, size=0.3)
        aim_obj(hl, (1.6, 2.2, 0.0))
        return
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
    # the room behind the door: same dim morning light and contents as the next shot (no black hole)
    # bright morning room behind the door
    wg = light('window_glow', 'AREA', (1.3, 3.25, 1.6), 450, (0.95, 0.95, 1.0), size=1.2)
    wg.rotation_euler = (math.radians(-90), 0, 0)
    light('room_fill', 'AREA', (1.5, 1.7, 2.62), 380, (1.0, 0.95, 0.88), size=2.0)
    light('room_fill2', 'POINT', (0.8, 1.2, 1.8), 60, (1.0, 0.95, 0.88), size=0.8)
    bedding(room)
    room_body(room)
    stain('stain', STAIN_POS, r=0.15)
    sets.candle('candle', CANDLE_POS)
    sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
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
    dorm_lights('day_bright')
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
            wrist = ch + Fw * (0.14 + 0.03 * smooth(u * 3)) + Lw * sg * 0.2 + Vector((0, 0, -0.24 + 0.04 * smooth(u * 3)))
            cn.arm_ik(s, wrist, Vector((sg * 0.5, 0.2, -1)) if False else (Lw * sg + Vector((0, 0, -1))))
            cn.hand(s, Fw * 0.5 + Vector((0, 0, 1)), Fw)
            cn.curl(s, 0.35, thumb=0.25)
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
    # push in on his face, then swing past him into the room (look DIRECTION is blended, never the aim point)
    E = [Vector((1.18, 1.3, 1.6)), Vector((1.02, 0.82, 1.68)), Vector((1.3, 0.9, 1.6)), Vector((1.72, 1.3, 1.35))]
    def eye(u, f): return catmull(E, u) + handheld(f, 0.006, 3)
    face = head + Vector((0, 0, 0.05))
    room_dirs = [Vector((2.3, 2.9, 1.15)), Vector((2.1, 2.6, 0.45)), Vector((1.9, 2.6, 0.3))]
    def tgt(u, f):
        e = eye(u, f)
        d_face = (face - e).normalized()
        d_room = (room_dirs[0] - e).normalized().lerp((room_dirs[1] - e).normalized(), smooth((u - 0.62) / 0.2))
        d_room = d_room.lerp((room_dirs[2] - e).normalized(), smooth((u - 0.82) / 0.18))
        w = smooth((u - 0.34) / 0.3)
        d = d_face.slerp(d_room.normalized(), w) if hasattr(d_face, 'slerp') else d_face.lerp(d_room, w)
        return e + d.normalized() * 1.5
    animate_camera(cam, f0, f1, eye, tgt, lens_fn=lambda u, f: 30 + 6 * smooth(u / 0.3) - 14 * smooth((u - 0.35) / 0.45))
    return cam

# ---------------------------------------------------------------- S4
def build_s4():
    f0, f1 = SHOTS['s4']
    room = sets.build_dorm('day', door_open=math.radians(82))
    dorm_lights('day_bright')
    bedding(room)
    body = room_body(room)
    stain('stain', STAIN_POS, r=0.15)
    c, fl, lt = sets.candle('candle', CANDLE_POS)
    sets.flicker(lt, fl, f0, f1, 3.0, seed=2)
    sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
    cam = camera('Cam', 26)
    E = [Vector((1.95, 1.2, 1.55)), Vector((1.8, 1.32, 1.2)), Vector((1.62, 1.42, 0.85)), Vector((1.45, 1.5, 0.62))]
    T = [Vector((2.55, BODY_Y, 0.55)), Vector((2.05, BODY_Y, 0.35)), Vector((1.6, BODY_Y, 0.15)), Vector((1.2, BODY_Y + 0.05, 0.08))]
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, 0.04 + 0.96 * u) + handheld(f, 0.004, 4), lambda u, f: catmull(T, 0.04 + 0.96 * u))
    return cam

# ---------------------------------------------------------------- S5a (flashback)
def sit(a, chair_xy, seat_z, yaw, lean=0.25, feet_fwd=0.45, feet_x=0.0, lift=0.0):
    a.reset()
    F, Lt = fwd(yaw), left(yaw)
    hips = Vector((chair_xy[0], chair_xy[1], seat_z)) + F * 0.0
    hips.z = seat_z + (a.hip_h - a.P('Lthigh').z) + 0.145 + lift
    a.place(hips, yaw, lean)
    for s, sg in (('L', 1), ('R', -1)):
        ank = hips + F * feet_fwd + Lt * (sg * 0.12 + feet_x)
        ank.z = a.ankle_h[s] + 0.012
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
    board = box('shtender_board', (0.44, 0.3, 0.015), (cx, cy - 0.04, tt + 0.02 + 0.15 * math.sin(slope) + 0.01), m_w, rot=(-slope, 0, 0))
    back = box_mm('shtender_back', (cx - 0.2, cy + 0.04, tt + 0.02), (cx + 0.2, cy + 0.06, tt + 0.16), m_w)
    lip = box_mm('shtender_lip', (cx - 0.22, cy - 0.19, tt), (cx + 0.22, cy - 0.16, tt + 0.05), m_w)
    bpy.context.view_layer.update()
    # gemara lies on the slanted board, facing Chaim (south side)
    g = sets.gemara('gemara', (0, 0, 0), scale=0.75)
    g.matrix_world = Matrix.Translation(board.matrix_world @ Vector((0, 0, 0.0075))) @ Matrix.Rotation(-slope, 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z')
    bpy.context.view_layer.update()
    gm = g.matrix_world
    # people
    ch = make_boy('chaim', pajamas=False)
    pt = make_man('partner', 'partner', height=1.7)
    seats = []
    for c in room['chairs']:
        mn, mx = bbox_world(c)
        seats.append(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, sets._top_z_at(c, Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)))))
    def hand_flat(a_, s_, p, fdir, curl=0.12):
        """Hand resting palm-down on the tabletop at p; elbow swung outward (stays above the table)."""
        fdir = Vector(fdir).normalized()
        sg = 1 if s_ == 'L' else -1
        Lw = left(math.pi if a_ is ch else 0.0)
        wrist = p - fdir * 0.05 + Vector((0, 0, 0.037))
        a_.arm_ik(s_, wrist, Lw * sg + Vector((0, 0, 0.25)))
        a_.hand(s_, fdir + Vector((0, 0, 0.1)), Vector((0, 0, -1)))   # fingers level, tips just on the wood
        a_.curl(s_, 0.0, thumb=-0.25)
    bn = (gm.to_3x3() @ Vector((0, 0, 1))).normalized()
    tip = gm @ Vector((0.06, 0.1, 0.0)) + bn * 0.06          # fingertip hovers just above the text
    point_dir = Vector((0, -0.8, -0.6)).normalized()
    front = sets.TABLE['cy'] - sets.TABLE['d'] / 2              # Chaim's table edge
    back_e = sets.TABLE['cy'] + sets.TABLE['d'] / 2             # partner's table edge
    for f in range(f0, f1 + 1, 2):
        ph = 2 * math.pi * f / (FPS * 1.1)
        # Chaim: leaning in toward the Gemara, both hands resting flat on the table either side of the stand
        sit(ch, seats[0][:2], seats[0][2], math.pi, lean=0.13 + 0.04 * math.sin(ph), feet_fwd=0.36, feet_x=-0.07)
        hand_flat(ch, 'L', Vector((cx - 0.335, front + 0.14, tt)), (0.2, 1, 0))
        hand_flat(ch, 'R', Vector((cx + 0.335, front + 0.14, tt)), (-0.2, 1, 0))
        ch.look(Vector((0, 1, -0.8)))
        ch.commit(f)
        # partner (facing -y): pointing at the text from above, left hand flat on the table
        sit(pt, seats[1][:2], seats[1][2], 0.0, lean=0.13 + 0.04 * math.sin(ph + 2), feet_fwd=0.36, feet_x=-0.07, lift=0.025)
        wrist = tip - point_dir * 0.175 + Vector((0, 0, 0.0))
        pt.arm_ik('R', wrist, Vector((-0.7, 0.3, -1)))
        pt.hand('R', point_dir, Vector((0, -0.2, -1)).cross(point_dir).cross(point_dir) * -1)
        pt.curl('R', [0.05, 1.5, 1.5, 1.5], thumb=0.9)
        hand_flat(pt, 'L', Vector((cx + 0.33, back_e - 0.12, tt)), (0.2, -1, 0))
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
    world_hdr(SKY_NIGHT, 0.22, rot_z=1.0)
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
        # one group per window pane: faces connected through shared vertices
        groups = {}; seen = set(); gid = 0
        for f in bm.faces:
            if f.index in seen: continue
            st = [f]; seen.add(f.index); comp = []
            while st:
                x = st.pop(); comp.append(x)
                for vv in x.verts:
                    for g in vv.link_faces:
                        if g.index not in seen: seen.add(g.index); st.append(g)
            groups[gid] = comp; gid += 1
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
        hips = Vector((2.5, 2.25, top + 0.12))
        ch.move('hips', hips - ch.P('hips'))
        for s, dx in (('L', -0.1), ('R', 0.1)):
            ch.ik2(s + 'thigh', s + 'shin', s + 'foot', Vector((2.5 + dx, 1.56, top + 0.058)), Vector((dx, 0.2, 1)))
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
    # pillow fitted under the head: its top meets the back of his head (no sinking in, no gap)
    dg = bpy.context.evaluated_depsgraph_get(); hz = 1e9
    for o in ch.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for vv in me.vertices:
            w = o.matrix_world @ vv.co
            if w.y > sets.BED['y1'] - 0.5 and abs(w.x - 2.5) < 0.25: hz = min(hz, w.z)
        oe.to_mesh_clear()
    pmn, pmx = bbox_world(pil)
    want = max(top + 0.04, hz - 0.001)
    pil.scale.z *= (want - pmn.z) / (pmx.z - pmn.z)
    pil.location.z += pmn.z - bbox_world(pil)[0].z
    bpy.context.view_layer.update()
    # blanket draped over him (chest down), hanging over the bed's open side
    blank = drape('blanket', (sets.BED['x0'] + 0.02, sets.BED['y0'] + 0.14, sets.BED['x1'] - 0.03, 2.62), [ch.meshes[i] for i in range(len(ch.meshes))] + [room['bed']], mat('blanket', (0.2, 0.24, 0.33), 0.95), lift=0.012, floor=top, res=0.015, avoid=list(ch.meshes))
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
    fd0, fd1 = f0 + 34, f0 + 52
    for f in range(f0, f1 + 1, 2):
        door.rotation_euler.z = math.radians(75) * smooth((f - fd0) / (fd1 - fd0)); door.keyframe_insert('rotation_euler', frame=f)
    EVENTS.setdefault('creak_slow', []).append(fd0)
    k = make_dave('figure', 'black', height=1.82)
    for f in range(f0, f1 + 1, 2):
        u = smooth((f - (fd0 + 6)) / 18.0)
        stand(k, (0.8, -0.55 + 0.4 * u, 0), math.pi, stance=0.12, foot_fwd=(0.05 * u, -0.03))
        arms_hang(k, math.pi, curl=0.5)
        k.commit(f)
    k.finalize()
    hall = light('hall_back', 'SPOT', (0.85, -1.75, 1.95), 0, (1.0, 0.88, 0.7), spot=math.radians(60), blend=0.4, size=0.05)
    aim_obj(hall, (2.3, 2.2, 0.55))
    for f, e in ((fd0 - 2, 0), (fd0 + 4, 60), (fd1 - 4, 900)):
        hall.data.energy = e; hall.data.keyframe_insert('energy', frame=f)
    light('hall_glow', 'AREA', (0.8, -1.2, 2.6), 0, (1.0, 0.9, 0.75), size=1.0)
    EVENTS['black'] = 478
    cam = camera('Cam', 30)
    clock_p = Vector(sets.CLOCK) + Vector((0, -0.05, 0))
    face_p = Vector((2.45, 3.0, 0.72))
    door_p = Vector((0.8, 0.0, 1.05))
    E = [Vector((1.7, 1.45, 1.75)), Vector((1.62, 1.25, 1.62)), Vector((1.55, 1.12, 1.55))]
    def tgt(u, f):
        a1 = smooth((f - (f0 + 26)) / 16.0)      # clock -> Chaim asleep (and the light reaching his bed)
        a2 = smooth((f - (f0 + 43)) / 13.0)      # -> the doorway and the silhouette
        return clock_p.lerp(face_p, a1).lerp(door_p, a2)
    animate_camera(cam, f0, f1, lambda u, f: catmull(E, min(1.0, (f - f0) / 67.0)) + handheld(f, 0.006, 7), tgt,
                   lens_fn=lambda u, f: 34 - 10 * smooth((f - (f0 + 44)) / 22.0))
    return cam

# ---------------------------------------------------------------- S7
FL_CURL, FL_THUMB, FL_PALM = 1.2, 0.75, 0.037

def flashlight(a, s, name):
    """Flashlight gripped in hand s: barrel across the palm, fingers wrapped around it."""
    m_b = mat('flashlight', (0.03, 0.03, 0.035), 0.35, metal=0.6)
    bpy.context.view_layer.update()
    hw = a.root.matrix_world
    h = a.P(s + 'hand'); mid = a.P(s + 'middle1'); idx = a.P(s + 'index1'); pk = a.P(s + 'pinky1')
    palm = a.cur_palm(s)
    fdir = (mid - h).normalized()
    axis = (idx - pk).normalized()          # barrel points out of the thumb/index side (= beam direction)
    c = h + fdir * 0.075 + palm * (FL_PALM + (0.007 if a.kind == 'man' else 0.0))
    root = empty(name)
    q = Vector((0, 0, 1)).rotation_difference(hw.to_3x3() @ axis)
    root.matrix_world = Matrix.Translation(hw @ c) @ q.to_matrix().to_4x4()
    body = cyl(name + '_body', 0.017, 0.2, (0, 0, -0.06), m_b, seg=16); body.parent = root
    head = cyl(name + '_head', 0.027, 0.05, (0, 0, 0.14), m_b, seg=16, r2=0.027); head.parent = root
    lens = cyl(name + '_lens', 0.022, 0.002, (0, 0, 0.19), emission_mat('fl_lens', (1, 0.97, 0.9), 40), seg=16); lens.parent = root
    sp = light(name + '_spot', 'SPOT', (0, 0, 0.2), 120, (1.0, 0.97, 0.9), spot=math.radians(28), blend=0.35, size=0.01)
    sp.parent = root; sp.rotation_euler = (math.pi, 0, 0)   # spot looks down its -z: flip to +z
    # visible beam (soft cone)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=0.022, radius2=0.3, depth=1.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.5 + 0.19))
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
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, 0.96, 0.88, 1); em.inputs[1].default_value = 0.35
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    gc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(gc.outputs['Generated'], sep.inputs[0])
    fade0 = nt.nodes.new('ShaderNodeMath'); fade0.operation = 'SUBTRACT'; fade0.inputs[0].default_value = 1.0
    nt.links.new(sep.outputs[2], fade0.inputs[1])
    fade = nt.nodes.new('ShaderNodeMath'); fade.operation = 'POWER'; fade.inputs[1].default_value = 2.0
    nt.links.new(fade0.outputs[0], fade.inputs[0])
    fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    nt.links.new(inv.outputs[0], fac.inputs[0]); nt.links.new(fade.outputs[0], fac.inputs[1])
    sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 0.07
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
    sheet = drape('sheet_cover', (0.72, BODY_Y - 0.36, 2.75, BODY_Y + 0.42), body.meshes + [room['bed']], mat('cover_sheet', (0.86, 0.86, 0.84), 0.9), lift=0.02, smooth_it=4, avoid=list(body.meshes))
    c, fl, lt = sets.candle('candle', CANDLE_POS)
    sets.flicker(lt, fl, f0, f1, 3.0, seed=3)
    sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
    # two officers with flashlights
    p1 = make_dave('cop1', 'police', height=1.82)
    p2 = make_man('cop2', 'police', height=1.8)
    for a, pos, yaw, tgt_fn in ((p1, (1.05, 1.05, 0), math.pi * 0.78, lambda f: Vector((0.45 + 0.3 * math.sin(f * 0.05), 2.1, 0.8))),
                                (p2, (1.92, 1.08, 0), math.pi * 1.16, lambda f: Vector((2.4 + 0.35 * math.sin(f * 0.04 + 1), 2.6, 0.4)))):
        for f in range(f0, f1 + 1, 2):
            stand(a, pos, yaw, stance=0.13, pitch=0.08)
            Fw, Lw = fwd(yaw), left(yaw)
            t = tgt_fn(f) - a.root.matrix_world.translation   # root is identity: world == char space
            sh = a.P('Rarm')
            d = (tgt_fn(f) - sh).normalized()
            wrist = sh + d * 0.46 + Lw * 0.06 + Vector((0, 0, -0.05))
            a.arm_ik('R', wrist, Vector((0, 0, -1)) - Lw * 0.5)
            # grip: barrel (index->pinky axis) along the beam direction, fingers wrapped round it
            fd = d.cross(Lw).normalized()
            a.hand('R', fd, -Lw)
            a.curl('R', FL_CURL - (0.08 if a.kind == 'man' else -0.05), thumb=(-0.25 if a.kind == 'man' else FL_THUMB))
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
    cam = camera('Cam', 18)
    cand = Vector(CANDLE_POS) + Vector((0, 0, 0.2))
    E = [Vector((1.42, 0.12, 1.75)), Vector((1.42, 0.45, 1.45)), Vector((1.41, 0.8, 0.75)), Vector((1.38, 1.5, 0.5)), Vector((1.36, 1.84, 0.3))]
    T = [Vector((1.4, 1.6, 1.05)), Vector((1.45, 2.2, 0.75)), Vector((1.37, 2.2, 0.3)), cand, cand]
    fpush = 607
    def eye(u, f):
        if f < fpush: return catmull(E[:3], (f - f0) / (fpush - f0)) + handheld(f, 0.008, 8)
        return catmull(E[2:], (f - fpush) / (f1 - fpush)) + handheld(f, 0.003, 8)
    def tgt(u, f):
        if f < fpush: return catmull(T[:3], (f - f0) / (fpush - f0))
        return catmull(T[2:], (f - fpush) / (f1 - fpush))
    animate_camera(cam, f0, f1, eye, tgt, lens_fn=lambda u, f: 18 + 22 * smooth((f - fpush) / (f1 - fpush)))
    return cam

def police_cap(a):
    """Peaked police cap sized from the actual head + hair: every hair/head point above the band's
    lower edge lies inside the cap (nothing pokes through) and the band touches the head where it is
    widest (not floating). Parented to the head bone."""
    a.sync(bpy.context.scene.frame_current)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    hw = a.root.matrix_world
    up = (hw.to_3x3() @ (a.P('head_end') - a.P('head'))).normalized()
    F = (hw.to_3x3() @ a.face_dir()).normalized()
    Lx = F.cross(up).normalized(); F = up.cross(Lx).normalized()
    R = Matrix((Lx, -F, up)).transposed()           # local: x = left, y = back, z = up
    top = hw @ a.P('head_end')
    pts = []
    for o in a.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for vv in me.vertices:
            q = R.transposed() @ ((o.matrix_world @ vv.co) - top)
            if q.z > -0.16 and Vector((q.x, q.y)).length < 0.2: pts.append(q)
        oe.to_mesh_clear()
    zmax = max(q.z for q in pts)
    zb = zmax - 0.085                                # band lower edge, ~8.5 cm below the crown
    ring = [q for q in pts if q.z >= zb]
    cx = (max(q.x for q in ring) + min(q.x for q in ring)) / 2
    cy = (max(q.y for q in ring) + min(q.y for q in ring)) / 2
    ex = max(abs(q.x - cx) for q in ring); ey = max(abs(q.y - cy) for q in ring)
    k = max(math.sqrt(((q.x - cx) / ex) ** 2 + ((q.y - cy) / ey) ** 2) for q in ring)
    ex, ey = ex * k + 0.004, ey * k + 0.004
    m_cap = mat('cap', (0.03, 0.04, 0.09), 0.6); m_peak = mat('peak', (0.01, 0.01, 0.01), 0.2)
    m_badge = mat('badge', (0.85, 0.7, 0.25), 0.3, metal=1)
    root = empty(a.name + '_cap')
    root.matrix_world = Matrix.Translation(top) @ R.to_4x4() @ Matrix.Translation((cx, cy, zb))
    hb = zmax - zb + 0.012
    bmb = bmesh.new()   # open band (no bottom disc cutting through the head)
    bmesh.ops.create_cone(bmb, cap_ends=False, segments=32, radius1=1.0, radius2=1.0, depth=hb)
    bmesh.ops.translate(bmb, verts=bmb.verts, vec=(0, 0, hb / 2))
    band = mesh_obj(a.name + '_capband', bmb, m_cap, smooth=True); band.parent = root
    band.modifiers.new('sol', 'SOLIDIFY').thickness = 0.004
    band.scale = (ex, ey, 1)
    crown = cyl(a.name + '_capcrown', 1.0, 0.03, (0, 0.01, hb), m_cap, seg=32, r2=1.12); crown.parent = root
    crown.scale = (ex * 1.08, ey * 1.12, 1)
    pk = sphere(a.name + '_cappeak', 1.0, (0, -ey - 0.062, 0.014), m_peak, seg=20, scale=(ex * 0.92, 0.06, 0.011)); pk.parent = root
    bd = cyl(a.name + '_capbadge', 0.017, 0.005, (0, -ey - 0.002, hb * 0.6), m_badge, seg=12, rot=(math.pi / 2, 0, 0)); bd.parent = root
    bone_parent(root, a.arm, a.B('head'))
    for c in root.children: bone_parent(c, a.arm, a.B('head'))
    return root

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
    world_hdr(SKY_DAWN, 0.55, rot_z=2.4)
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

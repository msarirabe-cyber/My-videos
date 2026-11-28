"""Writing grip on the guard's RIGHT hand (UPDATES 2026-11-27 grip guide: pen between thumb and index,
resting on the middle finger, ring + pinky curled; skin touches the pen 0-3 mm, never inside).
- pose_fingers(rig, curls): curl finger bones toward the palm (pose-bone layer, fixed while holding)
- fit_pen(rig, pen): place the pen against the posed fingers by optimisation on the skinned mesh,
  then tighten each contact finger until its gap is 0.3-2 mm. Returns the pen matrix relative to
  the RightHand bone (the ONE fixed offset used while held) and the contact report."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
PEN_R = 0.0045
SIDE = 'Right'
SD = 'R'
FN = lambda finger, k: f'{finger.lower()}{k}.{SD}'
HAND = 'hand.' + SD
# degrees toward the palm per joint (1, 2, 3); thumb: (opposition, mcp, ip)
WRITE = {'Thumb': (20, 18, 22), 'Index': (30, 32, 14), 'Middle': (42, 48, 30), 'Ring': (68, 82, 55), 'Pinky': (72, 85, 55)}


def _palm(rig):
    """world: palm normal (out of the palm), finger direction"""
    P = lambda n: rig.matrix_world @ rig.pose.bones[n].head
    h, i1, p1, m1 = P(HAND), P(FN('Index', 1)), P(FN('Pinky', 1)), P(FN('Middle', 1))
    f = (m1 - h).normalized()
    s = (i1 - p1)
    n = s.cross(f).normalized() if SIDE == 'Right' else f.cross(s).normalized()   # out of the PALM
    return n, f, s.normalized()


def pose_fingers(rig, curls=WRITE):
    """sets pose rotations of the finger bones (quaternions, local) from curl degrees"""
    bpy.context.view_layer.update()
    n, f, s = _palm(rig)
    mw = rig.matrix_world.to_3x3().normalized()
    for fname, angs in curls.items():
        for k in (1, 2, 3):
            pb = rig.pose.bones.get(FN(fname, k))
            if pb is None: continue
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
            bpy.context.view_layer.update()
            d = (rig.matrix_world @ pb.tail - rig.matrix_world @ pb.head).normalized()
            if fname == 'Thumb':
                # thumb flexes across the palm toward the index/middle; axis ~ finger dir x palm normal mixed
                ax = (n.cross(d) * 0.6 + f * 0.4 * (1 if SIDE == 'Right' else -1)).normalized()   # thumb flexes across the palm
            else:
                ax = d.cross(n).normalized()
            ang = math.radians(angs[k - 1])
            Rw = Matrix.Rotation(ang, 3, ax)
            if k == 1 and len(angs) > 3 and angs[3]:
                Rw = Matrix.Rotation(math.radians(angs[3]), 3, n) @ Rw     # sideways spread about the palm normal
            # world -> bone local: local delta = B^-1 Rw B, B = world rest/pose orientation of the bone
            B = (mw @ pb.matrix.to_3x3()).normalized()
            q = (B.inverted() @ Rw @ B).to_quaternion()
            pb.rotation_quaternion = q
            bpy.context.view_layer.update()


def hand_points(rig, body):
    """evaluated (render-level) skin points of the right hand + labels"""
    dg = bpy.context.evaluated_depsgraph_get()
    e = body.evaluated_get(dg); me = e.to_mesh()
    co = np.array([e.matrix_world @ v.co for v in me.vertices])
    e.to_mesh_clear()
    return co


def hand_vertex_mask(body, co):
    """which (evaluated) verts belong to the right hand + per-finger labels by nearest bone segment"""
    return None


def _seg_d(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t


def fit_pen(rig, body, pen_len=0.133, verbose=True):
    from scipy.optimize import minimize
    bpy.context.view_layer.update()
    W = lambda n: np.array(rig.matrix_world @ rig.pose.bones[n].head)
    Wt = lambda n: np.array(rig.matrix_world @ rig.pose.bones[n].tail)
    co = hand_points(rig, body)
    hand_c = W(HAND)
    near = co[np.linalg.norm(co - hand_c, axis=1) < 0.25]
    # finger tip regions: verts near the distal bone
    def region(fname, k=3, r=0.013):
        a, b = W(FN(fname, k)), Wt(FN(fname, k))
        d, t = _seg_d(near, a, b)
        return near[(d < r) & (t > 0.15)]
    thumb, index, middle = region('Thumb'), region('Index'), region('Middle')
    pinch = (Wt(FN('Thumb', 3)) + Wt(FN('Index', 3))) / 2
    web = (W(FN('Index', 1)) * 0.6 + W(FN('Thumb', 2)) * 0.4)
    n, f, s = [np.array(v) for v in _palm(rig)]
    web = web - n * 0.02          # pen rests over the back of the web, not in the palm
    d0 = web - pinch; d0 /= np.linalg.norm(d0)
    u = np.cross(d0, n); u /= np.linalg.norm(u); v = np.cross(d0, u)

    def line(x):
        c = pinch + u * x[0] + v * x[1]
        d = d0 + u * x[2] + v * x[3]; d /= np.linalg.norm(d)
        return c, d

    def dist(P, c, d):
        w = P - c; t = w @ d
        return np.linalg.norm(w - t[:, None] * d, axis=1), t

    def cost(x):
        c, d = line(x)
        out = 0
        for R, want in ((thumb, 0.0008), (index, 0.0008), (middle, 0.0012)):
            dd, _ = dist(R, c, d); out += ((dd.min() - PEN_R - want) * 1000) ** 2
        da, t = dist(near, c, d)
        on = (t > -0.03) & (t < 0.11)
        pen_in = np.clip(PEN_R + 0.0003 - da[on], 0, None)
        out += (pen_in * 1000).sum() * 40
        out += (np.linalg.norm(x[2:]) * 10) ** 2 * 0.5
        return out
    best = None
    for x0 in ([0, 0, 0, 0], [0.004, 0, 0, 0], [0, 0.004, 0, 0], [-0.004, -0.004, 0, 0]):
        r = minimize(cost, np.array(x0, float), method='Nelder-Mead', options=dict(maxiter=4000, xatol=1e-6, fatol=1e-6))
        if best is None or r.fun < best.fun: best = r
    c, d = line(best.x)
    rep = {}
    for nm, R in (('thumb', thumb), ('index', index), ('middle', middle)):
        dd, _ = dist(R, c, d); rep[nm] = round((dd.min() - PEN_R) * 1000, 2)
    da, t = dist(near, c, d); on = (t > -0.03) & (t < 0.11)
    rep['deepest_mm'] = round(float(max(0, (PEN_R - da[on]).max())) * 1000, 2)
    # pen object: local +Z from tip (0) to button; the tip sits 22 mm beyond the pinch, toward the paper
    tip = c - d * 0.022
    zax = Vector(d); xax = Vector(n).cross(zax).normalized(); yax = zax.cross(xax)
    R = Matrix((xax, yax, zax)).transposed()
    Mw = Matrix.Translation(Vector(tip)) @ R.to_4x4()
    hb = rig.pose.bones[HAND]
    HB = rig.matrix_world @ hb.matrix
    rel = HB.inverted() @ Mw
    if verbose: print('GRIP fit', rep, 'cost', round(best.fun, 3))
    return Mw, rel, rep


def tighten(rig, body, pen_world, rep, curls):
    """increase a contact finger's curl when its gap is > 2 mm, open it when < 0"""
    ch = dict(curls)
    for nm, key in (('thumb', 'Thumb'), ('index', 'Index'), ('middle', 'Middle')):
        g = rep[nm]
        if g > 2.0 or g < 0.0:
            a = list(ch[key]); step = max(-6, min(6, g * 1.5))
            a[1] += step; a[2] += step * 0.6; ch[key] = tuple(a)
    return ch


def _gaps(rig, body, c, d, t0=-0.03, t1=0.11):
    """min gap (mm) of thumb/index/middle tip regions to the pen line and deepest penetration (mm)"""
    W = lambda n: np.array(rig.matrix_world @ rig.pose.bones[n].head)
    Wt = lambda n: np.array(rig.matrix_world @ rig.pose.bones[n].tail)
    co = hand_points(rig, body)
    near = co[np.linalg.norm(co - W(HAND), axis=1) < 0.25]
    out = {}
    w = near - c; t = w @ d; dist = np.linalg.norm(w - t[:, None] * d, axis=1)
    on = (t > t0) & (t < t1)
    for nm, key in (('thumb', 'Thumb'), ('index', 'Index'), ('middle', 'Middle')):
        a, b = W(FN(key, 3)), Wt(FN(key, 3))
        dd, tt = _seg_d(near, a, b); R = (dd < 0.014) & (tt > 0.1)
        out[nm] = (dist[R].min() - PEN_R) * 1000 if R.any() else 99.0
    out['deepest_mm'] = max(0.0, float((PEN_R - dist[on]).max()) * 1000) if on.any() else 0.0
    return out


def solve(rig, body, rounds=6, verbose=True):
    """alternate: fit the pen to the fingers, then curl each contact finger (scaled base curl)
    until its pad sits 0.5-1.5 mm from the pen surface without any skin inside the pen."""
    curls = dict(WRITE)
    scale = {'Thumb': 1.0, 'Index': 1.0, 'Middle': 1.0}
    for r in range(rounds):
        pose_fingers(rig, {k: tuple(a * scale.get(k, 1.0) for a in v) for k, v in curls.items()})
        Mw, rel, rep = fit_pen(rig, body, verbose=False)
        c = np.array(Mw.to_translation()); d = np.array(Mw.to_3x3() @ Vector((0, 0, 1)))
        c = c + d * 0.022                      # back to the pinch point
        for key, nm in (('Index', 'index'), ('Middle', 'middle'), ('Thumb', 'thumb')):
            lo, hi = max(0.2, scale[key] * 0.5), min(2.4, scale[key] * 1.6 + 0.2)
            for it in range(14):
                mid = (lo + hi) / 2; scale[key] = mid
                pose_fingers(rig, {k: tuple(a * scale.get(k, 1.0) for a in v) for k, v in curls.items()})
                g = _gaps(rig, body, c, d)
                if g[nm] > 1.0 and g['deepest_mm'] < 0.3: lo = mid
                else: hi = mid
            scale[key] = lo
        pose_fingers(rig, {k: tuple(a * scale.get(k, 1.0) for a in v) for k, v in curls.items()})
        g = _gaps(rig, body, c, d)
        if verbose: print('GRIP round', r, {k: round(v, 2) for k, v in g.items()}, {k: round(v, 2) for k, v in scale.items()})
    # final pass: pen fixed, each finger closed to contact over the full range
    for key, nm in (('Index', 'index'), ('Middle', 'middle'), ('Thumb', 'thumb')):
        lo, hi = 0.2, 2.6
        for it in range(16):
            mid = (lo + hi) / 2; scale[key] = mid
            pose_fingers(rig, {k: tuple(a * scale.get(k, 1.0) for a in v) for k, v in curls.items()})
            gg = _gaps(rig, body, c, d)
            if gg[nm] > 0.8 and gg['deepest_mm'] < 0.3: lo = mid
            else: hi = mid
        scale[key] = lo
    final = {k: tuple(a * scale.get(k, 1.0) for a in v) for k, v in curls.items()}
    pose_fingers(rig, final)
    g = _gaps(rig, body, c, d)
    if verbose: print('GRIP final', {k: round(v, 2) for k, v in g.items()}, {k: round(v, 2) for k, v in scale.items()})
    return final, Mw, rel, g


def solve2(rig, body, verbose=True):
    """deterministic writing grip: index posed (WRITE), pen laid against the index pad along the finger
    toward the thumb web; middle + thumb closed by bisection until their pads touch the pen (0.3-1.5 mm)."""
    curls = dict(WRITE); scale = {'Thumb': 0.3, 'Middle': 0.4}
    P = lambda: {k: tuple(a * scale.get(k, 1.0) for a in v) for k, v in curls.items()}
    pose_fingers(rig, P())
    W = lambda nm: np.array(rig.matrix_world @ rig.pose.bones[nm].head)
    Wt = lambda nm: np.array(rig.matrix_world @ rig.pose.bones[nm].tail)
    n, f, s = [np.array(v) for v in _palm(rig)]
    co = hand_points(rig, body)
    near = co[np.linalg.norm(co - W(HAND), axis=1) < 0.25]
    a, b = W(FN('Index', 3)), Wt(FN('Index', 3))
    dd, tt = _seg_d(near, a, b); R = near[(dd < 0.014) & (tt > 0.25) & (tt < 0.85)]
    side = s * 0.75 + n * 0.65; side /= np.linalg.norm(side)
    pad = R[np.argmax(R @ side)]
    web = W(FN('Index', 1)) * 0.5 + W(FN('Thumb', 1)) * 0.5 - n * 0.018
    d = web - pad; d /= np.linalg.norm(d)
    side = side - d * (side @ d); side /= np.linalg.norm(side)
    c = pad + side * (PEN_R + 0.0008)
    # push off until no skin is inside the pen
    for it in range(40):
        w = near - c; t = w @ d; dist = np.linalg.norm(w - t[:, None] * d, axis=1)
        on = (t > -0.03) & (t < 0.11)
        if not on.any() or (PEN_R - dist[on]).max() < 0.0002: break
        c = c + side * 0.0005
    for key, nm in (('Middle', 'middle'), ('Thumb', 'thumb')):
        lo, hi = 0.0, 2.8
        for it in range(18):
            mid = (lo + hi) / 2; scale[key] = mid; pose_fingers(rig, P())
            g = _gaps(rig, body, c, d)
            if g[nm] > 0.8 and g['deepest_mm'] < 0.3: lo = mid
            else: hi = mid
        scale[key] = lo
    final = P(); pose_fingers(rig, final)
    g = _gaps(rig, body, c, d)
    tip = c - d * 0.024
    zax = Vector(-d); xax = Vector(n).cross(zax).normalized(); yax = zax.cross(xax)
    Mw = Matrix.Translation(Vector(tip)) @ Matrix((xax, yax, zax)).transposed().to_4x4()
    # pen local +Z runs tip -> button; we want the button toward the web: +Z = -(tip->web)?  tip is at c - d*0.024 (toward the fingertip side), button toward web = +d
    zax = Vector(d); xax = Vector(n).cross(zax).normalized(); yax = zax.cross(xax)
    tip = c - d * 0.024
    Mw = Matrix.Translation(Vector(tip)) @ Matrix((xax, yax, zax)).transposed().to_4x4()
    HB = rig.matrix_world @ rig.pose.bones[HAND].matrix
    rel = HB.inverted() @ Mw
    if verbose: print('GRIP2', {k: round(float(v), 2) for k, v in g.items()}, {k: round(v, 2) for k, v in scale.items()})
    return final, Mw, rel, g


def solve3(rig, body, verbose=True, maxfev=1500):
    """joint optimisation: per contact finger (base scale, tip scale) + pen line (2 offsets, 2 tilts).
    cost = contact gaps to 0.8 mm for thumb/index/middle pads + heavy penalty for skin inside the pen
    + small pull toward the WRITE pose. Pen starts from fit_pen on the WRITE pose."""
    from scipy.optimize import minimize
    base = dict(WRITE)
    pose_fingers(rig, base)
    Mw0, _, _ = fit_pen(rig, body, verbose=False)
    c0 = np.array(Mw0.to_translation()); d0 = np.array(Mw0.to_3x3() @ Vector((0, 0, 1)))
    c0 = c0 + d0 * 0.022
    n = np.array(_palm(rig)[0]); u = np.cross(d0, n); u /= np.linalg.norm(u); v = np.cross(d0, u)
    keys = ('Thumb', 'Index', 'Middle')

    def curls_of(x):
        out = dict(base)
        for i, k in enumerate(keys):
            s1, s2 = x[2 * i], x[2 * i + 1]
            a = base[k]; out[k] = (a[0] * s1, a[1] * s1, a[2] * s2)
        return out

    def line_of(x):
        c = c0 + u * x[6] + v * x[7]; d = d0 + u * x[8] + v * x[9]; d = d / np.linalg.norm(d)
        return c, d
    cache = {}

    def cost(x):
        pose_fingers(rig, curls_of(x)); c, d = line_of(x)
        g = _gaps(rig, body, c, d)
        e = sum(((g[k] - 0.8) / 1.0) ** 2 for k in ('thumb', 'index', 'middle'))
        e += 60 * g['deepest_mm'] ** 2
        e += 2.0 * sum((x[i] - 1) ** 2 for i in range(6)) + 2000 * float(np.sum(np.array(x[6:8]) ** 2)) + 300 * float(np.sum(np.array(x[8:]) ** 2))
        cache['g'] = g
        return e
    x0 = np.array([1, 1, 1, 1, 1, 1, 0, 0, 0, 0], float)
    r = minimize(cost, x0, method='Powell', options=dict(maxfev=maxfev, xtol=1e-3, ftol=1e-4))
    final = curls_of(r.x); pose_fingers(rig, final); c, d = line_of(r.x)
    g = _gaps(rig, body, c, d)
    zax = Vector(d); xax = Vector(n).cross(zax).normalized(); yax = zax.cross(xax)
    tip = c - d * 0.022
    Mw = Matrix.Translation(Vector(tip)) @ Matrix((xax, yax, zax)).transposed().to_4x4()
    HB = rig.matrix_world @ rig.pose.bones[HAND].matrix
    rel = HB.inverted() @ Mw
    if verbose: print('GRIP3', {k: round(float(v_), 2) for k, v_ in g.items()}, 'x', np.round(r.x, 3), 'cost', round(r.fun, 3), 'nfev', r.nfev)
    return final, Mw, rel, g

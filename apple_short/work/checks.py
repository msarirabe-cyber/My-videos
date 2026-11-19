"""Scripted frame checks for one shot: feet vs floor, apples resting, palm/finger contacts, intersections, joint limits.
usage: VERSION=people|noppl python checks.py SHOT [--step K]  -> prints a JSON report line"""
import sys, os, json, math, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--step', type=int, default=2)
a = ap.parse_args()
import bpy, bmesh, shots
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = shots.build_version(a.shot); s = S['scene']
f0, f1 = shots.SHOTS[a.shot]
c = S.get('char')
R = {'shot': a.shot, 'version': os.environ.get('VERSION', 'people'), 'issues': [], 'stats': {}}
def issue(f, kind, val): R['issues'].append({'frame': f, 'kind': kind, 'value': round(float(val), 4)})

def ev_verts(o, dg):
    e = o.evaluated_get(dg); M = e.matrix_world
    return np.array([tuple(M @ v.co) for v in e.data.vertices])

def bvh(o, dg):
    e = o.evaluated_get(dg); bm = bmesh.new(); bm.from_mesh(e.data); bm.transform(e.matrix_world)
    t = BVHTree.FromBMesh(bm); bm.free(); return t

floor_objs = [o for o in (bpy.data.objects.get('ground'), bpy.data.objects.get('sidewalk')) if o]
def floor_z(x, y):
    best = None
    dg = bpy.context.evaluated_depsgraph_get()
    for o in floor_objs:
        if o.type == 'CURVE':
            # sidewalk slab: inside the slab footprint -> 0.15 m
            ok, loc, n, i, ob, m = s.ray_cast(dg, Vector((x, y, 5)), Vector((0, 0, -1)), distance=10)
            if ok and ob.name in ('sidewalk', 'ground'): return loc.z
    return 0.0

def flex(c, up, low):
    """Signed flexion (deg) of joint between bones `up` and `low` about the child's local X axis (Mixamo hinge axis)."""
    U = c.B[up]; L = c.B[low]
    rest = U.bone.matrix_local.inverted() @ L.bone.matrix_local
    pose = U.matrix.inverted() @ L.matrix
    d = (rest.inverted() @ pose).to_quaternion()
    ax, ang = d.to_axis_angle()
    return math.degrees(ang) * ax.x, math.degrees(ang) * ax.y, math.degrees(ang) * ax.z


def joint_bend(c, up, mid, low, fwd_axis):
    """Signed bend of the joint at `mid`: >0 when the joint bends the natural way (knee forward / elbow backward)."""
    A = shots.bone_world(c, up).translation; B = shots.bone_world(c, mid).translation; C = shots.bone_world(c, low).translation
    line = (C - A); t = (B - A).dot(line) / max(line.length_squared, 1e-9); off = (B - (A + line * t))
    ang = math.degrees((A - B).angle(C - B)) if (A - B).length > 1e-6 and (C - B).length > 1e-6 else 180
    return off.dot(fwd_axis), 180 - ang

for f in range(f0, f1 + 1, a.step):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    if c is not None:
        fwd = (c.ctrl.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        shoes = [o for o in c.meshes if any(k in o.name for k in ('Footwear', 'Shoes'))]
        P = np.vstack([ev_verts(o, dg) for o in shoes])
        lo = P[np.argmin(P[:, 2])]
        fz = floor_z(lo[0], lo[1])
        d = lo[2] - fz
        R['stats'].setdefault('foot_gap', []).append(round(float(d), 4))
        if d > 0.025: issue(f, 'foot_floating', d)
        if d < -0.03: issue(f, 'foot_below_floor', d)
        # knees bend forward, elbows bend backward / never hyper-extend
        for side in ('Left', 'Right'):
            for jn, up, low in (('knee', f'{side}UpLeg', f'{side}Leg'), ('elbow', f'{side}Arm', f'{side}ForeArm')):
                fx, ty, tz = flex(c, up, low)
                R['stats'].setdefault(f'{side}_{jn}_flex', []).append(round(fx, 1))
                # calibrated on the walk mocap: knees flex toward -X, elbows toward +X in these rigs
                if jn == 'knee':
                    if fx > 4: issue(f, f'{side}_knee_hyperextended', fx)
                    if fx < -150: issue(f, f'{side}_knee_overbent', fx)
                    if abs(ty) > 25 or abs(tz) > 25: issue(f, f'{side}_knee_twisted', max(abs(ty), abs(tz)))
                else:
                    if fx < -4: issue(f, f'{side}_elbow_hyperextended', fx)
                    if fx > 150: issue(f, f'{side}_elbow_overbent', fx)
                    if abs(tz) > 30: issue(f, f'{side}_elbow_sideways', tz)
    ap_ = S.get('apple')
    if ap_ is not None and f == f0:
        A = ev_verts(ap_, dg); R['stats']['big_apple_min_z'] = round(float(A[:, 2].min()), 3)
        if A[:, 2].min() > 0.005: issue(f, 'big_apple_floating', A[:, 2].min())
        if A[:, 2].min() < -0.2: issue(f, 'big_apple_sunk', A[:, 2].min())
    tiny = S.get('tiny')
    if tiny is not None:
        T = bvh(tiny, dg)
        if c is not None:
            mit = c.mittens; M = ev_verts(mit, dg)
            dist = []; inside = 0
            for p in M[::3]:
                loc, n, i, dd = T.find_nearest(Vector(p))
                if loc is None: continue
                dist.append(dd)
                if (Vector(p) - loc).dot(n) < -0.0015: inside += 1
            dmin = min(dist)
            R['stats'].setdefault('tiny_contact', []).append(round(dmin, 4))
            if dmin > 0.004: issue(f, 'tiny_apple_not_touching_fingers', dmin)
            if inside > 6: issue(f, 'fingers_inside_tiny_apple', inside)
        else:
            A = ev_verts(tiny, dg)
            if A[:, 2].min() > 0.001: issue(f, 'tiny_apple_floating', A[:, 2].min())
    if c is not None and ap_ is not None:
        T = bvh(ap_, dg)
        body = [o for o in c.meshes if 'Wolf3D_Body' in o.name][0]      # hands/arms skin
        P = ev_verts(body, dg)
        inside = 0; dmin = 9
        for p in P[::2]:
            loc, n, i, dd = T.find_nearest(Vector(p))
            if loc is None: continue
            sd = (Vector(p) - loc).dot(n)
            dmin = min(dmin, dd)
            if sd < -0.004: inside += 1
        R['stats'].setdefault('palm_apple_gap', []).append(round(dmin, 4))
        if inside > 3: issue(f, 'body_inside_big_apple', inside)
        if a.shot in ('B2', 'B3') and dmin > 0.02: issue(f, 'palm_not_on_apple', dmin)
    # character vs taxis
    if c is not None:
        taxis = [o for o in bpy.data.objects if o.name.startswith('taxi') and o.type == 'MESH' and o.name.endswith('_body')]
        if taxis:
            body = [o for o in c.meshes if 'Outfit_Top' in o.name or 'Topmat' in o.name][0]
            Tb = bvh(body, dg)
            for t in taxis:
                if Tb.overlap(bvh(t, dg)): issue(f, 'char_taxi_intersection', 1)
    # props: taxis on the road, not through the apple or buildings
    taxis = [o for o in bpy.data.objects if o.name.startswith('taxi') and o.type == 'MESH' and o.name.endswith('_body')]
    for t in taxis:
        if f != f0 and not (t.parent and t.parent.animation_data): continue
        Tt = bvh(t, dg)
        if ap_ is not None and Tt.overlap(bvh(ap_, dg)): issue(f, f'{t.name}_through_apple', 1)
        city = bpy.data.objects.get('city')
        wz = min(ev_verts(w, dg)[:, 2].min() for w in t.parent.children if 'wheel' in w.name)
        if abs(wz) > 0.02: issue(f, f'{t.name}_wheels_off_ground', wz)
        if city is not None:
            loc = t.parent.matrix_world.translation
            ok, l2, n2, i2, ob2, m2 = s.ray_cast(dg, loc + Vector((0, 0, 0.8)), Vector((0, 0, 1)), distance=300)
            if ok and ob2 is city: issue(f, f'{t.name}_under_building', 1)
    # camera clearance: the lens is never inside / against geometry (flakes excluded)
    cp = s.camera.matrix_world.translation
    near = 9
    for dvec in [(0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0.7, 0.7, 0), (-0.7, 0.7, 0), (0.7, -0.7, 0), (-0.7, -0.7, 0)]:
        ok, l2, n2, i2, ob2, m2 = s.ray_cast(dg, cp, Vector(dvec), distance=near)
        if ok and ob2.name not in ('snowfall',):
            near = min(near, (l2 - cp).length)
            if (l2 - cp).length < 0.012 and ob2.name != 'tiny_apple': issue(f, f'camera_inside_{ob2.name}', (l2 - cp).length)
    ok, l2, n2, i2, ob2, m2 = s.ray_cast(dg, cp + Vector((0, 0, 0.001)), Vector((0, 0, 1)), distance=500)
    if ok and ob2.name == 'city' and n2.z > 0.5: issue(f, 'camera_inside_building', 1)
    R['stats'].setdefault('cam_clearance', []).append(round(near, 3))
    # the sign must not cut into a facade
    sgn = bpy.data.objects.get('welcome_sign')
    city = bpy.data.objects.get('city')
    if sgn is not None and city is not None and f == f0:
        Ts = bvh(sgn, dg); Tb = bvh(bpy.data.objects['welcome_sign_back'], dg); Tc = bvh(city, dg)
        if Ts.overlap(Tc) or Tb.overlap(Tc): issue(f, 'sign_intersects_building', 1)
    # the welcome sign posts stand on the sidewalk
    sg = bpy.data.objects.get('welcome_sign_root')
    if sg is not None and f == f0:
        posts = [o for o in sg.children if o.name.startswith('Cylinder')]
        for p_ in posts:
            z = ev_verts(p_, dg)[:, 2].min(); R['stats']['sign_post_min_z'] = round(float(z), 3)
            if abs(z - 0.0) > 0.2: issue(f, 'sign_post_floating', z)
    if tiny is not None and c is None:
        A = ev_verts(tiny, dg); R['stats'].setdefault('tiny_min_z', []).append(round(float(A[:, 2].min()), 4))
        if A[:, 2].min() < -0.006: issue(f, 'tiny_apple_sunk', A[:, 2].min())
for k, v in list(R['stats'].items()):
    if isinstance(v, list): R['stats'][k] = {'min': min(v), 'max': max(v), 'n': len(v)}
print('REPORT ' + json.dumps(R))

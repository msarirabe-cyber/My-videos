"""Every-frame error scan (UPDATES.md 2026-11-27 / 11-28).

  ~/bvenv/bin/python scripts/scan.py BLEND [F0 F1] [--jobs 4] [--allow 'Kid0:Hand,CopGirl0'] [--gap 0.15] [--log scan_log.txt]

Per frame (evaluated meshes, after armature) reports:
  INTERSECT  mesh penetration > 1 mm: char vs char, char vs props/cart/shelves/cuffs, prop vs prop,
             self (forearms/hands vs torso, left vs right shin/foot). BVHTree.overlap() finds touching
             triangle pairs; depth = how far the vertices of those triangles lie behind the other surface.
  GAP        two characters' bodies closer than --gap (15 cm), hands excluded only for --allow pairs
             ('A:Hand,B' = A's hands may touch B; several pairs separated by ';').
  FLOOR      character lowest point below the floor (>1 mm) or every foot > 1 cm above it.
  FLOAT      a moving prop whose bottom is > 3 mm above whatever is under it (and not near a hand).
Writes walmart_short/scan_log.txt with a summary line "Frames checked N, errors X".
Frames are split over --jobs worker processes (each opens the .blend itself).
"""
import sys, os, json, re, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def opt(name, default=None):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default


JOBS = int(opt('--jobs', os.cpu_count() or 4))
ALLOW = opt('--allow', '')
GAP = float(opt('--gap', 0.15))
LOG = opt('--log', os.path.join(ROOT, 'scan_log.txt'))
WORKER_OUT = opt('--worker-out')
FLOOR_Z = float(opt('--floor', 0.0))
PEN = 0.001      # penetration tolerance
FLOAT_TOL = 0.003
blend = args[0]


def parse_allow(s):
    out = []   # (charA, partA or None, charB, partB or None)
    for pair in filter(None, s.split(';')):
        a, b = pair.split(',')
        an, ap = (a.split(':') + [None])[:2]; bn, bp = (b.split(':') + [None])[:2]
        out.append((an.strip(), ap, bn.strip(), bp))
    return out


# ------------------------------------------------------------------ driver
if WORKER_OUT is None:
    if len(args) >= 3:
        f0, f1 = int(args[1]), int(args[2])
    else:
        out = subprocess.run([sys.executable, '-c', f"import bpy;bpy.ops.wm.open_mainfile(filepath={blend!r});"
                              "s=bpy.context.scene;print('RANGE',s.frame_start,s.frame_end)"], capture_output=True, text=True).stdout
        f0, f1 = map(int, re.search(r'RANGE (\d+) (\d+)', out).groups())
    t0 = time.time()
    n = f1 - f0 + 1; jobs = max(1, min(JOBS, n)); step = -(-n // jobs)
    procs = []
    for j in range(jobs):
        a = f0 + j * step; b = min(f1, a + step - 1)
        if a > b: continue
        o = f'/tmp/scan_part_{os.getpid()}_{j}.json'
        cmd = [sys.executable, __file__, blend, str(a), str(b), '--worker-out', o, '--gap', str(GAP), '--floor', str(FLOOR_Z)]
        if ALLOW: cmd += ['--allow', ALLOW]
        procs.append((subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True), o))
    errs = []
    for p, o in procs:
        _, se = p.communicate()
        if p.returncode != 0 and not os.path.exists(o):
            print(se[-3000:]); sys.exit('worker failed')
        errs += json.load(open(o)); os.remove(o)
    errs.sort(key=lambda e: (e[0], e[1]))
    frames_bad = sorted({e[0] for e in errs})
    from collections import Counter
    kinds = Counter(e[1] for e in errs)
    dt = time.time() - t0
    with open(LOG, 'w') as fh:
        fh.write(f'# scan of {os.path.basename(blend)} frames {f0}-{f1}  ({dt:.0f} s, {jobs} jobs)\n')
        fh.write('# frame | kind | detail\n')
        for f, k, d in errs:
            fh.write(f'{f:4d} | {k} | {d}\n')
        fh.write(f'# by kind: {dict(kinds)}\n# frames with errors: {len(frames_bad)}\n')
        fh.write(f'Frames checked {n}, errors {len(errs)}\n')
    print(f'Frames checked {n}, errors {len(errs)}  ({dt:.0f} s)  by kind {dict(kinds)}  -> {LOG}')
    sys.exit(0)

# ------------------------------------------------------------------ worker
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

f0, f1 = int(args[1]), int(args[2])
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene
vl = bpy.context.view_layer
allow = parse_allow(ALLOW)


def bone_key(n):
    return re.sub(r'_\d+$', '', n.split(':')[-1])


def part_of(bname):
    n = bone_key(bname)
    side = 'L' if n.startswith('Left') else 'R' if n.startswith('Right') else ''
    if 'Hand' in n: return 'hand' + side
    if 'ForeArm' in n: return 'farm' + side
    if n.startswith(('Spine', 'Hips', 'Neck')) or n == 'Head': return 'torso' if n != 'Head' else 'head'
    if n.endswith('UpLeg'): return 'thigh' + side
    if n.endswith('Leg') or 'Foot' in n or 'Toe' in n: return 'shin' + side
    return 'other'


def visible(o):
    return o.name in vl.objects and not o.hide_render and not o.hide_get()


# characters = armatures with deformed visible meshes
chars = {}
for arm in [o for o in scene.objects if o.type == 'ARMATURE']:
    ms = [c for c in arm.children_recursive if c.type == 'MESH']
    if ms: chars[arm.name] = {'arm': arm, 'meshes': ms}
char_mesh = {m.name: cn for cn, c in chars.items() for m in c['meshes']}

# moving props: animated objects (and everything parented under them) that are not characters
anim_roots = [o for o in scene.objects if o.type != 'ARMATURE' and o.animation_data and o.animation_data.action and o.type != 'CAMERA']
props = {}
for r in anim_roots:
    for o in [r] + list(r.children_recursive):
        if o.type in ('MESH', 'CURVE') and o.name not in char_mesh: props[o.name] = r.name
# static set = all other meshes
static = [o for o in scene.objects if o.type in ('MESH', 'CURVE') and o.name not in char_mesh and o.name not in props]


def world_mesh(o, dg):
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(ev.matrix_world, np.float32)
    co = co @ M[:3, :3].T + M[:3, 3]
    me.loop_triangles.foreach_get if False else None
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri)
    ev.to_mesh_clear()
    return co, tri.reshape(-1, 3)


class Body:
    def __init__(self, name, co, tri, vpart=None):
        self.name = name; self.co = co; self.tri = tri; self.vpart = vpart
        self.lo = co.min(0) if len(co) else np.zeros(3); self.hi = co.max(0) if len(co) else np.zeros(3)
        self._bvh = None

    @property
    def bvh(self):
        if self._bvh is None:
            self._bvh = BVHTree.FromPolygons([tuple(v) for v in self.co.tolist()], self.tri.tolist(), all_triangles=True, epsilon=0.0)
        return self._bvh

    def sub(self, mask_v, name):
        """sub-body from triangles whose 3 verts are all in mask_v"""
        keep = mask_v[self.tri].all(1)
        return Body(name, self.co, self.tri[keep]) if keep.any() else None


def boxes_touch(a, b, pad=0.0):
    return np.all(a.lo - pad <= b.hi) and np.all(b.lo - pad <= a.hi)


def depth(a, b, pairs):
    """penetration depth of overlapping triangle pairs (max over both directions)"""
    if not pairs: return 0.0
    pa = np.array(pairs)
    d = 0.0
    for X, Y, col in ((a, b, 0), (b, a, 1)):
        vids = np.unique(X.tri[np.unique(pa[:, col])].ravel())
        if len(vids) > 400: vids = vids[np.linspace(0, len(vids) - 1, 400).astype(int)]
        for v in X.co[vids]:
            loc, nrm, _, dist = Y.bvh.find_nearest(Vector(v))
            if loc is not None and (Vector(v) - loc).dot(nrm) < 0:
                d = max(d, dist)
    return d


def check_pair(a, b, f, kind, errs):
    if a is None or b is None or not boxes_touch(a, b): return
    pairs = a.bvh.overlap(b.bvh)
    if not pairs: return
    d = depth(a, b, pairs)
    if d > PEN:
        errs.append((f, 'INTERSECT', f'{kind}: {a.name} x {b.name} depth {d * 1000:.1f} mm ({len(pairs)} tri pairs)'))


static_cache = None
errs = []
for f in range(f0, f1 + 1):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    # ---- build character bodies (all visible meshes of a character merged) + part labels
    cb = {}
    for cn, c in chars.items():
        if not visible(c['arm']): continue
        cos, tris, parts = [], [], []; off = 0
        bones = {}; src = []
        for m in c['meshes']:
            if not visible(m): continue
            co, tri = world_mesh(m, dg)
            if not len(co): continue
            vp = np.full(len(co), 'other', dtype=object)
            if m.vertex_groups and len(m.data.vertices) == len(co):
                names = [part_of(g.name) for g in m.vertex_groups]
                best = np.full(len(co), -1); bw = np.zeros(len(co))
                for i, v in enumerate(m.data.vertices):
                    for g in v.groups:
                        if g.weight > bw[i]: bw[i] = g.weight; best[i] = g.group
                ok = best >= 0
                vp[ok] = np.array(names, dtype=object)[best[ok]]
            cos.append(co); tris.append(tri + off); parts.append(vp); src.append(np.full(len(co), len(src))); off += len(co)
        if not cos: continue
        co = np.concatenate(cos); tri = np.concatenate(tris); vp = np.concatenate(parts)
        cb[cn] = Body(cn, co, tri, vp); cb[cn].src = np.concatenate(src)
    pb = {}
    for pn in props:
        o = bpy.data.objects[pn]
        if not visible(o): continue
        co, tri = world_mesh(o, dg)
        if len(co): pb[pn] = Body(pn, co, tri)
    if static_cache is None:
        static_cache = []
        for o in static:
            if not visible(o): continue
            co, tri = world_mesh(o, dg)
            if len(co) and (co[:, 2].max() - co[:, 2].min() > 0.02 or co[:, 2].max() > FLOOR_Z + 0.01):   # skip the floor plane itself
                static_cache.append(Body(o.name, co, tri))
    names = list(cb)
    # ---- character vs character + 15 cm gap rule
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            A, B = cb[names[i]], cb[names[j]]
            if not boxes_touch(A, B, GAP): continue
            check_pair(A, B, f, 'char-char', errs)
            ea = np.isin(A.vpart, ['handL', 'handR']) & any(x[0] == A.name and x[2] == B.name or x[0] == B.name and x[2] == A.name for x in allow)
            eb = np.isin(B.vpart, ['handL', 'handR']) & any(x[0] == B.name and x[2] == A.name or x[0] == A.name and x[2] == B.name for x in allow)
            kb = KDTree(int((~eb).sum()))
            for k, v in zip(np.nonzero(~eb)[0][::3], B.co[~eb][::3]): kb.insert(v, int(k))
            kb.balance()
            best = 9.0
            for v in A.co[~ea][::3]:
                _, _, dist = kb.find(v)
                if dist < best: best = dist
            if best < GAP:
                errs.append((f, 'GAP', f'{A.name} - {B.name} {best * 100:.1f} cm < {GAP * 100:.0f} cm'))
    # ---- self intersections
    for cn, A in cb.items():
        for si in np.unique(A.src):
            sub = {p: A.sub((A.vpart == p) & (A.src == si), f'{cn}.{p}') for p in ('torso', 'farmL', 'farmR', 'handL', 'handR', 'shinL', 'shinR')}
            for x, y in (('farmL', 'torso'), ('farmR', 'torso'), ('handL', 'torso'), ('handR', 'torso'), ('shinL', 'shinR')):
                check_pair(sub[x], sub[y], f, 'self', errs)
        # ---- floor
        if A.lo[2] < FLOOR_Z - PEN:
            errs.append((f, 'FLOOR', f'{cn} {(-A.lo[2] + FLOOR_Z) * 1000:.0f} mm below floor'))
        feet = A.co[np.isin(A.vpart, ['shinL', 'shinR'])]
        if len(feet) and feet[:, 2].min() > FLOOR_Z + 0.01:
            errs.append((f, 'FLOOR', f'{cn} feet {(feet[:, 2].min() - FLOOR_Z) * 100:.1f} cm above floor'))
    # ---- characters vs props and set
    for cn, A in cb.items():
        for B in list(pb.values()) + static_cache:
            check_pair(A, B, f, 'char-prop' if B.name in pb else 'char-set', errs)
    # ---- props vs props / set ; floating props
    pl = list(pb.values())
    for i in range(len(pl)):
        for j in range(i + 1, len(pl)):
            if props[pl[i].name] == props[pl[j].name] and not pl[i].name.startswith(('TV', 'CartToy')) and not pl[j].name.startswith(('TV', 'CartToy')):
                continue   # parts of one built prop (cart wires) may touch each other
            oa, ob = bpy.data.objects[pl[i].name], bpy.data.objects[pl[j].name]
            if oa.parent == ob or ob.parent == oa:
                continue   # decal / window child planes of their own box
            check_pair(pl[i], pl[j], f, 'prop-prop', errs)
        for S in static_cache:
            check_pair(pl[i], S, f, 'prop-set', errs)
    # floating: per prop group (animated root), lowest point must rest on floor / something below / a hand
    groups = {}
    for b in pl: groups.setdefault(props[b.name], []).append(b)
    hands = [A.co[np.isin(A.vpart, ['handL', 'handR'])] for A in cb.values()]
    hands = np.concatenate(hands) if hands else np.zeros((0, 3))
    for g, bs in groups.items():
        for b in bs:
            if not b.name.startswith(('TVBox', 'CartToy', 'Cuffs', 'Wheel')) and b.name != g: continue
            if '_win' in b.name or 'Print' in b.name or 'Hills' in b.name: continue
            zmin = b.lo[2]
            bottom = b.co[b.co[:, 2] < zmin + 0.002]
            # bottom face = only corner/bevel verts on a box: add a grid of points across its footprint
            gx, gy = np.meshgrid(np.linspace(bottom[:, 0].min(), bottom[:, 0].max(), 12), np.linspace(bottom[:, 1].min(), bottom[:, 1].max(), 12))
            bottom = np.concatenate([bottom[::max(1, len(bottom) // 24)], np.stack([gx.ravel(), gy.ravel(), np.full(gx.size, zmin)], 1)])
            if zmin - FLOOR_Z <= FLOAT_TOL: continue
            if len(hands) and np.min(np.linalg.norm(hands[:, None, :] - bottom[None, ::max(1, len(bottom) // 20), :], axis=2)) < 0.05:
                continue   # held
            best = zmin - FLOOR_Z
            # support test: the bottom-face triangles lowered by 3.5 mm must cut into something below
            # (works for thin wires and flat tops alike; penetration itself is the INTERSECT check)
            bt = b.tri[(b.co[b.tri][:, :, 2] < zmin + 0.002).all(1)]
            if len(bt):
                sh = b.co - [0, 0, FLOAT_TOL + 0.0005]
                slab = BVHTree.FromPolygons(sh.tolist(), bt.tolist(), all_triangles=True)
                for O in pl + static_cache:
                    if O is b or O.lo[2] > zmin or O.hi[2] < zmin - 0.05 or not boxes_touch(b, O, 0.01): continue
                    if slab.overlap(O.bvh): best = 0.0; break
                    # flat tops (box on box): short rays down from a grid across the bottom face
                    tc = b.co[bt].mean(1)
                    for q in tc[::max(1, len(tc) // 30)]:
                        hit = O.bvh.ray_cast(Vector((q[0], q[1], zmin + 0.0002)), Vector((0, 0, -1)), FLOAT_TOL + 0.0002)
                        if hit[0] is not None: best = 0.0; break
                    if best == 0.0: break
            if best > FLOAT_TOL:
                errs.append((f, 'FLOAT', f'{b.name} nothing within 3 mm below it (bottom {best * 1000:.0f} mm above the floor)'))

json.dump(errs, open(WORKER_OUT, 'w'))

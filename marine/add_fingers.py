"""Add simple finger bones (3 per finger + thumb) to the existing MarineRig and split the hand weights.
The rest of the rig and all other weights stay untouched.
usage: python add_fingers.py IN.blend OUT.blend
"""
import bpy, sys
import numpy as np
from mathutils import Vector

IN, OUT = sys.argv[1:3]
bpy.ops.wm.open_mainfile(filepath=IN)
arm = bpy.data.objects['MarineRig']

# left-hand landmarks measured from the T-pose mesh (palm down, fingers along +X, thumb toward the front/-Y)
FING = {  # name: (knuckle, tip)
    'index': ((0.832, -0.072, 1.386), (0.906, -0.074, 1.345)),
    'middle': ((0.834, -0.041, 1.389), (0.930, -0.041, 1.343)),
    'ring': ((0.832, -0.011, 1.386), (0.926, -0.011, 1.343)),
    'pinky': ((0.826, 0.020, 1.379), (0.906, 0.021, 1.348)),
}
THUMB = [(0.748, -0.052, 1.372), (0.772, -0.085, 1.338), (0.789, -0.095, 1.315), (0.804, -0.096, 1.297)]
SPLIT = (0.0, 0.45, 0.75, 1.0)
WRIST = Vector((0.739, 0.0, 1.396))


def mirror(p, sx): return Vector((p[0] * sx, p[1], p[2]))


bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
SEGS = {'L': [], 'R': []}                         # (bone name, a, b) for weighting
for sd, sx in (('L', 1), ('R', -1)):
    for fn, (k, t) in FING.items():
        k, t = mirror(k, sx), mirror(t, sx)
        prev = f'hand.{sd}'
        SEGS[sd].append((f'hand.{sd}', mirror(WRIST, sx), k))         # palm rays to each knuckle
        for i in range(3):
            a = k.lerp(t, SPLIT[i]); b = k.lerp(t, SPLIT[i + 1])
            nm = f'{fn}{i + 1}.{sd}'
            bn = eb.new(nm); bn.head = a; bn.tail = b; bn.parent = eb[prev]; bn.use_connect = i > 0
            bn.align_roll(Vector((0, 0, 1)))
            SEGS[sd].append((nm, a, b)); prev = nm
    prev = f'hand.{sd}'
    for i in range(3):
        a, b = mirror(THUMB[i], sx), mirror(THUMB[i + 1], sx)
        nm = f'thumb{i + 1}.{sd}'
        bn = eb.new(nm); bn.head = a; bn.tail = b; bn.parent = eb[prev]; bn.use_connect = i > 0
        bn.align_roll(Vector((sx * 0.3, -0.2, 1)))
        SEGS[sd].append((nm, a, b)); prev = nm
bpy.ops.object.mode_set(mode='OBJECT')


def seg_dist(P, a, b):
    a = np.array(a); b = np.array(b); ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


# split each mesh's existing hand weight between the palm and the new finger bones (inverse-distance, sharp falloff)
for o in [c for c in arm.children if c.type == 'MESH']:
    M = np.array(o.matrix_world)
    for sd in ('L', 'R'):
        hg = o.vertex_groups.get(f'hand.{sd}')
        if hg is None: continue
        idx, hw = [], []
        for v in o.data.vertices:
            for g in v.groups:
                if g.group == hg.index and g.weight > 0:
                    idx.append(v.index); hw.append(g.weight)
        if not idx: continue
        idx = np.array(idx); hw = np.array(hw)
        P = np.array([o.data.vertices[i].co[:] for i in idx]) @ M[:3, :3].T + M[:3, 3]
        names = [s[0] for s in SEGS[sd]]
        D = np.stack([seg_dist(P, a, b) for _, a, b in SEGS[sd]], 1) + 1e-4
        W = D ** -8; W /= W.sum(1, keepdims=True)
        uniq = sorted(set(names))
        Wb = {n: W[:, [i for i, m in enumerate(names) if m == n]].sum(1) for n in uniq}
        for n in uniq:
            g = o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
            for i, w in zip(idx, Wb[n] * hw):
                if w > 1e-4: g.add([int(i)], float(w), 'REPLACE')
                elif n == f'hand.{sd}': g.remove([int(i)])
        print('FINGERS', o.name, sd, 'verts', len(idx))

print('bones now', len(arm.data.bones))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', OUT)

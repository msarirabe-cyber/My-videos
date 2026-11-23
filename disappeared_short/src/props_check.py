"""static prop-vs-prop intersection test for a scene (exact triangle overlap between separately placed things)
usage: python props_check.py <scene>"""
import bpy, sys, os, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import motion
from mathutils.bvhtree import BVHTree
name = sys.argv[-1]
S = motion.SCENES[name](samples=1, res=(100, 100))
bpy.context.scene.frame_set(1); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
chars = set()
for lab, a, r, _ in S['chars']:
    t = a
    while t.parent: t = t.parent
    chars.add(t.name)
def top(o):
    while o.parent: o = o.parent
    return o
groups = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.name.startswith(('Rain', 'LampBeam', 'Laser', 'MoonDisc', 'NeonGlow')): continue
    t = top(o)
    if t.name in chars or t.type == 'ARMATURE': continue
    key = t.name if t != o else o.name
    groups.setdefault(key, []).append(o)
def tree(objs):
    vs, ps = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); off = len(vs)
        vs += [e.matrix_world @ v.co for v in me.vertices]; ps += [tuple(i + off for i in p.vertices) for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps), vs, ps
T = {k: tree(v) for k, v in groups.items()}
big = [k for k in T]
for a, b in itertools.combinations(big, 2):
    if {a, b} == {'Sheet', 'Mattress'}: continue
    ov = T[a][0].overlap(T[b][0])
    if ov:
        va, pa = T[a][1], T[a][2]
        vb, pb = T[b][1], T[b][2]
        # contact vs penetration: overlapping triangles that span only a thin band (<6 mm) of height on both sides = resting contact
        za = [va[i].z for x, y in ov for i in pa[x]]; zb = [vb[i].z for x, y in ov for i in pb[y]]
        band = min(max(za), max(zb)) - max(min(za), min(zb))
        if max(za) - min(za) < 0.006 or max(zb) - min(zb) < 0.006 or band < 0.006:
            continue
        zs = [max(va[i].z for i in pa[x]) for x, y in ov]
        cs = [sum((va[i] for i in pa[x]), Vector()) / len(pa[x]) for x, y in ov[:3]]
        print(f'OVERLAP {a} x {b}: {len(ov)} tris, z {min(zs):.3f}-{max(zs):.3f}, at {[c.to_tuple(2) for c in cs]}')
print('PROPS DONE', name, len(groups), 'groups')

import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import film as FM
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter
S, cam, P = FM.build("ABCDEFGHIJK")
sc = bpy.context.scene
lane = [o for o in bpy.data.collections["Checkout"].objects if o.type == 'MESH']
def tree(objs, dg):
    V, Pl, owner = [], [], []
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; b = len(V)
        V += [mw @ v.co for v in me.vertices]
        for p in me.polygons: Pl.append([b + i for i in p.vertices]); owner.append((o.name, [v for v in p.vertices]))
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, Pl), owner, V
def char_parts(ch, dg):
    objs = ch.meshes + [o for o in bpy.data.objects if o.parent == ch.arm and o.type == 'MESH']
    V, Pl, grp = [], [], []
    for o in objs:
        if o.hide_render: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; b = len(V)
        V += [mw @ v.co for v in me.vertices]
        names = {g.index: g.name for g in o.vertex_groups}
        for p in me.polygons:
            Pl.append([b + i for i in p.vertices])
            v0 = o.data.vertices[p.vertices[0]] if p.vertices[0] < len(o.data.vertices) else None
            g = max(v0.groups, key=lambda x: x.weight).group if v0 is not None and len(v0.groups) else -1
            grp.append(o.name.split(".")[0] + ":" + names.get(g, "?").split(":")[-1].rsplit("_", 1)[0])
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, Pl), grp
cases = [(1, S.alice, lane, "lane"), (370, S.alice, [S.tv], "tv"), (470, S.alice, [S.cart] + list(S.cart.children_recursive), "cart"),
         (520, S.alice, [S.bill], "bill"), (664, S.cashier, lane, "lane"), (700, S.cashier, [S.handset] + list(S.handset.children), "handset"),
         (760, S.manager, [S.phone] + list(S.phone.children), "phone"), (850, S.alice, list(S.book[0].children_recursive), "book"), (390, S.alice, [S.mw]+list(S.mw.children), "mw")]
for f, ch, objs, nm in cases:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    tc, grp = char_parts(ch, dg); tp, owner, _ = tree(objs, dg)
    ov = tc.overlap(tp)
    print("IX", f, nm, len(ov), Counter(grp[a] for a, b in ov).most_common(5), Counter(owner[b][0] for a, b in ov).most_common(3))

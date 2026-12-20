"""Scan: no album part goes through another on any frame (BVH overlap of every evaluated mesh pair that can meet).
usage: python check_album.py"""
import bpy, sys, os
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
import album
A = album.build((0, 0, 0.75)); album.open_cover(1, 40); album.flip_page(1, 55, 95); album.flip_page(2, 110, 150)
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('album_') and o.name not in ('album_table',)]
# group parts by the board/leaf they belong to (parts of one leaf touch each other on purpose)
def group(o):
    p = o.parent.name if o.parent else o.name
    return p
fails = {}
for f in range(1, 171, 2):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); trees = []
    for o in meshes + [A['table']]:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear()
        trees.append((o, group(o), t))
    for i in range(len(trees)):
        for j in range(i + 1, len(trees)):
            a, b = trees[i], trees[j]
            if a[1] == b[1]: continue
            if a[2].overlap(b[2]):
                fails.setdefault((a[0].name, b[0].name), []).append(f)
for k, v in sorted(fails.items()): print('OVERLAP', k, 'frames', v[0], '..', v[-1], len(v))
print('PAIRS WITH OVERLAP:', len(fails), flush=True)
os._exit(0)

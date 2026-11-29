"""Bake a per-pixel garment mask (top vs. bottoms) for each outfit suit texture from its UV islands:
each UV island is one sewn piece; it counts as BOTTOMS when most of its vertex weight is on leg bones.
Output: textures/<suit>_mask.png (white = bottoms/trousers/shorts, black = top/shirt).
~/bpyenv/bin/python garment_masks.py <kid.blend> <textures dir>"""
import bpy, sys, os
import numpy as np
from PIL import Image, ImageDraw

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=a[0])
OUT = a[1]
LEG = ("UpLeg", "Leg", "Foot", "upperleg", "lowerleg", "foot", "toe", "Toe")
for suit in ("female_casualsuit02", "male_casualsuit02", "male_casualsuit03"):
    o = bpy.data.objects["Kid." + suit]
    me = o.data
    uvl = me.uv_layers.active.data
    gname = {g.index: g.name for g in o.vertex_groups}
    legw = np.zeros(len(me.vertices)); allw = np.zeros(len(me.vertices)) + 1e-9
    for v in me.vertices:
        for g in v.groups:
            allw[v.index] += g.weight
            if any(k in gname.get(g.group, "") for k in LEG):
                legw[v.index] += g.weight
    # UV islands via union-find on (vertex, rounded uv) shared between polygons
    parent = list(range(len(me.polygons)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    key2poly = {}
    for p in me.polygons:
        for li in p.loop_indices:
            k = (me.loops[li].vertex_index, round(uvl[li].uv[0], 4), round(uvl[li].uv[1], 4))
            if k in key2poly:
                ra, rb = find(p.index), find(key2poly[k])
                if ra != rb:
                    parent[ra] = rb
            else:
                key2poly[k] = p.index
    isl = {}
    for p in me.polygons:
        isl.setdefault(find(p.index), []).append(p.index)
    S = 2048
    im = Image.new("L", (S, S), 0); dr = ImageDraw.Draw(im)
    for r, polys in isl.items():
        vs = {v for pi in polys for v in me.polygons[pi].vertices}
        frac = sum(legw[v] for v in vs) / sum(allw[v] for v in vs)
        bottoms = frac > 0.5
        for pi in polys:
            p = me.polygons[pi]
            pts = [(uvl[li].uv[0] * S, (1 - uvl[li].uv[1]) * S) for li in p.loop_indices]
            dr.polygon(pts, fill=255 if bottoms else 0, outline=255 if bottoms else 0)
        print(suit, "island", len(polys), "polys leg-frac", round(frac, 2), "BOTTOMS" if bottoms else "top")
    im.save(os.path.join(OUT, suit + "_mask.png"))
print("masks ok")

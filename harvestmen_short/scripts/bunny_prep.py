"""Rebuild the owner's Bunny Harvestman (MamickaBeeGames, CC BY 4.0) from the salvaged OBJ parts (salvage.json).
- decimate every part for PS1, keep the vertex colours
- the 3 left mid leg sections lost in the damaged upload are rebuilt by mirroring the right ones; holes filled
- axes converted (model: +Z forward, +Y up, +X left  ->  scene: +X forward, +Z up, +Y left)
Saves BLEND with one object per part (TPL_<name>).   usage: python bunny_prep.py SALVAGE.json OUT.blend"""
import sys, json, numpy as np
import bpy, bmesh
src, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
D = {o['name']: o for o in json.load(open(src)) if o['v'] and o['f']}
def make(name, newname, ratio, mirror=False):
    o = D[name]; v = np.array(o['v'], float); xyz = v[:, :3].copy(); col = v[:, 3:6]
    if mirror: xyz[:, 0] *= -1
    xyz = np.stack([xyz[:, 2], xyz[:, 0], xyz[:, 1]], 1)
    bm = bmesh.new(); ca = bm.verts.layers.float_color.new('Col'); bv = [bm.verts.new(p) for p in xyz]
    for b, c in zip(bv, col): b[ca] = (*c, 1)
    for f in o['f']:
        try: bm.faces.new([bv[i] for i in (f[::-1] if mirror else f)])
        except Exception: pass
    for b in [b for b in bm.verts if not b.link_faces]: bm.verts.remove(b)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.holes_fill(bm, edges=bm.edges, sides=40)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('TPL_' + newname); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('TPL_' + newname, me); bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.modifier_apply(modifier='d'); ob.select_set(False)
    print(newname, len(me.vertices), len(me.polygons))
    return ob
for n in D:
    base = n.split('.')[0]
    if base.startswith(('Eye', 'LOST')): continue
    make(n, base + ('_' + n.split('.')[1] if base in ('Sphere', 'Fang', 'joint') else ''), 0.06 if 'Section' in n else 0.05)
for k in (2, 3, 4):
    make(f'{k}RLegMidSection.' + {2: '055', 3: '052', 4: '049'}[k], f'{k}LLegMidSection', 0.06, mirror=True)
bpy.ops.wm.save_as_mainfile(filepath=out)

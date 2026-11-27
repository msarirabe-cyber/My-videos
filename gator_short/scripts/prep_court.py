"""Courtroom: the CC BY courtroom (converted from ASCII FBX with assimp), in metres, logo + SketchUp person removed,
re-textured with Poly Haven CC0 wood / plaster / carpet."""
import bpy, bmesh, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
reset()
objs = import_any(BUILD + '/court_src.glb')
root = wrap(objs, 'COURT')
root.scale = (0.3048,) * 3          # source units are feet
bpy.context.view_layer.update()
ms = [o for o in objs if o.type == 'MESH']
mws = {o.name: o.matrix_world.copy() for o in ms}
print('scaled bounds', bounds(ms))
for o in ms:
    o.parent = None; o.matrix_world = Matrix()
    o.data = o.data.copy(); o.data.transform(mws[o.name])
for o in objs:
    if o.type != 'MESH': bpy.data.objects.remove(o)
bpy.data.objects.remove(root)
bpy.context.view_layer.update()
mn, mx = bounds(ms)
for o in ms:
    o.data.transform(Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))))
bpy.context.view_layer.update()
print('COURT', mn, mx, mx - mn, bounds(ms))
# remove the SketchUp 'Steve' person (every island touching a Steve_* face) and the 'sulogo' logo
for o in ms:
    bm = bmesh.new(); bm.from_mesh(o.data)
    names = [m.name for m in o.data.materials]
    bad = set(i for i, n in enumerate(names) if n.startswith('Steve') or n == 'sulogo')
    seen = set(); dele = []
    for f in bm.faces:
        if f.index in seen or f.material_index not in bad: continue
        st = [f]; seen.add(f.index)
        while st:
            x = st.pop(); dele.append(x)
            for v in x.verts:
                for y in v.link_faces:
                    if y.index not in seen: seen.add(y.index); st.append(y)
    bmesh.ops.delete(bm, geom=dele, context='FACES'); bm.to_mesh(o.data); bm.free()
    if dele: print('removed', o.name, len(dele))
# re-texture
walnut = mat_tex('court_walnut', 'american_walnut_veneer', scale=1.0, tint=(0.62, 0.36, 0.2))
oak = mat_tex('court_wood_light', 'american_walnut_veneer', scale=1.0, tint=(1.6, 1.4, 1.2))
plaster = mat_tex('court_plaster', 'white_plaster_02', tint=(1.0, 0.95, 0.85))
carpet = mat_tex('court_carpet', 'dirty_carpet', scale=1.0, tint=(0.55, 0.25, 0.22))
repl = {'wall5': walnut, 'wood1': walnut, 'Wood_Grain_Stain': walnut, 'Wood_Veneer_01': walnut,
        'wall1': plaster, 'FrontColor': plaster, 'BackColor': plaster, 'rug': carpet, 'rug1': carpet}
ceilm = mat_simple('court_ceiling', (0.8, 0.78, 0.74), 0.8)
for o in ms:
    for i, m in enumerate(o.data.materials):
        if m and m.name in repl: o.data.materials[i] = repl[m.name]
    for mm in (walnut, carpet, ceilm, plaster):
        if mm.name not in [x.name for x in o.data.materials if x]: o.data.materials.append(mm)
    idx = {x.name: i for i, x in enumerate(o.data.materials) if x}
    # SketchUp default-coloured faces: split by what they are
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    cnt = {}
    for ff in bm.faces:
        if o.data.materials[ff.material_index].name != 'court_plaster': continue
        c = ff.calc_center_median(); n = ff.normal
        outer = abs(c.x) > 8.5 or abs(c.y) > 6.2
        if abs(n.z) > 0.9 and c.z < 0.25: k = 'court_carpet'
        elif abs(n.z) > 0.9 and c.z > 2.6: k = 'court_ceiling'
        elif outer and c.z > 0.9: k = 'court_plaster'
        else: k = 'court_walnut'
        ff.material_index = idx[k]; cnt[k] = cnt.get(k, 0) + 1
    print('classified', o.name, cnt)
    bm.to_mesh(o.data); bm.free()
    cube_uv(o, 1.0)
    # assimp gives broken custom normals (renders black): drop them, merge doubles, recompute
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(o.data); bm.free()
    if o.data.has_custom_normals:
        bpy.context.view_layer.objects.active = o
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for p in o.data.polygons: p.use_smooth = False
    o.name = 'COURT_' + o.name
mn, mx = bounds(ms)
bpy.ops.mesh.primitive_plane_add(size=1, location=((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mx.z - 0.01))
cl = bpy.context.object; cl.name = 'COURT_ceiling'; cl.scale = (mx.x - mn.x, mx.y - mn.y, 1)
cl.data.materials.append(ceilm); ms.append(cl)
wrap(ms, 'COURT')
save(BUILD + '/court.blend')

"""Bathroom set (assets/buildings/bathroom_interior, CC BY 4.0 Oguz Kaya): toilet lid opened, broken toilet
normals fixed, water in the bowl. World coordinates = the model's own (metres)."""
from scene import *

TOILET = ('Material2.571', 'Material2.572')
BOWL_C = Vector((2.93, 3.535))          # centre of the bowl opening (x, y)


def fix_normals(o):
    me = o.data
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
        try:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
        except Exception:
            pass
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.update()


def load_bathroom():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=REPO + '/assets/buildings/bathroom_interior/scene.gltf')
    new = [o for o in bpy.data.objects if o not in before]
    cer = pmat('toilet_ceramic', (0.86, 0.86, 0.85), 0.08, coat=0.8)
    for nm in TOILET:
        o = bpy.data.objects[nm]
        for s in o.material_slots:
            s.material = cer
        fix_normals(o)
    lid = bpy.data.objects['Material2.572']
    piv = bpy.data.objects.new('LidHinge', None); link(piv); piv.location = (2.72, 3.535, 0.585)
    mw = lid.matrix_world.copy(); lid.parent = piv; lid.matrix_world = mw
    piv.rotation_euler = (0, math.radians(-98), 0)
    bpy.context.view_layer.update()
    water = make_water()
    return new, water


def bowl_profile():
    """inner wall of the bowl: ray casts from the centre outward at several heights"""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    out = []
    for z in np.linspace(0.30, 0.55, 6):
        rs = []
        for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
            d = Vector((math.cos(a), math.sin(a), 0))
            hit, loc, *_ = sc.ray_cast(dg, Vector((BOWL_C.x, BOWL_C.y, z)), d, distance=0.4)
            rs.append((loc - Vector((BOWL_C.x, BOWL_C.y, z))).length if hit else None)
        out.append((z, rs))
    return out


def water_level():
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    hit, loc, *_ = sc.ray_cast(dg, Vector((BOWL_C.x, BOWL_C.y, 0.56)), Vector((0, 0, -1)), distance=0.5)
    return loc.z if hit else 0.3


WATER_Z = 0.47


def make_water():
    """water surface: a disc fitted to the bowl's inner wall at WATER_Z (ray-cast outline), clear water shader"""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    c = Vector((BOWL_C.x, BOWL_C.y, WATER_Z))
    bm = bmesh.new(); ring = []
    rs = []
    for a in np.linspace(0, 2 * math.pi, 48, endpoint=False):
        d = Vector((math.cos(a), math.sin(a), 0))
        hit, loc, *_ = sc.ray_cast(dg, c, d, distance=0.3)
        rs.append((loc - c).length - 0.003 if hit else 9.0)
    rs = np.array(rs); ok = rs < 0.24
    med = float(np.median(rs[ok]))
    rs = np.where(ok, rs, med)
    # stray rays (through gaps in the bowl mesh) -> neighbour median; never wider than the bowl
    rs = np.array([min(rs[i], np.median(np.take(rs, range(i - 2, i + 3), mode='wrap'))) for i in range(len(rs))])
    rs = np.minimum(rs, 0.215)
    for a, r in zip(np.linspace(0, 2 * math.pi, 48, endpoint=False), rs):
        ring.append(bm.verts.new(c + Vector((math.cos(a), math.sin(a), 0)) * float(r)))
    ctr = bm.verts.new(c)
    for i in range(len(ring)):
        bm.faces.new((ctr, ring[i], ring[(i + 1) % len(ring)]))
    m = pmat('toilet_water', (0.62, 0.72, 0.76), 0.03, coat=1.0)   # clear water over white ceramic: light, glossy
    w = mesh_obj('ToiletWater', bm, m, smooth=False)
    return w

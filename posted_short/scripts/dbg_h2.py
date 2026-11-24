from sets import *
bpy.ops.wm.read_factory_settings(use_empty=True)
e, new = import_usd(WORK + "/house/scene.usdc", HOUSE_SCALE)
for o in new:
    if o.type != 'MESH': continue
    mw = o.matrix_world
    hits = [p.index for p in o.data.polygons if -0.6 < (mw @ p.center).x < 0.0 and 3.5 < (mw @ p.center).y < 4.3 and 1.0 < (mw @ p.center).z < 1.8]
    print(o.name, len(hits))
    if hits:
        pts = np.array([mw @ o.data.vertices[v].co for i in hits for v in o.data.polygons[i].vertices]); print(pts.min(0).round(3), pts.max(0).round(3))

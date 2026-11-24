from sets import *
bpy.ops.wm.read_factory_settings(use_empty=True)
e, new = import_usd(WORK + "/house/scene.usdc", HOUSE_SCALE)
for o in new:
    if o.type != 'MESH': continue
    mw = o.matrix_world
    for p in o.data.polygons:
        c = mw @ p.center
        if -1.1 < c.x < 0.1 and 3.7 < c.y < 4.4 and 0.3 < c.z < 2.5:
            pts = np.array([mw @ o.data.vertices[v].co for v in p.vertices])
            print(o.name, p.index, c.to_tuple(2), (pts.max(0) - pts.min(0)).round(3))

import bpy, sys, numpy as np
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib
lib.reset()
new = lib.import_any(lib.A + 'buildings/modern_apartment_interior/Modern_apartment_interior.usdz')
ms = [o for o in new if o.type == 'MESH']
g = lib.group(new, 'Apartment'); g.scale = (0.01,)*3
bpy.context.view_layer.update()
lo, hi = lib.bb_bounds(ms); print('ALL', lo.round(2), hi.round(2), len(ms))
for o in ms:
    l, h = lib.bb_bounds([o])
    print('M %-40s %-30s %s %s %d' % (o.name[:40], (o.data.materials[0].name if o.data.materials else '')[:30], l.round(2), h.round(2), len(o.data.polygons)))
bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/apt.blend')

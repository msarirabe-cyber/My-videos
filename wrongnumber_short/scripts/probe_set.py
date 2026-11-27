import bpy, sys
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib
which = sys.argv[-1]
lib.reset()
if which == 'shop':
    new = lib.import_any(lib.A + 'buildings/drive_thru_shopping_center/Shopping_Center.usdz')
    ms=[o for o in new if o.type=='MESH']; g = lib.group(new, 'SHOP'); g.scale = (0.0254,)*3
elif which == 'house':
    g, ms = lib.load_asset(lib.A + 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz', 'House', 0, 10.0)
bpy.context.view_layer.update()
lo, hi = lib.bb_bounds(ms); print('ALL', lo.round(2), hi.round(2))
for o in ms:
    l, h = lib.bb_bounds([o]); print('M', o.name, [m.name for m in o.data.materials if m][:3], l.round(2), h.round(2), len(o.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/%s.blend' % which)

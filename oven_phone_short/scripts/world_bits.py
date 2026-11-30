"""Apartment set-up for oven_phone_short (from microwave_short/scripts/world.py measurements)."""
from props2 import *

TABLE_TOP = 0.7715      # dining table used as his desk (x 1.97..3.94, y -1.83..-0.67)
DESK_X = 3.315
BACK_TOP = 0.869        # back kitchen counter (x 2.20..4.79, front y 2.16, wall 2.703)
ISLAND_TOP = 0.8495
LAP_Y = -1.55           # laptop base centre (near the table edge, within his reach)


def table_top():
    src = bpy.data.objects['Material3.018']
    me = src.data.copy(); top = bpy.data.objects.new('TableTop', me); link(top)
    top.matrix_world = src.matrix_world.copy(); bpy.context.view_layer.update()
    mwi = top.matrix_world.inverted()
    for v in me.vertices:
        w = top.matrix_world @ v.co; w.z = TABLE_TOP; v.co = mwi @ w
    for p in me.polygons:
        p.flip() if (top.matrix_world.to_3x3() @ p.normal).z < 0 else None
    return top


def apt_basics(screen='browser'):
    table_top()
    img = VID + f'/build/{screen}.png'
    if not os.path.exists(img):
        browser_image(VID + '/build/browser.png'); browser_image(VID + '/build/browser_sub.png', subscribe=True)
    lap = build_laptop((DESK_X, LAP_Y, TABLE_TOP), 0.0, img)
    lights = {}
    for i, (x, y) in enumerate([(3.0, -1.2), (4.4, 0.6), (1.2, -0.6), (2.6, 0.9), (3.6, 1.9)]):
        lights[f'ceil{i}'] = area(f'Ceil{i}', (x, y, 2.30), (0, 0, 0), 0.5, 170, (1.0, 0.72, 0.45), 'DISK')
    return dict(laptop=lap, lights=lights)

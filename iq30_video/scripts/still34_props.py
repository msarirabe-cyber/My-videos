"""stills: vehicles (3 cars + recolours, bus, van, ambulance) and the built props, raw + PS1."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build34 import *
args = sys.argv[sys.argv.index('--') + 1:]; OUT, WHAT, MODE = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('floor', (0.35, 0.35, 0.36), rough=0.8); bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.data.materials.append(fl)
world((0.62, 0.72, 0.9), 0.8); sun((50, 0, 140), 3.0); objs = []
if WHAT == 'vehicles':
    for i, (k, col) in enumerate((('coupe66', (0.15, 0.45, 0.4)), ('wagon', None), ('coupe2', None), ('coupe66', None), ('wagon', (0.2, 0.3, 0.7)), ('coupe2', (0.75, 0.7, 0.2)))):
        c = load_car(k, 'CAR%d' % i, col, loc=(-9 + i * 3.4, 0, 0), heading=math.radians(-35)); c.scale = (1.5,) * 3; objs.append(c)
    b = load_bus(loc=(-6, 9, 0), heading=math.radians(-90)); b.scale = (0.9,) * 3; objs.append(b)
    v = load_van('VAN', loc=(2.5, 9, 0), heading=math.radians(-35)); objs.append(v)
    a = load_van('AMBULANCE', True, loc=(8.5, 9, 0), heading=math.radians(-35)); objs += [a] + list(a.children)
    camera((0, -15, 6.5), (0, 4, 0.8), 30)
else:
    items = []
    w, p = make_watch(); w.location = (-0.75, 0, 0.032); w.rotation_euler.y = math.radians(90); items += p
    m = make_ski_mask(); m.location = (-0.45, 0.05, 0.14); items.append(m)
    s, p = make_sack(); s.location = (-0.05, 0.1, 0.33); items += p
    for i in range(3):
        r, p = make_toilet_roll('ROLL%d' % i); r.location = (0.28 + 0.13 * i, -0.15, 0.0575 if i < 2 else 0.055); r.rotation_euler.x = math.radians(90 if i == 2 else 0)
        if i == 2: r.location.z = 0.0585
        items += p
    k, p = make_knife(); k.location = (0.25, 0.15, 0.0135); k.rotation_euler = (math.radians(90), 0, math.radians(20)); items += p
    sg, p = make_stop_sign('SIGN', (1.0, 0.6, 0), math.radians(160)); items += p
    a = make_arrow('ARROW', (-0.3, -1.1, 0), math.radians(90), 1.4, 0.45); items.append(a)
    st, p = make_stretcher(); st.location = (-1.0, 1.6, 0); st.rotation_euler.z = math.radians(10); items += p
    bu = make_bumper(); bu.location = (0.7, -0.6, 0.07); bu.rotation_euler.z = math.radians(-20); items.append(bu)
    gl = make_glass_shards('GLASS', 60, (0.6, 0.4)); gl.location = (1.25, -0.9, 0); items.append(gl)
    sm = make_steam('STEAM', (1.6, 0.2, 0)); sm.scale = (0.5,) * 3; items.append(sm)
    for o in items: print('PROP', o.name, [round(x, 3) for x in o.dimensions])
    objs = items
    camera((0.15, -3.6, 1.6), (0.15, 0.3, 0.35), 32)
if MODE == 'ps1': ps1.textures(objs, 64); ps1.wobble([o for o in objs if o.type == 'MESH'], 0.004)
n = f'{OUT}/{WHAT}'
if MODE == 'raw': render(n + '_raw.png', 960, 540, 16)
else: render(n + '_ps1lo.png', 480, 270, 16); ps1.post(n + '_ps1lo.png', n + '_ps1.png', (960, 540))
os._exit(0)

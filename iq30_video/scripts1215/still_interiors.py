"""stills: how the no-interior sets are shot.
pp_out / pp_in: power plant -> its raised glass booth is the control room (console + operator inside, cooling tower
outside). tower_out / tower_in: air-traffic tower glass cab (controller + console inside, Yak42 circling outside).
usage: python still_interiors.py -- OUTDIR view"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Vector
import sets1215 as S
from build import camera, mat, pose_idle, upright, area
from cast1215 import load_role, eval_bbox
from props1215 import make_console, make_swivel_chair, make_banana, make_donut
import ps1
OUT = sys.argv[sys.argv.index('--') + 1]; view = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def gnd(col=(0.25, 0.27, 0.22)):
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.01)); bpy.context.object.data.materials.append(mat('gnd', col, rough=0.9))
def person(role, at, heading, z):
    arm, ms, ex = load_role(role); pose_idle(arm, at, heading); upright(arm, [20]); sc.frame_set(20)
    lo, hi = eval_bbox(ms); arm.location.z += z - lo.z; bpy.context.view_layer.update(); return arm, ms
if view.startswith('pp'):
    gnd(); h, ms = S.load_power_plant((0, 0, 0), 0, S.PP_SCALE); S.look_golden(); B = S.pp_booth(ms)
    print('WIN', [(tuple(round(x, 2) for x in c), tuple(round(x, 2) for x in n)) for c, n in B['windows']])
    z = B['floor']; x0, x1 = B['x']; y0, y1 = B['y']
    con, btns = make_console(); con.location = (x0 + 0.45, (y0 + y1) / 2, z); con.rotation_euler.z = math.radians(90)
    ch = make_swivel_chair(); ch.location = (x0 + 1.5, (y0 + y1) / 2, z)
    arm, pm = person('operator', (x0 + 1.25, (y0 + y1) / 2), -90, z)
    L = bpy.data.objects.new('ROOM', bpy.data.lights.new('ROOM', 'AREA')); sc.collection.objects.link(L)
    L.data.energy = 120; L.data.size = 1.5; L.data.color = (1.0, 0.9, 0.75); L.location = ((x0 + x1) / 2, (y0 + y1) / 2, B['ceil'] - 0.15)
    if view == 'pp_out': camera(((x0 + x1) / 2 + 1.5, y0 - 5.0, z + 1.4), (x0 + 1.0, (y0 + y1) / 2, z + 1.1), 32)
    else: camera((x0 + 2.4, y0 + 0.6, z + 1.55), (x0 + 0.9, y1 - 0.2, z + 1.3), 22)
else:
    gnd((0.3, 0.32, 0.3)); h, ms = S.load_tower((0, 0, 0), 0, 42); S.look_dusk(0.6)
    C = S.tower_cab(ms); z = C['floor']
    con, btns = make_console(width=1.6); con.location = (0, 2.7, z); con.rotation_euler.z = math.radians(180)
    ch = make_swivel_chair(); ch.location = (1.1, 1.2, z)
    arm, pm = person('controller', (0.2, 1.6), 0, z)
    L = bpy.data.objects.new('CAB', bpy.data.lights.new('CAB', 'AREA')); sc.collection.objects.link(L)
    L.data.energy = 150; L.data.size = 2.0; L.data.color = (1.0, 0.92, 0.8); L.location = (0, 0, z + 3.0)
    if view == 'tower_out':
        yk, yms = S.load_yak((-60, 70, 48), 150, 36); camera((3.5, -9.0, z + 1.6), (0.2, 1.6, z + 1.2), 30)
    else:
        yk, yms = S.load_yak((-45, 40, 36), 160, 36); camera((2.4, -1.0, z + 1.45), (-0.2, 2.4, z + 1.45), 22)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.render.filepath = f'{OUT}/int_{view}_raw.png'; bpy.ops.render.render(write_still=True)
mm = [o for o in sc.objects if o.type == 'MESH']; ps1.textures(mm, 64)
sc.render.resolution_x, sc.render.resolution_y = 480, 270
sc.render.filepath = f'{OUT}/int_{view}_lo.png'; bpy.ops.render.render(write_still=True)
ps1.post(f'{OUT}/int_{view}_lo.png', f'{OUT}/int_{view}_ps1.png', (960, 540))
os._exit(0)

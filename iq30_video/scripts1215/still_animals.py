"""stills: every animal of scenes 12-15 in its poses (raw + PS1 pass).
dog = german_shepherd (stand, sit, ears up); crows = low_poly_crow (perched, flap); raccoon = low_poly_raccoon_run
(run clip frame, standing on hind legs, paws up); cow = cow; horse = horse."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Vector
from animals1215 import *
import sets1215  # adds scripts/ to the path
from build import camera, mat
import sets1215 as S
import ps1
OUT = sys.argv[sys.argv.index('--') + 1]; which = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat('gnd', (0.42, 0.42, 0.4), rough=0.9))
S.look_golden()
if which == 'small':
    h, dog, dm = load_dog('DOG', (-0.9, 0, 0), 90)
    h2, dog2, dm2 = load_dog('DOG2', (-0.2, 0.9, 0), 120); dog_ik(dog2); dog_sit(dog2)
    c, cr, cm = load_crow('CROW', (0.35, -0.2, 0), 70); crow_wings(cr, 1.0)
    c2, cr2, cm2 = load_crow('CROW2', (0.65, 0.2, 0.25), 90); crow_wings(cr2, -1.0)
    r, ra, rm = load_raccoon('RAC', (1.0, -0.1, 0), 90); sc.frame_set(6)
    r2, ra2, rm2 = load_raccoon('RAC2', (1.5, 0.3, 0), 30); racc_static(ra2); racc_stand(ra2)
    r3, ra3, rm3 = load_raccoon('RAC3', (2.0, 0.1, 0), 60); racc_static(ra3); racc_stand(ra3, paws_up=1.0)
    camera((0.6, -3.6, 1.1), (0.55, 0.2, 0.35), 32)
else:
    co, _, com = load_cow('COW', (-1.5, 0, 0), 90)
    ho, har, hm = load_horse('HORSE', (2.0, 1.0, 0), 90)
    camera((0.3, -8.5, 2.0), (0.3, 0.5, 0.9), 32)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.render.filepath = f'{OUT}/animals_{which}_raw.png'; bpy.ops.render.render(write_still=True)
ms = [o for o in sc.objects if o.type == 'MESH']; ps1.textures(ms, 64)
sc.render.resolution_x, sc.render.resolution_y = 480, 270
sc.render.filepath = f'{OUT}/animals_{which}_lo.png'; bpy.ops.render.render(write_still=True)
ps1.post(f'{OUT}/animals_{which}_lo.png', f'{OUT}/animals_{which}_ps1.png', (960, 540))
os._exit(0)

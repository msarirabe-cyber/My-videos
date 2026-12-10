import bpy, sys, os
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import j_set as J
OUT = f'{J.VID}/outputs/stills'
J.su.clear(); sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = 540; sc.render.resolution_y = 960; sc.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 2000
def look(loc, tgt, lens):
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
def shot(name):
    sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('STILL', name)
J.space_world(sc); J.space_lights(sc); e = J.earth(sc)
look((0, -24, 3), (0, 0, 0), 35); shot('j_earth')
g = J.atoms(sc); look(J.ATOM_C + Vector((1.2, -5.5, 2.0)), J.ATOM_C + Vector((0, 0, -0.5)), 30); shot('j_atoms')
root, piv, plank = J.seesaw(sc)
r, arm, ms, res = J.man(sc, Vector((0, 0, 0)), 0.0, name='SRC'); sc.frame_set(1)
pile = J.people_pile(sc, ms, arm, plank, 1)
r.hide_render = True
for o in ms: o.hide_render = True
piv.rotation_euler = (0, -0.12, 0)
look(J.SEESAW_C + Vector((8, -34, 8)), J.SEESAW_C + Vector((0, 0, 3)), 35); shot('j_seesaw')
os._exit(0)

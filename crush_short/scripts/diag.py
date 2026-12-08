import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cs import *
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
root, bar = load_bar()
mn_arm, mn_meshes, _ = load_man_seated(60)
wroot, warm, wme = load_woman(1.3); seat_woman(wroot, warm, wme)
wroot.location = Vector((WOM_X, SEAT_Y - 0.14, 0.9)); bpy.context.view_layer.update()
for _ in range(6):
    z = lowest_over_seat(wme); wroot.location.z -= (z - SEAT_Z - 0.003); bpy.context.view_layer.update()
sc.frame_set(2)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
sc.render.resolution_x = sc.render.resolution_y = 700
for nm, loc, rot, sc_ in (('top', (-5.8, 18.5, 20), (0, 0, 0), 5.0), ('side', (0, 18.1, 1.0), (math.pi / 2, 0, -math.pi / 2), 5.0)):
    cam.data.ortho_scale = sc_; cam.location = loc if nm == 'top' else (-2.0, 18.1, 1.0); cam.rotation_euler = rot
    if nm == 'side': cam.location = (5.0, 18.1, 1.0); cam.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    sc.render.filepath = f'/tmp/claude-0/s/700091357148/scratchpad/diag_{nm}.png'; bpy.ops.render.render(write_still=True)
print('MAN HIPS', wpos(mn_arm, 'Hips'), 'WOM', wroot.location)
os._exit(0)

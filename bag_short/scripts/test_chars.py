import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, bpy, math
from mathutils import Vector
lib.clear()
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.07, 0.12, 1)
C = lib.coll('chars')
jam = lib.load_cool('jamie', 'Jamie', (0, 0, 0), col=C)
fr = lib.load_cool('friend', 'Friend', (1.2, 0, 0), col=C)
gi = lib.load_girl('Cashier', (-1.2, 0, 0), col=C)
for ch, x in ((jam, 0), (fr, 1.2), (gi, -1.2)):
    lib.pose_with(ch, [('idle_standing', 0.5, 3.0)], (x, 0), 0)
sc.frame_set(20)
bag = lib.plastic_bag(jam, C)
lib.scarf(fr, C)
bpy.ops.object.light_add(type='AREA', location=(1.5, -3, 3)); L = bpy.context.object; L.data.energy = 600; L.data.size = 2
L.rotation_euler = (Vector((0, 0, 1)) - L.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='AREA', location=(-2, 2, 2.5)); R = bpy.context.object; R.data.energy = 300; R.data.color = (0.5, 0.7, 1)
R.rotation_euler = (Vector((0, 0, 1.5)) - R.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(lib.mat('fl', (0.3, 0.3, 0.3), 0.8))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def shot(t, d, lens, fn):
    cam.data.lens = lens; cam.location = Vector(t) + Vector((0, -d, 0.05))
    cam.rotation_euler = (Vector(t) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
W = lib.WORK
shot((0, 0, 0.95), 6.5, 35, W + '/t_all.png')
h = lib.bone_head(jam.arm, 'Head'); shot((h.x, h.y, h.z + 0.08), 0.9, 50, W + '/t_jamie_face.png')
h = lib.bone_head(fr.arm, 'Head'); shot((h.x, h.y, h.z + 0.08), 0.9, 50, W + '/t_friend_face.png')
bpy.ops.wm.save_as_mainfile(filepath='/root/test_chars.blend')

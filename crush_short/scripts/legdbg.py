import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots_c.py')).read().split("if __name__ == '__main__':")[0]
exec(compile(src, 'shots_c', 'exec'))
ctx = build(); sc = ctx['sc']; sc.frame_set(60)
for n in ('Cube.018',): bpy.data.objects[n].hide_render = True
W = ctx['warm'].matrix_world
for b in ctx['warm'].pose.bones: print('WB', b.name, [round(x, 2) for x in W @ b.head], [round(x, 2) for x in W @ b.tail])
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
cam.location = (-3.2, 18.3, 0.6); cam.rotation_euler = (Vector((-6, 18.3, 0.6)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x, sc.render.resolution_y = 600, 600; sc.render.filepath = '/tmp/claude-0/s/700091357148/scratchpad/leg.png'; bpy.ops.render.render(write_still=True)
os._exit(0)

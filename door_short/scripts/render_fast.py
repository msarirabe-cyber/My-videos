import bpy,os
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
sc=bpy.context.scene; sc.cycles.samples=10; sc.render.filepath='/home/user/My-videos/door_short/frames/f_'
sc.render.use_overwrite=False; sc.render.use_placeholder=True
bpy.ops.render.render(animation=True)
os._exit(0)

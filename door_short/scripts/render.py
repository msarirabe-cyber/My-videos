import bpy
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
sc=bpy.context.scene; sc.render.filepath='/home/user/My-videos/door_short/frames/f_'; sc.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)

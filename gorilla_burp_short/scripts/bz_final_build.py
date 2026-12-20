"""Build the final scene once, pack every texture into the .blend, save it for all render sessions."""
import bpy, sys, os
sys.path.insert(0, '/tmp/work/burp/scripts')
import bz_scene, bz_layout as L
S = bz_scene.build(samples=24)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 1280, 100
sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.use_motion_blur = False
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.frame_start, sc.frame_end = 1, L.LAST
sc.render.use_persistent_data = True
try: bpy.ops.file.pack_all()
except Exception as e: print('PACK WARN', e)
for im in bpy.data.images:
    if im.source == 'SEQUENCE': print('SEQ', im.name, im.filepath)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/final_scene.blend', compress=True)
print('SAVED')

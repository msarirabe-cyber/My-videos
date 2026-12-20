import bpy, sys, os
B = '/mnt/project-files/gorilla_burp_short/build'; OUT = '/mnt/project-files/gorilla_burp_short/frames'
bpy.ops.wm.open_mainfile(filepath=B + '/final_scene.blend')
for im in bpy.data.images:
    if im.source == 'SEQUENCE': im.filepath = B + '/phone_seq/0001.png'; im.reload()
sc = bpy.context.scene
for f in [f for f in range(11, 54) if (f - 1) % 3 != 0]:
    if os.path.exists(f'{OUT}/f{f:04d}.png'): continue
    sc.frame_set(f); p = f'{OUT}/f{f:04d}.png'; sc.render.filepath = p + '.tmp.png'
    bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.png', p); print('DONE FRAME', f, flush=True)

"""Fast check renders (Workbench, textured) of every frame. usage: -- full.blend outdir f0 f1"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene
s.render.engine = 'BLENDER_WORKBENCH'
s.display.shading.light = 'STUDIO'
s.display.shading.color_type = 'TEXTURE'
s.display.shading.show_shadows = True
s.display.shading.show_cavity = True
s.render.resolution_x, s.render.resolution_y = 360, 640
s.render.use_motion_blur = False
s.view_settings.view_transform = 'Standard'
os.makedirs(a[1], exist_ok=True)
t0 = time.time()
frames = [int(x) for x in a[4].split(',')] if len(a) > 4 else range(int(a[2]), int(a[3]) + 1)
for f in frames:
    s.frame_set(f)
    s.render.filepath = os.path.join(a[1], f'{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    if f % 50 == 0:
        print('R', f, round(time.time() - t0), flush=True)
print('DONE', round(time.time() - t0))

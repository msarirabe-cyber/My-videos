import bpy, sys, os
a = sys.argv[sys.argv.index('--')+1:]
blend, f0, f1, step, out, res, samples = a[0], int(a[1]), int(a[2]), int(a[3]), a[4], int(a[5]), int(a[6])
bpy.ops.wm.open_mainfile(filepath=blend)
scn = bpy.context.scene
scn.render.resolution_x, scn.render.resolution_y = res, res*16//9
scn.cycles.samples = samples
os.makedirs(out, exist_ok=True)
for f in range(f0, f1+1, step):
    fp = f'{out}/f{f:04d}.png'
    if os.path.exists(fp): continue
    scn.frame_set(f); scn.render.filepath = fp; bpy.ops.render.render(write_still=True)

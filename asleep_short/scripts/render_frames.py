"""render frames from a saved blend: python render_frames.py <blend> <outdir> <w> <h> <spp> <frames: 1,5,9 or 1-100>"""
import bpy, sys, os
blend, out, w, h, spp, fr = sys.argv[-6:]
bpy.ops.wm.open_mainfile(filepath=blend)
scn = bpy.context.scene
scn.render.resolution_x, scn.render.resolution_y = int(w), int(h)
scn.cycles.samples = int(spp)
frames = []
for part in fr.split(','):
    if '-' in part:
        a, b = part.split('-'); frames += list(range(int(a), int(b) + 1))
    else:
        frames.append(int(part))
os.makedirs(out, exist_ok=True)
for f in frames:
    scn.frame_set(f)
    scn.render.filepath = os.path.join(out, f'{f:04d}.png')
    bpy.ops.render.render(write_still=True)

from sets import *
import time
mode = sys.argv[-1]
scn, cam = setup((720, 1280)); sun(3.5)
S = store()
idiot = dress(character('idiot')); animate(idiot, [('idle_still', 0.5, 3.0)], (-1.75, -0.25), 90)
look(cam, (-2.9, -1.6, 1.65), (-1.6, -0.15, 1.15), lens=24)
scn.eevee.taa_render_samples = 8
if 'noshadow' in mode:
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type != 'SUN': o.data.use_shadow = False
if 'cycles' in mode:
    scn.render.engine = 'CYCLES'; scn.cycles.samples = 12; scn.cycles.use_denoising = True; scn.cycles.device = 'CPU'
    scn.cycles.max_bounces = 3; scn.render.use_persistent_data = True
for f in range(1, 3):
    scn.frame_set(f); scn.render.filepath = f'/tmp/claude-0/-home-user-My-videos/92ca3773-f3a4-5627-9163-0c4b2a0d69a1/scratchpad/sp/{mode}{f}.png'
    t0 = time.time(); bpy.ops.render.render(write_still=True); print('FRAME', mode, f, round(time.time() - t0, 1))

from sets import *
import time
scn, cam = setup((720, 1280)); sun(3.5)
S = store()
idiot = dress(character('idiot')); animate(idiot, [('idle_still', 0.5, 3.0)], (-1.75, -0.25), 90)
scn.eevee.taa_render_samples = int(sys.argv[-1])
look(cam, (-2.9, -1.6, 1.65), (-1.6, -0.15, 1.15), lens=24)
scn.frame_start, scn.frame_end = 1, 4
scn.render.filepath = '/tmp/claude-0/-home-user-My-videos/92ca3773-f3a4-5627-9163-0c4b2a0d69a1/scratchpad/sp/f'
scn.render.image_settings.file_format = 'PNG'
t = time.time()
for f in range(1, 5):
    scn.frame_set(f); scn.render.filepath = f'/tmp/claude-0/-home-user-My-videos/92ca3773-f3a4-5627-9163-0c4b2a0d69a1/scratchpad/sp/f{f}.png'
    t0 = time.time(); bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t0, 1))

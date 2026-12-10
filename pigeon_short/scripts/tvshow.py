"""render the TV programme frames: usage tvshow.py -- OUT_DIR X0 X1 N   (ball rolls from X0 to X1 over N pictures)"""
import sys, os, bpy; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index('--') + 1:]; out, x0, x1, n = a[0], float(a[1]), float(a[2]), int(a[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
import set_p
s, ball, cam = set_p.ball_scene_image(f'{out}/_probe.png', x0); s.eevee.taa_render_samples = 8
for i in range(1, n + 1):
    if os.path.exists(f'{out}/tv_{i:04d}.png'): continue
    t = (i - 1) / max(1, n - 1); ball.location.x = x0 + (x1 - x0) * t
    ball.location.z = 0.5 + 1.2 * abs(__import__('math').sin(t * 3 * 3.14159))     # bounces 3 times across
    ball.rotation_euler.y = 6 * t
    s.render.filepath = f'{out}/tv_{i:04d}.png'; bpy.ops.render.render(write_still=True)
os._exit(0)

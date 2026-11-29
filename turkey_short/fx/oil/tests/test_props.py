import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, math
import common as C, props as P
C.reset_scene(); C.setup_render((720, 1280), samples=int(os.environ.get('SAMPLES', 48)))
C.world_hdri('abandoned_garage', 0.8)
C.floor_plane(8)
s = P.fryer_setup((0, 0, 0))
tk = P.turkey(frost=False); tk.location = (-0.55, 0.15, 0.0); tk.rotation_euler.z = 0.6
rk = P.fryer_rack(); rk.location = (-0.55, -0.35, 0)
hk = P.lift_hook(); hk.location = (-0.3, -0.35, 0.0); hk.rotation_euler = (0, -0.25, 0); hk.location.z = 0.03
al = P.smoke_alarm(); al.location = (0.2, 0.3, 0.6); al.rotation_euler.x = math.pi * 0.7
P.alarm_blink(al, 1, 10)
C.add_camera((0.3, -2.3, 1.25), (-0.1, 0, 0.3), lens=32)
C.area_light('key', (-1.5, -1.5, 2.0), (0, 0, 0.3), 300, 1.5)
C.area_light('rim', (1.2, 1.8, 1.5), (0, 0, 0.3), 400, 1.0)
t = time.time()
C.render_still(os.path.join(os.path.dirname(__file__), 'props_overview.png'))
print('render s', time.time() - t)

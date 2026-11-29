import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, math
import common as C, props as P
C.reset_scene(); C.setup_render((720, 1280), samples=int(os.environ.get('SAMPLES', 24)))
C.world_hdri('abandoned_garage', 0.8)
C.floor_plane(4)
frost = os.environ.get('FROST', '0') == '1'
tk = P.turkey(frost=frost)
tk.rotation_euler.z = float(os.environ.get('ROTZ', '2.4'))
bpy.context.view_layer.update()
print('DIMS', tuple(round(d, 3) for d in tk.dimensions), 'verts', len(tk.data.vertices))
C.add_camera((0.62, -0.62, 0.5), (-0.02, 0, 0.07), lens=50)
C.area_light('key', (-0.8, -0.8, 1.2), (0, 0, 0.1), 80, 0.8)
C.area_light('rim', (0.6, 0.9, 0.7), (0, 0, 0.1), 120, 0.6)
C.render_still(os.path.join(os.path.dirname(__file__), os.environ.get('OUT', 'turkey_shape.png')))

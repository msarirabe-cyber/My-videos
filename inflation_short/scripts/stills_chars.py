"""Checkpoint 1: one still per character (full body + face close-up)."""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from cast import *
OUT = VID + '/stills/'
which = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['king', 'baker', 'townsman0', 'townsman1', 'townsman2', 'townswoman', 'modern']
B = {'king': king, 'baker': baker, 'townswoman': townswoman, 'modern': modern_man,
     'townsman0': lambda: townsman(0), 'townsman1': lambda: townsman(1), 'townsman2': lambda: townsman(2)}
for w in which:
    reset(); render_setup((540, 960), 48); daylight(strength=0.8, sun_energy=3.5)
    bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(pbr('ground', (0.2, 0.17, 0.13), 0.9, noise=0.4, noise_scale=3, bump=0.2))
    c = B[w](); pose_idle(c)
    mn, mx = bounds(c['meshes']); h = mx[2]
    area('rim', (1.2, 2.2, 2.4), (0, 0, 1.3), energy=900, size=1.5, color=(1, 0.9, 0.75))
    cam = camera(lens=40)
    look(cam, (1.6, -4.4, 1.25), (0, 0, h * 0.52)); render(OUT + 'char_%s_full.png' % w)
    head = bone_head(c, 'Head')[0]
    cam.data.lens = 85
    look(cam, (head.x + 0.45, head.y - 1.35, head.z + 0.12), (head.x, head.y, head.z + 0.02)); render(OUT + 'char_%s_face.png' % w)

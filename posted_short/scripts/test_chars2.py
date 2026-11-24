from lib import *
import props as P
OUT = sys.argv[-1]
scn, cam = setup((1080, 960))
sun(3.2)
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(tex_mat('fl', 'large_grey_tiles', 1))
for i, lk in enumerate(['clerk', 'idiot', 'cop']):
    ch = character(lk); dress(ch)
    animate(ch, [('idle_still', 0.5, 3.0)], at=((i - 1) * 0.95, 0), heading=-20 if i == 1 else 0)
look(cam, (0.0, -4.4, 1.25), (0, 0, 0.95), lens=40); render(OUT + "/chars_front.png", 30)
look(cam, (2.4, 2.9, 1.6), (0, 0, 1.0), lens=40); render(OUT + "/chars_back.png", 30)
look(cam, (0.0, -1.1, 1.62), (0, 0, 1.55), lens=55); render(OUT + "/idiot_face.png", 30)

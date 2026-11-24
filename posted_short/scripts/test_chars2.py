from lib import *
OUT = sys.argv[-1]
scn, cam = setup((1080, 960))
sun(3.2)
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(tex_mat('fl', 'concrete_floor_02', 4))
chars = []
for i, lk in enumerate(['clerk', 'idiot', 'cop']):
    ch = character(lk, at=((i - 1) * 0.95, 0, 0)); dress(ch)
    seq = mocap.Sequence(30); seq.add('idle_still', 0.5, 3.0)
    res = mocap.apply(ch['arm'], seq, start_frame=1, at=((i - 1) * 0.95, 0), heading=-15 if i==1 else 0)
    chars.append(ch)
look(cam, (0.0, -4.4, 1.25), (0, 0, 0.95), lens=40); render(OUT + "/chars2.png", 30)
look(cam, (2.2, 2.6, 1.5), (0, 0, 1.0), lens=40); render(OUT + "/chars2_back.png", 30)
look(cam, (0.95, -1.0, 1.75), (0.95, 0, 1.65), lens=50); render(OUT + "/cop_face.png", 30)

from lib import *
import props as P
OUT = sys.argv[-1]
scn, cam = setup((900, 900)); sun(3.2)
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(tex_mat('fl', 'large_grey_tiles', 1))
ch = character('idiot', at=(0, 0, 0)); dress(ch)
seq = mocap.Sequence(30); seq.add('walk', 0.0, 2.0)
res = mocap.apply(ch['arm'], seq, start_frame=1, at=(0, 0), heading=0)
cop = character('cop', at=(3, 0, 0)); dress(cop)
seq = mocap.Sequence(30); seq.add('idle_still', 0.5, 2.0); mocap.apply(cop['arm'], seq, start_frame=1, at=(3, 0), heading=0)
bag = P.backpack('openbag', open_top=True); bag.location = (-3, 0, 0); bpy.context.view_layer.update(); P.fill_bag(bag)
bpy.context.scene.frame_set(20)
hx = res.hips[19]
look(cam, (hx[0] + 1.2, hx[1] + 1.8, 1.6), (hx[0], hx[1], 1.15), lens=35); render(OUT + "/bp_back.png", 20)
look(cam, (hx[0] - 0.6, hx[1] - 1.3, 1.5), (hx[0], hx[1], 1.25), lens=35); render(OUT + "/bp_front.png", 20)
look(cam, (3.0, -0.9, 1.85), (3, 0, 1.72), lens=50); render(OUT + "/cop_face2.png", 20)
look(cam, (-3.0, -0.12, 1.15), (-3, 0, 0.3), lens=40); render(OUT + "/bag_top.png", 20)

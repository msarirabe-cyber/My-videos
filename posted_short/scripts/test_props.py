from lib import *
import props as P
OUT = sys.argv[-1]
scn, cam = setup((1080, 1080))
sun(3.0)
bpy.ops.mesh.primitive_plane_add(size=6); bpy.context.object.data.materials.append(tex_mat('fl', 'laminate_floor_02', 3))
items = []
def place(o, x, y, rz=0, z=0): o.location = (x, y, z); o.rotation_euler[2] = math.radians(rz); return o
place(P.backpack('bp'), -0.45, 0.25, 20)
place(P.backpack('bpo', open_top=True), 0.15, 0.3, -10)
for i in range(4): place(P.snack_bag(f'sn{i}', i), -0.15 + i * 0.12, -0.25, 10 * i - 15)
for i in range(4): place(P.can(f'cn{i}', i), 0.45 + 0.07 * (i % 2), -0.05 + 0.08 * (i // 2))
h = P.headphones('hp'); place(h, -0.65, -0.3, 30, 0.045); h.rotation_euler[0] = math.radians(90)
place(P.ball_cap('cap'), 0.55, -0.4, 200, 0.0)
place(P.police_cap('pcap'), -0.75, 0.6, 20)
r, s = P.phone('ph'); place(r, 0.5, 0.45, 0, 0.0043); r.rotation_euler[0] = math.radians(-90)
place(P.handcuffs('cuffs'), 0.15, -0.55, 0, 0.005); bpy.data.objects['cuffs'].rotation_euler[0] = math.radians(90)
c, s2 = P.computer('pc'); place(c, -0.1, 1.0, 0)
look(cam, (0.0, -1.7, 1.5), (-0.05, 0.15, 0.1), lens=32)
render(OUT + "/props.png", 1)

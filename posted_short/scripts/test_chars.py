from lib import *
OUT = sys.argv[-1]
scn, cam = setup((900, 800))
sun()
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(tex_mat('fl', 'concrete_floor_02', 4))
chars = []
for i, lk in enumerate(['clerk', 'idiot', 'cop']):
    ch = character(lk, at=((i - 1) * 0.9, 0, 0))
    seq = mocap.Sequence(30); seq.add('idle_still', 0.5, 3.0)
    res = mocap.apply(ch['arm'], seq, start_frame=1, at=((i - 1) * 0.9, 0), heading=0)
    chars.append(ch)
for m in bpy.data.materials:
    pass
look(cam, (0.0, -4.6, 1.2), (0, 0, 0.95), lens=40)
render(OUT + "/chars.png", 30)
look(cam, (0.0, -0.9, 1.62), (0, 0, 1.6), lens=50)
render(OUT + "/face.png", 30)
for m in bpy.data.materials:
    if m.name.startswith('idiot'):print(m.name)
ob = chars[1]['meshes']
for o in ob:
    if o.data.shape_keys: print(o.name, [k.name for k in o.data.shape_keys.key_blocks][:60])

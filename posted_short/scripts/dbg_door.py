from sets import *
scn, cam = setup((360, 640)); sun(3.5)
e, new, door, hinge, db = house((0, 0, 0))
print('door', door.name, len(door.data.polygons), door.matrix_world.translation, door.parent.name, [m.name for m in door.data.materials], door.hide_render)
mn, mx = db; print(mn, mx)
for p in door.data.polygons: print(p.normal, p.center, p.material_index)
uv = door.data.uv_layers[0].data
print([tuple(round(c, 3) for c in uv[l].uv) for l in range(len(uv))])
hinge.rotation_euler[2] = math.radians(60); look(cam, (mn[0] + 0.45, mx[1] + 3, 1.4), (mn[0] + 0.45, mx[1], 1.3), lens=35)
from common import render_setup
render_setup(scn, 'quick'); scn.render.filepath = '/tmp/claude-0/-home-user-My-videos/92ca3773-f3a4-5627-9163-0c4b2a0d69a1/scratchpad/door.png'; bpy.ops.render.render(write_still=True)
door.modifiers.clear()
scn.render.filepath = '/tmp/claude-0/-home-user-My-videos/92ca3773-f3a4-5627-9163-0c4b2a0d69a1/scratchpad/door2.png'; bpy.ops.render.render(write_still=True)
m = pbr('testred', (1, 0, 0), 0.5); door.data.materials[0] = m
scn.render.filepath = '/tmp/claude-0/-home-user-My-videos/92ca3773-f3a4-5627-9163-0c4b2a0d69a1/scratchpad/door3.png'; bpy.ops.render.render(write_still=True)
print('ws', [ (door.matrix_world @ v.co) for v in door.data.vertices][:3])

"""SHOTS 9-11 (police office) global frames 375-480"""
from common import *
args = sys.argv[sys.argv.index('--') + 1:]
quality = args[0]; frames = [int(x) for x in args[1].split(',')] if len(args) > 1 and args[1] else None
FA, FB = 375, 480
scn, cam = setup((720, 1280)); sun(3.5)
O = office()
fz = O['floor']
# monitor plays the per-frame screen images
scr = O['screen']; m = scr.data.materials[0]
tex = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'][0]
img = bpy.data.images.load(GEN + '/scr/scr_0370.png'); img.source = 'SEQUENCE'; tex.image = img
tex.image_user.frame_duration = 115; tex.image_user.frame_start = 370; tex.image_user.frame_offset = 369; tex.image_user.use_auto_refresh = True
cop = dress(character('cop'))
r = animate(cop, [('get_up_from_chair', 0.0, 0.8, 0.3, 1.0, 4.5)], (0, 0.08), 180, fz, start_frame=FA - 5)
chair, cn, seat, hp = seat_chair(cop['arm'], r, frames=range(FA, FA + 30, 6), floor_z=fz)
chair.location.y = hp[1] - 0.08; chair.rotation_euler[2] = math.radians(180)
O['chair'].hide_render = True
for o in O['chair'].children_recursive: o.hide_render = True
sc = scr.matrix_world.translation.copy()
W_, H_ = 0.52, 0.30
def on_screen(px, py): return Vector((sc.x - W_ / 2 + px / 1280 * W_, sc.y - 0.002, sc.z + H_ / 2 - py / 720 * H_))
heart = on_screen(598, 605); sub = on_screen(803, 607); vidc = on_screen(480, 290)
scn.frame_set(400); head = bone_world(cop, 'Head').translation + Vector((0, 0, 0.1))
print('screen', sc, 'head', head)
F = [
 dict(f0=FA, f1=404, eye0=tuple(vidc + Vector((0, -0.32, 0.0))), tgt0=tuple(vidc), eye1=tuple(head + Vector((0.42, -0.55, 0.22))), tgt1=tuple(vidc + Vector((0, 0, -0.05))), lens0=40, lens1=30),
 dict(f0=411, f1=427, eye0=tuple(heart + Vector((0.02, -0.3, 0.02))), tgt0=tuple(heart), eye1=tuple(heart + Vector((0.02, -0.22, 0.015))), tgt1=tuple(heart), lens0=50, lens1=50),
 dict(f0=433, f1=FB, eye0=tuple(sub + Vector((-0.02, -0.22, 0.02))), tgt0=tuple(sub), eye1=tuple(sub + Vector((0.03, -0.3, 0.03))), tgt1=tuple(sub + Vector((0.01, 0, 0))), lens0=50, lens1=48),
]
run(scn, cam, F, FA, FB, quality, 'C', frames, obstacles=[o for o in cn + O['desk'].children_recursive if o.type == 'MESH'])

"""SHOTS 1-3 (store) global frames 1-143"""
from common import *
import props as P
args = sys.argv[sys.argv.index('--') + 1:]
quality = args[0]; frames = [int(x) for x in args[1].split(',')] if len(args) > 1 and args[1] else None
scn, cam = setup((720, 1280)); sun(3.5)
GRAB_Y = (-0.45, 0.25)
S = store(shift_left=0.5)
idiot = dress(character('idiot'))
idiot['backpack'].hide_render = True
for o in idiot['backpack'].children_recursive: o.hide_render = True
for o in bpy.data.objects:
    if o.name.startswith('bp_strap'): o.hide_render = True
r = animate(idiot, [('idle', 0.5, 1.0), ('place_object', 2.2, 8.8, 0.3, 1.5), ('idle', 1.0, 4.0, 0.4)], (-2.5, -0.4), 90)
print('A floor lift', mocap.fix_floor(idiot['arm'], r))
clerk = dress(character('clerk'))
cs = S['clerk_spot']
rc = animate(clerk, [('scared', 1.75, 6.5)], (cs[0] - 0.45, cs[1]), 180)
mocap.fix_floor(clerk['arm'], rc)
# --- open backpack on the floor (with loot) + the item he grabs from the bottom shelf and drops in
Tt = r.T; Pp = mocap.target_fk(Tt, r.M, r.hips); R = np.array(r.Mx)[:3, :3]; t = np.array(r.Mx)[:3, 3]
lh = Pp[:, Tt.map['LeftHand']] @ R.T + t
g = 15 + int(np.argmin(lh[15:40, 2])) + 1
d = 100 + int(np.argmin(lh[100:130, 2])) + 1
print('grab', g, lh[g - 1].round(2), 'drop', d, lh[d - 1].round(2))
bag = P.backpack('floorbag', open_top=True)
bag.location = (lh[d - 1][0] - 0.02, lh[d - 1][1], 0.0); bag.rotation_euler = (0, 0, math.radians(0))
bpy.context.view_layer.update(); P.fill_bag(bag)
item = P.snack_bag('grab_item', 3, w=0.15, h=0.22)
# snack display: a carton on the floor in front of the shelf with packs standing on it
box, bxn = ph('cardboard_box_01', loc=(lh[g - 1][0] + 0.25, lh[g - 1][1] + 0.05, 0), rot_z=0)
bpy.context.view_layer.update(); btop = bounds(bxn)[1][2]
for k, (dx, dy) in enumerate(((0.3, 0.1), (0.12, 0.3), (0.3, 0.3))):
    o = P.snack_bag(f'display_{k}', k, w=0.15, h=0.22); o.location = (lh[g - 1][0] + dx, lh[g - 1][1] + dy, btop + 0.019); o.rotation_euler = (math.radians(90), 0, math.radians(4 * k))
rest = Matrix.Translation((lh[g - 1][0] + 0.11, lh[g - 1][1] + 0.1, btop + 0.019)) @ Matrix.Rotation(math.radians(90), 4, 'X')
scn.frame_set(g); off = hand_matrix(idiot, 'Left').inverted() @ rest
inbag = bag.matrix_world @ Matrix.Translation((0.04, -0.02, 0.2)) @ Matrix.Rotation(math.radians(-60), 4, 'X')
def fpos(f):
    if f < g: return rest
    if f <= d: return hand_matrix(idiot, 'Left') @ off
    hm = hand_matrix(idiot, 'Left') @ off; k = CP.ease_io(min(1.0, (f - d) / 6.0))
    return Matrix.LocRotScale(hm.translation.lerp(inbag.translation, k), hm.to_quaternion().slerp(inbag.to_quaternion(), k), Vector((1, 1, 1)))
mats = {}
for f in range(1, 144): scn.frame_set(f); mats[f] = fpos(f) if f <= d + 6 else mats[d + 6]
bake_follow(item, range(1, 144), lambda f: mats[f])
# --- camera (built from where things really are)
def face(f):
    scn.frame_set(f); hm = bone_world(idiot, 'Head')
    up = (hm.to_3x3() @ Vector((0, 1, 0))).normalized(); fw = (hm.to_3x3() @ Vector((0, 0, 1))).normalized()
    return hm.translation + up * 0.09 + fw * 0.06, fw
fc, fw = face(1); fc2, fw2 = face(15)
bc = bag.matrix_world.translation + Vector((0, 0, 0.3))
side = Vector((0, 1, 0))
fwh = Vector((fw.x, fw.y, 0)).normalized()
fwr = (fwh * math.cos(math.radians(-30)) + side * math.sin(math.radians(-30)) + Vector((0, 0, 0.05))).normalized()
FC = {}
for f in range(1, 16): FC[f] = face(f)[0]
for f in range(1, 16):     # smooth the tracked point (no shake)
    FC[f] = sum((FC[k] for k in range(max(1, f - 3), min(15, f + 3) + 1)), Vector()) / len(range(max(1, f - 3), min(15, f + 3) + 1))
F = [
 dict(f0=1, f1=11, arc=0.35, ease='io', fn=lambda f: (tuple(FC[1] + fwr * 0.42 + Vector((0, 0, 0.005 * (f - 1)))), tuple(FC[f])), lens0=40, lens1=34),
 dict(f0=20, f1=52, eye0=(-1.33, 0.22, 1.5), tgt0=(-1.12, -0.12, 0.45), eye1=(-1.45, 1.0, 1.7), tgt1=(-1.85, -2.2, 0.95), lens0=22, lens1=24, arc=0.45, ease='io'),
 dict(f0=60, f1=143, eye0=tuple(bc + Vector((-0.3, -0.38, 0.8))), tgt0=tuple(bc), eye1=tuple(bc + Vector((-0.13, -0.3, 0.58))), tgt1=tuple(bc + Vector((0, 0.02, -0.02))), lens0=28, lens1=30),
]
run(scn, cam, F, 1, 143, quality, 'A', frames, obstacles=[o for o in S['shelves'][1][1] + S['shelves'][3][1] + bxn if o.type == 'MESH'])

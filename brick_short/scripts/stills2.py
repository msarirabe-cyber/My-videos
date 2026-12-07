"""Checkpoint stills from the real shot builds: python stills2.py -- SHOT OUT
Views per shot: characters front/side/back, grip close-ups (3 angles), set. PS1 pass, 540x960."""
import sys, os
sys.argv = [sys.argv[0], '--', sys.argv[sys.argv.index('--') + 1], 'x', 'x']
SHOT = sys.argv[2]
OUT = os.environ.get('OUT', '../stills')
import shots as S
from shots import bpy, B, Vector, H, palm, np, FLOOR, GLASS_X, IMPACT_Y
import ps1
from PIL import Image
os.makedirs(OUT, exist_ok=True)
ctx = S.build(SHOT); S.ps1_pass(ctx)
(r1, m1, _), (r2, m2, _) = ctx['r1'], ctx['r2']
cam = bpy.context.scene.camera
cam.animation_data_clear()
for c in list(cam.constraints): cam.constraints.remove(c)

def shoot(name, f, loc, look, lens):
    bpy.context.scene.frame_set(f)
    cam.location = loc; d = (Vector(look) - Vector(loc))
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y'); cam.data.lens = lens
    S.render_lo(f'{OUT}/lo.png')
    Image.fromarray(ps1.post_array(np.array(Image.open(f'{OUT}/lo.png').convert('RGB')), (540, 960))).save(f'{OUT}/{name}.png')
    print('STILL', name, flush=True)

def around(name, f, c, dist, lens, dz=0.0, views=(('front', -90), ('side', 180), ('back', 90))):
    import math
    for v, ang in views:
        a = math.radians(ang)
        loc = c + Vector((math.cos(a) * dist, math.sin(a) * dist, dz))
        if loc.x < GLASS_X + 0.1 and c.x > GLASS_X: loc.x = GLASS_X - 0.02 if v == 'front' else loc.x
        shoot(f'{name}_{v}', f, loc, c, lens)

if SHOT == '1':
    f = 40; bpy.context.scene.frame_set(f)
    for arm, nm in ((r1, 'R1'), (r2, 'R2')):
        c = H(arm, 'Spine1') + Vector((0, 0, -0.05))
        import math
        for v, off in (('front', Vector((-1.0, 0, 0.1))), ('side', Vector((0, -2.6, 0.1))), ('back', Vector((2.6, 0, 0.1)))):
            loc = c + off
            if v == 'front': loc = Vector((GLASS_X - 0.15, c.y, c.z + 0.1))     # from inside the bank, through the glass
            shoot(f'{nm}_{v}', f, loc, c, 24 if v == 'front' else 35)
    shoot('set_street', 1, Vector((12.0, 3.0, 2.6)), Vector((3.0, -0.4, 2.6)), 20)
elif SHOT == '2':
    f = 110; bpy.context.scene.frame_set(f)
    c = (palm(r1, 'R') + palm(r1, 'L')) / 2
    for v, off in (('a', Vector((-0.6, -0.5, 0.15))), ('b', Vector((0.55, -0.6, 0.25))), ('c', Vector((0.1, 0.7, 0.1)))):
        loc = c + off; loc.x = max(loc.x, GLASS_X + 0.08)
        shoot(f'grip_carry_{v}', f, loc, c, 30)
    c = (H(r1, 'Spine1') + H(r2, 'Spine1')) / 2
    shoot('carry_wide', f, c + Vector((-0.4 + 0.0, -2.6, 0.2)), c, 30)
    if os.environ.get('TOP'):
        c = (palm(r1, 'R') + palm(r1, 'L')) / 2
        shoot('carry_top', f, c + Vector((0.001, 0.0, 1.2)), c, 30)
        shoot('carry_back', f, c + Vector((1.2, 0.3, 0.3)), c, 30)
elif SHOT == '3':
    f = 150; bpy.context.scene.frame_set(f)
    c = H(r2, 'Head')
    shoot('R2_forehead_gap', f, c + Vector((0.05, -0.75, 0.05)), Vector((GLASS_X + 0.04, c.y, c.z)), 35)
elif SHOT == '4':
    fg = ctx['brick_grab']; br = ctx['brick']
    for f, tag in ((fg - 6, 'pile'), (ctx['brick_grab'] + 30, 'lifted')):
        bpy.context.scene.frame_set(f); c = br.matrix_world.translation.copy()
        for v, off in (('a', Vector((-0.45, -0.45, 0.2))), ('b', Vector((0.45, -0.4, 0.25))), ('c', Vector((-0.1, 0.55, 0.3)))):
            shoot(f'grip_brick_{tag}_{v}', f, c + off, c, 30)
elif SHOT == '5':
    f = ctx['f_rel'] - 10; br = ctx['brick']; bpy.context.scene.frame_set(f); c = br.matrix_world.translation.copy()
    for v, off in (('a', Vector((-0.4, -0.35, 0.1))), ('b', Vector((0.4, -0.35, 0.15))), ('c', Vector((0.0, 0.45, 0.1)))):
        shoot(f'grip_throw_{v}', f, c + off, c, 30)
    c = H(r1, 'Spine1'); shoot('throw_wide', f, c + Vector((0.3, -2.6, 0.2)), c, 28)
elif SHOT == '6':
    f = 340; bpy.context.scene.frame_set(f); c = H(r2, 'Head')
    shoot('impact_inside', f, c + Vector((-1.2, 0.3, 0.0)), c, 30)
    shoot('impact_outside', f, c + Vector((1.3, -1.2, 0.1)), c, 28)
os.remove(f'{OUT}/lo.png')
os._exit(0)

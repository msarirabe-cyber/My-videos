"""stills for the checkpoint (raw vs PS1 side by side like 30 IQ).  usage: python stills.py -- OUT PART   (PART = set|man|snake)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb
from sb import *
import shots
from PIL import Image, ImageDraw
a = sys.argv[sys.argv.index('--') + 1:]; OUT, PART = a[0], a[1]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
S = setup_set(0.42); fz = S['floor_z']; g = bowl_geom(); water = make_water(); lights()
C = Vector((g['c'].x, g['c'].y, g['water_z']))
cam = camera((0, 0, 1), (0, 1, 1), 30)
def shoot(name, loc, look, lens, w=270, h=480):
    camera(loc, look, lens); render(f'{OUT}/{name}.png', w, h, 8)
def ps1_shoot(name, loc, look, lens):
    camera(loc, look, lens); render(f'{OUT}/_lo.png', 270, 480, 8)
    Image.fromarray(ps1.post_array(np.array(Image.open(f'{OUT}/_lo.png').convert('RGB')), (540, 960))).save(f'{OUT}/{name}.png')
def pair(name, views, apply_ps1, w=540, h=960):
    """raw at 540x960 (16 samples) | PS1 (270x480, 8 samples, 15-bit dither, nearest x2)"""
    for i, (loc, look, lens) in enumerate(views):
        camera(loc, look, lens); render(f'{OUT}/_raw{i}.png', w, h, 16)
    apply_ps1()
    for i, (loc, look, lens) in enumerate(views): ps1_shoot(f'_ps{i}', loc, look, lens)
    tiles = []
    for i in range(len(views)): tiles += [Image.open(f'{OUT}/_raw{i}.png').convert('RGB'), Image.open(f'{OUT}/_ps{i}.png').convert('RGB')]
    c = Image.new('RGB', (w * len(tiles), h + 40), 'white'); d = ImageDraw.Draw(c)
    for i, t in enumerate(tiles):
        c.paste(t, (w * i, 40)); d.text((w * i + 10, 12), ('RAW' if i % 2 == 0 else 'PS1'), fill=(0, 0, 0))
    c.save(f'{OUT}/{name}.jpg', quality=88)

if PART == 'set':
    pair('bathroom_raw_vs_ps1', [((4.55, 4.95, 1.75), (3.0, 3.35, 0.55), 18), ((3.75, 3.2, 1.05), (2.95, 3.53, 0.3), 26)],
         lambda: B.ps1_apply(S['set'], 128, 0.5))

if PART == 'snake':
    sn = Snake(2.4)
    c_, L_ = rise_curve(C + Vector((0.03, 0, 0)), C + Vector((-0.01, 0, 0.18)), Vector((1, 0, 0.55)), k_back=0.06)
    sn.pose(1, c_, jaw_deg=-14, head_roll=14)
    R = (sn.length + sn.snout - 0.02) / (2 * math.pi)
    sn2 = Snake(2.4); sn2.pose(1, ring_curve(Vector((3.62, 3.08, fz + 0.022)), R, 0.0, sn2.snout, lvis=sn2.length), jaw_deg=-4)
    sc.frame_set(1)
    def p1():
        ps1.textures([sn.mesh, sn2.mesh], 128); ps1.wobble([sn.mesh, sn2.mesh], shots.SNAKE_SNAP)
    pair('snake_raw_vs_ps1', [((3.32, 3.3, 0.6), C + Vector((0, 0, 0.13)), 35), ((4.35, 3.1, 1.05), (3.62, 3.08, 0.02), 32)], p1)

if PART == 'man':
    tiles = []
    arm, meshes, objs, cloth = shots.man('sweater')
    def seq():
        q = mocap.Sequence(fps=FPS); q.add('get_up_from_chair', start=1.6, end=2.5, hold=1.0); return q
    B.apply_facing(arm, seq, 1, (2.67, 3.53), (1, 0, 0), fz)
    def dev():
        q = mocap.Sequence(fps=FPS); q.add('look_at_device', start=2.4, end=6.0); return q
    layer_clip(arm, dev, ARM_BONES['L'] + ARM_BONES['R'], list(range(1, 30)), lambda f: 1.0)
    shots.fist(arm, 'R', range(1, 30), 35, 45); shots.fist(arm, 'L', range(1, 30), 20, 25)
    sc.frame_set(15)
    ph = make_phone(); ph.matrix_world = B.hand_hold_matrix(arm, 'Wrist_R', ['Lower_Fingers_R', 'Upper_Fingers_R'], 0.018)
    hd = wpos(arm, 'Head'); mid = wpos(arm, 'Hips') + Vector((0, 0, 0.1))
    for nm, off in (('seated_front', Vector((1.6, 0.0, 0.25))), ('seated_side', Vector((0.25, -1.55, 0.2))), ('seated_back34', Vector((0.9, 1.15, 0.9)))):
        shoot('_' + nm, mid + off, mid, 30); tiles.append(('seated: ' + nm.split('_')[1], f'{OUT}/_{nm}.png'))
    for o in objs + cloth + [ph]: o.hide_render = True
    arm2, meshes2, objs2, cloth2 = shots.man('towel')
    def seq2():
        q = mocap.Sequence(fps=FPS); q.add('idle_still', start=0.5, end=1.5); return q
    B.apply_facing(arm2, seq2, 1, (3.9, 4.4), (0, -1, 0), fz)
    sc.frame_set(12); m2 = wpos(arm2, 'Hips') + Vector((0, 0, 0.0))
    for nm, off in (('standing_front', Vector((0.0, -1.45, 0.1))), ('standing_side', Vector((2.4, -0.5, 0.1))), ('standing_back', Vector((-0.3, 2.0, 0.1)))):
        loc = m2 + off
        loc.y = min(loc.y, 5.25); loc.x = min(max(loc.x, 2.7), 4.7)
        shoot('_' + nm, loc, m2, 18); tiles.append(('standing (towel): ' + nm.split('_')[1], f'{OUT}/_{nm}.png'))
    W_, H_ = 270, 480
    c = Image.new('RGB', (W_ * len(tiles), H_ + 30), 'white'); d = ImageDraw.Draw(c)
    for i, (lab, p) in enumerate(tiles):
        c.paste(Image.open(p).convert('RGB'), (W_ * i, 30)); d.text((W_ * i + 6, 8), lab, fill=(0, 0, 0))
    c.save(f'{OUT}/man_views.jpg', quality=88)
    # expression sheet on the model (shots use: neutral, blink, shocked, scream, angry)
    hd2 = wpos(arm2, 'Head') + Vector((0, 0, 0.09))
    camera(hd2 + Vector((0.0, -0.55, 0.0)), hd2, 60)
    ex = []
    for i, n in enumerate(('neutral', 'blink', 'shocked', 'scream', 'angry')):
        faces.key(meshes2, 12, n); sc.frame_set(12); render(f'{OUT}/_face_{i}.png', 240, 300, 8); ex.append((n, f'{OUT}/_face_{i}.png'))
    c = Image.new('RGB', (240 * len(ex), 330), 'white'); d = ImageDraw.Draw(c)
    for i, (lab, p) in enumerate(ex):
        c.paste(Image.open(p).convert('RGB'), (240 * i, 30)); d.text((240 * i + 8, 8), lab, fill=(0, 0, 0))
    c.save(f'{OUT}/man_expressions.jpg', quality=90)
    # props: phone (blank screen) + towel close
    camera(ph.matrix_world.translation + Vector((0.25, -0.15, 0.2)), ph.matrix_world.translation, 50)
    for o in objs + cloth + [ph]: o.hide_render = False
    for o in objs2 + cloth2: o.hide_render = True
    sc.frame_set(15)
    pair('props_raw_vs_ps1', [(ph.matrix_world.translation + Vector((0.32, -0.05, 0.22)), ph.matrix_world.translation, 50)],
         lambda: ps1.textures([ph] + list(ph.children), 32), 270, 480)
os._exit(0)

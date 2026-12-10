"""mirror_short stills checkpoint: the dim bathroom + mirror (reflection), the man at the sink (front/side/back + faces),
built props (bulb, wall clock). Raw vs PS1 side by side.  usage: python stills.py -- OUT"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mr import *
from PIL import Image, ImageDraw
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
S = setup_set()
bulb, BULB = make_bulb()
lights(BULB)
croot, cobjs, hh, mh = make_wall_clock((2.745, 2.025, 2.2))
arm, meshes, objs = load_man()
def seq():
    q = mocap.Sequence(fps=FPS); q.add('idle_still', start=0.5, end=3.0); return q
B.apply_facing(arm, seq, 1, MAN_AT, (0, -1, 0), 0.0)
arm2, meshes2, objs2 = reflection_of(arm, meshes)
sc.frame_set(20); bpy.context.view_layer.update()
hd = wpos(arm, 'Head') + Vector((0, 0, 0.08)); print('HEAD', hd)

def lo(name, loc, look, lens, w=270, h=480, samples=8):
    camera(loc, look, lens); render(f'{OUT}/{name}.png', w, h, samples)
def ps1_img(p, size=(540, 960)):
    return Image.fromarray(ps1.post_array(np.array(Image.open(p).convert('RGB')), size))
VIEWS = [('over_shoulder', hd + Vector((0.22, 0.55, 0.12)), hd + Vector((-0.05, -0.6, -0.05)), 30),
         ('room_wide', Vector((3.0, 4.2, 1.9)), Vector((3.67, 2.3, 1.3)), 18),
         ('from_ceiling_bulb', BULB + Vector((0.08, 0.38, 0.2)), hd + Vector((0, -0.3, -0.35)), 20),
         ('clock', Vector((3.05, 2.75, 2.05)), Vector((2.745, 2.05, 2.2)), 40)]
for nm, l, k, lens in VIEWS: lo('_raw_' + nm, l, k, lens, 540, 960, 16)
B.ps1_apply(S['set'], 128, 0.5); ps1.textures(S['mset'], 128); ps1.decimate(S['mset'], 0.5); ps1.wobble(S['mset'])
ps1.textures(bulb + cobjs, 32); ps1.wobble(bulb + cobjs)
for nm, l, k, lens in VIEWS: lo('_lo_' + nm, l, k, lens); ps1_img(f'{OUT}/_lo_{nm}.png').save(f'{OUT}/_ps1_{nm}.png')
tiles = []
for nm, *_ in VIEWS: tiles += [('RAW ' + nm, f'{OUT}/_raw_{nm}.png'), ('PS1 ' + nm, f'{OUT}/_ps1_{nm}.png')]
def sheet(name, tiles, w=270, h=480):
    c = Image.new('RGB', (w * len(tiles), h + 28), 'white'); d = ImageDraw.Draw(c)
    for i, (lab, p) in enumerate(tiles):
        c.paste(Image.open(p).convert('RGB').resize((w, h)), (w * i, 28)); d.text((w * i + 6, 8), lab, fill=(0, 0, 0))
    c.save(f'{OUT}/{name}.jpg', quality=88)
sheet('set_mirror_raw_vs_ps1', tiles)
# the man: front (seen through the mirror = his reflection), side, back
mid = wpos(arm, 'Hips') + Vector((0, 0, 0.15))
MV = [('front_in_mirror', Vector((3.4, 3.6, 1.45)), Vector((3.67, 1.6, 1.15)), 26), ('side', mid + Vector((1.0, -0.05, 0.1)), mid, 24),
      ('back', mid + Vector((0.0, 1.4, 0.25)), mid, 22)]
for nm, l, k, lens in MV: lo('_man_' + nm, l, k, lens); ps1_img(f'{OUT}/_man_{nm}.png').save(f'{OUT}/_mps1_{nm}.png')
sheet('man_views', [(nm, f'{OUT}/_mps1_{nm}.png') for nm, *_ in MV])
# faces on the model (seen in the mirror): the reflection's own face can change independently
camera(hd + Vector((0.12, 0.35, 0.02)), hd + Vector((-0.1, -1.4, 0.0)), 50)
ex = []
for i, n in enumerate(('neutral', 'blink', 'shocked', 'scared', 'angry', 'big grin')):
    faces.key(meshes2, 20, n); sc.frame_set(20); render(f'{OUT}/_face_{i}.png', 270, 480, 8)
    ps1_img(f'{OUT}/_face_{i}.png').save(f'{OUT}/_fps1_{i}.png'); ex.append(('reflection: ' + n, f'{OUT}/_fps1_{i}.png'))
sheet('reflection_faces', ex)
os._exit(0)

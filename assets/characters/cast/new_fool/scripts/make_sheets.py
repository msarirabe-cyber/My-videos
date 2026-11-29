"""Assemble the deliverable sheets from work/ renders (labels only on the sheets, never in videos).
    python3 make_sheets.py <work dir> <character dir>"""
import sys, os, shutil
from PIL import Image, ImageDraw, ImageFont
W, C = sys.argv[1], sys.argv[2]
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)


def sheet(out, rows, tile_h=640, cols=None):
    ims = [[(lab, Image.open(p).convert('RGB')) for lab, p in r if os.path.exists(p)] for r in rows]
    ims = [r for r in ims if r]
    def sz(im):
        return (int(im.width * tile_h / im.height), tile_h)
    width = max(sum(sz(im)[0] for _, im in r) for r in ims)
    S = Image.new('RGB', (width, tile_h * len(ims)), 'white'); d = ImageDraw.Draw(S)
    for i, r in enumerate(ims):
        x = 0
        for lab, im in r:
            w, h = sz(im); S.paste(im.resize((w, h)), (x, i * tile_h))
            d.text((x + 10, i * tile_h + 8), lab, fill='black', font=F, stroke_width=3, stroke_fill='white'); x += w
    S.save(os.path.join(C, out)); print('SHEET', out, S.size)


st = os.path.join(W, 'st'); h = os.path.join(W, 'hands'); ref = os.path.join(W, 'ref')
sheet('turnaround.png', [[(v, f'{st}/body_{v}.png') for v in ('front', '34', 'side', 'back')]], 1000)
sheet('outfits.png', [[(f'{o} {v}', f'{st}/outfit_{o}_{v}.png') for v in ('front', 'back')] for o in ('fool', 'tee', 'guard')], 800)
ex = ['neutral', 'smile', 'big_smile', 'grin', 'shock', 'sad', 'angry', 'disgusted', 'blink', 'talk_open', 'talk_O', 'look_left', 'look_right']
sheet('expressions.png', [[(e, f'{st}/face_{e}.png') for e in ex[:7]], [(e, f'{st}/face_{e}.png') for e in ex[7:]],
                         [(e + ' 3/4', f'{st}/face_{e}_34.png') for e in ('neutral', 'smile', 'big_smile', 'talk_open', 'talk_O', 'shock')]], 700)
sheet('hands.png', [[(n, f'{h}/hand_{n}.png') for n in ('relaxed', 'fist', 'point')], [(n, f'{h}/hand_{n}.png') for n in ('cup', 'handle', 'handshake')]], 600)
sheet('compare.png', [[('THE FOOL ' + v, f'{ref}/ref_head_{v}.png') for v in ('front', '34', 'side')] + [('THE FOOL ' + v, f'{ref}/ref_body_{v}.png') for v in ('front', 'side')],
                      [('NEW FOOL ' + v, f'{st}/nf_head_{v}.png') for v in ('front', '34', 'side')] + [('NEW FOOL ' + v, f'{st}/nf_body_{v}.png') for v in ('front', 'side')]], 700)
os.makedirs(os.path.join(C, 'stills'), exist_ok=True)
for d_ in (st, h):
    for f in sorted(os.listdir(d_)):
        if f.endswith('.png'):
            Image.open(os.path.join(d_, f)).convert('RGB').save(os.path.join(C, 'stills', f[:-4] + '.jpg'), quality=88)
print('done')

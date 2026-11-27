import sys, os
from PIL import Image
base = sys.argv[1]; out = sys.argv[2]; h = int(sys.argv[3]) if len(sys.argv) > 3 else 480
names = ['full_front', 'full_34', 'face_neutral', 'face_shocked', 'face_laughing', 'face_sad']
rows = []
for d in ('A_makehuman', 'B_coolman'):
    ims = [Image.open(os.path.join(base, d, n + '.png')).convert('RGB') for n in names]
    ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
    rows.append(ims)
W = sum(i.width for i in rows[0]); S = Image.new('RGB', (W, h * 2), 'white')
for r, ims in enumerate(rows):
    x = 0
    for i in ims: S.paste(i, (x, r * h)); x += i.width
S.save(out)

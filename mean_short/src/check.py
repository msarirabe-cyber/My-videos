"""Frame-by-frame check: contact sheets of every frame (360x640, 30 per sheet, frame numbers)
plus scripted joint-limit checks (elbows bend one way only, knees one way only)."""
import sys, os, math
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import person
from gfx import FPS

LOG = []
_orig = person.Person.skeleton


def skel(self, pose):
    sk = _orig(self, pose)
    for side in ('r', 'l'):
        a = sk['arm_' + side]
        bend = (a[4] - a[3] + 180) % 360 - 180
        if sk['view'] in ('F', 'B'):
            bend = abs(bend)
        if not (-6 <= bend <= 145):
            LOG.append(f'elbow {bend:.0f}')
        lg = sk['leg_' + side]
        if sk['view'] not in ('F', 'B'):
            kb = (lg[3] - lg[4] + 180) % 360 - 180
            if not (-6 <= kb <= 145):
                LOG.append(f'knee {kb:.0f}')
    return sk


person.Person.skeleton = skel


def job(i):
    from render import render, scene_at
    del LOG[:]
    a = render(i / FPS)
    im = Image.fromarray(a).resize((360, 640), Image.BILINEAR)
    return i, im.tobytes(), list(set(LOG)), scene_at(i / FPS)[0]


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    N = round(47.3 * FPS)
    issues = {}
    frames = {}
    with Pool(4) as p:
        for i, b, log, sc in p.imap(job, range(N), chunksize=6):
            frames[i] = b
            if log:
                issues[i] = (sc, log)
    for s in range(0, N, 30):
        sheet = Image.new('RGB', (360 * 6, 640 * 5), 'black')
        d = ImageDraw.Draw(sheet)
        for k in range(30):
            i = s + k
            if i >= N:
                break
            im = Image.frombytes('RGB', (360, 640), frames[i])
            x, y = (k % 6) * 360, (k // 6) * 640
            sheet.paste(im, (x, y))
            d.rectangle((x, y, x + 70, y + 22), fill='black')
            d.text((x + 4, y + 4), str(i), fill='yellow')
        sheet.resize((1440, 2133)).save(f'{out}/sheet_{s // 30:02d}.jpg', quality=85)
    with open(f'{out}/joint_check.txt', 'w') as f:
        for i in sorted(issues):
            f.write(f'{i} {issues[i][0]} {issues[i][1]}\n')
    print('frames with joint issues:', len(issues))

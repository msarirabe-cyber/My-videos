"""Lip-sync mouth textures for the PSX faces (iq30 scenes 10-11, 2026-12-02).
Builds, in every <char>/faces*/ folder, from the approved face textures:
  face_talk.png       = neutral, with the open mouth of 'shocked' pasted into the mouth area only
  face_talk_half.png  = neutral, mouth half way (50% blend of the two mouths)
  face_smile_talk.png = smile, with the open mouth pasted in
The mouth area per atlas is a box (found from the neutral/shocked difference, checked by eye);
inside it only pixels that differ are copied (feathered), so the eyes/brows stay as in the base face.
Run: python3 talk_faces.py"""
import os, numpy as np
from PIL import Image, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)) + '/../'
MOUTH = {  # (y0, y1, x0, x1) in atlas pixels
    'psx_male_02': (100, 148, 0, 38),
    'psx_high_school': (428, 496, 222, 266),
    'psx_man': (226, 262, 418, 483),
    'psx_walk_cycle_man': (412, 445, 570, 612),
}

def _mask(a, b, box, shape):
    y0, y1, x0, x1 = box
    m = np.zeros(shape[:2], np.float32)
    d = (np.abs(a.astype(int) - b.astype(int)).sum(2) > 25).astype(np.float32)
    m[y0:y1, x0:x1] = d[y0:y1, x0:x1]
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    return np.array(im, np.float32)[..., None] / 255

def make_dir(char, folder):
    p = lambda n: os.path.join(folder, 'face_%s.png' % n)
    if not os.path.exists(p('neutral')): return
    ims = {n: Image.open(p(n)) for n in ('neutral', 'shocked', 'smile')}
    mode = ims['neutral'].mode
    A = {n: np.array(im.convert('RGBA')).astype(np.float32) for n, im in ims.items()}
    m = _mask(A['neutral'][..., :3], A['shocked'][..., :3], MOUTH[char], A['neutral'].shape)
    def save(arr, name):
        a = np.clip(arr, 0, 255).astype(np.uint8)
        Image.fromarray(a if mode == 'RGBA' else a[..., :3], 'RGBA' if mode == 'RGBA' else 'RGB').save(p(name))
    save(A['neutral'] * (1 - m) + A['shocked'] * m, 'talk')
    save(A['neutral'] * (1 - 0.5 * m) + A['shocked'] * 0.5 * m, 'talk_half')
    ms = _mask(A['smile'][..., :3], A['shocked'][..., :3], MOUTH[char], A['smile'].shape)
    save(A['smile'] * (1 - ms) + A['shocked'] * ms, 'smile_talk')

if __name__ == '__main__':
    for c in MOUTH:
        for f in sorted(os.listdir(D + c)):
            if f.startswith('faces') and os.path.isdir(D + c + '/' + f):
                make_dir(c, D + c + '/' + f); print('ok', c, f)

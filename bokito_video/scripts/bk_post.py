#!/usr/bin/env python3
"""Bokito video frame finishing: frames -> 6-frame cross-dissolves at the segment joins -> white flash -> lanczos
upscale to 1920x1080 -> grade (eq contrast 1.07, saturation 1.13) -> captions (drawn last, so they stay pure white
with a black outline). Writes raw RGB24 frames to stdout for ffmpeg (see bk_assemble.sh).

Frames: $FR/NNNNN.png, video frame f = 1 + round(t * 30), 960x540 (any size works; it is scaled to 1920x1080).
Dissolves: at each join frame J the 6 frames J-3 .. J+2 mix the two segments. The main folder has the outgoing
segment for f < J and the incoming one for f >= J; the OTHER side of those 6 frames goes in $XF/NNNNN.png:
  incoming segment renders J-3, J-2, J-1 into $XF,   outgoing segment renders J, J+1, J+2 into $XF.
If an $XF frame is missing, that join is a hard cut (and it says so on stderr).

usage: python3 bk_post.py F0 F1 > raw.rgb           env: FR, XF, HOLD_MISSING=1 (repeat the last frame if one is missing)
"""
import os, sys, numpy as np
from multiprocessing import Pool
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bk_subtitles

FPS = 30; W, H = 1920, 1080
FR = os.environ.get('FR', '/mnt/project-files/bokito_video/frames')
XF = os.environ.get('XF', os.path.join(FR, 'xfade'))
HOLD = os.environ.get('HOLD_MISSING') == '1'
# Zack D takes (TAKES.md -> CUTS.txt via bk_cuts.py): transitions made here from the rendered frames, all SHARP (no
# motion blur, Solo Nov 19). ZOOM: 4 frames punch in (1.00 -> 1.30) then 4 frames settle (1.30 -> 1.00).
# WHIP: 6-frame sideways slide, outgoing out to the left while incoming comes in from the right (ends held).
# DISS: 5-frame cross-dissolve (other side from $XF if rendered, else the held end frame). IN: plain cut.
CUTS_FILE = os.environ.get('CUTS', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'CUTS.txt'))
CUTS = {}
if os.path.exists(CUTS_FILE):
    for ln in open(CUTS_FILE):
        if ln.strip(): c, k = ln.split()[:2]; CUTS[int(c)] = k
JOINS_S = ()                                              # the old one-camera dissolves (replaced by CUTS)
FLASH_S = (80.1,)                                         # "bit": white flash, 3 frames (effects.white_flash, done here)
FLASH = (0.92, 0.6, 0.28)
CONTRAST, SAT = 1.07, 1.13


def fr(t): return 1 + int(round(t * FPS))


JOINS = [fr(t) for t in JOINS_S]
FLASHES = {fr(t) + k: a for t in FLASH_S for k, a in enumerate(FLASH)}
CAP = None


def load(path):
    im = Image.open(path).convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)     # frames can come at 960x540 or 1920x1080
    return np.asarray(im, np.float32) / 255.0


# frames where the camera sits inside the 5 cm window glass (C5 'passes through the glass'): Cycles renders them
# nearly black. Replace them with a quick blend from the last frame in front of the glass to the first one behind it.
GLASS_PASS = ((1258, 1264),)


def main_frame(f):
    for a, b in GLASS_PASS:
        if a < f < b:
            w = (f - a) / (b - a)
            return (1 - w) * main_frame(a) + w * main_frame(b)
    p = os.path.join(FR, '%05d.png' % f)
    if os.path.exists(p): return load(p)
    if HOLD:
        for g in range(f - 1, 0, -1):
            q = os.path.join(FR, '%05d.png' % g)
            if os.path.exists(q): return load(q)
    raise FileNotFoundError(p)


def _ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def _zoom(img, z):
    if z <= 1.0001: return img
    h, w = img.shape[:2]; cw, ch = w / z, h / z; x0, y0 = (w - cw) / 2, (h - ch) / 2
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
    return np.asarray(im, np.float32) / 255.0


def _other(f, held):
    p = os.path.join(XF, '%05d.png' % f)
    return load(p) if os.path.exists(p) else main_frame(held)


def cut_frame(f):
    """the frame with any take transition applied, or None if f is not inside one"""
    for c, k in CUTS.items():
        if k == 'ZOOM' and c - 4 <= f <= c + 3:
            img = main_frame(f)
            z = 1 + 0.30 * (_ease((f - (c - 4) + 1) / 4.0) if f < c else 1 - _ease((f - c + 1) / 4.0))
            return _zoom(img, z)
        if k == 'WHIP' and c - 3 <= f <= c + 2:
            a = main_frame(min(f, c - 1)); b = main_frame(max(f, c))
            if b.shape != a.shape: b = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).resize(a.shape[1::-1], Image.LANCZOS), np.float32) / 255
            w = a.shape[1]; u = int(round(_ease((f - (c - 3) + 0.5) / 6.0) * w))
            out = np.empty_like(a); out[:, :w - u] = a[:, u:]; out[:, w - u:] = b[:, :u]
            return out
        if k == 'DISS' and c - 2 <= f <= c + 2:
            w_in = (f - (c - 2) + 0.5) / 5.0
            if f < c: return main_frame(f) * (1 - w_in) + _other(f, c) * w_in
            return _other(f, c - 1) * (1 - w_in) + main_frame(f) * w_in
    return None


HELD = {}          # frames that are a held take still (FALLBACK in bk_gather.py): realpath -> (first, last) frame


def _held_runs():
    if HELD or not os.path.isdir(FR): return
    for n in sorted(os.listdir(FR)):
        p = os.path.join(FR, n)
        if not n.endswith('.png') or not os.path.islink(p): continue
        r = os.path.realpath(p)
        if '/stills/' in r:
            f = int(n[:-4]); a, b = HELD.get(r, (f, f)); HELD[r] = (min(a, f), max(b, f))


def held_push(f, img):
    """a held still gets a slow push (1.00 -> 1.08 over its take) so the camera never stops in the preview"""
    _held_runs(); p = os.path.join(FR, '%05d.png' % f)
    if os.path.islink(p):
        r = os.path.realpath(p)
        if r in HELD:
            a, b = HELD[r]; return _zoom(img, 1 + 0.08 * (f - a) / max(1, b - a))
    return img


def frame(f):
    img = cut_frame(f)
    if img is None: img = held_push(f, main_frame(f))
    for J in JOINS:
        if J - 3 <= f <= J + 2:
            other = os.path.join(XF, '%05d.png' % f)
            if os.path.exists(other):
                o = load(other)
                if o.shape != img.shape: o = np.asarray(Image.fromarray((o * 255).astype(np.uint8)).resize(img.shape[1::-1], Image.LANCZOS), np.float32) / 255
                w_in = (f - (J - 3) + 0.5) / 6.0                  # share of the incoming segment: 1/12 .. 11/12
                img = img * w_in + o * (1 - w_in) if f >= J else img * (1 - w_in) + o * w_in
            else:
                print(f'warning: no dissolve frame {other} - hard cut at frame {J}', file=sys.stderr)
    if f in FLASHES: img = img + (1 - img) * FLASHES[f]
    return img


def finish(f):
    global CAP
    if CAP is None: CAP = bk_subtitles.Captions()
    img = frame(f)
    if img.shape[:2] != (H, W):
        img = np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((W, H), Image.LANCZOS), np.float32) / 255
    # grade = ffmpeg eq=contrast:saturation (luma around mid-grey, chroma scaled), BT.709
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    cb = (b - y) / 1.8556 * SAT; cr = (r - y) / 1.5748 * SAT
    y = (y - 0.5) * CONTRAST + 0.5
    r = y + 1.5748 * cr; b = y + 1.8556 * cb; g = (y - 0.2126 * r - 0.0722 * b) / 0.7152
    out = np.clip(np.stack([r, g, b], -1), 0, 1)
    cap = CAP.at((f - 1) / FPS)
    if cap:
        band, y0 = cap; a = np.asarray(band, np.float32) / 255.0
        reg = out[y0:y0 + a.shape[0]]; al = a[..., 3:4]
        out[y0:y0 + a.shape[0]] = reg * (1 - al) + a[..., :3] * al
    return (out * 255 + 0.5).astype(np.uint8).tobytes()


if __name__ == '__main__':
    f0, f1 = int(sys.argv[1]), int(sys.argv[2])
    with Pool(int(os.environ.get('JOBS', os.cpu_count() or 4))) as pool:
        for k, buf in enumerate(pool.imap(finish, range(f0, f1 + 1), chunksize=4)):
            sys.stdout.buffer.write(buf)
            if k % 150 == 0: print(f'frame {f0 + k}', file=sys.stderr, flush=True)

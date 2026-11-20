"""Shot framework for 'The King's Chessboard': Whisper word timing, shot table, resumable renderer,
contact sheets."""
import bpy, json, math, os, sys, time
from mathutils import Vector

FPS = 30
NF = 1206                       # 40.2 s: 38.7 s of voice + 1.5 s tail
ROOT = "/home/user/chess_work"
WORDS = json.load(open(f"{ROOT}/words.json"))["words"]


def tw(word, n=0, end=False):
    hits = [w for w in WORDS if w["w"].lower().strip(".,!?'") == word.lower()]
    return hits[n]["e" if end else "s"]


def wn(word, near, end=False):
    """occurrence of `word` whose start is closest to `near` seconds"""
    hits = [w for w in WORDS if w["w"].lower().strip(".,!?'") == word.lower()]
    w = min(hits, key=lambda w: abs(w["s"] - near)); return w["e" if end else "s"]


def F(t):
    return int(round(t * FPS))


SHOTS = {
    "A1": (0, 42),                                 # dive through the hall to the inventor setting the last piece
    "A2": (42, F(tw("so")) - 2),                   # whip to the king: leans forward, claps
    "B1": (F(tw("so")) - 2, F(tw("any")) - 2),     # king gets up from the throne
    "B2": (F(tw("any")) - 2, F(tw("so", 1)) - 3),  # arms spread to the treasure
    "B3": (F(tw("so", 1)) - 3, F(tw("just", 1)) - 2), # inventor raises one finger
    "C1": (F(tw("just", 1)) - 2, F(wn("two", 9.7)) - 12),    # macro: ONE grain lands on square 1
    "C2": (F(wn("two", 9.7)) - 12, F(wn("and", 11.5)) - 2),     # two on square 2, four on square 3
    "C3": (F(wn("and", 11.5)) - 2, F(wn("the", 12.44)) - 3),   # keep doubling: camera rises, 8 16 32 land
    "D1": (F(wn("the", 12.44)) - 3, F(wn("that's", 13.6)) - 2),   # king laughs, hand on belly
    "D2": (F(wn("that's", 13.6)) - 2, F(wn("but", 14.46)) - 3),      # shrug: that's it?
    "D3": (F(wn("but", 14.46)) - 3, F(wn("because", 15.94)) - 2),     # the inventor: calm, the last laugh
    "E1": (F(wn("because", 15.94)) - 2, F(wn("by", 18.0)) - 2),   # square ten: a spoonful
    "E2": (F(wn("by", 18.0)) - 2, F(wn("by", 19.8)) - 2),     # square twenty: two servants drag the big sack
    "E3": (F(wn("by", 19.8)) - 2, F(wn("and", 21.68)) - 2),    # square thirty: dump truck in the courtyard
    "F1": (F(wn("and", 21.68)) - 2, F(wn("it", 22.7)) - 2),    # the last square (64)
    "F2": (F(wn("it", 22.7)) - 2, F(wn("entire", 23.64)) - 4),    # rice floods out of the palace
    "F3": (F(wn("entire", 23.64)) - 4, F(wn("in", 24.82)) - 2),    # the Earth covered in rice
    "F4": (F(wn("in", 24.82)) - 2, F(wn("now", 26.14)) - 3),       # the king buried to the chest, shocked
    "G1": (F(wn("now", 26.14)) - 3, F(wn("your", 27.6)) - 2),        # rice grains turn into gold coins
    "G2": (F(wn("your", 27.6)) - 2, F(wn("and", 29.16)) - 3),     # money makes money: a coin pops a second coin
    "G3": (F(wn("and", 29.16)) - 3, F(wn("put", 30.92)) - 3),      # those make more: growing pile
    "H1": (F(wn("put", 30.92)) - 3, F(wn("and", 33.38)) - 2),      # the $1,000 bundle drops into the jar
    "H2": (F(wn("and", 33.38)) - 2, F(wn("it's", 34.22)) - 2),     # fifty years: pages flipping fast
    "H3": (F(wn("it's", 34.22)) - 2, F(wn("the", 36.48)) - 3),     # jar fills and overflows
    "I1": (F(wn("the", 36.48)) - 3, F(wn("it's", 37.78)) - 2),  # king counts his treasure impatiently
    "I2": (F(wn("it's", 37.78)) - 2, NF),                   # inventor cross-legged on the rice mountain, hourglass
}


def check_table():
    prev = 0
    for k, (a, b) in SHOTS.items():
        assert a == prev, (k, a, prev); assert b > a, (k, a, b); prev = b
    assert prev == NF
    return True


def out_dir(quality):
    d = f"{ROOT}/full/{quality}"; os.makedirs(d + "/frames", exist_ok=True); os.makedirs(d + "/data", exist_ok=True)
    return d


def render_range(sc, shot, quality, per_frame=None, frames=None, skip_existing=True):
    f0, f1 = SHOTS[shot]; d = out_dir(quality)
    times = []
    for f in (frames if frames is not None else range(f0, f1)):
        sc.frame_set(f)
        if per_frame: per_frame(f)
        fn = f"{d}/frames/{f:04d}.png"
        if os.path.exists(fn) and skip_existing: continue
        sc.render.filepath = fn; t = time.time(); bpy.ops.render.render(write_still=True); times.append(time.time() - t)
        print(f"FRAME {shot} {f} {times[-1]:.1f}s", flush=True)
    if times: print(f"AVG_FRAME_S {shot} {sum(times) / len(times):.2f}")
    return times


def contact_sheets(quality="check", per=30, cols=6, tw_=180, th_=320, frange=None):
    from PIL import Image, ImageDraw, ImageFont
    d = out_dir(quality); os.makedirs(d + "/sheets", exist_ok=True)
    font = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 22)
    frames = sorted(int(x[:4]) for x in os.listdir(d + "/frames") if x.endswith(".png"))
    if frange: frames = [f for f in frames if frange[0] <= f < frange[1]]
    shot_of = {f: k for k, (a, b) in SHOTS.items() for f in range(a, b)}
    out = []
    for i in range(0, len(frames), per):
        chunk = frames[i:i + per]; rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * tw_, rows * th_), (15, 15, 15)); dr = ImageDraw.Draw(sheet)
        for k, f in enumerate(chunk):
            im = Image.open(f"{d}/frames/{f:04d}.png").convert("RGB").resize((tw_, th_))
            x, y = (k % cols) * tw_, (k // cols) * th_; sheet.paste(im, (x, y))
            dr.text((x + 6, y + 4), f"{f} {shot_of.get(f, '')}", font=font, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
        fn = f"{d}/sheets/sheet_{chunk[0]:04d}-{chunk[-1]:04d}.png"; sheet.save(fn); out.append(fn)
    return out

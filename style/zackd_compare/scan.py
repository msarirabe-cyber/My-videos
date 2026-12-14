#!/usr/bin/env python3
"""Zack D comparison scan: compares our rendered frames with real Zack D Films stills,
category by category, and writes ZACKD_COMPARE.md plus RESEARCH_NEEDED.md when something fails.

Needs only numpy + Pillow (ffmpeg for .mp4 input). Three steps, see README.md:

  1. prepare  - measures every frame, flags problems, makes compare sheets (ours vs Zack D)
       python3 style/zackd_compare/scan.py prepare --video croc_short/final.mp4 --out croc_short/zackd_compare
       python3 style/zackd_compare/scan.py prepare --frames croc_short/render/ --fps 24 --tags croc_short/zackd_tags.json --out ...
  2. the session LOOKS at every sheet in <out>/sheets/ and fills <out>/verdicts.json
     (and runs blender_physics.py and style/compare_reference.py)
  3. report   - merges everything into <video>/ZACKD_COMPARE.md and <video>/RESEARCH_NEEDED.md
       python3 style/zackd_compare/scan.py report --out croc_short/zackd_compare --physics croc_short/zackd_compare/physics.json --camera-report croc_short/zackd_compare/camera.txt
     Exit code 1 if any category fails or was not checked.

  build-refs - re-measure the reference stills after adding or removing some (writes ref_image_stats.json)
"""
import argparse, datetime, glob, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.join(HERE, "references")
CATS_FILE = os.path.join(HERE, "categories.json")
REF_STATS = os.path.join(HERE, "ref_image_stats.json")
W, H = 180, 320            # analysis size (same as style/compare_reference.py)
BAND = (0.09, 0.72)        # rows compared: skips YouTube buttons on the refs and subtitles on both
SHEET_TILE = (252, 448)
DETAIL_CATS = {"hands_holding", "pressure_contact", "faces_expression", "materials_skin", "animals_creatures", "water_fluids"}


# ---------------------------------------------------------------- helpers
def load_cats():
    with open(CATS_FILE) as f:
        return json.load(f)["categories"]


def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial.ttf",
              "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def ranges(frames):
    """[1,2,3,7,8] -> '1-3, 7-8'"""
    fr = sorted(set(int(x) for x in frames))
    if not fr:
        return ""
    out, a, b = [], fr[0], fr[0]
    for x in fr[1:]:
        if x == b + 1:
            b = x
        else:
            out.append(f"{a}-{b}" if a != b else f"{a}")
            a = b = x
    out.append(f"{a}-{b}" if a != b else f"{a}")
    return ", ".join(out)


def parse_range(s):
    s = str(s).strip()
    if "-" in s:
        a, b = s.split("-", 1)
        return int(a), int(b)
    return int(s), int(s)


def box_blur(a, r):
    if r <= 0:
        return a
    k = 2 * r + 1
    p = np.pad(a, r, mode="edge")
    c = np.cumsum(np.cumsum(p, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def lap(g):
    return (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])


def metrics(rgb):
    """rgb: HxWx3 uint8 at analysis size. Returns per-frame measures on the compare band."""
    a = rgb.astype(np.float32)
    y0, y1 = int(BAND[0] * H), int(BAND[1] * H)
    band = a[y0:y1]
    lum = 0.2126 * band[..., 0] + 0.7152 * band[..., 1] + 0.0722 * band[..., 2]
    mx, mn = band.max(-1), band.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    L = lap(lum)
    gx = np.diff(lum, axis=1)[:-1, :]
    gy = np.diff(lum, axis=0)[:, :-1]
    ex, ey = float((gx ** 2).mean()), float((gy ** 2).mean())
    e = box_blur(np.abs(L), 8)
    ys, xs = np.mgrid[0:e.shape[0], 0:e.shape[1]]
    t = e.sum() + 1e-6
    cx = float((e * xs).sum() / t / e.shape[1])
    cy = float(((e * ys).sum() / t + y0 + 1) / H)
    flat = np.abs(L)[np.abs(L) < np.percentile(np.abs(L), 50)]
    return {
        "lum_mean": float(lum.mean()),
        "contrast": float(np.percentile(lum, 95) - np.percentile(lum, 5)),
        "saturation": float(sat.mean()),
        "warmth": float((band[..., 0] - band[..., 2]).mean()),
        "clipped_highlights": float((lum > 250).mean() * 100),
        "crushed_shadows": float((lum < 6).mean() * 100),
        "sharpness": float(L.var()),
        "anisotropy": float(abs(ex - ey) / (ex + ey + 1e-6)),
        "noise": float(np.median(flat)) if flat.size else 0.0,
        "centroid_x": cx,
        "centroid_y": cy,
    }


def to_analysis(img):
    return np.asarray(img.convert("RGB").resize((W, H), Image.BILINEAR))


# ---------------------------------------------------------------- subject clarity (lighting separates subjects)
def lab(rgb):
    c = rgb.astype(np.float32) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], np.float32)
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089], np.float32)
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def clarity(rgb, core, ring, area=None):
    """how well the light separates a subject (core pixels) from what is around it (ring pixels)
      sep     1 - overlap of the subject's and the surroundings' colour/brightness histograms (0 = identical, 1 = no overlap)
      detail  subject detail / background detail (Zack D keeps backgrounds calmer than the subject)
      dL      brightness difference, subject minus surroundings (L*, 0-100)
      chroma, dark, bright  whole-frame colour richness, black level and highlight level (haze / wash-out)"""
    L = lab(rgb)
    l = L[..., 0]
    g = np.hypot(*np.gradient(l))
    a, b = L[core], L[ring]
    rng = [(0, 100), (-60, 60), (-60, 80)]
    ha, _ = np.histogramdd(a, bins=(10, 8, 8), range=rng)
    hb, _ = np.histogramdd(b, bins=(10, 8, 8), range=rng)
    area = np.ones(l.shape, bool) if area is None else area
    return {"sep": float(1 - np.minimum(ha / max(ha.sum(), 1), hb / max(hb.sum(), 1)).sum()),
            "detail": float(g[core].mean() / (g[ring].mean() + 1e-6)),
            "dL": float(np.median(a[:, 0]) - np.median(b[:, 0])),
            "chroma": float(np.hypot(L[..., 1], L[..., 2])[area].mean()),
            "dark": float(np.percentile(l[area], 2)), "bright": float(np.percentile(l[area], 98))}


def ellipse_masks(h, w, e, band=(0.08, 0.74)):
    cx, cy, rx, ry = e
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx / w - cx) / rx) ** 2 + ((yy / h - cy) / ry) ** 2)
    bm = (yy / h > band[0]) & (yy / h < band[1])
    return (r < 0.7) & bm, (r > 1.15) & (r < 1.6) & bm, bm


def silhouette_masks(mask_img):
    """core = silhouette shrunk 2 px, ring = a band around it about a quarter of the subject's size wide"""
    from PIL import ImageFilter
    m = mask_img.convert("L")
    a = np.asarray(m) > 127
    n = int(a.sum())
    if n < 40:
        return None, None
    d = int(max(6, min(40, 0.25 * np.sqrt(n)))) | 1
    core = np.asarray(m.filter(ImageFilter.MinFilter(5))) > 127
    near = np.asarray(m.filter(ImageFilter.MaxFilter(5))) > 127
    far = np.asarray(m.filter(ImageFilter.MaxFilter(d))) > 127
    return core, far & ~near


# ---------------------------------------------------------------- references
def ref_files():
    return sorted(glob.glob(os.path.join(REF_DIR, "*.jpg")) + glob.glob(os.path.join(REF_DIR, "*.png")))


def ref_path(stem):
    for ext in (".jpg", ".png"):
        p = os.path.join(REF_DIR, stem + ext)
        if os.path.exists(p):
            return p
    return None


def build_refs(_args):
    cats = load_cats()
    per = {}
    for f in ref_files():
        stem = os.path.splitext(os.path.basename(f))[0]
        per[stem] = metrics(to_analysis(Image.open(f)))
    keys = list(next(iter(per.values())).keys())
    usable = {k: v for k, v in per.items() if "REFUSE" not in k}

    def agg(stems):
        out = {}
        for k in keys:
            v = np.array([usable[s][k] for s in stems if s in usable])
            if len(v):
                out[k] = {"p5": float(np.percentile(v, 5)), "p50": float(np.median(v)),
                          "p95": float(np.percentile(v, 95)), "min": float(v.min()), "max": float(v.max())}
        return out
    stats = {"_about": "Measured from references/ by scan.py build-refs at 180x320, rows 9%-72%.",
             "all": agg(list(usable)), "per_ref": per,
             "per_category": {c: agg(d.get("refs", [])) for c, d in cats.items()}}
    sj = os.path.join(REF_DIR, "subjects.json")
    if os.path.exists(sj):
        sub = json.load(open(sj))["subjects"]
        sc = {}
        for stem, e in sub.items():
            if not ref_path(stem):
                continue
            rgb = np.asarray(Image.open(ref_path(stem)).convert("RGB").resize((270, 480), Image.BILINEAR))
            core, ring, band = ellipse_masks(480, 270, e)
            sc[stem] = clarity(rgb, core, ring, band)
        pct = {k: {"p10": float(np.percentile([v[k] for v in sc.values()], 10)),
                   "p50": float(np.median([v[k] for v in sc.values()])),
                   "p90": float(np.percentile([v[k] for v in sc.values()], 90))} for k in next(iter(sc.values()))}
        stats["subject_clarity"] = {"_about": "subject vs surroundings on the stills in references/subjects.json (270x480)",
                                    "per_ref": sc, "pct": pct}
    with open(REF_STATS, "w") as f:
        json.dump(stats, f, indent=1)
    missing = [s for d in cats.values() for s in d.get("refs", []) if not ref_path(s)]
    print(f"measured {len(per)} reference stills -> {REF_STATS}")
    if missing:
        print("WARNING: categories.json names stills that are not in references/:", missing)


# ---------------------------------------------------------------- reading frames
def read_frames(args):
    """Yields (frame_number, small_rgb) for every frame, and returns a loader for full-size frames."""
    if args.video:
        cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=r_frame_rate,width,height", "-of", "json", args.video]
        info = json.loads(subprocess.check_output(cmd))["streams"][0]
        num, den = info["r_frame_rate"].split("/")
        fps = float(num) / float(den)
        def gen():
            proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", args.video, "-vf", f"scale={W}:{H}",
                                     "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            i = 0
            while True:
                buf = proc.stdout.read(W * H * 3)
                if len(buf) < W * H * 3:
                    break
                i += 1
                yield i, np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            proc.wait()

        def full(fr):
            t = (fr - 1) / fps
            out = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", args.video,
                                           "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"])
            import io
            return Image.open(io.BytesIO(out)).convert("RGB")
        return fps, gen(), full
    files = sorted(f for f in glob.glob(os.path.join(args.frames, "*"))
                   if f.lower().endswith((".png", ".jpg", ".jpeg", ".exr", ".tif", ".tiff")))
    if not files:
        sys.exit(f"no frames found in {args.frames}")

    def num(f):
        m = re.findall(r"\d+", os.path.basename(f))
        return int(m[-1]) if m else None
    nums = [num(f) for f in files]
    if None in nums or len(set(nums)) != len(nums):
        nums = list(range(1, len(files) + 1))
    by = dict(zip(nums, files))

    def gen():
        for n, f in zip(nums, files):
            yield n, to_analysis(Image.open(f))
    return args.fps, gen(), lambda fr: Image.open(by[fr]).convert("RGB")


# ---------------------------------------------------------------- prepare
def segments_from_tags(tags_path, first, last, fps, cats):
    always = [c for c, d in cats.items() if d.get("always")]
    segs = []
    if tags_path:
        with open(tags_path) as f:
            t = json.load(f)
        for s in t.get("segments", t if isinstance(t, list) else []):
            a, b = parse_range(s["frames"])
            extra = [c for c in s.get("categories", []) if c in cats]
            bad = [c for c in s.get("categories", []) if c not in cats]
            if bad:
                print("WARNING: unknown categories in tags:", bad)
            if s.get("emotion") and "faces_expression" not in extra:
                extra.append("faces_expression")
            segs.append({"frames": [max(a, first), min(b, last)], "categories": list(dict.fromkeys(extra + always)),
                         "note": s.get("note", ""), "emotion": s.get("emotion", "")})
    else:
        step = int(round(3 * fps))
        a = first
        while a <= last:
            segs.append({"frames": [a, min(a + step - 1, last)], "categories": list(always), "note": "auto (no tags.json)"})
            a += step
    n_open = int(round(cats["opening"].get("auto_first_seconds", 3) * fps))
    for s in segs:
        if s["frames"][0] < first + n_open and "opening" not in s["categories"]:
            s["categories"].insert(0, "opening")
    # split long segments so each sheet covers at most ~3 s
    out, mx = [], int(round(3 * fps))
    for s in segs:
        a, b = s["frames"]
        while a <= b:
            out.append(dict(s, frames=[a, min(a + mx - 1, b)]))
            a += mx
    return out


def flag_frames(fr, M, fps, refstats):
    """Scripted flags. hard = counts as a fail; warn = the session must look at it on the sheet."""
    n = len(fr)
    flags = []
    lum = np.array([m["lum_mean"] for m in M])
    sh = np.array([m["sharpness"] for m in M])
    an = np.array([m["anisotropy"] for m in M])
    diff = np.array([m.get("diff", 0) for m in M])
    cut = np.array([m.get("cut", False) for m in M])
    allr = refstats.get("all", {})
    win = max(3, int(fps // 2))
    for i in range(n):
        f = fr[i]
        lo, hi = max(0, i - win), min(n, i + win + 1)
        near_cut = cut[max(0, i - 1):min(n, i + 2)].any()
        # blur: sharp drop against neighbours, smeared in one direction
        med = np.median(sh[lo:hi])
        if not near_cut and med > 0 and sh[i] < 0.45 * med:
            hard = an[i] > 0.35
            flags.append({"frame": f, "category": "no_motion_blur", "level": "hard" if hard else "warn",
                          "problem": f"frame is {100 * (1 - sh[i] / med):.0f}% softer than its neighbours"
                                     + (" and smeared in one direction (motion blur)" if hard else " (blur, focus pull or a soft frame?)")})
        # flicker: brightness jumps and comes back
        if 0 < i < n - 1 and not near_cut:
            j1, j2 = lum[i] - lum[i - 1], lum[i] - lum[i + 1]
            if abs(j1) > 6 and abs(j2) > 6 and np.sign(j1) == np.sign(j2):
                flags.append({"frame": f, "category": "lighting", "level": "hard",
                              "problem": f"brightness flickers by {abs(j1):.0f}/255 for one frame"})
        if M[i].get("glitch"):
            jump = lum[i] - lum[i - 1]
            flags.append({"frame": f, "category": "lighting" if abs(jump) > 6 else "physics_motion", "level": "hard",
                          "problem": (f"one-frame flash: brightness jumps {jump:+.0f}/255 and snaps back" if abs(jump) > 6
                                      else "one-frame glitch: the picture changes for a single frame and snaps back")})
            continue
        # pops / teleports: a one-frame jump in pixel change that isn't a cut
        if i > 0 and not cut[i] and not M[i - 1].get("glitch"):
            md = np.median(diff[lo:hi]) + 1e-6
            if diff[i] > 12 and diff[i] > 4 * md:
                flags.append({"frame": f, "category": "physics_motion", "level": "warn",
                              "problem": f"sudden jump between frames ({diff[i]:.1f} vs usual {md:.1f}) - something pops or teleports?"})
    # whole-segment style checks against the reference range, judged per frame but reported as ranges
    def out_of(name, k, cat, margin, text_lo, text_hi, level="warn"):
        r = allr.get(k)
        if not r:
            return
        for i, m in enumerate(M):
            v = m[k]
            if v < r["min"] - margin:
                flags.append({"frame": fr[i], "category": cat, "level": level, "problem": f"{name} {v:.1f} is below Zack D ({r['min']:.1f}-{r['max']:.1f}): {text_lo}"})
            elif v > r["max"] + margin:
                flags.append({"frame": fr[i], "category": cat, "level": level, "problem": f"{name} {v:.1f} is above Zack D ({r['min']:.1f}-{r['max']:.1f}): {text_hi}"})
    out_of("brightness", "lum_mean", "lighting", 12, "too dark", "too bright")
    out_of("contrast", "contrast", "lighting", 15, "flat, grey image", "harsh, too contrasty")
    out_of("saturation x100", "saturation", "lighting", 0.06, "washed out colour", "oversaturated")
    out_of("clipped highlights %", "clipped_highlights", "lighting", 2.0, "", "blown-out highlights", level="hard")
    out_of("crushed shadows %", "crushed_shadows", "lighting", 5.0, "", "black, crushed shadows")
    out_of("noise", "noise", "lighting", 1.5, "", "noisy / grainy render - more samples or denoise")
    out_of("sharpness", "sharpness", "camera_framing_focus", 0, "soft / out of focus compared with Zack D", "")
    for i, m in enumerate(M):
        if not (0.35 <= m["centroid_x"] <= 0.65):
            flags.append({"frame": fr[i], "category": "composition_clarity", "level": "warn",
                          "problem": f"detail sits at x={m['centroid_x']:.2f}; Zack D keeps the subject centred (0.48-0.52)"})
    # flags for 'sharpness' only make sense on the in-focus subject; keep only frames far below
    return flags


def make_sheet(path, ours, refs, title, lines, tile=SHEET_TILE):
    tw, th = tile
    f_big, f_small = font(22), font(17)
    cols = max(len(ours), len(refs), 1)
    text_h = 40 + 22 * len(lines)
    img = Image.new("RGB", (tw * cols, 34 + th * 2 + 34 + text_h), (24, 24, 24))
    d = ImageDraw.Draw(img)
    d.text((8, 6), "OURS  " + title, fill=(255, 220, 90), font=f_big)
    for i, (lab, im) in enumerate(ours):
        img.paste(im.resize(tile, Image.BILINEAR), (i * tw, 34))
        d.rectangle([i * tw, 34, i * tw + 120, 58], fill=(0, 0, 0))
        d.text((i * tw + 4, 36), lab, fill=(255, 255, 255), font=f_small)
    y = 34 + th
    d.text((8, y + 6), "ZACK D FILMS (reference)", fill=(120, 200, 255), font=f_big)
    for i, (lab, im) in enumerate(refs):
        img.paste(im.resize(tile, Image.BILINEAR), (i * tw, y + 34))
        d.rectangle([i * tw, y + 34, i * tw + tw, y + 56], fill=(0, 0, 0))
        d.text((i * tw + 4, y + 36), lab[:30], fill=(200, 230, 255), font=f_small)
    y = y + 34 + th + 8
    for ln in lines:
        d.text((8, y), ln, fill=(230, 230, 230), font=f_small)
        y += 22
    img.save(path, quality=88)


def make_grid(path, ours, title, lines, cols=4, tile=SHEET_TILE):
    """contact sheet of our frames only, for the 'what looks wrong or random?' look"""
    tw, th = tile
    rows = (len(ours) + cols - 1) // cols
    f_big, f_small = font(22), font(17)
    img = Image.new("RGB", (tw * cols, 34 + th * rows + 12 + 22 * len(lines) + 10), (24, 24, 24))
    d = ImageDraw.Draw(img)
    d.text((8, 6), title, fill=(255, 220, 90), font=f_big)
    for i, (lab_, im) in enumerate(ours):
        x, y = (i % cols) * tw, 34 + (i // cols) * th
        img.paste(im.resize(tile, Image.BILINEAR), (x, y))
        d.rectangle([x, y, x + 120, y + 24], fill=(0, 0, 0))
        d.text((x + 4, y + 2), lab_, fill=(255, 255, 255), font=f_small)
    y = 34 + th * rows + 8
    for ln in lines:
        d.text((8, y), ln, fill=(230, 230, 230), font=f_small)
        y += 22
    img.save(path, quality=88)


def wrap(text, n=100):
    out, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > n:
            out.append(cur)
            cur = "    " + w
        else:
            cur = cur + " " + w if cur else w
    if cur:
        out.append(cur)
    return out


def prepare(args):
    cats = load_cats()
    if not os.path.exists(REF_STATS):
        build_refs(args)
    with open(REF_STATS) as f:
        refstats = json.load(f)
    fps, gen, full = read_frames(args)
    os.makedirs(os.path.join(args.out, "sheets"), exist_ok=True)
    fr, M, prev, prev2 = [], [], None, None
    for n, small in gen:
        m = metrics(small)
        g = small.astype(np.float32).mean(-1)
        if prev2 is not None:
            M[-1]["diff_skip"] = float(np.abs(g - prev2).mean())
        prev2 = prev
        if prev is not None:
            m["diff"] = float(np.abs(g - prev).mean())
            h1, _ = np.histogram(g, 32, (0, 256))
            h2, _ = np.histogram(prev, 32, (0, 256))
            m["cut"] = bool(np.corrcoef(h1, h2)[0, 1] < 0.6)
        prev = g
        fr.append(n)
        M.append(m)
    if not fr:
        sys.exit("no frames read")
    # a one-frame change that snaps straight back is a glitch (flash, pop), not a cut
    for i in range(1, len(M) - 1):
        if M[i].get("cut") and M[i + 1].get("cut") and M[i].get("diff_skip", 99) < 5:
            M[i]["cut"] = M[i + 1]["cut"] = False
            M[i]["glitch"] = True
    print(f"measured {len(fr)} frames at {fps:.2f} fps")
    flags = flag_frames(fr, M, fps, refstats)
    segs = segments_from_tags(args.tags, fr[0], fr[-1], fps, cats)
    idx = {f: i for i, f in enumerate(fr)}
    verdicts = {"_how": "Look at each sheet. For every category set pass true/false and write what you saw in 'why' "
                        "(for a fail: what is wrong and on which frames). Leave nothing null - null counts as NOT CHECKED.",
                "sheets": []}
    for k, s in enumerate(segs):
        a, b = s["frames"]
        inseg = [f for f in fr if a <= f <= b]
        if not inseg:
            continue
        seg_flags = [x for x in flags if a <= x["frame"] <= b]
        pick = list(dict.fromkeys([inseg[0], inseg[len(inseg) // 3], inseg[2 * len(inseg) // 3], inseg[-1]]))
        worst = sorted({x["frame"] for x in seg_flags if x["level"] == "hard"})
        for w in worst[:2]:
            if w not in pick:
                pick[-1 if len(pick) >= 4 else len(pick):] = [w]
        pick = sorted(set(pick))[:4]
        ours = [(f"frame {p}", full(p)) for p in pick]
        refstems = []
        order = sorted(s["categories"], key=lambda c: (0 if not cats[c].get("always") and c != "opening" else 1 if c == "opening" else 2))
        for c in order:
            if c in ("lighting", "no_intersections"):
                continue
            for r in cats[c].get("refs", [])[:2]:
                if r not in refstems and "REFUSE" not in r:
                    refstems.append(r)
        refstems = refstems[:4] or cats["lighting"]["refs"][:4]
        refs = [(r.split("_")[0] + " " + r.split("_")[2] if r.count("_") >= 2 else r, Image.open(ref_path(r)))
                for r in refstems if ref_path(r)]
        lines = [f"segment {a}-{b} ({(a - 1) / fps:.1f}-{b / fps:.1f} s)  {s.get('note', '')}"]
        if s.get("emotion"):
            lines.append(f"EMOTIONAL BEAT: {s['emotion'].upper()} - must read at full strength like the Zack D peak below, or it FAILS")
        for c in s["categories"]:
            lines += wrap(f"[{c}] " + " / ".join(cats[c]["look_for"][:2]))
        for x in seg_flags[:8]:
            lines += wrap(f"SCAN {x['level'].upper()} f{x['frame']} [{x['category']}] {x['problem']}")
        if len(seg_flags) > 8:
            lines.append(f"... and {len(seg_flags) - 8} more scan flags on this segment (see run.json)")
        name = f"sheet_{k + 1:03d}_f{a}-{b}.jpg"
        make_sheet(os.path.join(args.out, "sheets", name), ours, refs, f"frames {a}-{b}", lines)
        entry = {"sheet": "sheets/" + name, "frames": f"{a}-{b}", "shown": pick, "emotion": s.get("emotion", ""),
                 "verdicts": {c: {"pass": None, "why": ""} for c in s["categories"]}}
        # detail sheet: one full-size frame next to the two closest refs for hands/faces/skin
        det = [c for c in s["categories"] if c in DETAIL_CATS]
        if det:
            mid = inseg[len(inseg) // 2]
            drefs = []
            for c in det:
                for r in cats[c]["refs"][:2]:
                    if r not in drefs and ref_path(r):
                        drefs.append(r)
            drefs = drefs[:2]
            dname = f"detail_{k + 1:03d}_f{mid}.jpg"
            make_sheet(os.path.join(args.out, "sheets", dname), [(f"frame {mid}", full(mid))],
                       [(r[:30], Image.open(ref_path(r))) for r in drefs], f"DETAIL frame {mid} - " + ", ".join(det),
                       sum([wrap(f"[{c}] " + " / ".join(cats[c]["look_for"])) for c in det], []), tile=(504, 896))
            entry["detail_sheet"] = "sheets/" + dname
        verdicts["sheets"].append(entry)
    # plausibility sheets: 2 frames a second, 8 to a sheet, judged with one question
    pl = cats.get("physical_plausibility")
    if pl:
        pf = fr[::max(1, int(round(fps / 2)))]
        if pf[-1] != fr[-1]:
            pf.append(fr[-1])
        checklist = wrap("WHAT HERE LOOKS WRONG OR RANDOM? DOES EVERY BODY LOOK LIKE A REAL PERSON OR ANIMAL? Anything you'd think twice about FAILS:", 96)
        for x in pl["look_for"][1:9]:
            checklist += wrap("- " + x, 96)
        if "subject_clarity" in cats:
            checklist += wrap("- LIGHTING: " + cats["subject_clarity"]["look_for"][0], 96)
        for k in range(0, len(pf), 8):
            chunk = pf[k:k + 8]
            fl = [x for x in flags if chunk[0] <= x["frame"] <= chunk[-1] and x["category"] in ("physical_plausibility", "subject_clarity")]
            name = f"plaus_{k // 8 + 1:03d}_f{chunk[0]}-{chunk[-1]}.jpg"
            make_grid(os.path.join(args.out, "sheets", name), [(f"frame {p}", full(p)) for p in chunk],
                      f"PLAUSIBILITY frames {chunk[0]}-{chunk[-1]}", checklist + [f"SCAN f{x['frame']}: {x['problem']}" for x in fl[:4]])
            v = {"physical_plausibility": {"pass": None, "why": ""}}
            if "subject_clarity" in cats:
                v["subject_clarity"] = {"pass": None, "why": ""}
            verdicts["sheets"].append({"sheet": "sheets/" + name, "kind": "plausibility",
                                       "frames": f"{chunk[0]}-{chunk[-1]}", "shown": chunk, "verdicts": v})
    run = {"created": datetime.datetime.now().isoformat(timespec="seconds"),
           "source": args.video or args.frames, "fps": fps, "frames": [fr[0], fr[-1]], "n_frames": len(fr),
           "segments": segs, "flags": flags,
           "per_frame": {str(f): {k: round(v, 3) if isinstance(v, float) else v for k, v in m.items()} for f, m in zip(fr, M)}}
    with open(os.path.join(args.out, "run.json"), "w") as f:
        json.dump(run, f, indent=1)
    vpath = os.path.join(args.out, "verdicts.json")
    if os.path.exists(vpath) and not args.force:
        vpath = os.path.join(args.out, "verdicts.new.json")
        print("verdicts.json already exists - wrote the fresh template to verdicts.new.json (use --force to overwrite)")
    with open(vpath, "w") as f:
        json.dump(verdicts, f, indent=1)
    hard = sum(1 for x in flags if x["level"] == "hard")
    print(f"{len(verdicts['sheets'])} sheets in {args.out}/sheets, {hard} hard flags, {len(flags) - hard} warnings")
    print(f"NEXT: open every sheet, fill {vpath}, run blender_physics.py and style/compare_reference.py, then 'report'.")


# ---------------------------------------------------------------- report
def git(*a, cwd=None):
    try:
        return subprocess.check_output(["git", *a], cwd=cwd, stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return ""


def parse_camera_report(path):
    fails = []
    if not path or not os.path.exists(path):
        return None
    for ln in open(path, encoding="utf-8", errors="replace"):
        if "TOO LOW" in ln or "TOO HIGH" in ln:
            fails.append(re.sub(r"\s+", " ", ln.strip()))
    return fails


def read_request(path):
    if not os.path.exists(path):
        return None
    txt = open(path, encoding="utf-8").read()
    m = re.search(r"<!-- research-request v1\s*(\{.*?\})\s*-->", txt, re.S)
    return json.loads(m.group(1)) if m else None


def subject_clarity_check(run, phys, phys_dir):
    """measure each character silhouette (written by blender_physics.py) against its surroundings on our frames"""
    from types import SimpleNamespace
    pct = json.load(open(REF_STATS)).get("subject_clarity", {}).get("pct")
    if not pct:
        return [{"frames": "", "level": "warn", "problem": "ref_image_stats.json has no subject_clarity numbers - run scan.py build-refs"}]
    src = run["source"]
    ns = SimpleNamespace(video=src if os.path.isfile(src) else None, frames=None if os.path.isfile(src) else src, fps=run["fps"])
    try:
        _, _, full = read_frames(ns)
    except SystemExit:
        return [{"frames": "", "level": "warn", "problem": f"couldn't reopen {src} to measure the subjects"}]
    off = int(phys.get("frame_offset", 0) or 0)
    first, last = run["frames"]
    out = []
    zd = lambda k: pct[k]["p50"]
    for fs, subs in sorted(phys["subjects"].items(), key=lambda x: int(x[0])):
        fr = int(fs) - off
        if not (first <= fr <= last) or not subs:
            continue
        try:
            img = full(fr)
        except Exception:
            continue
        mask0 = Image.open(os.path.join(phys_dir, subs[0]["file"]))
        rgb = np.asarray(img.convert("RGB").resize(mask0.size, Image.BILINEAR))
        frame_done = False
        for sb in subs:
            if sb.get("area", 0) < 0.01:
                continue
            core, ring = silhouette_masks(Image.open(os.path.join(phys_dir, sb["file"])))
            if core is None or ring.sum() < 40:
                continue
            m = clarity(rgb, core, ring)
            if not frame_done:
                frame_done = True
                if m["chroma"] < pct["chroma"]["p10"]:
                    out.append({"frames": fr, "level": "fail", "problem": f"washed-out, hazy colour: colour strength {m['chroma']:.0f} (Zack D {zd('chroma'):.0f}, lowest ok {pct['chroma']['p10']:.0f}) - raise contrast/saturation (AgX Punchy / Filmic High Contrast), cut the haze or fog, warmer key light"})
                if m["dark"] > pct["dark"]["p90"]:
                    out.append({"frames": fr, "level": "fail", "problem": f"no real blacks: darkest tones sit at L {m['dark']:.0f} (Zack D {zd('dark'):.0f}) - the image looks hazy; lower the world/fill light or add contrast"})
                elif m["bright"] > pct["bright"]["p90"] + 3 and m["dark"] > zd("dark"):
                    out.append({"frames": fr, "level": "warn", "problem": f"highlights near white (L {m['bright']:.0f}) with lifted blacks - looks washed out"})
            who = sb["name"]
            if m["sep"] < pct["sep"]["p10"]:
                out.append({"frames": fr, "level": "fail", "problem": f"{who} blends into the background: subject/background separation {m['sep']:.2f} (Zack D {zd('sep'):.2f}, lowest ok {pct['sep']['p10']:.2f}), brightness difference {m['dL']:+.0f} - add a rim/back light or darken/brighten the background behind {who}"})
            elif m["detail"] < pct["detail"]["p10"] and m["sep"] < zd("sep"):
                out.append({"frames": fr, "level": "fail", "problem": f"{who} doesn't stand out: the background behind it is as busy as {who} (detail ratio {m['detail']:.2f}, Zack D {zd('detail'):.2f}) and the tones are close (separation {m['sep']:.2f}) - calm or blur the background (depth of field), light {who} brighter than its surroundings"})
    return out


def report(args):
    cats = load_cats()
    with open(os.path.join(args.out, "run.json")) as f:
        run = json.load(f)
    vpath = args.verdicts or os.path.join(args.out, "verdicts.json")
    verd = json.load(open(vpath)) if os.path.exists(vpath) else {"sheets": []}
    phys = json.load(open(args.physics)) if args.physics and os.path.exists(args.physics) else None
    cam = parse_camera_report(args.camera_report)
    video_dir = os.path.abspath(args.video_dir or os.path.dirname(os.path.abspath(args.out.rstrip("/"))))
    video = os.path.basename(video_dir)
    blender_cats = {c for c, d in cats.items() if any(s.startswith("blender:") for s in d.get("scripted", []))}

    R = {c: {"checked": 0, "unchecked": [], "fail": [], "warn": [], "sources": set()} for c in cats}
    for sh in verd.get("sheets", []):
        for c, v in sh.get("verdicts", {}).items():
            if c not in R:
                continue
            R[c]["sources"].add("looked")
            if v.get("pass") is None:
                R[c]["unchecked"].append(sh["frames"])
            else:
                R[c]["checked"] += 1
                if v["pass"] is False:
                    R[c]["fail"].append({"frames": sh["frames"], "problem": v.get("why") or "failed (no reason written)", "src": "looked"})
    for x in run["flags"]:
        c = x["category"]
        R[c]["sources"].add("scripted")
        (R[c]["fail"] if x["level"] == "hard" else R[c]["warn"]).append({"frames": x["frame"], "problem": x["problem"], "src": "scripted"})
    if phys:
        for c, d in phys.get("categories", {}).items():
            if c not in R:
                continue
            R[c]["sources"].add("blender")
            R[c]["checked"] += 1
            for x in d.get("failures", []):
                R[c]["fail"].append({"frames": x.get("frames", ""), "problem": x["problem"], "src": "blender"})
            for x in d.get("warnings", []):
                R[c]["warn"].append({"frames": x.get("frames", ""), "problem": x["problem"], "src": "blender"})
    if phys and phys.get("subjects") and "subject_clarity" in R:
        R["subject_clarity"]["sources"] |= {"scripted", "blender"}
        R["subject_clarity"]["checked"] += 1
        for x in subject_clarity_check(run, phys, os.path.dirname(os.path.abspath(args.physics))):
            (R["subject_clarity"]["fail"] if x["level"] == "fail" else R["subject_clarity"]["warn"]).append(
                {"frames": x["frames"], "problem": x["problem"], "src": "scripted"})
    if cam is not None:
        R["camera_framing_focus"]["sources"].add("camera_report")
        for ln in cam:
            R["camera_framing_focus"]["fail"].append({"frames": "whole video", "problem": "camera rhythm vs Zack D: " + ln, "src": "camera_report"})

    def group(items):
        """merge per-frame items with the same problem text into frame ranges"""
        by = {}
        for it in items:
            key = re.sub(r"[-\d.]+", "#", it["problem"]) + "|" + it["src"]
            g = by.setdefault(key, {"frames": [], "problem": it["problem"], "src": it["src"], "labels": []})
            if isinstance(it["frames"], int):
                g["frames"].append(it["frames"])
            else:
                g["labels"].append(str(it["frames"]))
        out = []
        for g in by.values():
            fl = ", ".join([ranges(g["frames"])] if g["frames"] else []) + (", ".join(dict.fromkeys(g["labels"])) if g["labels"] else "")
            out.append({"frames": fl, "problem": g["problem"], "src": g["src"]})
        return out

    rows, failed = [], {}
    for c, d in cats.items():
        r = R[c]
        used = bool(r["sources"])
        if not used:
            continue
        missing = []
        if c in blender_cats and "blender" not in r["sources"] and (d.get("always") or r["checked"] or r["unchecked"]):
            missing.append("blender_physics.py not run")
        if c == "camera_framing_focus" and cam is None:
            missing.append("compare_reference.py not run")
        fails, warns = group(r["fail"]), group(r["warn"])
        if fails:
            status = "FAIL"
        elif r["unchecked"] or missing or ("looked" not in r["sources"] and r["checked"] == 0):
            status = "NOT CHECKED"
        else:
            status = "PASS"
        rows.append((c, d["name"], status, fails, warns, r, missing))
        if status != "PASS":
            failed[c] = (fails, r["unchecked"], missing)

    commit = git("rev-parse", "--short", "HEAD", cwd=video_dir)
    branch = git("rev-parse", "--abbrev-ref", "HEAD", cwd=video_dir)
    now = datetime.datetime.now().isoformat(timespec="minutes")
    L = [f"# Zack D comparison: {video}", "",
         f"Scanned {run['n_frames']} frames ({run['frames'][0]}-{run['frames'][1]}) at {run['fps']:.0f} fps from `{run['source']}` on {now}"
         + (f", branch `{branch}` commit `{commit}`." if commit else "."),
         "Sources: looked = the session compared the sheets with Zack D stills by eye; scripted = measured from pixels; "
         "blender = measured in the .blend by blender_physics.py; camera_report = style/compare_reference.py.", "",
         "| Category | Result | Checked by | Failed frames |", "|---|---|---|---|"]
    for c, name, status, fails, warns, r, missing in rows:
        fr = "; ".join(x["frames"] for x in fails) or ("; ".join(r["unchecked"]) + " not checked" if r["unchecked"] else "")
        if missing:
            fr = (fr + "; " if fr else "") + ", ".join(missing)
        L.append(f"| {name} | **{status}** | {', '.join(sorted(r['sources']))} | {fr or '-'} |")
    L.append("")
    for c, name, status, fails, warns, r, missing in rows:
        if not fails and not warns and not r["unchecked"] and not missing:
            continue
        L.append(f"## {name}: {status}")
        for x in fails:
            L.append(f"- FAIL frames {x['frames']} ({x['src']}): {x['problem']}")
        for x in r["unchecked"]:
            L.append(f"- NOT CHECKED: sheet for frames {x} has no verdict")
        for x in missing:
            L.append(f"- NOT CHECKED: {x}")
        for x in warns[:15]:
            L.append(f"- warning frames {x['frames']} ({x['src']}): {x['problem']}")
        if len(warns) > 15:
            L.append(f"- ... {len(warns) - 15} more warnings in run.json")
        L.append("")
    n_fail = sum(1 for row in rows if row[2] == "FAIL")
    n_nc = sum(1 for row in rows if row[2] == "NOT CHECKED")
    L.append(f"**Overall: {'PASS' if not failed else f'{n_fail} failed, {n_nc} not checked'}.** "
             + ("Fix every FAIL, read RESEARCH_NEEDED.md / YT_RESEARCH file, re-render the frames and re-run the scan." if failed else ""))
    with open(os.path.join(video_dir, "ZACKD_COMPARE.md"), "w") as f:
        f.write("\n".join(L) + "\n")

    # ---- research request: only for categories that FAILED (not merely unchecked)
    rq_path = os.path.join(video_dir, "RESEARCH_NEEDED.md")
    old = read_request(rq_path) or {}
    old_topics = {t["id"]: t for t in old.get("topics", [])}
    topics = []
    for c, (fails, _, _) in failed.items():
        if not fails or cats[c].get("research") is False:
            continue
        prev = old_topics.get(c, {})
        topics.append({
            "id": c, "name": cats[c]["name"],
            "status": "done" if prev.get("status") == "done" else "open",
            "answer": prev.get("answer", ""),
            "failed_frames": "; ".join(x["frames"] for x in fails)[:300],
            "problem": " | ".join(x["problem"] for x in fails)[:600],
            "search": cats[c]["youtube"],
        })
    status = "none" if not topics else ("open" if any(t["status"] == "open" for t in topics) else "done")
    req = {"video": video, "path": os.path.relpath(video_dir, git("rev-parse", "--show-toplevel", cwd=video_dir) or video_dir),
           "branch": branch, "commit": commit, "created": now, "status": status,
           "answer_file": f"YT_RESEARCH_{video}.md", "topics": topics}
    T = [f"<!-- research-request v1\n{json.dumps(req, indent=1)}\n-->", f"# Research needed: {video}", ""]
    if status == "none":
        T.append("Nothing failed in the last Zack D comparison, so no YouTube research is needed.")
    else:
        T += [f"Status: **{status}**. The Zack D comparison failed the categories below. "
              f"A research session watches YouTube for each open topic and writes `{req['answer_file']}` next to this file "
              "(sources with timestamps, what real people / good animators do, and the exact Blender fix with numbers), "
              "then sets that topic's status to done. Code sessions: keep fixing what you can, `git pull` at every stage, "
              "and use the research as soon as it lands.", ""]
        for t in topics:
            T += [f"## {t['name']} ({t['status']})", f"- Failed frames: {t['failed_frames']}", f"- What's wrong: {t['problem']}",
                  "- Search YouTube for:"] + [f"  - {q}" for q in t["search"]] + [""]
    with open(rq_path, "w") as f:
        f.write("\n".join(T) + "\n")
    print("\n".join(L[5:5 + len(rows) + 2]))
    print(f"\nwrote {os.path.join(video_dir, 'ZACKD_COMPARE.md')} and {rq_path} (research status: {status})")
    sys.exit(1 if failed else 0)


def mark_done(args):
    """research sessions: mark topics answered in RESEARCH_NEEDED.md once YT_RESEARCH_<video>.md is written"""
    req = read_request(args.request)
    if not req:
        sys.exit("no research-request block in " + args.request)
    ids = set(args.topics.split(",")) if args.topics else {t["id"] for t in req["topics"]}
    for t in req["topics"]:
        if t["id"] in ids:
            t["status"], t["answer"] = "done", args.answer or req["answer_file"]
    req["status"] = "open" if any(t["status"] == "open" for t in req["topics"]) else "done"
    txt = open(args.request, encoding="utf-8").read()
    txt = re.sub(r"<!-- research-request v1\s*\{.*?\}\s*-->", lambda m: f"<!-- research-request v1\n{json.dumps(req, indent=1)}\n-->", txt, count=1, flags=re.S)
    txt = re.sub(r"^Status: \*\*\w+\*\*", f"Status: **{req['status']}**", txt, count=1, flags=re.M)
    for t in req["topics"]:
        txt = re.sub(rf"^## {re.escape(t['name'])} \((open|done)\)", f"## {t['name']} ({t['status']})", txt, flags=re.M)
    open(args.request, "w", encoding="utf-8").write(txt)
    print(f"{args.request}: status {req['status']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build-refs")
    b.set_defaults(fn=build_refs)
    p = sub.add_parser("prepare")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--video")
    g.add_argument("--frames")
    p.add_argument("--fps", type=float, default=24.0, help="for --frames input")
    p.add_argument("--tags", help="tags.json: which frames show hands, faces, water, creatures ...")
    p.add_argument("--out", required=True, help="e.g. croc_short/zackd_compare")
    p.add_argument("--force", action="store_true", help="overwrite an existing verdicts.json")
    p.set_defaults(fn=prepare)
    r = sub.add_parser("report")
    r.add_argument("--out", required=True)
    r.add_argument("--verdicts")
    r.add_argument("--physics", help="physics.json from blender_physics.py")
    r.add_argument("--camera-report", help="saved output of style/compare_reference.py")
    r.add_argument("--video-dir", help="where ZACKD_COMPARE.md goes (default: parent of --out)")
    r.set_defaults(fn=report)
    m = sub.add_parser("mark-done")
    m.add_argument("--request", required=True, help="path to RESEARCH_NEEDED.md")
    m.add_argument("--topics", help="comma list of topic ids (default: all)")
    m.add_argument("--answer", help="answer file name (default: YT_RESEARCH_<video>.md)")
    m.set_defaults(fn=mark_done)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()

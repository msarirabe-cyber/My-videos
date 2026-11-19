"""Shot framework for the Franz Reichelt short: global timing (Whisper), shot table, resumable renderer,
scripted checks (feet on surfaces, mesh intersections, joint bend directions) and contact sheets."""
import bpy, json, math, os, sys, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FPS = 30
LEAD = 0.047                        # silence trimmed from the head of franz_voice.mp3 (post_preview.py)
NF = 1221                           # 40.7 s: 39.1 s of voice + tail
ROOT = "/home/user/franz_work"
WORDS = json.load(open(f"{ROOT}/words.json"))["words"]
for _w in WORDS:
    _w["s"] = max(0.0, _w["s"] - LEAD); _w["e"] = max(0.0, _w["e"] - LEAD)


def tw(word, n=0, end=False):
    hits = [w for w in WORDS if w["w"].lower().strip(".,!?") == word.lower()]
    return hits[n]["e" if end else "s"]


def F(t):
    return int(round(t * FPS))


# global frame ranges [f0, f1) of every shot (cuts sit just before the next spoken phrase)
SHOTS = {
    "A":  (0, 110),                                   # dive, orbit, leap, DIED (rendered for the preview)
    "B1": (110, F(tw("a")) - 1),                      # swoop over Paris, 1912
    "B2": (F(tw("a")) - 1, F(tw("invented")) - 6),     # tailor shop: sewing, name tag
    "B3": (F(tw("invented")) - 6, F(tw("he")) - 4),    # holds up the suit, wears it, arms spread
    "C":  (F(tw("he")) - 4, F(tw("yet")) - 3),         # courtyard: dummies thrown, CRASH x2
    "D":  (F(tw("yet")) - 3, F(tw("so")) - 3),         # not high enough
    "E1": (F(tw("so")) - 3, F(tw("promising")) - 3),   # push up the tower, APPROVED
    "E2": (F(tw("promising")) - 3, F(tw("but", 1)) - 3),  # handshake, DUMMY tick
    "F":  (F(tw("but", 1)) - 3, F(tw("cameras")) - 3),    # walks up in the suit, double-take, WAIT...
    "G1": (F(tw("cameras")) - 3, F(tw("he", 4)) - 1),  # cameraman cranks
    "G2": (F(tw("he", 4)) - 1, F(tw("then")) - 3),     # climbs onto the railing
    "H":  (F(tw("then")) - 3, F(tw("the", 4)) - 3),    # then he jumped
    "I1": (F(tw("the", 4)) - 3, F(tw("fell"))),        # fabric wraps around him, FAIL
    "I2": (F(tw("fell")), F(tw("straight"))),          # 187 FT height line
    "I3": (F(tw("straight")), F(tw("and", 2)) - 1),    # looking down from the platform, white-flash cut
    "J1": (F(tw("and", 2)) - 1, F(tw("6")) - 2),       # head first in the hole, legs up
    "J2": (F(tw("6")) - 2, F(tw("the", 6)) - 3),       # ruler 6 INCHES, crowd leans in
    "K":  (F(tw("the", 6)) - 3, NF),                   # hats off, GENIUS, RIP 1912, pull back
}


def check_table():
    prev = 0
    for k, (a, b) in SHOTS.items():
        assert a == prev, (k, a, prev); assert b > a, k; prev = b
    assert prev == NF
    return True


# ------------------------------------------------------------------ render
def setup_render(sc, quality):
    addon = __import__("addon_utils"); addon.enable("cycles")
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.render.fps = FPS
    if quality == "check":
        sc.render.resolution_x, sc.render.resolution_y = 360, 640; sc.cycles.samples = 8
        sc.render.use_motion_blur = False
    elif quality == "preview":
        sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.cycles.samples = 24
        sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    else:   # final: 720x1280, fast settings, upscaled to 1080x1920 afterwards
        sc.render.resolution_x, sc.render.resolution_y = 720, 1280; sc.cycles.samples = 20
        sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    try:
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.15


def out_dir(quality):
    d = f"{ROOT}/full/{quality}"; os.makedirs(d + "/frames", exist_ok=True); os.makedirs(d + "/data", exist_ok=True)
    return d


def render_range(sc, shot, quality, per_frame=None, frames=None):
    """Render the shot's global frames (resumable). per_frame(f) may update the scene before each render
    and return a dict of overlay data (screen positions etc.) saved to data/<shot>.json."""
    f0, f1 = SHOTS[shot]; d = out_dir(quality)
    data_path = f"{d}/data/{shot}.json"
    data = json.load(open(data_path)) if os.path.exists(data_path) else {}
    times = []
    for f in (frames if frames is not None else range(f0, f1)):
        sc.frame_set(f)
        if per_frame:
            r = per_frame(f)
            if r: data[str(f)] = r
        fn = f"{d}/frames/{f:04d}.png"
        if os.path.exists(fn) and frames is None:
            continue
        sc.render.filepath = fn; t = time.time(); bpy.ops.render.render(write_still=True); times.append(time.time() - t)
        print(f"FRAME {shot} {f} {times[-1]:.1f}s", flush=True)
        json.dump(data, open(data_path, "w"))
    json.dump(data, open(data_path, "w"))
    if times: print(f"AVG_FRAME_S {shot} {sum(times) / len(times):.2f}")
    return times


def screen(sc, cam, p):
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(sc, cam, Vector(p)); return [v.x, v.y, v.z]


# ------------------------------------------------------------------ scripted checks
def _eval_world(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh()
    vs = [e.matrix_world @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear(); return vs, fs


def bvh_of(objs, dg):
    V = []; Fc = []
    for o in objs:
        if not o.visible_get() or o.hide_render: continue
        vs, fs = _eval_world(o, dg); off = len(V); V += vs; Fc += [tuple(i + off for i in f) for f in fs]
    return BVHTree.FromPolygons(V, Fc) if V else None


def lowest(objs, dg, mats=("Footwear", "Shoesmat")):
    z = None
    for o in objs:
        if o.type != 'MESH' or not o.visible_get() or o.hide_render: continue
        if mats and not (o.material_slots and any(k in (o.material_slots[0].material.name if o.material_slots[0].material else "") for k in mats)):
            continue
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        zz = min((mw @ v.co).z for v in me.vertices); e.to_mesh_clear()
        z = zz if z is None else min(z, zz)
    return z


def bend_report(arm):
    """Knees must bend backward (shin behind thigh), elbows forward/inward; report the angle and the sign."""
    import lib_char as C
    out = {}
    def w(b, tail=False):
        p = C.pb(arm, b); return arm.matrix_world @ (p.tail if tail else p.head)
    left = (w("LeftUpLeg") - w("RightUpLeg")).normalized(); up = (w("Spine1") - w("Hips")).normalized()
    fwd = left.cross(up).normalized()                     # body forward, works in any pose
    for side in ("Left", "Right"):
        try:
            hip, knee, ank = w(f"{side}UpLeg"), w(f"{side}Leg"), w(f"{side}Foot")
            th = (knee - hip).normalized(); sh = (ank - knee).normalized()
            ang = math.degrees(th.angle(sh))
            ha = (ank - hip); k_off = (knee - hip) - ha * ((knee - hip).dot(ha) / max(ha.length_squared, 1e-9))
            bad = ang > 8 and k_off.dot(fwd) < -0.01          # the knee must sit in FRONT of the hip-ankle line
            out[f"{side}Knee"] = (round(ang, 1), bool(bad or ang > 160))
            sh_, el, wr = w(f"{side}Arm"), w(f"{side}ForeArm"), w(f"{side}Hand")
            ua = (el - sh_).normalized(); fa = (wr - el).normalized()
            ang = math.degrees(ua.angle(fa)); out[f"{side}Elbow"] = (round(ang, 1), bool(ang > 165))
        except KeyError:
            pass
    return out


class Checker:
    """Collects per-frame checks for one shot.
    feet: list of (name, char_objs, support_fn(frame)->z or None when airborne)
    pairs: list of (name, objsA, objsB) that must not intersect
    rigs: list of (name, armature) for joint checks"""
    def __init__(self, shot):
        self.shot = shot; self.feet = []; self.pairs = []; self.rigs = []; self.extras = []; self.rows = []

    def run(self, f):
        dg = bpy.context.evaluated_depsgraph_get(); row = {"f": f}
        for name, objs, support in self.feet:
            s = support(f)
            if s is None: continue
            lz = lowest(objs, dg)
            if lz is None: continue
            h = lz - s; row[f"feet:{name}"] = round(h * 100, 1)            # cm above the surface
            if not (-0.5 <= h * 100 <= 2.0): row.setdefault("FAIL", []).append(f"{name} feet {h * 100:.1f} cm")
        for item in self.pairs:
            name, A, B = item[:3]; hands = item[3] if len(item) > 3 else None
            if hands is None:
                ta, tb = bvh_of(A, dg), bvh_of(B, dg)
                n = len(ta.overlap(tb)) if (ta and tb) else 0
            else:
                n = contact_filtered_overlaps(A, B, hands, dg)
            row[f"hit:{name}"] = n
            if n: row.setdefault("FAIL", []).append(f"{name} intersect {n}")
        for fn in self.extras:                 # custom checks: fn(f) -> (values dict, list of failure strings)
            vals, fl = fn(f); row.update(vals)
            if fl: row.setdefault("FAIL", []).extend(fl)
        for name, arm in self.rigs:
            for j, (ang, bad) in bend_report(arm).items():
                if bad: row.setdefault("FAIL", []).append(f"{name} {j} {ang}deg")
        self.rows.append(row)
        return row

    def save(self, quality="check"):
        d = out_dir(quality); fails = [r for r in self.rows if r.get("FAIL")]
        json.dump(dict(shot=self.shot, frames=len(self.rows), fails=fails, rows=self.rows), open(f"{d}/data/check_{self.shot}.json", "w"), indent=0)
        print(f"CHECK {self.shot}: {len(self.rows)} frames, {len(fails)} failing")
        for r in fails[:12]: print("  FAIL", r["f"], r["FAIL"])
        return fails


# ------------------------------------------------------------------ contact sheets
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
            lab = f"{f} {shot_of.get(f, '')}"
            dr.text((x + 6, y + 4), lab, font=font, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
        fn = f"{d}/sheets/sheet_{chunk[0]:04d}-{chunk[-1]:04d}.png"; sheet.save(fn); out.append(fn)
    return out


def overlap_detail(A, B, dg=None):
    """Which object pairs intersect, how many triangle pairs, and where (centroid)."""
    dg = dg or bpy.context.evaluated_depsgraph_get(); out = []
    cache = {}
    def tri(o):
        if o.name not in cache:
            vs, fs = _eval_world(o, dg); cache[o.name] = (vs, fs, BVHTree.FromPolygons(vs, fs))
        return cache[o.name]
    for a in A:
        if a.hide_render or not a.visible_get() or a.type not in ('MESH', 'CURVE'): continue
        va, fa, ta = tri(a)
        for b in B:
            if b.hide_render or not b.visible_get() or b.type not in ('MESH', 'CURVE'): continue
            vb, fb, tb = tri(b); ov = ta.overlap(tb)
            if ov:
                c = sum((sum((va[i] for i in fa[p]), Vector()) / len(fa[p]) for p, q in ov), Vector()) / len(ov)
                out.append((a.name, b.name, len(ov), tuple(round(x, 3) for x in c)))
    return out


def contact_filtered_overlaps(A, B, arm, dg, radius=0.13):
    """Overlapping triangle pairs between A and B, ignoring those within `radius` of either palm
    (hands that are meant to hold / rest on something; gloves are part of some coat meshes)."""
    import lib_people as P
    palms = [P.palm_center(arm, s)[0] for s in ("Left", "Right")]
    VA, FA = [], []
    for o in A:
        if o.hide_render or not o.visible_get() or o.type not in ('MESH', 'CURVE'): continue
        vs, fs = _eval_world(o, dg); off = len(VA); VA += vs; FA += [tuple(i + off for i in f) for f in fs]
    VB, FB = [], []
    for o in B:
        if o.hide_render or not o.visible_get() or o.type not in ('MESH', 'CURVE'): continue
        vs, fs = _eval_world(o, dg); off = len(VB); VB += vs; FB += [tuple(i + off for i in f) for f in fs]
    if not FA or not FB: return 0
    ov = BVHTree.FromPolygons(VA, FA).overlap(BVHTree.FromPolygons(VB, FB))
    n = 0
    for ia, ib in ov:
        c = sum((VA[i] for i in FA[ia]), Vector()) / len(FA[ia])
        if min((c - p).length for p in palms) > radius: n += 1
    return n

"""jump_short - whole video. Two worlds, joined by short dissolves:
  STREET  (scene 'STREET')  the jumping crowd, opening + ending
  SPACE   (scene 'SPACE')   Earth / atoms / seesaw
usage: shots_j.py -- OUT F0 F1        renders clean 540x960 frames f F0..F1 into OUT (skips existing)
Beats = Whisper word times (jump_words.json). Source 24 fps; the finished video plays at 1.1x (assemble.sh)."""
import sys, os, json, math, random, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import j_set as J, face_rig
import mocap

VID = J.VID; FPS = 24
WORDS = json.load(open(os.path.join(VID, 'jump_words.json')))
def tw(word, k=0, end=False):
    hits = [w for w in WORDS if w[2].strip('.,?!').lower() == word.lower()]; return hits[k][1 if end else 0]
def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def eo(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def eio(u): u = max(0.0, min(1.0, u)); return u * u * u * (u * (6 * u - 15) + 10)
def lerp(a, b, u): return a + (b - a) * u

# ---------------------------------------------------------------- beats (source frames, 24 fps)
F_EVERY = fr(tw('everyone')); F_JUMPED = fr(tw('jumped')); F_PLANET = fr(tw('planet')); F_LESS = fr(tw('less'))
F_ATOM = fr(tw('atom')); F_ALL = fr(tw('all')); F_WEIGH = fr(tw('weigh')); F_KILOS = fr(tw('kilos'))
F_EARTH2 = fr(tw('earth', 1)); F_WEIGHS = fr(tw('weighs')); F_TRILLION = fr(tw('trillion')); F_SO = fr(tw('so'))
F_END = fr(tw('yeah', end=True) + 0.9)
F_TAKEOFF = fr(1.30)                       # feet leave the ground on "jumped ... at the same time"
SLOW0, SLOW_RATE = F_TAKEOFF + 1, 0.28
LIFT = 0.75                                 # extra jump height (m) at the top (owner: "a clearer, higher jump")
def anim_t(f):
    """animation time of the opening street at frame f (slow motion from the crouch dip on)"""
    return f if f <= SLOW0 else SLOW0 + (f - SLOW0) * SLOW_RATE
# dissolves (frame ranges); between them one world fills the screen
DIS = [('STREET', 'EARTH', fr(2.45), fr(2.75)), ('EARTH', 'ATOMS', fr(4.55), fr(4.85)),
       ('ATOMS', 'SEESAW', fr(6.45), fr(6.75)), ('SEESAW', 'STREET', fr(13.75), fr(14.1))]
def world(f):
    """[(segment, weight)] for frame f"""
    seq = ['STREET', 'EARTH', 'ATOMS', 'SEESAW', 'STREET2']
    for i, (a, b, d0, d1) in enumerate(DIS):
        if f < d0: return [(seq[i], 1.0)]
        if f <= d1:
            u = ss((f - d0) / (d1 - d0)); return [(seq[i], 1 - u), (seq[i + 1], u)]
    return [('STREET2', 1.0)]

# ---------------------------------------------------------------- camera paths
def path(keys, f):
    """keys: [(frame, loc, target, lens)], eased (ease-in-out) between keys"""
    if f <= keys[0][0]: k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3]
    for a, b in zip(keys, keys[1:]):
        if f <= b[0]:
            u = (f - a[0]) / (b[0] - a[0]); e = b[4](u) if len(b) > 4 else eio(u)
            return Vector(a[1]).lerp(Vector(b[1]), e), Vector(a[2]).lerp(Vector(b[2]), e), lerp(a[3], b[3], e)
    k = keys[-1]; return Vector(k[1]), Vector(k[2]), k[3]
def set_cam(cam, loc, tgt, lens, roll=0.0):
    cam.location = loc; q = (tgt - loc).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()).to_euler(); cam.data.lens = lens

H = J.HERO
def head_of(R, f):
    arm = R['arm']; return arm.matrix_world @ arm.pose.bones['mixamorig:Head_1'].head
def street_cam(R, f, second=False):
    """STREET opening (frames 1..~66) and ending (STREET2, ~330..END)"""
    hd = R['headpos'][f] if f in R['headpos'] else head_of(R, f)
    X = Vector((1, 0, 0))                               # crowd faces +X; the camera sits on +X
    if not second:
        # Zack D style: wide lens tight on the face -> fast crane up to a top-down of the whole crouching crowd ("everyone")
        # -> dive down to the ground as they jump ("jumped") -> ride up with him in slow motion ("at the same time")
        # -> rise high over everyone in the air and keep flying up (dissolves into space: Earth)
        face = hd + Vector((0.45, -0.16, 0.02))
        keys = [(1, face, hd + Vector((0, 0, 0.01)), 26),                                             # tight on the gritted face, wide lens
                (4, hd + Vector((0.55, -0.2, 0.08)), hd + Vector((0, 0, 0.0)), 25),                     # (creeps back on "If")
                (16, H + Vector((0.5, -0.6, 13.0)), H + Vector((-6.0, 0, 0)), 24, eio),                # crane up: top-down on the crowd
                (22, H + Vector((1.0, -0.5, 11.5)), H + Vector((-5.5, 0, 0)), 24),                    # creep in
                (33, H + Vector((2.5, -0.6, 0.30)), H + Vector((-3, 0.3, 1.5)), 22, eio),               # dive to the ground as they jump
                (47, H + Vector((2.4, -0.5, 1.35)), H + Vector((-4, 0.3, 2.4)), 26),                    # SLOW-MO: rise with him, low angle
                (60, H + Vector((3.0, -3.0, 13.0)), H + Vector((-8, 0, 0.5)), 24, eio),                # high over everyone in the air
                (fr(2.75) + 1, H + Vector((3.5, -3.5, 24.0)), H + Vector((-9, 0, 0)), 24, lambda u: u)]   # ...still rising into the sky
        loc, tgt, lens = path(keys, f)
        return loc, tgt, lens
    # ending: glide down to the man, he looks down, shrugs; slow push in to the face
    keys = [(DIS[3][2], H + Vector((7.5, -3.5, 9.0)), H + Vector((-4, 0, 0.5)), 24),
            (fr(14.9), H + Vector((3.2, -1.4, 1.7)), hd + Vector((0, 0, -0.25)), 32, eo),
            (F_END, hd + Vector((1.15, -0.42, 0.02)), hd + Vector((0, 0, -0.03)), 45)]
    return path(keys, f)

E2 = Vector((J.SEESAW_C.x + 12.6, J.SEESAW_C.y, 0))      # where the small Earth lands (on the +X end of the plank)
def space_cam(seg, f):
    if seg == 'EARTH':
        keys = [(DIS[0][2], Vector((1.5, -24, 5.0)), Vector((0, 0, 0.5)), 30),                    # carries on the rise from the street:
                (F_LESS, Vector((0.5, -32, 2.5)), Vector((0, 0, 0.0)), 32, eo),                     # slow pull back from the planet                         # slow push on the "..." pause
                (DIS[1][3], Vector((0.3, -6.9, 1.9)), Vector((0.0, -5.0, 1.2)), 38, lambda u: u ** 2.2)]   # dive into the surface
        return path(keys, f)
    if seg == 'ATOMS':
        c = J.ATOM_C
        keys = [(DIS[1][2], c + Vector((0.4, -9.0, 4.0)), c + Vector((0, 0, -0.6)), 30),
                (F_ATOM, c + Vector((1.0, -5.6, 2.2)), c + Vector((0, 0, -0.6)), 30, eo),
                (DIS[2][3], c + Vector((1.4, -4.6, 1.7)), c + Vector((0, 0, -0.6)), 30)]
        return path(keys, f)
    c = J.SEESAW_C                                                                                # SEESAW
    # owner: "zoom into scale by each side and zoom out for a little bit"
    # wide (You see) -> push into the people end as the pile builds -> slide-hold close on "500 billion kilos"
    # -> pull out to the whole seesaw -> push into the Earth end as it drops / lands on "weighs" -> slide-hold
    # -> pull out to the whole seesaw on "times more than that" (until the dissolve)
    F_PO = fr(10.95); F_WE = F_WEIGHS + 6; F_PO2 = fr(13.0)
    keys = [(DIS[2][2], c + Vector((-4, -46, 9.0)), c + Vector((-2, 0, 3.5)), 30),               # wide: the whole seesaw
            (F_ALL + 2, c + Vector((-5, -42, 8.5)), c + Vector((-3, 0, 3.5)), 30),                 # (creeps in)
            (fr(8.3), c + Vector((-10.0, -15, 5.0)), c + Vector((-10.5, 0, 3.6)), 30),            # push into the people end: the pile builds
            (F_PO, c + Vector((-12.5, -14, 3.6)), c + Vector((-11.5, 0, 2.4)), 30),               # slide-hold close as it tips down ("500 billion kilos")
            (F_EARTH2 - 3, c + Vector((1, -44, 11.0)), c + Vector((2.0, 0, 8.0)), 30),                     # pull out: the whole seesaw
            (F_WE, c + Vector((9.5, -18, 6.0)), c + Vector((11.0, 0, 4.6)), 30),                  # push into the Earth end as it lands ("weighs")
            (F_PO2, c + Vector((12.0, -17, 5.0)), c + Vector((11.5, 0, 4.4)), 30),                # slide-hold close ("over 10 trillion")
            (DIS[3][3], c + Vector((-1, -50, 12.0)), c + Vector((0, 0, 7.0)), 30)]                # pull out: the whole seesaw, flung people
    return path(keys, f)

# ---------------------------------------------------------------- build
def build_street():
    sc = bpy.context.scene; sc.name = 'STREET'; sc.render.fps = FPS
    J.street(sc)
    def hero_seq():
        # jump from the crouch -> stand (idle) -> CMU shrug on "So yeah" -> idle
        Fs = F_TAKEOFF - int(0.36 * FPS)                         # the sequence's first frame (times below are relative to it)
        idle_len = (F_SO - 8 - Fs) / FPS - (2.7 - 0.72) + 0.45 + 0.4   # shrug starts ~8 frames before "So"
        s = mocap.Sequence(fps=FPS); s.add('jump_vertical', start=0.72)
        s.add('idle_still', start=0.0, end=max(1.0, idle_len), blend=0.45)
        s.add('shrug_2', start=0.0, blend=0.4); s.add('idle_still', start=4.0, blend=0.4)
        return s
    r, arm, ms, res = J.man(sc, H, heading=90.0, name='HERO', start_frame=F_TAKEOFF - int(0.36 * FPS), seq_fn=hero_seq)
    K = face_rig.rig_face(ms)
    men = [(r, arm, ms, res)]
    rng = random.Random(5)
    for i in range(24):
        p = Vector((H.x - 2.0 - i * 1.2 + rng.uniform(-0.4, 0.4), H.y + ((i * 0.618) % 1 - 0.5) * 9.0 + rng.uniform(-0.4, 0.4), 0))
        off = rng.choice((-1, 0, 0, 1))
        men.append(J.man(sc, p, heading=90 + rng.uniform(-12, 12), outfit=J.OUTFITS[i % len(J.OUTFITS)], name=f'M{i}',
                         start_frame=F_TAKEOFF - int(0.36 * FPS) + off, seq_fn=lambda: mocap.Sequence(fps=FPS).add('jump_vertical', start=0.72).add('idle_still', blend=0.45)))
    # owner: "a clearer, higher jump" - an extra ballistic lift on top of the mocap jump while the feet are off the ground
    # (mocap: takeoff ~9 frames, landing ~22 frames after each man's start frame); the landing happens after the
    # dissolve to space, so the street only shows the rise to the top in slow motion
    for (r_, arm_, ms_, res_) in men:
        s0 = res_.frames[0]; t0, t1 = s0 + 9, s0 + 22
        for k in range(t0 - 1, t1 + 2):
            u = (k - t0) / (t1 - t0); r_.location.z = LIFT * 4 * u * (1 - u) if 0 <= u <= 1 else 0.0
            r_.keyframe_insert('location', index=2, frame=k)
    # hero face: gritted while crouched, mouth open in the air, calm after, shrug smile on "so yeah"
    a = K
    for k in a.values(): k.key(1, 0.0)
    for n, v in (('brow_down', 1.0), ('lips_part', 0.7), ('mouth_wide', 1.0), ('squint', 0.8)): a[n].key(1, v); a[n].key(F_TAKEOFF - 2, v); a[n].key(F_TAKEOFF + 14, 0.0)
    a['jaw_open'].key(F_TAKEOFF - 2, 0.0); a['jaw_open'].key(F_TAKEOFF + 3, 0.75); a['jaw_open'].key(F_TAKEOFF + 14, 0.0)
    for n, v in (('brow_up', 1.0), ('smile', 0.75)): a[n].key(F_SO - 4, 0.0); a[n].key(F_SO + 4, v); a[n].key(F_END, v)
    sc.frame_set(1)
    col = gather(sc, 'STREETC')
    return dict(sc=sc, men=men, arm=arm, meshes=ms, res=res, K=K, headpos={}, col=col, world=sc.world)

def gather(sc, name):
    """move every object now in the scene's master collection (and loose child collections) into one new collection"""
    col = bpy.data.collections.new(name)
    objs = [o for o in sc.collection.all_objects if not any(o.name in c.objects for c in bpy.data.collections if c.name in ('STREETC', 'SPACEC'))]
    sc.collection.children.link(col)
    for o in objs:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    return col

class _Holder:
    def __init__(self, col): self.collection = col; self.world = None

def build_space():
    real = bpy.context.scene; scol = bpy.data.collections.new('SPACEC'); real.collection.children.link(scol); sc = _Holder(scol)
    J.space_world(sc); J.space_lights(sc); earth = J.earth(sc); grid = J.atoms(sc)
    root, piv, plank = J.seesaw(sc)
    # the pile: tiny copies of the man, posed standing (frame 1 of an idle clip on a temp man)
    tmp = J.man(sc, Vector((0, -300, 0)), 0.0, name='TMP', seq_fn=lambda: mocap.Sequence(fps=FPS).add('idle_still'))
    pile = J.people_pile(sc, tmp[2], tmp[1], plank, 1)
    for o in [tmp[0]] + list(tmp[0].children_recursive): o.hide_render = True
    small = J.earth(sc, R=3.4, loc=(0, 0, 0)); small.name = 'EARTH2'
    rng = random.Random(9)
    kids = sorted(pile.children, key=lambda o: o.location.z)
    # pile grows on "all eight billion humans" (people drop in, lowest first)
    for i, o in enumerate(kids):
        land = Vector(o.location); s0 = o.scale[0]; t = F_ALL + int((fr(8.5) - F_ALL) * i / len(kids))
        o.location = land + Vector((0, 0, 7)); o.scale = (0.0001,) * 3; o.keyframe_insert('location', frame=t - 1); o.keyframe_insert('scale', frame=t - 1)
        o.scale = (s0,) * 3; o.keyframe_insert('scale', frame=t)
        o.location = land; o.keyframe_insert('location', frame=t + 6)
        # flung up when the Earth slams the other end
        v = Vector((rng.uniform(-3, 3), rng.uniform(-2, 2), rng.uniform(14, 24)))
        tf = F_WEIGHS + 2
        for k in range(0, 40, 3):
            tt = k / FPS; o.location = land + v * tt + Vector((0, 0, -4.9 * tt * tt))
            o.rotation_euler = (o.rotation_euler[0] + 0.25 * k / 3 * (1 if i % 2 else -1), o.rotation_euler[1], o.rotation_euler[2])
            o.keyframe_insert('location', frame=tf + k); o.keyframe_insert('rotation_euler', frame=tf + k)
        o.location = land; o.keyframe_insert('location', frame=tf - 1)
    # beam: level -> people end tips down on "weigh" -> slams the other way when the Earth lands
    piv.rotation_euler = (0, 0, 0); piv.keyframe_insert('rotation_euler', frame=1); piv.keyframe_insert('rotation_euler', frame=F_WEIGH)
    piv.rotation_euler = (0, -0.20, 0); piv.keyframe_insert('rotation_euler', frame=F_WEIGH + 18); piv.keyframe_insert('rotation_euler', frame=F_WEIGHS)
    piv.rotation_euler = (0, 0.21, 0); piv.keyframe_insert('rotation_euler', frame=F_WEIGHS + 5)
    piv.rotation_euler = (0, 0.20, 0); piv.keyframe_insert('rotation_euler', frame=F_WEIGHS + 9)
    # small Earth drops on "while Earth", lands on "weighs" (rides the +X end afterwards: parented)
    small.parent = piv; end_local = Vector((11.0, 0, 0.25 + 3.4))
    small.location = end_local + Vector((0, 0, 400)); small.keyframe_insert('location', frame=F_EARTH2 - 9)   # parked far out of view
    small.location = end_local + Vector((0, 0, 24)); small.keyframe_insert('location', frame=F_EARTH2 - 8)   # in view on "Earth"
    small.location = end_local; small.keyframe_insert('location', frame=F_WEIGHS)
    for fc in small.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'QUAD'; kp.easing = 'EASE_IN'
    small.rotation_euler = (0.3, 0, 0); small.keyframe_insert('rotation_euler', frame=F_EARTH2 - 8)
    small.rotation_euler = (0.3, 0, 0.8); small.keyframe_insert('rotation_euler', frame=F_END)
    # Earth: slow spin; atoms: the grid shifts a hair on "atom" and settles back
    earth.rotation_euler = (0.25, 0, 0); earth.keyframe_insert('rotation_euler', frame=1); earth.rotation_euler = (0.25, 0, 0.35); earth.keyframe_insert('rotation_euler', frame=F_END)
    grid.keyframe_insert('location', frame=F_ATOM - 2); grid.location = J.ATOM_C + Vector((0, 0, 0.08)); grid.keyframe_insert('location', frame=F_ATOM + 3)
    grid.location = J.ATOM_C; grid.keyframe_insert('location', frame=F_ATOM + 12)
    for o in [o for o in real.collection.objects]:          # the temp man was imported into the master collection
        real.collection.objects.unlink(o); scol.objects.link(o)
    return dict(sc=real, earth=earth, grid=grid, piv=piv, plank=plank, pile=pile, small=small, col=scol, world=sc.world)

# ---------------------------------------------------------------- glow outline on the crowd (by ~2 s), post, from projected vertices
def glow_amt(f):
    a, b, c, d = fr(0.3), fr(0.55), fr(1.05), fr(1.3)          # on "everyone", over the top-down crowd
    if f < a or f > d: return 0.0
    return ss((f - a) / (b - a)) if f < b else (1.0 if f < c else 1 - ss((f - c) / (d - c)))
def crowd_mask(sc, cam, men, W, Hh):
    """filled silhouettes of the crowd (every triangle projected), so the glow is a clean outline with no holes"""
    m = Image.new('L', (W, Hh), 0); d = ImageDraw.Draw(m); dg = bpy.context.evaluated_depsgraph_get()
    P = np.array(cam.calc_matrix_camera(dg, x=W, y=Hh)) @ np.array(cam.matrix_world.inverted())
    for (r, arm, ms, res) in men:
        for o in ms:
            oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
            n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co)
            co = np.c_[co.reshape(-1, 3), np.ones(n)] @ (P @ np.array(o.matrix_world)).T
            ok = co[:, 3] > 0.05; xy = co[:, :2] / np.where(ok, co[:, 3], 1)[:, None]
            xs = (xy[:, 0] * 0.5 + 0.5) * W; ys = (0.5 - xy[:, 1] * 0.5) * Hh
            tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri)
            for a, b, c in tri.reshape(-1, 3):
                if ok[a] and ok[b] and ok[c]: d.polygon([(xs[a], ys[a]), (xs[b], ys[b]), (xs[c], ys[c])], fill=255)
            oe.to_mesh_clear()
    return m
def add_glow(img, mask, amt):
    if amt <= 0: return img
    W = img.size[0]; k = max(3, int(W / 540 * 7) | 1)
    ring = Image.eval(mask.filter(ImageFilter.MaxFilter(k)), lambda v: v) ; inner = mask
    edge = Image.fromarray(np.clip(np.asarray(ring, np.int16) - np.asarray(inner, np.int16), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 540 * 2.2))
    a = np.asarray(edge, np.float32)[..., None] / 255 * amt
    col = np.array([255, 236, 140], np.float32)
    out = np.asarray(img, np.float32) * (1 - a) + col * a
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

# ---------------------------------------------------------------- render
def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    OUT, F0, F1 = argv[0], int(argv[1]), int(argv[2]); os.makedirs(OUT, exist_ok=True)
    RES = os.environ.get('RES', '540x960'); W, Hh = map(int, RES.split('x'))
    LIST = os.environ.get('LIST'); rng_ = [int(x) for x in LIST.split(',')] if LIST else range(F0, F1 + 1)
    todo = [f for f in rng_ if not os.path.exists(f'{OUT}/f{f:04d}.png')]
    if not todo and not os.environ.get('ANCHORS'): print('nothing to do'); return
    J.su.clear()
    S = build_street(); P = build_space()
    sc = S['sc']
    sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = W; sc.render.resolution_y = Hh; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.eevee.taa_render_samples = int(os.environ.get('TAA', '16')); sc.render.use_motion_blur = False
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.02; cam.data.clip_end = 3000
    SEESAW_OBJS = [P['piv'].parent] + list(P['piv'].parent.children_recursive)
    if os.environ.get('ANCHORS'):
        # weight labels (owner: "write weight on scale"): screen positions of the two plank ends, for labels.py
        out = {}
        for f in range(F0, F1 + 1):
            wg = dict(world(f)).get('SEESAW', 0.0)
            if wg <= 0: continue
            sc.frame_set(f); loc, tgt, lens = space_cam('SEESAW', f); set_cam(sc.camera, loc, tgt, lens)
            bpy.context.view_layer.update(); M = P['piv'].matrix_world
            d = {'w': wg}
            for k, pt in (('people', Vector((-11.0, 0, 5.4))), ('earth', Vector((11.0, 0, 7.9)))):
                v = world_to_camera_view(sc, sc.camera, M @ pt); d[k] = [v.x, 1 - v.y, v.z]
            out[f] = d
        json.dump(out, open(os.environ['ANCHORS'], 'w'), indent=0); print('anchors', len(out)); return
    tmp = f'{OUT}/_tmp_{F0}'; os.makedirs(tmp, exist_ok=True)
    for f in todo:
        imgs = []
        for seg, wgt in world(f):
            st = seg.startswith('STREET'); S['col'].hide_render = not st; P['col'].hide_render = st; sc.world = S['world'] if st else P['world']
            for o in SEESAW_OBJS: o.hide_render = seg != 'SEESAW'          # the seesaw set only shows in its own shot
            if seg == 'STREET':
                g = anim_t(f); sc.frame_set(int(g), subframe=g - int(g))
            else: sc.frame_set(f)
            if seg.startswith('STREET'):
                S['headpos'][f] = head_of(S, f)
                loc, tgt, lens = street_cam(S, f, second=(seg == 'STREET2'))
                set_cam(sc.camera, loc, tgt, lens, roll=0.0)
                sc.camera.data.dof.use_dof = True; sc.camera.data.dof.focus_distance = max(0.3, (S['headpos'][f] - loc).length - 0.09 if lens >= 40 else (H + Vector((-3, 0, 1)) - loc).length)
                sc.camera.data.dof.aperture_fstop = 4.5 if lens >= 40 else 8.0
            else:
                loc, tgt, lens = space_cam(seg, f); set_cam(sc.camera, loc, tgt, lens); sc.camera.data.dof.use_dof = False
            sc.render.filepath = f'{tmp}/{seg}.png'; bpy.ops.render.render(write_still=True)
            im = Image.open(f'{tmp}/{seg}.png').convert('RGB')
            if seg == 'STREET' and glow_amt(f) > 0: im = add_glow(im, crowd_mask(sc, sc.camera, S['men'], W, Hh), glow_amt(f))
            imgs.append((im, wgt))
        im = imgs[0][0] if len(imgs) == 1 else Image.blend(imgs[0][0], imgs[1][0], imgs[1][1])
        im.save(f'{OUT}/f{f:04d}.png'); print('FRAME', f, flush=True)

if __name__ == '__main__':
    main(); os._exit(0)

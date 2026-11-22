"""The Shower Burglar - all takes after the opening. Each take is one continuous camera move over one set.
usage: film.py <take> stills f1,f2,..   |   film.py <take> check   |   film.py <take> render [a b]
Frames are GLOBAL video frames (30 fps, frame 1 = 0.0 s)."""
import bpy, bmesh, sys, math, json, os, numpy as np
from mathutils import Vector, Matrix
S = "/home/user/My-videos/shower_short/"
sys.path.insert(0, S + "scripts"); sys.path.insert(0, "/home/user/My-videos/mocap")
import rutil, cast, mocap, dog, props, sets, acting
import shot1 as s1
import shot2 as s2
FPS = 30
RES = tuple(int(v) for v in os.environ.get("RES", "340x604").split("x"))
SCR = "/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
TAKES = {'T2': (141, 345), 'T3': (336, 389), 'T4': (380, 459), 'T5': (450, 602), 'T5b': (594, 681), 'T6': (672, 933), 'T7': (924, 1167),
         'T8': (1158, 1215), 'T9': (1206, 1281), 'T10': (1272, 1470)}


def fr(t): return int(round(t * FPS)) + 1


SPLIT = (fr(35.15), fr(36.40))       # split-screen frames (rendered by a second camera in T7)


def fast_settings(s, interior=True):
    s.cycles.max_bounces = 3; s.cycles.transparent_max_bounces = 5; s.cycles.glossy_bounces = 2; s.cycles.transmission_bounces = 2; s.cycles.diffuse_bounces = 2
    s.cycles.use_fast_gi = interior; s.cycles.fast_gi_method = 'REPLACE'; s.cycles.ao_bounces_render = 2
    s.cycles.caustics_reflective = False; s.cycles.caustics_refractive = False
    s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.08
    s.render.use_persistent_data = True; s.render.use_motion_blur = False


class Cam:
    """camera path: keys (frame, pos, look, lens[, roll_deg]). Between keys the move starts fast and lands soft;
    every key-to-key segment also keeps a slow creep so the camera never stops."""

    def __init__(self, name="cam"):
        self.o = rutil.cam((0, -1, 1), (0, 0, 1), 35, name); self.o.data.sensor_fit = 'VERTICAL'; self.o.data.sensor_height = 36
        self.o.data.clip_start = 0.05; self.o.data.clip_end = 3000; self.keys = []

    def key(self, f, pos, look, lens=35, roll=0.0, ease=2.6, clip=0.05):
        self.keys.append((f, Vector(pos), Vector(look), lens, roll, ease, clip)); return self

    def bake(self, a, b, follow=None):
        """follow: optional fn(frame) -> Vector offset added to pos & look (e.g. tracking a character)"""
        K = sorted(self.keys, key=lambda k: k[0]); s = bpy.context.scene
        for f in range(a, b + 1):
            i = max([j for j in range(len(K)) if K[j][0] <= f] or [0]); j = min(i + 1, len(K) - 1)
            k0, k1 = K[i], K[j]
            u = 0.0 if j == i else (f - k0[0]) / (k1[0] - k0[0]); u = min(max(u, 0), 1)
            e = 1 - (1 - u) ** k1[5]
            p = k0[1].lerp(k1[1], e); l = k0[2].lerp(k1[2], e); lens = k0[3] + (k1[3] - k0[3]) * e; roll = k0[4] + (k1[4] - k0[4]) * e
            if follow is not None:
                s.frame_set(f); off = follow(f); p = p + off; l = l + off
            rutil.look(self.o, p, l)
            if abs(roll) > 1e-4:
                self.o.rotation_euler = (self.o.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')).to_euler()
            self.o.data.lens = lens; self.o.data.clip_start = k0[6] + (k1[6] - k0[6]) * e
            self.o.keyframe_insert('location', frame=f); self.o.keyframe_insert('rotation_euler', frame=f)
            self.o.data.keyframe_insert('lens', frame=f); self.o.data.keyframe_insert('clip_start', frame=f)
        return self.o


def surface_z(x, y, z0=3.0, skip=()):
    """height of the first surface below (x, y) - for putting props ON furniture"""
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector((x, y, z0))
    for _ in range(8):
        hit, loc, nrm, idx, ob, mat = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: return 0.0
        if ob.name not in skip and nrm.z > 0.7: return loc.z
        o = loc - Vector((0, 0, 0.002))
    return 0.0


def keep_clear(cam, arm, a, b, keys=('Head', 'Spine2'), dmin=0.35, aim=None):
    """push the camera out of any character's head/chest (it never enters a body)"""
    s = bpy.context.scene
    for f in range(a, b + 1):
        s.frame_set(f); p = cam.matrix_world.translation.copy(); moved = False
        for k in keys:
            c = Vector(bone_world(arm, k)); d = p - c
            if d.length < dmin:
                p = c + (d.normalized() if d.length > 1e-4 else Vector((0, -1, 0))) * dmin; moved = True
        if moved:
            cam.location = p; cam.keyframe_insert('location', frame=f)
            t = aim(f) if aim else None
            if t is not None:
                rutil.look(cam, p, t); cam.keyframe_insert('rotation_euler', frame=f)


def bone_world(arm, key):
    b = [x.name for x in arm.data.bones if x.name.split(':')[-1].split('_')[0] == key or x.name == key][0]
    return arm.matrix_world @ arm.pose.bones[b].head


def check_char(tag, arm, res, obstacles=()):
    # mocap.check labels the mesh's own vertices: switch off modifiers that change the vertex count
    # (clothes solidify/subsurf, body mask) while checking, then restore them
    off = []
    for o in mocap.body_meshes(arm):
        for m in o.modifiers:
            if m.type != 'ARMATURE' and m.show_viewport:
                m.show_viewport = False; off.append(m)
    try:
        rep = mocap.check(arm, res, obstacles=list(obstacles), every=2, verbose=False)
    finally:
        for m in off: m.show_viewport = True
    print("CHECK", tag, {k: (v[0], round(v[1], 1), len(v[2])) for k, v in rep['self'].items()}, 'floor', len(rep['floor']), (max(x[1] for x in rep['floor']) if rep['floor'] else 0),
          'props', {k: str(v)[:80] for k, v in rep['props'].items()}, 'joints', {k: len(v) for k, v in rep['joints'].items()}, 'slide', rep['slide_cm'])
    return rep


def key_vis(o, frames_on):
    """show object only inside [a,b] ranges"""
    def setv(f, hide):
        o.hide_render = hide; o.hide_viewport = hide
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    setv(0, True)
    for a, b in frames_on:
        setv(a, False); setv(b + 1, True)


# =====================================================================================================
# T2  (4.7 - 11.4 s)  B: aerial glide to the house -> Timothy sneaks along the side -> thumb scrolls past the channel -> window
# =====================================================================================================
WIN_X = (-1.03, -0.29); WALL_Y = -4.84; SILL_Z = 0.90


def feed_image(path):
    """a video-app feed: coloured thumbnails + grey bars (no text). One row is a 'channel' banner with a round avatar."""
    from PIL import Image, ImageDraw
    W, H = 512, 2400; im = Image.new('RGB', (W, H), (16, 17, 22)); d = ImageDraw.Draw(im)
    cols = [(210, 70, 60), (60, 140, 210), (220, 180, 60), (80, 180, 110), (180, 90, 190), (230, 130, 60), (70, 80, 200), (200, 60, 120)]
    y = 20; i = 0
    while y < H - 300:
        if i == 3:      # the channel banner he scrolls straight past
            d.rounded_rectangle((16, y, W - 16, y + 250), 24, fill=(38, 40, 52))
            d.ellipse((40, y + 45, 200, y + 205), fill=(240, 200, 60)); d.ellipse((85, y + 90, 115, y + 120), fill=(30, 30, 30)); d.ellipse((130, y + 90, 160, y + 120), fill=(30, 30, 30))
            d.arc((80, y + 110, 165, y + 175), 20, 160, fill=(30, 30, 30), width=8)
            d.rounded_rectangle((230, y + 70, 470, y + 100), 10, fill=(200, 200, 205)); d.rounded_rectangle((230, y + 125, 400, y + 185), 20, fill=(215, 45, 45))
            y += 280
        else:
            d.rounded_rectangle((16, y, W - 16, y + 250), 18, fill=cols[i % len(cols)])
            d.polygon([(W / 2 - 28, y + 90), (W / 2 - 28, y + 160), (W / 2 + 36, y + 125)], fill=(255, 255, 255))
            d.ellipse((20, y + 268, 76, y + 324), fill=cols[(i + 3) % len(cols)])
            d.rounded_rectangle((92, y + 272, 440, y + 292), 8, fill=(190, 190, 196)); d.rounded_rectangle((92, y + 304, 300, y + 318), 6, fill=(110, 110, 118))
            y += 350
        i += 1
    im.save(path)


def scroll_phone(name, f_scroll):
    """phone whose screen shows the scrolling feed; f_scroll = [(frame, offset 0..1), ...]"""
    ph = props.phone(name, screen='off')
    img_path = S + "tex/feed.png"
    if not os.path.exists(img_path): feed_image(img_path)
    m = bpy.data.materials.new(name + "_feed"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(img_path)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'scroll'
    nt.links.new(tc.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], tex.inputs[0])
    nt.links.new(tex.outputs[0], b.inputs['Emission Color']); nt.links.new(tex.outputs[0], b.inputs['Base Color']); b.inputs['Emission Strength'].default_value = 1.6
    b.inputs['Roughness'].default_value = 0.1
    bm = bmesh.new(); w, h = 0.050, 0.088; y = -0.0095 / 2 - 0.0011
    vs = [bm.verts.new(p) for p in ((-w / 2, y, -h / 2 + 0.004), (w / 2, y, -h / 2 + 0.004), (w / 2, y, h / 2 + 0.004), (-w / 2, y, h / 2 + 0.004))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new('UVMap')
    vis = 0.088 / 0.050 * (512 / 2400)                        # fraction of the feed height visible at once
    for l, (u_, v_) in zip(f.loops, ((0, 0), (1, 0), (1, vis), (0, vis))): l[uv].uv = (u_, v_)
    me = bpy.data.meshes.new(name + "_screen"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    scr = bpy.data.objects.new(name + "_screen", me); bpy.context.scene.collection.objects.link(scr); scr.parent = ph
    for fnum, off in f_scroll:
        mp.inputs['Location'].default_value = (0, (1 - vis) * (1 - off), 0); mp.inputs['Location'].keyframe_insert('default_value', frame=fnum)
    return ph


def hold_in_front(arm, res, side, w, phone, lift=0.0):
    """hold the phone in front of the chest, screen tilted up toward the face (hand turned by IK, fingers wrapped)"""
    T = res.T; M = res.M; hips = res.hips
    hp, Dh, fwd0, left0, hh, P = acting.head_axes(T, M, hips)
    ic = T.map['Spine2'] if 'Spine2' in T.map else T.map['Spine1']
    Dc = M[:, ic] @ T.R[ic].T
    sg = 1.0 if side == 'Left' else -1.0; out0 = left0 * sg; up0 = np.array([0, 0, 1.0])
    f0, n0 = acting.hand_frame(T, side)
    f1 = acting._unit(fwd0 * 0.55 - out0 * 0.62 + up0 * 0.55)           # fingers point across and up
    n1 = acting._unit(-fwd0 * 0.62 + up0 * 0.75 + out0 * 0.05)          # palm (and the screen) faces up toward the eyes
    Dhand = Dc @ acting.frame_rot(f0, n0, f1, n1)
    M = acting.set_delta_subtree(T, M, side + 'Hand', Dhand, w)
    ih = T.map[side + 'Hand']; m1 = T.map[side + 'HandMiddle1']
    palm_rest = (T.H[m1] - T.H[ih]) * 0.80 + n0 * 0.030
    chest = P[:, ic]
    H = float(T.H[T.map['Head']][2] - T.H[T.map['Hips']][2])
    phone_c = chest + np.einsum('fij,j->fi', Dc, fwd0 * (0.50 * H) + out0 * (0.06 * H) + up0 * (0.02 * H + lift))
    wrist = phone_c - np.einsum('fij,j->fi', Dhand, palm_rest)
    M = acting.reach(T, M, hips, side, wrist, w, pole=(0.7, -0.7, -0.1))
    M = acting.set_delta_subtree(T, M, side + 'Hand', Dhand, w)
    M = acting.curl_fingers(T, M, side, {'Index': (30, 35, 20), 'Middle': (34, 38, 22), 'Ring': (38, 40, 24), 'Pinky': (42, 42, 26), 'Thumb': (10, 8, 6)}, w)
    res.M = M; mocap.write_action(T, M, hips, res.frames[0], res.action.name)
    if phone is not None: acting.attach_to_hand(arm, T, side, phone, palm_rest, f0, n0)
    return phone_c, Dhand


def thumb_over(arm, res, side, w, target, point_finger='Index'):
    """other hand hovers over the phone: wrist by IK so the index fingertip is at target[F,3]; index straight, others curled"""
    T = res.T; M = res.M; hips = res.hips
    hp, Dh, fwd0, left0, hh, P = acting.head_axes(T, M, hips)
    ic = T.map['Spine2'] if 'Spine2' in T.map else T.map['Spine1']; Dc = M[:, ic] @ T.R[ic].T
    sg = 1.0 if side == 'Left' else -1.0; out0 = left0 * sg; up0 = np.array([0, 0, 1.0])
    f0, n0 = acting.hand_frame(T, side)
    f1 = acting._unit(fwd0 * 0.35 - out0 * 0.80 - up0 * 0.45); n1 = acting._unit(-up0 * 0.8 - fwd0 * 0.3 - out0 * 0.3)
    Dhand = Dc @ acting.frame_rot(f0, n0, f1, n1)
    M = acting.set_delta_subtree(T, M, side + 'Hand', Dhand, w)
    ih = T.map[side + 'Hand']; tip = T.map[f'{side}Hand{point_finger}4']
    tip_rest = T.H[tip] - T.H[ih]
    wrist = target - np.einsum('fij,j->fi', Dhand, tip_rest)
    M = acting.reach(T, M, hips, side, wrist, w, pole=(0.8, -0.6, 0.0))
    M = acting.set_delta_subtree(T, M, side + 'Hand', Dhand, w)
    M = acting.curl_fingers(T, M, side, {'Index': (4, 6, 4), 'Middle': (55, 70, 40), 'Ring': (60, 75, 40), 'Pinky': (62, 75, 40), 'Thumb': (15, 20, 10)}, w)
    res.M = M; mocap.write_action(T, M, hips, res.frames[0], res.action.name)


def garden_crate(h):
    """weathered wooden garden crate (slatted, 50 x 34 cm, height h), standing on the lawn"""
    wood = cast.principled("crate_wood", (0.36, 0.26, 0.17), 0.8); parts = []
    w, d = 0.50, 0.34; n = max(2, int(h / 0.09))
    for k in range(n):
        z = (k + 0.5) * h / n
        for (sx, sy, lx, ly) in ((w, 0.018, 0, -d / 2 + 0.009), (w, 0.018, 0, d / 2 - 0.009), (0.018, d, -w / 2 + 0.009, 0), (0.018, d, w / 2 - 0.009, 0)):
            parts.append(props._box("crate", (sx, sy, h / n * 0.78), wood, bevel=0.003, seg=2, loc=(lx, ly, z)))
    for x in (-w / 2 + 0.02, w / 2 - 0.02):
        for y in (-d / 2 + 0.02, d / 2 - 0.02):
            parts.append(props._box("crate", (0.04, 0.04, h), wood, bevel=0.004, seg=2, loc=(x, y, h / 2)))
    for i in range(6):
        parts.append(props._box("crate", (0.078, d, 0.02), wood, bevel=0.003, seg=2, loc=(-w / 2 + 0.042 + i * 0.083, 0, h - 0.01)))
    return props.join(parts, "GardenCrate")


def build_exterior(a, b):
    ctx = s2.build(RES, 16); s = ctx['scene']; fast_settings(s, interior=False); s.frame_start = a; s.frame_end = b
    return ctx


def open_window(ctx):
    """cut the fixed glass out of the climb-in window and build a sliding sash in its place (frame + glass). Returns the sash."""
    house = ctx['house']
    box = (WIN_X[0] - 0.06, WIN_X[1] + 0.06, WALL_Y - 0.4, WALL_Y + 0.5, SILL_Z - 0.03, SILL_Z + 1.30)
    for o in sets.meshes(house):
        if not any(('glass' in (m.name.lower() if m else '') or 'window' in (m.name.lower() if m else '')) for m in o.data.materials): continue
        mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        dead = [f for f in bm.faces if box[0] < (mw @ f.calc_center_median()).x < box[1] and box[2] < (mw @ f.calc_center_median()).y < box[3] and box[4] < (mw @ f.calc_center_median()).z < box[5]]
        if dead: bmesh.ops.delete(bm, geom=dead, context='FACES')
        bm.to_mesh(o.data); bm.free()
    wood = cast.principled("sash_wood", (0.85, 0.85, 0.80), 0.5)
    gl = bpy.data.materials.new("sash_glass"); gl.use_nodes = True; bb = gl.node_tree.nodes['Principled BSDF']
    bb.inputs['Base Color'].default_value = (0.5, 0.6, 0.7, 1); bb.inputs['Roughness'].default_value = 0.05; bb.inputs['Alpha'].default_value = 0.3
    w = WIN_X[1] - WIN_X[0]; h = 0.62; parts = []
    def bar(x, z, sx, sz):
        return props._box("sash", (sx, 0.035, sz), wood, bevel=0.006, seg=3, loc=(x, 0, z))
    parts += [bar(0, 0.02, w, 0.045), bar(0, h - 0.02, w, 0.045), bar(-w / 2 + 0.02, h / 2, 0.045, h), bar(w / 2 - 0.02, h / 2, 0.045, h)]
    g = props._box("sash_g", (w - 0.06, 0.005, h - 0.06), gl, bevel=0, loc=(0, 0, h / 2)); parts.append(g)
    sash = props.join(parts, "WindowSash"); sash.location = ((WIN_X[0] + WIN_X[1]) / 2, WALL_Y + 0.02, SILL_Z)
    return sash


def take_T2(a, b):
    ctx = build_exterior(a, b); s = ctx['scene']
    sash = open_window(ctx)
    f_walk = fr(6.95); f_stop = fr(8.30); f_win = fr(10.05); f_end = b + 2
    tim, parts = cast.load_timothy('hoodie', 'Timothy')
    wx = (WIN_X[0] + WIN_X[1]) / 2
    seq = mocap.Sequence(fps=FPS)
    seq.add('walk_sneak', start=1.2, end=1.2 + (f_stop - f_walk) / FPS + 0.2)        # sidesteps with his back to the wall
    seq.add('look_at_device', start=2.2, end=2.2 + (f_win - f_stop) / FPS, blend=0.45)
    seq.add('climb_ladder', start=0.25, end=1.05, blend=0.4, turn=180, hold=(f_end - f_win) / FPS - 0.5)   # one foot up onto the crate, hands on the sill, leaning in
    r = acting.apply_at(tim, seq, (wx + 1.42, WALL_Y - 0.72), 0, start_frame=f_walk)
    F = len(r.M); f0 = f_walk
    # phone: in his left hand at the chest while he scrolls, the right index swipes up twice
    wl = acting.weight_curve(F, f_stop - f0 + 2, f_stop - f0 + 14, f_win - f0 - 8, f_win - f0 + 4)
    ph = scroll_phone("PhoneTim", [(fr(8.5), 0.0), (fr(8.7), 0.0), (fr(9.0), 0.42), (fr(9.2), 0.44), (fr(9.55), 0.95), (fr(10.2), 1.0)])
    phone_c, Dhand = hold_in_front(tim, r, 'Left', wl, ph)
    key_vis(ph, [(f_stop + 4, f_win + 2)])
    for c in ph.children: key_vis(c, [(f_stop + 4, f_win + 2)])
    T = r.T; f_l, n_l = acting.hand_frame(T, 'Left')
    up_s = np.einsum('fij,j->fi', Dhand, f_l); nrm = np.einsum('fij,j->fi', Dhand, n_l)
    fr_idx = np.arange(F) + f0
    def sw_(fa, fb):
        u = np.clip((fr_idx - fa) / (fb - fa), 0, 1); return u * u * (3 - 2 * u)
    sw = sw_(fr(8.7), fr(9.0)) - sw_(fr(9.0), fr(9.2)) + sw_(fr(9.2), fr(9.55)) - sw_(fr(9.55), fr(9.7))
    tip = phone_c + up_s * (-0.022 + 0.045 * sw)[:, None] + nrm * 0.026
    wr_ = acting.weight_curve(F, f_stop - f0 + 6, f_stop - f0 + 18, f_win - f0 - 8, f_win - f0 + 2)
    thumb_over(tim, r, 'Right', wr_, tip)
    # window: both hands push the sash up, then grip the sill
    lift = sw_(f_win + 4, f_win + 16)
    for f in range(f_win + 3, f_win + 18):
        sash.location.z = SILL_Z + 0.56 * float(lift[f - f0]); sash.keyframe_insert('location', frame=f)
    wwin = acting.weight_curve(F, f_win - f0 - 4, f_win - f0 + 4)
    to_sill = sw_(f_win + 18, f_win + 26)
    grip_z = (SILL_Z + 0.06 + 0.56 * lift) * (1 - to_sill) + (SILL_Z + 0.06) * to_sill
    for side, dx in (('Left', 0.20), ('Right', -0.20)):
        tgt = np.stack([np.full(F, wx + dx), np.full(F, WALL_Y - 0.09), grip_z], 1)
        r.M = acting.reach(r.T, r.M, r.hips, side, tgt, wwin, pole=(0.8, -0.6, -0.2))
        r.M = acting.curl_fingers(r.T, r.M, side, {'Index': (45, 50, 28), 'Middle': (48, 52, 30), 'Ring': (50, 52, 30), 'Pinky': (52, 52, 30), 'Thumb': (20, 15, 10)}, wwin)
    mocap.write_action(r.T, r.M, r.hips, r.frames[0], r.action.name)
    print("KNEEFIX", acting.fix_knees(tim, r))
    hold = acting.weight_curve(F, f_win - f0 + 22, f_win - f0 + 30)          # on the crate: he peers in, head turning left and right
    tt = (np.arange(F) - (f_win - f0 + 22)) / FPS
    acting.head_turn(tim, r, 22 * np.sin(2 * np.pi * 0.7 * tt) * hold, 8 * hold)
    # a garden crate under the window: the first foot he lifts in the climb lands on its lid
    P = mocap.target_fk(r.T, r.M, r.hips); best = None
    for side in ('Left', 'Right'):
        z = P[f_win - f0 + 4:, r.T.map[side + 'Foot'], 2]; i = int(np.argmax(z)) + f_win - f0 + 4
        if best is None or z.max() > best[0]: best = (float(z.max()), i, side)
    fz, fi, fs = best
    ball = P[fi, r.T.map[fs + 'ToeBase']] if fs + 'ToeBase' in r.T.map else P[fi, r.T.map[fs + 'Foot']]
    top = min(0.5, max(0.25, fz - 0.085))
    crate = garden_crate(top)
    crate.location = (ball[0], ball[1] - 0.04, 0)
    print("CRATE", round(top, 2), crate.location[:])
    # light on him: cool moon key + warm spill, rim from behind
    s1.light("tim_key", 'AREA', (-0.5, -9.5, 4.2), 260, (0.75, 0.85, 1.0), 2.5, rot=(55, 0, 0))
    s1.light("tim_rim", 'SPOT', (-4.5, -5.6, 3.3), 600, (1.0, 0.8, 0.55), 0.2, rot=(70, 0, -80), spot=60)
    # ---------------- camera
    def at(f, key):
        s.frame_set(f); return Vector(bone_world(tim, key))
    def phone_at(f):
        s.frame_set(f); return ph.matrix_world.translation.copy()
    c = Cam()
    c.key(141, (62, -26, 34), (8, -4, 6), 24)
    c.key(fr(6.3), (24, -9, 6.5), (3, -2.5, 1.8), 30)                         # glide down over the trees to the lit house
    f1, f2 = fr(7.1), fr(8.35)
    for f in range(f1, f2 + 1, 6):                                             # swing round the corner -> side tracking, pushing in on his face
        u = (f - f1) / (f2 - f1); h = at(f, 'Hips'); hd = at(f, 'Head')
        c.key(f, (h.x - 0.55 + 0.45 * u, h.y - 2.6 + 1.15 * u, 1.30 + 0.12 * u), (h.x - 0.1 * (1 - u), h.y, hd.z - 0.10 + 0.08 * u), 32 + 18 * u, ease=2.4 if f == f1 else 1.0)
    f3, f4 = fr(8.75), fr(9.6)
    for f in list(range(f3, f4, 4)) + [f4]:                                     # over his shoulder onto the phone, slow creep (tracks his head every 4 frames)
        u = (f - f3) / (f4 - f3); hd = at(f, 'Head'); pc = phone_at(f)
        c.key(f, (pc.x + 0.30 - 0.02 * u, pc.y + 0.02, pc.z + 0.36 - 0.04 * u), (pc.x, pc.y, pc.z - 0.01), 40 + 8 * u, ease=2.2 if f == f3 else 1.0)
    c.key(fr(10.15), (wx + 1.65, WALL_Y - 1.75, 1.75), (wx + 0.10, WALL_Y - 0.40, 1.05), 30)   # pull away out in front of him: the window
    c.key(fr(10.25), (wx + 1.45, WALL_Y - 1.05, 1.85), (wx + 0.15, WALL_Y - 0.55, 1.15), 30)   # swing out to his side (around him, not through him)
    c.key(fr(10.6), (wx + 1.15, WALL_Y - 2.35, 1.35), (wx + 0.05, WALL_Y - 0.25, 0.95), 28)   # pull out: he climbs in the window
    c.key(b, (wx + 0.85, WALL_Y - 2.0, 1.30), (wx, WALL_Y - 0.2, 1.0), 30, ease=1.0)
    cam = c.bake(a, b)
    keep_clear(cam, tim, a, b, aim=lambda f: phone_at(f) if f3 <= f <= f4 else None)
    return dict(scene=s, cam=cam, chars=[('tim', tim, r, [crate])], dogs=[])


# =====================================================================================================
# T3  (11.2 - 12.9 s)  C: through the living room past a TV, a laptop and a jewellery box - he doesn't look at them
# =====================================================================================================
def interior_scene(a, b):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = rutil.setup(RES, 14); fast_settings(s, True); s.frame_start = a; s.frame_end = b
    s.world.node_tree.nodes['Background'].inputs[0].default_value = (0.010, 0.012, 0.02, 1); s.world.node_tree.nodes['Background'].inputs[1].default_value = 0.3
    return s


def take_T3(a, b):
    s = interior_scene(a, b)
    liv = sets.load_living_room(); bpy.context.view_layer.update()
    ct = surface_z(1.6, 0.3)
    lap = props.laptop(); lap.location = (1.18, 0.12, ct); lap.rotation_euler = (0, 0, math.radians(172))
    jb = props.jewelry_box(); jb.location = (2.02, -0.02, ct); jb.rotation_euler = (0, 0, math.radians(192))
    # night: warm lamp by the sofa, warm ceiling bounce, cool moonlight through the balcony side, rim on him
    s1.light("lamp", 'POINT', (-0.34, 1.30, 1.15), 70, (1.0, 0.72, 0.42), 0.12)
    s1.light("ceil", 'AREA', (1.4, -0.6, 2.6), 90, (1.0, 0.82, 0.62), 2.5)
    s1.light("moon", 'AREA', (-3.6, -0.8, 2.2), 120, (0.55, 0.68, 1.0), 2.0, rot=(0, -70, 0))
    s1.light("rim", 'SPOT', (0.4, -2.0, 2.3), 160, (1.0, 0.85, 0.65), 0.15, rot=(50, 0, 60), spot=70)
    tim, parts = cast.load_timothy('hoodie', 'Timothy')
    seq = mocap.Sequence(fps=FPS); seq.add('walk', start=0.4, end=0.4 + (b - a + 4) / FPS)
    r = acting.apply_at(tim, seq, (3.75, -1.10), -90, start_frame=a)
    print("KNEEFIX", acting.fix_knees(tim, r)); mocap.fix_floor(tim, r)
    def at(f, key):
        s.frame_set(f); return Vector(bone_world(tim, key))
    c = Cam()                                                    # slow lateral dolly along the valuables, he walks past behind them
    f_mid = (a + b) // 2
    c.key(a, (3.05, 1.05, 0.95), (2.55, -1.2, 0.85), 24)
    c.key(fr(11.6), (2.65, 1.10, 0.92), (2.10, -1.2, 0.85), 24, ease=1.6)
    c.key(fr(12.25), (1.85, 1.15, 0.92), (1.40, -1.3, 0.88), 24, ease=1.0)
    c.key(b, (1.05, 1.25, 0.95), (0.60, -1.2, 0.95), 23, ease=1.0)
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('tim', tim, r, [o for o in sets.meshes(liv) if o.name in ('Object_12', 'Object_16', 'Object_13')])], dogs=[])


# =====================================================================================================
# bathroom + hallway set (shot 1 layout): bathroom at the origin, the apartment hallway outside its +X door
# =====================================================================================================
def bath_hall(a, b, door_rz=0.0, steam=0.0, lights=True):
    s = interior_scene(a, b)
    bath = sets.load_bathroom(); apt = sets.load_apartment(); apt.location = (1.30, -3.73, 0)
    bpy.context.view_layer.update()
    s1.cut_hole(apt, (1.0, 1.5, -0.56, 0.30, 0.03, 2.12))
    bpy.data.objects[bath['door']].rotation_euler.z = door_rz
    if lights:
        s1.light("bath_key", 'AREA', (0.0, -0.2, 2.45), 32, (1.0, 0.96, 0.90), 1.2)
        s1.light("bath_fill", 'POINT', (-0.5, -0.9, 1.7), 5, (0.95, 0.97, 1.0), 0.3)
        s1.light("shower_rim", 'SPOT', (0.2, 1.3, 2.3), 60, (0.8, 0.9, 1.0), 0.15, rot=(62, 0, 160), spot=70)
        s1.light("hall_key", 'AREA', (2.1, -0.2, 2.3), 40, (1.0, 0.78, 0.52), 0.9)
        s1.light("hall_rim", 'SPOT', (2.2, 1.2, 2.2), 70, (1.0, 0.85, 0.65), 0.15, rot=(65, 0, -170), spot=75)
        s1.light("hall_front", 'POINT', (1.9, -1.6, 1.6), 8, (1.0, 0.85, 0.7), 0.4)
    return s, bath, apt


def obj(root, key):
    return bpy.data.objects[root[key]] if isinstance(root[key], str) else root[key]


def shower_stream(name, head, n_frames, f_on, radius=0.11, height=2.0):
    """falling water: a widening cone of thin streaks; the streak texture slides down over time"""
    bm = bmesh.new(); r0, r1 = radius * 0.8, radius * 1.9; seg = 32
    top = [bm.verts.new((head[0] + r0 * math.cos(2 * math.pi * i / seg), head[1] + r0 * math.sin(2 * math.pi * i / seg), head[2] - 0.02)) for i in range(seg)]
    bot = [bm.verts.new((head[0] + r1 * math.cos(2 * math.pi * i / seg), head[1] + r1 * math.sin(2 * math.pi * i / seg), head[2] - height)) for i in range(seg)]
    uv = bm.loops.layers.uv.new('UVMap')
    for i in range(seg):
        j = (i + 1) % seg; f = bm.faces.new((top[i], top[j], bot[j], bot[i]))
        for l, (u_, v_) in zip(f.loops, ((i / seg, 1), ((i + 1) / seg, 1), ((i + 1) / seg, 0), (i / seg, 0))): l[uv].uv = (u_, v_)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = (0.85, 0.92, 1.0, 1); em.inputs[1].default_value = 3.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 2.2, 1)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = 2
    rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs[1].default_value = 0.56; rp.inputs[2].default_value = 0.70; rp.inputs[3].default_value = 0.0; rp.inputs[4].default_value = 0.85
    on = nt.nodes.new('ShaderNodeMath'); on.operation = 'MULTIPLY'; on.name = 'on'
    nt.links.new(tc.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], rp.inputs[0])
    nt.links.new(rp.outputs[0], on.inputs[0]); nt.links.new(on.outputs[0], nt.nodes.new('ShaderNodeMixShader').inputs[0])
    mix = [x for x in nt.nodes if x.type == 'MIX_SHADER'][0]
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND'; me.materials.append(m); o.visible_shadow = False
    for f in range(f_on - 2, f_on + n_frames + 1):
        mp.inputs['Location'].default_value = (0, (f - f_on) * 0.11, 0); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
    on.inputs[1].default_value = 0.0; on.inputs[1].keyframe_insert('default_value', frame=f_on - 1)
    on.inputs[1].default_value = 1.0; on.inputs[1].keyframe_insert('default_value', frame=f_on + 3)
    return o


def add_steam(loc, size, f_a, f_b, d0, d1, n=7, seed=2):
    """steam = a soft white fog volume (noise-shaped wisps, fading at the edges) that thickens and drifts up"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    me = bpy.data.meshes.new("Steam"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("Steam", me)
    bpy.context.scene.collection.objects.link(o); o.location = (loc[0], loc[1], loc[2] + size[2] / 2 - 0.3)
    m = bpy.data.materials.new("SteamVol"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (0.95, 0.96, 0.98, 1); vol.inputs['Anisotropy'].default_value = 0.3
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'flow'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 4; nz.inputs['Roughness'].default_value = 0.55
    rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs[1].default_value = 0.40; rp.inputs[2].default_value = 0.75; rp.inputs[3].default_value = 0.0; rp.inputs[4].default_value = 1.0
    gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    gm = nt.nodes.new('ShaderNodeMapping'); gm.inputs['Location'].default_value = (-1, -1, -1); gm.inputs['Scale'].default_value = (2, 2, 2)
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.name = 'amount'
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], rp.inputs[0])
    nt.links.new(tc.outputs['Generated'], gm.inputs[0]); nt.links.new(gm.outputs[0], gr.inputs[0])
    nt.links.new(rp.outputs[0], m1.inputs[0]); nt.links.new(gr.outputs['Fac'], m1.inputs[1]); nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(m2.outputs[0], vol.inputs['Density']); nt.links.new(vol.outputs[0], out.inputs['Volume'])
    me.materials.append(m); o.visible_shadow = False
    for f, v in ((f_a, d0), (f_b, d1)):
        m2.inputs[1].default_value = v * 6.0; m2.inputs[1].keyframe_insert('default_value', frame=f)
        mp.inputs['Location'].default_value = (0.05 * (f - f_a) / FPS, 0, -0.35 * (f - f_a) / FPS); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
    for fc in nt.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    bpy.context.scene.cycles.volume_step_rate = 4; bpy.context.scene.cycles.volume_bounces = 0
    return o


def scrub_hair(arm, res, w, f_from):
    """both hands on his scalp, fingers spread, rubbing in small circles (shampoo)"""
    T = res.T; M = res.M; hips = res.hips; F = len(M)
    hp, Dh, fwd0, left0, hh, P = acting.head_axes(T, M, hips)
    t = (np.arange(F) - f_from) / FPS
    for side, sg, ph in (('Left', 1, 0.0), ('Right', -1, 1.7)):
        f0, n0 = acting.hand_frame(T, side)
        out0 = left0 * sg; up0 = np.array([0, 0, 1.0])
        f1 = acting._unit(up0 * 0.55 - out0 * 0.55 + fwd0 * 0.25); n1 = acting._unit(-out0 * 0.75 - up0 * 0.45)
        Dhand = Dh @ acting.frame_rot(f0, n0, f1, n1)
        M = acting.set_delta_subtree(T, M, side + 'Hand', Dhand, w)
        ih = T.map[side + 'Hand']; m1 = T.map[side + 'HandMiddle1']
        palm = (T.H[m1] - T.H[ih]) * 0.9 + n0 * 0.02
        circ = (np.cos(2 * np.pi * 2.2 * t + ph)[:, None] * fwd0 * 0.025 + np.sin(2 * np.pi * 2.2 * t + ph)[:, None] * up0 * 0.02)
        pt = hp + np.einsum('fij,j->fi', Dh, out0 * 0.075 + up0 * (0.62 * hh) + fwd0 * 0.0) + circ
        wrist = pt - np.einsum('fij,j->fi', Dhand, palm)
        M = acting.reach(T, M, hips, side, wrist, w, pole=(1.0, -0.2, 0.1))
        M = acting.set_delta_subtree(T, M, side + 'Hand', Dhand, w)
        M = acting.curl_fingers(T, M, side, {'Index': (20, 25, 15), 'Middle': (22, 26, 15), 'Ring': (24, 26, 15), 'Pinky': (26, 26, 15), 'Thumb': (5, 5, 5)}, w)
    res.M = M; mocap.write_action(T, M, hips, res.frames[0], res.action.name)


# =====================================================================================================
# T4  (12.6 - 15.3 s)  C: push in through the bathroom door; shower on, steam; him humming, scrubbing his hair
# =====================================================================================================
SH_HEAD = (-0.80, 1.05, 2.08)


def take_T4(a, b):
    s, bath, apt = bath_hall(a, b, door_rz=1.35)
    tim, parts = cast.load_timothy('towel', 'Timothy')
    seq = mocap.Sequence(fps=FPS); seq.add('idle_still', start=2.0, end=2.0 + (b - a + 4) / FPS)
    r = acting.apply_at(tim, seq, (-0.74, 1.06), 40, start_frame=a)
    print("KNEEFIX", acting.fix_knees(tim, r))
    F = len(r.M); w = acting.weight_curve(F, fr(13.0) - a, fr(13.35) - a)
    scrub_hair(tim, r, w, fr(13.0) - a)
    acting.head_turn(tim, r, 10 * np.sin(np.arange(F) / FPS * 2 * np.pi * 0.6), 6 * w)    # sways to his humming, chin up
    shower_stream("Water", SH_HEAD, b - a + 4, fr(12.9), radius=0.10, height=0.30)
    add_steam((-0.1, 0.95, 0.8), (1.7, 0.8, 1.6), fr(12.9), b, 0.0, 0.42)
    add_steam((0.2, -0.3, 1.4), (1.6, 1.6, 1.0), fr(13.6), b, 0.0, 0.22, n=5, seed=5)     # steam drifting into the room
    c = Cam()                                                    # push in through the bathroom door to the shower
    c.key(a, (2.55, -0.18, 1.62), (0.0, 0.55, 1.45), 26)
    c.key(fr(13.6), (1.15, -0.12, 1.62), (-0.40, 0.95, 1.55), 30)
    c.key(b, (0.80, -0.08, 1.70), (-0.55, 1.05, 1.60), 32, ease=1.0)
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('tim', tim, r, [])], dogs=[])


# =====================================================================================================
def run():
    take = sys.argv[1]; mode = sys.argv[2]; a, b = TAKES[take]
    ctx = globals()['take_' + take](a, b); s = ctx['scene']
    s.render.resolution_x, s.render.resolution_y = RES
    if mode == 'stills':
        for f in [int(x) for x in sys.argv[3].split(',')]:
            rutil.render(SCR + f"{take}_{f:04d}.png", f)
    elif mode == 'check':
        for tag, arm, r, obs in ctx['chars']: check_char(tag, arm, r, obs)
        for tag, darm, dm, d, f0, n in ctx['dogs']: print("DOG", tag, dog.check(darm, dm, f0, f0 + n - 1, floor=ctx.get('dog_floor', 0.0), contact=d.contact))
    elif mode == 'render':
        if len(sys.argv) > 4: a, b = int(sys.argv[3]), int(sys.argv[4])
        s.frame_start = a; s.frame_end = b
        out = S + f"render/{os.environ.get('OUT', 'low')}/"; os.makedirs(out, exist_ok=True)
        s.render.filepath = out + f"{take}_"; s.render.image_settings.file_format = 'PNG'
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    run()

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
TAKES = {'T2': (141, 345), 'T3': (336, 389), 'T4': (380, 459), 'T5': (450, 681), 'T6': (672, 933), 'T7': (924, 1167),
         'T8': (1158, 1215), 'T9': (1206, 1281), 'T10': (1272, 1470)}


def fr(t): return int(round(t * FPS)) + 1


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


def bone_world(arm, key):
    b = [x.name for x in arm.data.bones if x.name.split(':')[-1].split('_')[0] == key or x.name == key][0]
    return arm.matrix_world @ arm.pose.bones[b].head


def check_char(tag, arm, res, obstacles=()):
    rep = mocap.check(arm, res, obstacles=list(obstacles), every=2, verbose=False)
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
GY = 1.0            # the side yard is a raised garden terrace: window sill 0.9 m above it
WIN_X = (-1.03, -0.29); WALL_Y = -4.84; SILL_Z = 1.90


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


def build_exterior(a, b):
    ctx = s2.build(RES, 16); s = ctx['scene']; fast_settings(s, interior=False); s.frame_start = a; s.frame_end = b
    grass = bpy.data.materials['grass']
    # raised garden terrace along the wing wall (so the window is reachable): lawn at z=GY with a low stone edge
    s2.plane("terrace", -9.0, 3.4, -11.5, WALL_Y, GY, grass)
    stone = cast.principled("stone_edge", (0.38, 0.37, 0.35), 0.9)
    for (x0, x1, y0, y1) in ((-9.0, 3.4, -11.7, -11.5), (3.4, 3.6, -11.7, WALL_Y), (-9.2, -9.0, -11.7, WALL_Y)):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), GY / 2 + 0.03 + v.co.z * (GY + 0.06)))
        me = bpy.data.meshes.new("edge"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("edge", me); s.collection.objects.link(o); me.materials.append(stone)
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.03; bv.segments = 3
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
    seq = mocap.Sequence(fps=FPS)
    seq.add('walk_sneak', start=1.2, end=1.2 + (f_stop - f_walk) / FPS + 0.2)
    seq.add('look_at_device', start=2.2, end=2.2 + (f_win - f_stop) / FPS, blend=0.45, turn=-90)
    seq.add('climb_ladder', start=0.25, end=0.25 + (f_end - f_win) / FPS + 0.3, blend=0.4)
    r = acting.apply_at(tim, seq, (1.75, WALL_Y - 0.78), -90, start_frame=f_walk, floor_z=GY)
    F = len(r.M); f0 = f_walk
    # phone: in his left hand at the chest while he scrolls, thumb/index of the right hand swipes up twice
    wl = acting.weight_curve(F, f_stop - f0 + 2, f_stop - f0 + 14, f_win - f0 - 8, f_win - f0 + 4)
    ph = scroll_phone("PhoneTim", [(fr(8.5), 0.0), (fr(8.85), 0.0), (fr(9.2), 0.42), (fr(9.45), 0.44), (fr(9.85), 0.95), (fr(10.2), 1.0)])
    for fc in bpy.data.materials["PhoneTim_feed"].node_tree.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'BEZIER'
    phone_c, Dhand = hold_in_front(tim, r, 'Left', wl, ph)
    key_vis(ph, [(f_stop + 4, f_win + 2)])
    for c in ph.children: key_vis(c, [(f_stop + 4, f_win + 2)])
    # swiping finger: tip moves up the screen during each scroll
    T = r.T; f_l, n_l = acting.hand_frame(T, 'Left')
    up_s = np.einsum('fij,j->fi', Dhand, f_l); nrm = np.einsum('fij,j->fi', Dhand, n_l)
    fr_idx = np.arange(F) + f0
    def swipe(fa, fb):
        u = np.clip((fr_idx - fa) / (fb - fa), 0, 1); return u * u * (3 - 2 * u)
    sw = swipe(fr(8.85), fr(9.2)) - swipe(fr(9.2), fr(9.45)) + swipe(fr(9.45), fr(9.85)) - swipe(fr(9.85), fr(10.0))
    tip = phone_c + up_s * (-0.022 + 0.045 * sw)[:, None] + nrm * (0.028 + 0.012 * (1 - np.abs(np.gradient(sw)) * 20).clip(0, 1))[:, None]
    wr_ = acting.weight_curve(F, f_stop - f0 + 6, f_stop - f0 + 18, f_win - f0 - 8, f_win - f0 + 2)
    thumb_over(tim, r, 'Right', wr_, tip)
    # window: both hands push the sash up, then grip the sill
    wx = (WIN_X[0] + WIN_X[1]) / 2
    lift = swipe(f_win + 6, f_win + 20)
    sash.location.z = SILL_Z; sash.keyframe_insert('location', frame=f_win + 6)
    for f in range(f_win + 6, f_win + 21):
        sash.location.z = SILL_Z + 0.56 * float(lift[f - f0]); sash.keyframe_insert('location', frame=f)
    wwin = acting.weight_curve(F, f_win - f0 - 2, f_win - f0 + 6)
    grip_z = SILL_Z + 0.03 + 0.56 * lift
    to_sill = swipe(f_win + 22, f_win + 30)
    for side, dx in (('Left', -0.22), ('Right', 0.22)):
        sg = 1 if side == 'Left' else -1
        tgt = np.stack([np.full(F, wx - dx * 1.0 * sg * sg * (1 if side == 'Left' else 1) * 0 + (wx - 0.22 if side == 'Left' else wx + 0.22) - wx), np.full(F, WALL_Y - 0.035), grip_z * (1 - to_sill) + (SILL_Z + 0.075) * to_sill], 1)
        tgt[:, 0] += wx
        r.M = acting.reach(r.T, r.M, r.hips, side, tgt, wwin, pole=(0.7, -0.7, -0.2))
        r.M = acting.curl_fingers(r.T, r.M, side, {'Index': (40, 45, 25), 'Middle': (44, 48, 28), 'Ring': (46, 50, 28), 'Pinky': (48, 50, 30), 'Thumb': (20, 15, 10)}, wwin)
    mocap.write_action(r.T, r.M, r.hips, r.frames[0], r.action.name)
    print("KNEEFIX", acting.fix_knees(tim, r))
    # light on him: cool moon key + warm spill, rim from behind
    s1.light("tim_key", 'AREA', (-0.5, -9.5, 4.2), 900, (0.75, 0.85, 1.0), 2.5, rot=(55, 0, 0))
    s1.light("tim_rim", 'SPOT', (-4.5, -5.6, 3.3), 600, (1.0, 0.8, 0.55), 0.2, rot=(70, 0, -80), spot=60)
    # ---------------- camera
    c = Cam()
    c.key(141, (62, -26, 34), (8, -4, 6), 24)
    c.key(fr(6.4), (26, -9, 7.5), (4.5, 0.2, 3.3), 30)                     # glide down over the trees to the lit house
    c.key(fr(6.95), (21, -10.5, 5.6), (3.5, -2.0, 3.0), 32, ease=1.0)        # (keeps creeping in)
    c.key(fr(7.5), (3.6, -9.6, 2.75), (0.8, -5.5, 2.45), 35)                # swing round the corner: Timothy sneaking along the side
    c.key(fr(8.35), (-0.9, -7.9, 2.55), (-0.55, -5.6, 2.52), 50, ease=1.6)   # side tracking, pushing in on his face
    c.key(fr(8.8), (-0.42, -6.05, 2.86), (-0.62, -5.33, 2.36), 40)           # over his shoulder onto the phone
    c.key(fr(10.05), (-0.50, -5.98, 2.78), (-0.63, -5.33, 2.37), 46, ease=1.0)  # macro creep while the thumb scrolls past
    c.key(fr(10.5), (0.35, -7.0, 2.9), (-0.66, -4.9, 2.5), 30)               # pull back: the window
    c.key(b, (0.15, -6.5, 2.95), (-0.66, -4.8, 2.6), 32, ease=1.0)
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('tim', tim, r, [])], dogs=[], floor=GY)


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

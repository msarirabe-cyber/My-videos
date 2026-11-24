"""Builds the whole Selfie video scene (all shots) into one Blender scene.
Run:  ~/bvenv/bin/python build_video.py -- <out.blend>       (then render_video.py renders frame ranges)
Frame f  <->  time (f-1)/30 s.  870 frames."""
import bpy, sys, math, json, os, numpy as np
B = '/home/user/My-videos/selfie_short/build/'
sys.path.insert(0, B); sys.path.insert(0, '/home/user/My-videos/mocap'); sys.path.insert(0, '/home/user/My-videos/mocap/examples')
from mathutils import Vector, Matrix, Euler
import scene_utils as su, sets, chars, props as P, anim, mocap, rsettings
import scene_home as H, scene_station as ST
from mocap import target_fk

N = 870
def F(t): return int(round(t * 30)) + 1
# shot start frames (SHOTLIST.md)
SH = {1: 1, 2: 24, 3: 51, 4: 106, 5: 157, 6: 199, 7: 247, 8: 282, 9: 325, 10: 370, 11: 412, 12: 469, 13: 505,
      14: 547, 15: 574, 16: 604, 17: 655, 18: 706, 19: 736, 20: 790}
CAR_S = 0.0088 / 0.0081          # police car scale relative to sets.police_car default
LOG = {}
CHECKS = []   # (label, ch, res, obstacles, frames)


# ------------------------------------------------------------------ helpers
def vis(objs, ranges):
    """object(s) render-visible only inside frame ranges [(a,b),...] (inclusive)"""
    allo = []
    for o in objs:
        allo.append(o); allo += list(o.children_recursive)
    allo = [o for o in allo if not o.hide_render]
    for o in allo:
        keys = {}
        keys[1] = True
        for a, b in ranges:
            keys[max(1, a - 1)] = True; keys[a] = False; keys[b] = False; keys[b + 1] = True
        on = lambda f: any(a <= f <= b for a, b in ranges)
        for f in sorted(set([1] + [max(1, a - 1) for a, b in ranges] + [a for a, b in ranges] + [b for a, b in ranges] + [b + 1 for a, b in ranges])):
            o.hide_render = not on(f); o.keyframe_insert('hide_render', frame=f)
            o.hide_viewport = not on(f); o.keyframe_insert('hide_viewport', frame=f)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path in ('hide_render', 'hide_viewport'):
                    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def char_objs(ch):
    top = ch['root']
    return [top]


def head(ch, f):
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    a = ch['arm']; return a.matrix_world @ a.pose.bones['mixamorig:Head_1'].head


def face(ch, f):
    """a point in the middle of the face (eyes/nose) at frame f"""
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    a = ch['arm']; pb = a.pose.bones['mixamorig:Head_1']
    m = a.matrix_world @ pb.matrix
    fw = (m.to_3x3() @ Vector((0, 0, 1))); fw.z = 0; fw.normalize()
    return a.matrix_world @ pb.head + Vector((0, 0, 0.075)) * a.matrix_world.to_scale().z / a.matrix_world.to_scale().z + fw * 0.07


def bone_pt(ch, bone, f, tail=False):
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    a = ch['arm']; pb = a.pose.bones[[b.name for b in a.data.bones if b.name.startswith('mixamorig:' + bone + '_')][0]]
    return a.matrix_world @ (pb.tail if tail else pb.head)


def face_keys(ch, keys):
    """keys: list of (frame, dict) - each dict sets the listed shape keys at that frame"""
    names = set()
    for f, d in keys: names |= set(d)
    for f, d in sorted(keys, key=lambda k: k[0]):
        vals = {n: d.get(n, 0.0) for n in names}
        chars.face(ch, frame=f, **vals)


def finger_pose(ch, frames, kind='thumbs_up', side='Right'):
    """override finger rotations in the action between frames (a,b) with eased in/out (6 f)"""
    arm = ch['arm']; act = arm.animation_data.action
    a, b = frames
    curl = {'Index': 85, 'Middle': 90, 'Ring': 90, 'Pinky': 88}
    for fn, deg in curl.items():
        for j in (1, 2, 3):
            bn = [x.name for x in arm.data.bones if x.name.startswith(f'mixamorig:{side}Hand{fn}{j}_')]
            if not bn: continue
            bn = bn[0]
            q = Euler((math.radians(deg if j == 1 else deg * 0.9), 0, 0)).to_quaternion()
            for k in range(4):
                fc = act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=k)
                if fc is None: continue
                for kp in fc.keyframe_points:
                    f = kp.co[0]
                    w = min(1, max(0, (f - a) / 6.0), max(0, (b - f) / 6.0)) if a <= f <= b else 0
                    if w > 0:
                        kp.co[1] = kp.co[1] * (1 - w) + q[k] * w
                fc.update()


# ------------------------------------------------------------------ camera
class Cam:
    def __init__(self):
        scn = bpy.context.scene
        self.cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(self.cam)
        self.aim = P.empty('Aim'); scn.camera = self.cam
        c = self.cam.constraints.new('TRACK_TO'); c.target = self.aim; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        self.cam.data.clip_start = 0.01; self.cam.data.clip_end = 400
        self.cam.data.sensor_fit = 'VERTICAL'; self.cam.data.sensor_height = 24
        self.keys = []

    def key(self, f, loc, aim, lens, cut=False, interp='BEZIER'):
        self.keys.append((f, Vector(loc), Vector(aim), lens, cut, interp))

    def bake(self):
        """per-frame keys from a Catmull-Rom (Hermite) spline through the keys, split at cuts.
        Ends use one-sided tangents so the camera is already moving at a cut."""
        ks = sorted(self.keys, key=lambda k: k[0])
        segs, cur = [], []
        for k in ks:
            if k[4] and cur: segs.append(cur); cur = []
            cur.append(k)
        segs.append(cur)
        last = N
        for si, sg in enumerate(segs):
            f_end = (segs[si + 1][0][0] - 1) if si + 1 < len(segs) else last
            fr = np.array([k[0] for k in sg], float)
            vals = np.array([list(k[1]) + list(k[2]) + [k[3]] for k in sg], float)
            n = len(fr)
            if n == 1:
                fr = np.array([fr[0], fr[0] + 1.0]); vals = np.stack([vals[0], vals[0]]); n = 2
            tan = np.zeros_like(vals)
            for i in range(n):
                if i == 0: tan[i] = (vals[1] - vals[0]) / (fr[1] - fr[0])
                elif i == n - 1: tan[i] = (vals[-1] - vals[-2]) / (fr[-1] - fr[-2])
                else: tan[i] = 0.4 * (vals[i + 1] - vals[i - 1]) / (fr[i + 1] - fr[i - 1])
            for f in range(int(sg[0][0]), f_end + 1):
                if f <= fr[0]: v = vals[0] + tan[0] * (f - fr[0])
                elif f >= fr[-1]: v = vals[-1] + tan[-1] * (f - fr[-1])
                else:
                    i = int(np.searchsorted(fr, f) - 1)
                    h = fr[i + 1] - fr[i]; t = (f - fr[i]) / h
                    h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t; h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
                    v = h00 * vals[i] + h10 * h * tan[i] + h01 * vals[i + 1] + h11 * h * tan[i + 1]
                self.cam.location = v[0:3]; self.cam.keyframe_insert('location', frame=f)
                self.aim.location = v[3:6]; self.aim.keyframe_insert('location', frame=f)
                self.cam.data.lens = float(v[6]); self.cam.data.keyframe_insert('lens', frame=f)
        for ob in (self.cam, self.aim, self.cam.data):
            for fc in ob.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


# ------------------------------------------------------------------ build
def build():
    su.clear()
    scn = bpy.context.scene
    rsettings.fast(scn)
    scn.frame_start, scn.frame_end = 1, N
    house = sets.street(); sun = sets.sky(); H.room_lights()
    cam = Cam()

    # ============ Donald in his room (shots 1-13, frames 1-546)
    D1 = chars.load_char('donald')
    R = H.build(D1, B + 'screen_room/0001.jpg', up_clip='typing_laptop', up_start=1.0, dur=546 / 30)
    res = R['res']
    # screen = image sequence
    tex = R['monitor']['tex']; img = tex.image
    img.source = 'SEQUENCE'
    tex.image_user.frame_duration = 546; tex.image_user.frame_start = 1; tex.image_user.frame_offset = 0
    tex.image_user.use_auto_refresh = True; tex.image_user.use_cyclic = False
    # upper-body timeline: typing -> cry (offended, f330) -> typing -> phone_answer (hair, f470) -> typing
    T0 = res.frames[0]
    sq = mocap.Sequence()
    sq.add('typing_laptop', start=0.4, end=8.70, speed=0.73)                        # cry starts ~f330
    sq.add('cry', start=0.6, end=3.4, blend=0.45)                                    # hands to face
    sq.add('typing_laptop', start=2.0, end=4.19, blend=0.5, speed=0.8)
    sq.add('typing_laptop', start=4.5, end=7.1, blend=0.4)                          # (hand to the hair by IK below)
    sq.add('typing_laptop', start=4.0, end=7.0, blend=0.4)
    src, loc_, root_, marks = sq.build()
    LOG['d1_marks'] = marks
    up = mocap.apply(D1['arm'], sq, start_frame=1, at=(H.DX, res.hips[0][1]), heading=0)
    # put the cry/phone segments where they belong: offset so 'cry' starts at f330, phone at f472
    cry_start = marks[1][0] + 1; ph_start = marks[3][0] + 1
    LOG['cry_start'] = cry_start; LOG['phone_start'] = ph_start
    anim.splice_upper(res, up, lean_deg=6.0)
    # arms out of the body - except while he covers his face (crying clip: hands must stay on the face)
    _M0 = res.M.copy()
    anim.fix_arms(res)
    _a, _b = marks[1][0] + 4, marks[2][0] + 8
    _w = np.ones(len(res.M)); _w[_a:_b] = 0
    for _t in range(len(res.M)):
        if _w[_t] == 0: res.M[_t] = _M0[_t]
    res.action = mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    anim.smooth_motion(res, sigma=1.5)
    # head: look at the screen, webcam while posing, free while crying
    sc = R['monitor']['screen'].matrix_world.translation + Vector((0, 0, 0.07))
    wc = R['webcam'].matrix_world.translation + Vector((0, 0.03, 0.026))
    hl = [(1, tuple(sc)), (cry_start - 4, tuple(sc)), (cry_start + 4, None), (ph_start - 8, None),
          (ph_start + 4, tuple(wc)), (505, tuple(wc)), (514, tuple(sc)), (546, tuple(sc))]
    hl = [k for k in hl]
    anim.head_look(res, hl, max_deg=85)
    # hands: right hand on the mouse when he uses it
    ms = R['mouse'].location
    mouse_w = (ms.x + 0.0, ms.y + 0.115, ms.z + 0.072)
    click = (ms.x, ms.y + 0.115, ms.z + 0.066)
    hk = [(1, mouse_w), (33, mouse_w), (35, click), (38, mouse_w), (60, mouse_w), (72, None),
          (150, None), (162, mouse_w), (cry_start - 2, mouse_w), (cry_start + 6, None),
          (500, None), (507, mouse_w), (514, mouse_w), (517, click), (520, mouse_w), (546, mouse_w)]
    anim.hand_to(res, 'Right', hk)
    md = (0.0, -1.0, -0.12)
    anim.hand_dir(res, 'Right', [(k[0], md if k[1] is not None else None) for k in hk])
    # fixing his hair for the selfie: right hand up to the side of his head and back
    hh = head(D1, 486)
    hair = (hh.x - 0.13, hh.y + 0.03, hh.z + 0.21)
    face_keys(D1, [(1, {}), (14, {'brows_frown': 0.3}), (40, {'smile': 0.4}), (60, {}),
                   (160, {'sad': 0.35, 'squint': 0.25}), (240, {'sad': 0.2}), (300, {}),
                   (cry_start - 6, {}), (cry_start - 1, {'mouth_open': 0.7, 'brows_up': 1.0}),
                   (cry_start + 30, {'mouth_open': 0.5, 'brows_up': 0.8, 'sad': 0.3}),
                   (ph_start - 10, {}), (ph_start, {'smile': 1.0, 'brows_up': 0.3}), (505, {'smile': 1.0}),
                   (518, {'smile': 0.8}), (546, {'smile': 0.6})])
    CHECKS.append(('D1 room', D1, res, [o for n in ['desk', 'chair', 'keyboard', 'mouse', 'monitor'] for o in ([bpy.data.objects[n]] + list(bpy.data.objects[n].children_recursive)) if o.type == 'MESH'], (1, 546)))
    LOG['room'] = dict(desk_top=R['desk_top'], mouse=list(ms), screen=list(sc), webcam=list(wc))

    # ============ police office (shots 10, 11, 14, 15)
    Sd = ST.build()
    C1 = chars.load_char('cop', at=(ST.X0 + 3.2, ST.Y0 + 1.25, ST.FLOOR)); chars.dress_cop(C1)
    sq = mocap.Sequence(); sq.add('point', start=1.6, end=1.6 + 100 / 30)
    r1 = mocap.apply(C1['arm'], sq, start_frame=SH[10] - 4, at=(ST.X0 + 3.15, ST.Y0 + 1.15), heading=-20, floor_z=ST.FLOOR)
    anim.smooth_motion(r1)
    anim.unlock_knees(r1)
    ph = Sd['donald_photo'].matrix_world.translation
    sh_ = bone_pt(C1, 'RightArm', SH[10] + 10)
    reach = sh_ + (Vector(ph) - sh_).normalized() * 0.55
    anim.hand_to(r1, 'Right', [(SH[10] - 4, None), (SH[10] + 6, tuple(reach)), (SH[11] + 50, tuple(reach))])
    anim.head_look(r1, [(SH[10] - 4, tuple(ph)), (SH[11] + 50, tuple(ph))], max_deg=40, chain=(('Neck', 0.4), ('Head', 0.6)))
    face_keys(C1, [(SH[10] - 4, {'smile': 0.5}), (SH[11] + 50, {'smile': 0.5})])
    vis([C1['root']], [(SH[10] - 4, SH[12] - 1)])
    CHECKS.append(('C1 point', C1, r1, [], (SH[10], SH[12] - 1)))

    # cop at his desk (west wall, facing -X) - shot 14/15
    C2 = chars.load_char('cop', at=(ST.X0 + 1.2, (ST.Y0 + ST.Y1) / 2 + 0.2, ST.FLOOR)); chars.dress_cop(C2)
    desk_back = ST.X0 + 0.01; depth = 0.70; desk_front = desk_back + depth
    cy = (ST.Y0 + ST.Y1) / 2 + 0.2
    xg = desk_front + 0.45
    r2, inf = H.seat(C2, (xg, cy), 'typing_laptop', 1.0, 60 / 30, start_frame=SH[14] - 4, heading=-90, lean=4.0)
    wx = (inf['lw'][0] + inf['rw'][0]) / 2
    r2, inf = H.seat(C2, (xg + (desk_front - 0.08) - wx, cy), 'typing_laptop', 1.0, 60 / 30, start_frame=SH[14] - 4, heading=-90, lean=4.0)
    anim.smooth_motion(r2)
    dtop = ST.FLOOR + 0.74
    cdesk = P.computer_desk('cop_desk', (desk_back + depth / 2, cy, ST.FLOOR), 1.4, depth, 0.74, math.pi / 2)
    cchair, _ = sets.place_chair_under(C2, r2, math.radians(-90), 'cop_chair')
    cmon = P.monitor('cop_monitor', B + 'screens/cop_page.png', loc=(desk_back + 0.14, cy, dtop), rot_z=math.pi / 2, size=0.60, lift=0.20)
    ckb = P.keyboard('cop_keyboard', loc=(desk_front - 0.21, cy, dtop), rot_z=math.pi / 2)
    ccup = P.cyl('cop_mug', 0.04, 0.10, 32, P.mat('mug_white', (0.9, 0.9, 0.88), 0.3), loc=(desk_back + 0.35, cy - 0.45, dtop + 0.05))
    # thumbs-up toward his screen: right wrist in front of the chest, raised
    chest = bone_pt(C2, 'Spine2', SH[14] + 10)
    thumb = chest + Vector((-0.38, 0.14, 0.10))
    anim.hand_to(r2, 'Right', [(SH[14] - 4, None), (SH[14] + 6, tuple(thumb)), (SH[15] + 30, tuple(thumb))])
    cms = cmon['screen'].matrix_world.translation
    anim.head_look(r2, [(SH[14] - 4, tuple(cms)), (SH[15] + 30, tuple(cms))], max_deg=35, chain=(('Neck', 0.4), ('Head', 0.6)))
    anim.fix_arms(r2)
    finger_pose(C2, (SH[14] + 2, SH[15] + 40))
    face_keys(C2, [(SH[14] - 4, {'smile': 1.0}), (SH[15] + 30, {'smile': 1.0})])
    vis([C2['root']], [(SH[14] - 4, SH[16] - 1)])
    CHECKS.append(('C2 desk', C2, r2, [o for n in ['cop_desk', 'cop_chair', 'cop_keyboard', 'cop_monitor'] for o in ([bpy.data.objects[n]] + list(bpy.data.objects[n].children_recursive)) if o.type == 'MESH'], (SH[14], SH[16] - 1)))
    LOG['station'] = dict(photo=list(ph), cop_screen=list(cms))

    # ============ the arrest at the front door (shot 16)
    door_x, door_y, porch = 3.07, 0.92, 0.042
    D2 = chars.load_char('donald', at=(door_x + 0.38, door_y, porch))
    sq = mocap.Sequence(); sq.add('look_at_device', start=2.0, end=2.0 + 60 / 30)
    r3 = mocap.apply(D2['arm'], sq, start_frame=SH[16] - 4, at=(door_x + 0.38, door_y), heading=90, floor_z=porch)
    anim.smooth_motion(r3)
    anim.unlock_knees(r3)
    hz = bone_pt(D2, 'Hips', SH[16] + 10)
    wl = Vector((door_x + 0.38 + 0.33, door_y + 0.095, hz.z + 0.06)); wr = Vector((door_x + 0.38 + 0.33, door_y - 0.095, hz.z + 0.06))
    anim.hand_to(r3, 'Left', [(SH[16] - 4, tuple(wl)), (SH[17], tuple(wl))])
    anim.hand_to(r3, 'Right', [(SH[16] - 4, tuple(wr)), (SH[17], tuple(wr))])
    for _s, _dy in (('Left', 0.15), ('Right', -0.15)):
        anim.hand_dir(r3, _s, [(SH[16] - 4, (1.0, _dy, -0.35)), (SH[17], (1.0, _dy, -0.35))])
    face_keys(D2, [(SH[16] - 4, {'sad': 0.6, 'brows_up': 0.3}), (SH[16] + 22, {'mouth_open': 0.4, 'brows_up': 0.9}), (SH[17], {'sad': 0.8})])
    cuffs, cuff_parts = P.handcuffs('cuffs', (0, 0, 0), wrist_r=0.034, gap=0.13)
    _cuff_to_wrists(D2, cuffs, cuff_parts, SH[16] + 5)
    C3 = chars.load_char('cop', at=(door_x + 0.75, door_y - 0.62, porch)); chars.dress_cop(C3)
    sq = mocap.Sequence(); sq.add('two_hand_work', start=2.0, end=2.0 + 60 / 30)
    r4 = mocap.apply(C3['arm'], sq, start_frame=SH[16] - 4, at=(door_x + 0.75, door_y - 0.62), heading=-36, floor_z=porch)
    anim.smooth_motion(r4)
    anim.unlock_knees(r4)
    cl = cuffs.matrix_world.translation
    anim.hand_to(r4, 'Right', [(SH[16] - 4, tuple(Vector(wl) + Vector((0.03, 0.0, -0.05)))), (SH[16] + 26, tuple(Vector(wl) + Vector((0.03, 0, -0.05)))), (SH[17], None)])
    anim.hand_to(r4, 'Left', [(SH[16] - 4, tuple(Vector(wr) + Vector((0.04, -0.03, -0.06)))), (SH[17], tuple(Vector(wr) + Vector((0.04, -0.03, -0.06))))])
    anim.head_look(r4, [(SH[16] - 4, tuple(cl)), (SH[17], tuple(cl))], max_deg=35, chain=(('Neck', 0.4), ('Head', 0.6)))
    anim.fix_arms(r4)
    PL = bpy.data.lights.new('porch_fill', 'AREA'); PL.energy = 260; PL.size = 1.5; PL.color = (1.0, 0.95, 0.88)
    plo = bpy.data.objects.new('porch_fill', PL); bpy.context.scene.collection.objects.link(plo)
    plo.location = (door_x + 2.2, door_y - 0.6, 2.0); plo.rotation_euler = (Vector((door_x + 0.5, door_y, 1.2)) - plo.location).to_track_quat('-Z', 'Y').to_euler()
    plo.visible_camera = False
    vis([D2['root'], C3['root'], cuffs, plo], [(SH[16] - 4, SH[17] - 1)])
    CHECKS.append(('D2 door', D2, r3, [], (SH[16], SH[17] - 1)))
    CHECKS.append(('C3 door', C3, r4, [], (SH[16], SH[17] - 1)))
    LOG['door'] = dict(wl=list(wl), wr=list(wr))

    # ============ police car + Donald in the back (shots 17-20)
    car_loc = Vector((16.6, 1.0, -0.16))
    car, cm = sets.police_car(tuple(car_loc), 0)
    car.scale = (0.0088,) * 3
    bpy.context.view_layer.update()
    mn, mx = sets.measure(car)
    ccx, ccy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    L = mx.y - mn.y
    bpy.context.view_layer.update()
    _dg = bpy.context.evaluated_depsgraph_get()
    def zhit(x, y):
        h = bpy.context.scene.ray_cast(_dg, Vector((x, y, 1.05)), Vector((0, 0, -1)))
        return h[1].z if h[0] else None
    # the car's own seats (measured): rear seat cushion ~0.11-0.17 L behind the middle, footwell in front of it
    rear_y = ccy + 0.14 * L
    xr, xf = ccx - 0.38, ccx + 0.38
    seat_r = zhit(xr, ccy + 0.13 * L); floor_r = min(z for z in (zhit(xr, ccy + 0.05 * L), zhit(xr, ccy + 0.07 * L)) if z is not None)
    front_y = ccy - 0.025 * L
    seat_f = zhit(xf, ccy - 0.035 * L)
    _ff = [zhit(xf, ccy + k * L) for k in (-0.09, -0.11, -0.13)]
    floor_f = min(z for z in _ff if z is not None)
    LOG['car_seats'] = dict(seat_r=seat_r, floor_r=floor_r, seat_f=seat_f, floor_f=floor_f, ff=_ff)
    fab = P.mat('car_seat', (0.04, 0.04, 0.045), 0.85)
    D3 = chars.load_char('donald', height=1.70, at=(xr, rear_y, floor_r))
    r5, i5 = H.seat(D3, (xr, rear_y), 'idle_still', 2.0, (N - SH[17] + 8) / 30, start_frame=SH[17] - 4, heading=0, lean=0.0, floor_z=floor_r)
    anim.smooth_motion(r5)
    bseat, stop = sets.place_chair_under(D3, r5, 0.0, 'dummy_seat')
    for o in [bseat] + list(bseat.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True) if o.name in bpy.data.objects else None
    # sit ON the car's seat cushion: move the hips to the cushion, legs re-solved to the same feet
    anim.unlock_knees(r5, drop=stop - (seat_r + 0.01))
    # hands in the lap, together (cuffed)
    hzz = bone_pt(D3, 'Hips', SH[17] + 10)
    lap_l = Vector((hzz.x + 0.065, hzz.y - 0.30, hzz.z + 0.11)); lap_r = Vector((hzz.x - 0.065, hzz.y - 0.30, hzz.z + 0.11))
    anim.hand_to(r5, 'Left', [(SH[17] - 4, tuple(lap_l)), (N, tuple(lap_l))])
    anim.hand_to(r5, 'Right', [(SH[17] - 4, tuple(lap_r)), (N, tuple(lap_r))])
    face_keys(D3, [(SH[17] - 4, {'sad': 1.0}), (N, {'sad': 1.0})])
    cuffs2, cp2 = P.handcuffs('cuffs2', (0, 0, 0), wrist_r=0.034, gap=0.13)
    _cuff_to_wrists(D3, cuffs2, cp2, SH[17] + 5)
    C4 = chars.load_char('cop', height=1.70, at=(xf, front_y, floor_f)); chars.dress_cop(C4)
    r6, i6 = H.seat(C4, (xf, front_y), 'drive', 2.0, (N - SH[17] + 8) / 30, start_frame=SH[17] - 4, heading=0, lean=4.0, floor_z=floor_f)
    anim.smooth_motion(r6)
    fseat, fstop = sets.place_chair_under(C4, r6, 0.0, 'dummy_seat2')
    for o in [fseat] + list(fseat.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True) if o.name in bpy.data.objects else None
    anim.unlock_knees(r6, drop=fstop - (seat_f + 0.01))
    stop = seat_r
    interior = [o for o in cm if o.name.startswith('interior')]
    bench = P.empty('rear_bench'); fbench = P.empty('front_seat')
    CHECKS.append(('D3 car', D3, r5, interior, (SH[17], N)))
    CHECKS.append(('C4 car', C4, r6, interior, (SH[17], N)))
    CL = bpy.data.lights.new('car_inside', 'POINT'); CL.energy = 25; CL.shadow_soft_size = 0.15; CL.color = (1.0, 0.95, 0.88)
    clo = bpy.data.objects.new('car_inside', CL); bpy.context.scene.collection.objects.link(clo)
    clo.location = (ccx - 0.1, rear_y - 0.35, 1.15)
    rig_extra = [clo]
    LOG['car'] = dict(ccx=ccx, ccy=ccy, rear_y=rear_y, seat_top=stop, mn=list(mn), mx=list(mx))
    # Donald's head in the car (look at the camera in shot 18 - set after camera keys)
    # parent everyone to the car and drive away (shot 19-20): accelerate toward -Y
    rig_objs = [D3['root'], C4['root'], bench, fbench, cuffs2] + rig_extra
    for o in rig_objs:
        mw = o.matrix_world.copy(); o.parent = car; o.matrix_world = mw
    t0 = SH[19] + 6
    for f in range(1, N + 1):
        if f < t0 and f not in (1, t0 - 1): continue
        dt = max(0, f - t0) / 30
        car.location = car_loc + Vector((0, -0.5 * 2.6 * dt * dt, 0))
        car.keyframe_insert('location', frame=f)
    for fc in car.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    # wheels spin
    for o in cm:
        if 'Wheel_' in o.name and 'Brake' not in o.name:
            for f in range(t0 - 1, N + 1, 3):
                dt = max(0, f - t0) / 30
                dist = 0.5 * 2.6 * dt * dt
                o.rotation_euler.x = -dist / (0.33 / 0.0088 * 0.01 * 0 + 0.32) if False else o.rotation_euler.x
            # rotate about the wheel's own X through a driver-free keyframe on delta rotation
            for f in range(t0 - 1, N + 1, 2):
                dt = max(0, f - t0) / 30
                o.delta_rotation_euler = (-(0.5 * 2.6 * dt * dt) / 0.32, 0, 0)
                o.keyframe_insert('delta_rotation_euler', frame=f)
    vis([D3['root'], C4['root'], cuffs2], [(SH[17] - 4, N)])
    vis([D1['root']], [(1, SH[14] - 1)])

    _hk = [(f, tuple(head(D3, f) + Vector((-0.25, -1.2, -0.40)))) for f in (SH[17] - 4, SH[18], SH[19], N)]
    anim.head_look(r5, _hk, max_deg=20, chain=(('Neck', 0.45), ('Head', 0.55)))
    # ============ camera
    shots_camera(cam, D1, R, C1, C2, Sd, cmon, D2, cuffs, D3, car, ccx, rear_y)
    cam.bake()
    # Donald in the car looks at the camera during shot 18
    camp = cam.cam.location
    hl = [(SH[17] - 4, 'DOWN'), (SH[18] - 6, 'DOWN'), (SH[18] + 4, 'CAM'), (SH[19] - 2, 'CAM'), (SH[19] + 8, 'DOWN'), (N, 'DOWN')]
    keys = []
    for f, t in hl:
        if t == 'CAM':
            bpy.context.scene.frame_set(f); keys.append((f, tuple(cam.cam.matrix_world.translation)))
        elif t == 'DOWN':
            hz3 = head(D3, f); keys.append((f, tuple(hz3 + Vector((0.0, -1.2, -0.45)))))
        else:
            keys.append((f, None))
    return LOG


def _cuff_to_wrists(ch, cuffs, parts, f):
    """put one cuff ring on each wrist (parented to the forearm bones at the wrist)"""
    arm = ch['arm']
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    for side, part in (('Left', parts[0]), ('Right', parts[1])):
        bn = [b.name for b in arm.data.bones if b.name.startswith(f'mixamorig:{side}Hand_')][0]
        pb = arm.pose.bones[bn]
        m = arm.matrix_world @ pb.matrix
        tail = arm.matrix_world @ pb.head + (m.to_3x3() @ Vector((0, 1, 0))).normalized() * 0.055
        y = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        z = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
        x = y.cross(z)
        R3 = Matrix((x, y, z)).transposed()
        part.matrix_world = Matrix.Translation(tail - y * 0.035) @ R3.to_4x4()
        bpy.context.view_layer.update()
        mw = part.matrix_world.copy()
        part.parent = arm; part.parent_type = 'BONE'; part.parent_bone = bn
        bpy.context.view_layer.update(); part.matrix_world = mw
    # chain links follow the left cuff
    for o in cuffs.children:
        if 'link' in o.name:
            mw = o.matrix_world.copy(); o.parent = parts[0]; o.matrix_world = mw


def shots_camera(cam, D1, R, C1, C2, Sd, cmon, D2, cuffs, D3, car, ccx, rear_y):
    K = cam.key
    DX = H.DX
    bpy.context.view_layer.update()
    mon = R['monitor']; scr = mon['screen'].matrix_world.translation
    Wm, Hm = mon['w'], mon['h']

    def sp(u, v, d=0.0):
        """point on Donald's screen from image pixel (u,v of 1920x1080), d metres in front"""
        return Vector((scr.x - (u / 1920 - 0.5) * Wm, scr.y + d, scr.z + (0.5 - v / 1080) * Hm))

    h = lambda f: head(D1, f)
    ms_ = R['mouse'].location.copy()
    # 1 face push-in (IDIOT)
    K(1, Vector((DX + 0.28, -4.86, 1.19)), face(D1, 12), 24)
    K(22, Vector((DX + 0.23, -4.82, 1.20)), face(D1, 12), 24)
    K(29, Vector((DX - 0.20, -4.93, 1.00)), ms_ + Vector((0, 0.05, 0.03)), 24)
    # 2 macro on the hand on the mouse (from his right, in front)
    ms = R['mouse'].location
    K(36, Vector((ms.x - 0.10, -4.95, ms.z + 0.30)), ms + Vector((0.0, 0.07, 0.04)), 26)
    K(50, Vector((ms.x - 0.07, -4.93, ms.z + 0.27)), ms + Vector((0.0, 0.07, 0.04)), 26)
    K(57, Vector((DX - 0.22, -4.84, 1.12)), sp(960, 520), 20)
    # 3 the selfie on screen: push in
    K(64, sp(960, 500, 0.21) + Vector((0.03, 0, 0.0)), sp(960, 500), 18)
    K(104, sp(960, 500, 0.16), sp(960, 500), 18)
    # 4 pull out through the window: room -> street
    K(116, Vector((0.40, -3.70, 1.30)), h(116) + Vector((0, 0, -0.05)), 26)
    K(127, Vector((0.80, -2.76, 1.08)), Vector((DX, -4.55, 1.0)), 26, interp='LINEAR')
    K(133, Vector((1.55, -2.76, 1.10)), Vector((DX, -4.4, 1.1)), 26)
    K(145, Vector((6.0, -3.2, 1.9)), Vector((0.8, -2.6, 1.6)), 24)
    K(156, Vector((13.0, -6.5, 3.2)), Vector((1.0, -1.0, 2.6)), 20)
    # 5 Donald bored (cut back inside): side slide
    fc = face(D1, 175)
    K(157, Vector((DX + 1.30, -4.40, 1.18)), fc + Vector((0, -0.15, -0.18)), 28, cut=True)
    K(196, Vector((DX + 1.25, -4.62, 1.20)), fc + Vector((0, -0.15, -0.18)), 28)
    # 6 arrow passes the red button: lateral slide
    K(210, sp(450, 850, 0.19), sp(520, 840), 18)
    K(246, sp(1000, 840, 0.18), sp(1030, 830), 18)
    # 7 WANTED poster push-in
    K(258, sp(960, 820, 0.21), sp(960, 820), 18)
    K(281, sp(960, 820, 0.17), sp(960, 820), 18)
    # 8 pull back: the whole police page (above his head)
    K(296, sp(900, 600, 0.18) + Vector((0.03, 0, 0.04)), sp(900, 600), 16)
    K(324, sp(900, 540, 0.28) + Vector((0.10, 0, 0.12)), sp(900, 540), 16)
    # 9 offended: low front push toward the face (beside the monitor)
    fc = face(D1, 345)
    K(338, Vector((DX + 0.62, -4.88, 0.98)), fc, 30)
    K(368, Vector((DX + 0.56, -4.86, 1.00)), fc, 30)
    # 10 station: reveal pan from the cop to the board
    hc = face(C1, 380); ph = Sd['donald_photo'].matrix_world.translation
    K(370, hc + Vector((1.55, -0.15, -0.10)), hc + Vector((-0.10, -0.10, -0.15)), 20, cut=True)
    K(410, hc + Vector((1.45, -0.25, -0.08)), (hc + Vector(ph)) / 2 + Vector((0, 0, -0.1)), 20)
    # 11 along his arm to the mugshot, push in until it fills the frame
    K(424, Vector(ph) + Vector((0.12, 0.75, 0.02)), Vector(ph), 40)
    K(467, Vector(ph) + Vector((0.02, 0.42, 0.0)), Vector(ph), 40)
    # 12 webcam POV on Donald posing
    wc = R['webcam'].matrix_world.translation
    fc = face(D1, 485)
    K(469, Vector((DX + 0.16, -4.94, 1.33)), fc, 24, cut=True)
    K(503, Vector((DX + 0.14, -4.91, 1.32)), fc, 24)
    # 13 send: close on the chat window / send button (in front of his face)
    K(505, sp(1440, 800, 0.20), sp(1440, 800), 18, cut=True)
    K(518, sp(1460, 780, 0.18), sp(1460, 780), 18)
    K(546, sp(1530, 600, 0.27), sp(1530, 600), 18)
    # 14 over the cop's monitor toward the cop
    hc2 = head(C2, 560)
    mpos = cmon['screen'].matrix_world.translation
    K(547, mpos + Vector((0.22, -0.80, 0.18)), hc2 + Vector((0, 0.10, -0.20)), 26, cut=True)
    K(573, mpos + Vector((0.26, -0.68, 0.16)), hc2 + Vector((0, 0.10, -0.20)), 26)
    # 15 his screen: glide around to the two photos, pull back
    cs = mpos
    K(574, cs + Vector((0.32, 0.01, 0.01)), cs, 18, cut=True)
    K(603, cs + Vector((0.36, 0.03, 0.03)), cs, 18)
    # 16 cuffs macro -> up to Donald's face
    lw = Vector(LOG['door']['wl']); rw = Vector(LOG['door']['wr']); mid = (lw + rw) / 2
    fd = face(D2, 640)
    K(604, mid + Vector((1.10, 0.60, 0.25)), mid, 35, cut=True)
    K(624, mid + Vector((0.98, 0.52, 0.22)), mid, 35)
    K(654, fd + Vector((1.25, 0.55, -0.15)), fd, 40)
    # 17 the car: through the rear side window to Donald
    hd3 = head(D3, 680)
    K(655, Vector((ccx - 2.6, rear_y + 0.3, 1.15)), hd3 + Vector((0, 0, -0.10)), 30, cut=True)
    K(704, Vector((ccx - 1.55, rear_y + 0.08, 1.12)), hd3 + Vector((0, 0, -0.08)), 30)
    # 18 sad face, slow push (outside the rear side window)
    fd3 = face(D3, 720)
    K(716, Vector((ccx - 1.70, rear_y - 0.40, 1.12)), fd3, 50)
    K(735, Vector((ccx - 1.58, rear_y - 0.36, 1.12)), fd3, 50)
    # 19 car drives away: tracking from the sidewalk
    K(750, Vector((ccx - 3.2, 4.5, 1.0)), Vector((ccx, -1.0, 0.8)), 28)
    K(789, Vector((ccx - 3.0, 2.5, 1.2)), Vector((ccx, -5.5, 0.8)), 28)
    # 20 crane up over the street, keeps moving to the end
    K(830, Vector((ccx - 2.0, 4.0, 6.0)), Vector((ccx, -14.0, 0.0)), 24)
    K(870, Vector((ccx - 1.0, 6.0, 11.0)), Vector((ccx, -22.0, 0.0)), 24)


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]
    log = build()
    json.dump({k: v for k, v in log.items()}, open(B + 'build_log.json', 'w'), default=str, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SAVED', out)
    if '--check' in sys.argv:
        for o in bpy.data.objects:          # visibility keys off for the checks (file already saved)
            if o.animation_data and o.animation_data.action:
                for fc in list(o.animation_data.action.fcurves):
                    if fc.data_path in ('hide_render', 'hide_viewport'):
                        o.animation_data.action.fcurves.remove(fc)
            if 'glasses' in o.name and o.hide_render: continue
            o.hide_viewport = False
        allrep = {}
        for label, ch, rr, obs, fr in CHECKS:
            print('=== CHECK', label)
            rp = mocap.check(ch['arm'], rr, obstacles=obs, every=3)
            allrep[label] = rp
        json.dump(allrep, open(B + 'check_report.json', 'w'), default=str, indent=1)
    from bpy_extras.object_utils import world_to_camera_view
    scn = bpy.context.scene; D1 = bpy.data.objects['donald_rig']
    fp = {}
    for f in range(1, 31):
        scn.frame_set(f)
        pb = D1.pose.bones['mixamorig:Head_1']; p = D1.matrix_world @ pb.head + Vector((0, 0, 0.07))
        c = world_to_camera_view(scn, scn.camera, p); fp[f] = [c.x, 1 - c.y]
    json.dump(fp, open(B + 'face_px.json', 'w'))

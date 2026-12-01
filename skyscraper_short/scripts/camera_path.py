"""Camera for skyscraper_short (SHOTLIST.md). One continuous camera 'CamMain' (+ 'CamFlash' for the
flashback, joined by two 5-frame dissolves). Each framing = keys (frame, location, look-at target, lens);
Bezier auto-clamped keys give eased glides; every shot creeps (never still)."""
import bpy
import numpy as np
from mathutils import Vector

FPS = 30


def fr(t):
    return int(round(t * FPS)) + 1


def _cam(name, lens=35):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 6000
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24.0
    co = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(co)
    tg = bpy.data.objects.new(name + 'Target', None); bpy.context.scene.collection.objects.link(tg)
    c = co.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return co, tg


def _key(co, tg, f, loc, look, lens):
    co.location = Vector(loc); co.keyframe_insert('location', frame=f)
    tg.location = Vector(look); tg.keyframe_insert('location', frame=f)
    co.data.lens = lens; co.data.keyframe_insert('lens', frame=f)


def build(info):
    sc = bpy.context.scene
    L = Vector(info['L']); P = Vector(info['PHONE_AT']); BD = Vector(info['BACKDROP_AT'])
    B = Vector(info['BUTTON_AT']); ST = Vector(info['STAND'])
    tr = info['track']                       # per frame: hips, head, hands-mid
    co, tg = _cam('CamMain')
    V = lambda *a: Vector(a)
    # ---- shot 1 (0.00-0.40): beside him close to the wall: his straining face in profile, hands on the edge above, the drop below
    h0 = Vector(tr[0][1])
    _key(co, tg, 1, L + V(-0.78, -0.16, -0.05), L + V(-0.05, -0.22, -0.42), 16)
    _key(co, tg, fr(0.40), L + V(-0.70, -0.16, -0.10), L + V(-0.05, -0.24, -0.47), 16)
    # ---- fall (0.40-1.88): the camera lets go with him and falls alongside him, side-on (his face in profile)
    f_rel = fr(0.40)
    head0 = Vector(tr[f_rel - 1][1])
    cam0 = L + V(-0.70, -0.16, -0.10); tgt0 = L + V(-0.05, -0.24, -0.47)
    off0 = cam0 - head0; toff0 = tgt0 - head0
    for f in range(f_rel + 1, fr(1.88) + 1):
        hips, head = Vector(tr[f - 1][0]), Vector(tr[f - 1][1])
        u = min(1.0, (f - f_rel) / 12.0); u = u * u * (3 - 2 * u)
        off1 = V(-1.55, -0.55, -0.45)
        toff1 = (hips + head) / 2 + V(0, 0, 0.12) - head
        _key(co, tg, f, head + off0.lerp(off1, u), head + toff0.lerp(toff1, u), 16 + 6 * u)
    # ---- shot 2a (1.88-2.70): close near-profile on the gag, a bit wider so more of SUBSCRIBE reads
    gag = [Vector(tr[f - 1][0]) * 0.5 + Vector(tr[f - 1][1]) * 0.5 for f in range(fr(2.05), fr(2.70))]
    mid = sum(gag, Vector()) / len(gag)
    _key(co, tg, fr(1.98), mid + V(-2.05, -1.05, 0.05), mid + V(0.25, 0.10, -0.05), 26)
    _key(co, tg, fr(2.70), mid + V(-1.90, -0.98, 0.02), mid + V(0.25, 0.10, -0.07), 26)
    # ---- shot 2b (2.70-4.54): he falls back onto the pavement; the camera rises and eases onto the grey button, his still face in front
    btn_c = V(B.x, B.y - 0.4, 0.95)
    _key(co, tg, fr(3.30), btn_c + V(-1.2, -4.6, 2.3), btn_c + V(0.0, -1.5, -0.45), 26)
    _key(co, tg, fr(4.54), btn_c + V(-0.6, -4.0, 2.0), btn_c + V(0.0, -1.2, -0.30), 28)
    # ---- shots 4-9 on the roof, seen from the roof side: the phone's screen (record dot) faces us, his face rises over the edge
    R = fr(7.50)
    hd = lambda t: Vector(tr[fr(t) - 1][1])
    hm = lambda t: Vector(tr[fr(t) - 1][2])
    # shot 4 (7.64-10.00): over the phone's shoulder to his hands on the edge; push in; his face comes up over the edge on pull-up 1
    _key(co, tg, R, P + V(0.25, 1.30, 0.42), P * 0.6 + L * 0.4 + V(0.0, -0.10, 0.12), 26)
    _key(co, tg, fr(8.80), P + V(0.18, 1.05, 0.40), P * 0.55 + L * 0.45 + V(0.0, -0.10, 0.10), 26)
    _key(co, tg, fr(10.00), L + V(0.55, 0.95, 0.42), hd(10.2) + V(0.0, 0.05, -0.05), 26)
    # shot 5 (10.00-11.82): crane up and out over the edge - him hanging, the street far below
    _key(co, tg, fr(10.90), L + V(-0.40, 0.55, 1.65), hd(10.9) + V(0.0, -0.6, -1.2), 20)
    _key(co, tg, fr(11.82), L + V(-0.90, 0.20, 2.40), hd(11.8) + V(0.0, -1.0, -2.0), 19)
    # shot 6 (11.82-13.08): side tracking on his arms (3rd pull-up), from the roof side so his straining face reads
    _key(co, tg, fr(12.35), hd(12.4) + V(-1.05, 0.95, 0.30), (hd(12.4) + hm(12.4)) / 2, 30)
    _key(co, tg, fr(13.08), hd(13.0) + V(-0.80, 0.95, 0.28), (hd(13.0) + hm(13.0)) / 2, 30)
    # shot 7 (13.08-14.04): macro on his left hand's fingers sliding off the edge (from the roof side)
    lh = Vector(tr[fr(13.3) - 1][2]) + V(-0.23, 0.0, 0.0)
    _key(co, tg, fr(13.40), lh + V(-0.18, 0.42, 0.20), lh + V(0.0, 0.0, -0.01), 30)
    _key(co, tg, fr(13.95), lh + V(-0.15, 0.36, 0.17), lh + V(0.0, -0.04, -0.03), 30)
    # shot 8 (14.04-15.90): pushes past the recording phone, out over the edge, and looks straight down the facade - he is gone
    _key(co, tg, fr(14.30), P + V(-0.25, 0.65, 0.36), P + V(-0.05, -0.10, 0.16), 26)
    _key(co, tg, fr(14.85), P + V(-0.30, 0.10, 0.85), L + V(0.2, -6.0, -2.5), 22)
    _key(co, tg, fr(15.35), L + V(0.25, -1.20, 1.30), L + V(0.25, -60.0, -200.0), 20)
    _key(co, tg, fr(15.90), L + V(0.30, -1.70, 1.10), L + V(0.30, -100.0, -305.0), 20)
    # shot 9 (15.90-17.00): pulls back up over the edge, tilting up from the street to the phone (screen recording) beside the empty ledge
    _key(co, tg, fr(16.30), L + V(0.50, 0.30, 1.70), P + V(-0.10, -1.50, -0.80), 24)
    _key(co, tg, fr(16.70), P + V(0.30, 0.80, 0.75), P + V(-0.05, -0.15, 0.14), 30)
    _key(co, tg, 510, P + V(0.24, 0.62, 0.45), P + V(-0.05, -0.15, 0.14), 32)
    for ob in (co, tg, co.data):
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()
    # ---- flashback camera: slow push-in on him posing (4.54-7.64)
    cf, tf = _cam('CamFlash')
    _key(cf, tf, 130, BD + V(0.35, -3.6, 1.45), BD + V(0.0, -0.9, 1.30), 38)
    _key(cf, tf, 236, BD + V(0.10, -2.9, 1.45), BD + V(0.0, -0.9, 1.30), 40)
    for ob in (cf, tf, cf.data):
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
    # markers: main -> flash at the middle of the first dissolve, back at the middle of the second
    sc.timeline_markers.clear()
    for f, cam in ((1, co), (137, cf), (230, co)):
        m = sc.timeline_markers.new(f'cam{f}', frame=f); m.camera = cam
    sc.camera = co

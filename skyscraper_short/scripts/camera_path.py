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
    # ---- shot 1 (0.00-0.40): tight on the fingers gripping the ledge, face straining below, street far below
    h0 = Vector(tr[0][1])
    # above and behind his hands, looking down past his fingers and face to the street 1,000 ft below
    _key(co, tg, 1, L + V(-0.95, -0.62, 0.55), L + V(-0.05, -0.30, -0.80), 17)
    _key(co, tg, fr(0.40), L + V(-0.85, -0.58, 0.48), L + V(-0.05, -0.30, -0.85), 17)
    # ---- fall (0.40-1.88): the camera lets go with him and falls alongside, easing from the close-up offset to a side view
    f_rel = fr(0.40)
    head0 = Vector(tr[f_rel - 1][1]); hips0 = Vector(tr[f_rel - 1][0])
    cam0 = L + V(-0.85, -0.58, 0.48); tgt0 = L + V(-0.05, -0.30, -0.85)
    off0 = cam0 - head0; toff0 = tgt0 - head0
    for f in range(f_rel + 1, fr(1.88) + 1):
        hips, head = Vector(tr[f - 1][0]), Vector(tr[f - 1][1])
        u = min(1.0, (f - f_rel) / 14.0); u = u * u * (3 - 2 * u)
        v = (f - f_rel) / (fr(1.80) - f_rel)
        off1 = V(-1.5 - 0.4 * v, -2.3 + 0.3 * v, -0.5 - 0.3 * v)
        toff1 = (hips + head) / 2 + V(0, 0, 0.15) - head
        _key(co, tg, f, head + off0.lerp(off1, u), head + toff0.lerp(toff1, u), 22 + 2 * u)
    # ---- shot 2a (1.88-2.70): glides into a close side view (near profile), head to knees, SUBSCRIBE readable
    gag = [Vector(tr[f - 1][0]) * 0.5 + Vector(tr[f - 1][1]) * 0.5 for f in range(fr(2.05), fr(2.70))]
    mid = sum(gag, Vector()) / len(gag)
    mid.z -= 0.05
    _key(co, tg, fr(1.98), mid + V(-1.95, -0.62, -0.02), mid + V(0.0, 0.05, -0.02), 30)
    _key(co, tg, fr(2.70), mid + V(-1.80, -0.56, -0.04), mid + V(0.0, 0.05, -0.04), 30)
    # ---- shot 2b (2.70-4.54): he falls onto his back; camera eases onto the pressed grey button (him in the foreground)
    btn_c = V(B.x, B.y - 0.4, 0.95)
    _key(co, tg, fr(3.25), btn_c + V(-1.4, -4.6, 1.1), btn_c + V(0.0, -1.2, 0.2), 30)
    _key(co, tg, fr(4.54), btn_c + V(0.9, -3.4, 0.75), btn_c + V(0.0, -0.4, 0.05), 32)
    # ---- shots 4-9 on the roof
    R = fr(7.50)
    # shot 4 (7.64-10.00): the phone recording on the ledge, him hanging beside it; push in on the pull-up
    hd = lambda t: Vector(tr[fr(t) - 1][1])
    hm = lambda t: Vector(tr[fr(t) - 1][2])
    # phone + his head (below the edge) both in frame, then push in on his face as he pulls up
    _key(co, tg, R, L + V(0.75, -1.75, 0.35), (P + hd(7.6)) / 2 + V(0, -0.05, 0.0), 26)
    _key(co, tg, fr(8.70), L + V(0.60, -1.45, 0.30), (P + hd(8.7)) / 2 + V(0, -0.05, 0.0), 26)
    _key(co, tg, fr(10.00), hd(10.0) + V(0.45, -1.25, 0.15), hd(10.0) + V(0.15, 0.0, -0.10), 28)
    # shot 5 (10.00-11.82): crane up and out - him on the ledge, the street far below
    _key(co, tg, fr(10.80), L + V(-1.4, -3.0, 1.8), hd(10.8) + V(0.0, -1.2, -2.2), 22)
    _key(co, tg, fr(11.82), L + V(-1.9, -3.9, 2.5), hd(11.8) + V(0.0, -3.0, -6.0), 20)
    # shot 6 (11.82-13.08): side tracking on his arms for the 3rd pull-up
    _key(co, tg, fr(12.50), hd(12.5) + V(-1.65, -0.55, 0.15), (hd(12.5) + hm(12.5)) / 2, 30)
    _key(co, tg, fr(13.08), hd(13.0) + V(-1.50, -0.80, 0.20), (hd(13.0) + hm(13.0)) / 2, 30)
    # shot 7 (13.08-14.04): macro on his fingers sliding off the ledge
    lh = Vector(tr[fr(13.3) - 1][2]) + V(-0.20, 0.0, 0.0)          # his left hand on the edge
    _key(co, tg, fr(13.45), lh + V(-0.40, -0.42, 0.22), lh + V(0.0, 0.0, -0.02), 30)
    _key(co, tg, fr(14.04), lh + V(-0.34, -0.36, 0.20), lh + V(0.0, 0.0, -0.04), 30)
    # shot 8 (14.04-15.90): pushes past the phone and looks down the long drop - he is gone
    _key(co, tg, fr(14.70), P + V(-0.25, 0.35, 0.42), P + V(0.0, -0.2, 0.12), 24)
    _key(co, tg, fr(15.40), P + V(-0.10, -0.25, 0.65), L + V(0.3, -18.0, -120.0), 20)
    _key(co, tg, fr(15.90), L + V(0.4, -0.75, 0.75), L + V(0.3, -22.0, -305.0), 20)
    # shot 9 (15.90-17.00): the phone on the empty ledge, slow push in, still moving on the last frame
    _key(co, tg, fr(16.45), P + V(0.30, -1.05, 0.30), P + V(0.0, 0.0, 0.16), 30)
    _key(co, tg, 510, P + V(0.20, -0.78, 0.24), P + V(0.0, 0.0, 0.16), 32)
    for ob in (co, tg, co.data):
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()
    # ---- flashback camera: slow push-in on him posing (4.54-7.64)
    cf, tf = _cam('CamFlash')
    _key(cf, tf, 130, BD + V(0.35, -6.0, 1.45), BD + V(0.0, -0.9, 1.15), 34)
    _key(cf, tf, 236, BD + V(0.15, -3.7, 1.35), BD + V(0.0, -0.9, 1.20), 36)
    for ob in (cf, tf, cf.data):
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
    # markers: main -> flash at the middle of the first dissolve, back at the middle of the second
    sc.timeline_markers.clear()
    for f, cam in ((1, co), (137, cf), (230, co)):
        m = sc.timeline_markers.new(f'cam{f}', frame=f); m.camera = cam
    sc.camera = co

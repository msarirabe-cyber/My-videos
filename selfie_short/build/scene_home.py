"""Donald's house: street + his computer room (inside the suburban house model)."""
import bpy, math, sys, numpy as np
from mathutils import Vector
sys.path.insert(0, '/home/user/My-videos/selfie_short/build')
sys.path.insert(0, '/home/user/My-videos/mocap'); sys.path.insert(0, '/home/user/My-videos/mocap/examples')
import sets, props as P, chars, mocap, anim
from mocap import target_fk

S = sets.HOUSE_S
FLOOR = 0.04 * S
WALL_Y = -4.54 * S          # -Y wall of the room (desk wall)
ROOM = dict(x0=-4.58 * S, x1=0.99 * S, y0=WALL_Y, y1=-1.32 * S, z0=FLOOR, z1=2.21 * S)
WIN = dict(x=0.81 * S, y0=-2.75 * S, y1=-2.15 * S, z0=0.42 * S, z1=1.43 * S)   # +X wing window
DX = -1.60                    # Donald's x at the desk (flat part of the -Y wall)
SCR = sets.B + 'screens/'


def room_lights():
    # ceiling light (warm white) + soft window fill + a warm practical lamp
    L = bpy.data.lights.new('ceiling', 'AREA'); L.energy = 120; L.size = 0.6; L.color = (1.0, 0.92, 0.82)
    o = bpy.data.objects.new('ceiling_light', L); bpy.context.scene.collection.objects.link(o)
    o.location = (-1.6, -3.3 * S, ROOM['z1'] - 0.05)
    # the light is seen as a square LED ceiling panel: give it a white plastic frame
    fr = P.mat('panel_frame', (0.85, 0.85, 0.83), 0.4)
    for k, (dx, dy, sx, sy) in enumerate([(0, 0.32, 0.68, 0.04), (0, -0.32, 0.68, 0.04), (0.32, 0, 0.04, 0.6), (-0.32, 0, 0.04, 0.6)]):
        P.rbox(f'panel_frame{k}', (sx, sy, 0.03), 0.005, material=fr, loc=(o.location.x + dx, o.location.y + dy, ROOM['z1'] - 0.035))
    W = bpy.data.lights.new('window_fill', 'AREA'); W.energy = 120; W.size = 1.0; W.color = (0.85, 0.92, 1.0)
    w = bpy.data.objects.new('window_fill', W)
    w.location = (WIN['x'] - 0.6, (WIN['y0'] + WIN['y1']) / 2, (WIN['z0'] + WIN['z1']) / 2)
    w.rotation_euler = (0, math.radians(-90), 0)
    w.visible_camera = False; o.visible_camera = False
    return o, w


def seat(D, at, up_clip='typing_laptop', up_start=1.0, dur=6.0, start_frame=1, heading=0.0, lean=6.0, floor_z=None):
    """seated legs (CMU get-up-from-chair, seated part, held) + upper body from `up_clip`."""
    sq = mocap.Sequence(); sq.add(up_clip, start=up_start, end=up_start + dur)
    fz = FLOOR if floor_z is None else floor_z
    up = mocap.apply(D['arm'], sq, start_frame=start_frame, at=at, heading=heading, floor_z=fz)
    sb = mocap.Sequence(); sb.add('get_up_from_chair', start=0.4, end=2.2, hold=max(0.0, dur - 1.8))
    base = mocap.apply(D['arm'], sb, start_frame=start_frame, at=at, heading=heading, floor_z=fz)
    anim.splice_upper(base, up, lean_deg=lean)
    anim.fix_arms(base)
    mocap.fix_floor(D['arm'], base, every=3)
    T = base.T; Pp = target_fk(T, base.M, base.hips)
    info = dict(hips=Pp[:, T.map['Hips']].mean(0), lw=Pp[:, T.map['LeftHand']].mean(0), rw=Pp[:, T.map['RightHand']].mean(0))
    return base, info


def build(D, screen_img=None, up_clip='typing_laptop', up_start=1.0, dur=6.0, start_frame=1):
    """furnish the room around seated Donald. D = load_char('donald'). Returns dict of objects."""
    screen_img = screen_img or SCR + 'desktop.png'
    desk_back = WALL_Y + 0.01
    desk_depth = 0.70
    desk_front = desk_back + desk_depth
    # 1) seat Donald; shift so his wrists hover over the keyboard just behind the desk front
    y_guess = desk_front + 0.45
    res, info = seat(D, (DX, y_guess), up_clip, up_start, dur, start_frame)
    wy = (info['lw'][1] + info['rw'][1]) / 2
    shift = (desk_front - 0.16) - wy
    res, info = seat(D, (DX, y_guess + shift), up_clip, up_start, dur, start_frame)
    wz = (info['lw'][2] + info['rw'][2]) / 2
    desk_top = wz - 0.045
    # 2) desk (Poly Haven metal office desk): 2.0 x 0.95 x 0.787 at scale 1
    desk = P.computer_desk('desk', (DX + 0.1, desk_back + desk_depth / 2, FLOOR), 1.4, desk_depth, desk_top - FLOOR, math.pi)
    # 3) chair under him
    chair, seat_top = sets.place_chair_under(D, res, 0.0, 'chair')
    # 4) computer
    mon = P.monitor('monitor', screen_img, loc=(DX, WALL_Y + 0.14, desk_top), rot_z=math.pi, size=0.60, lift=0.20)
    kb = P.keyboard('keyboard', loc=(DX + 0.02, desk_front - 0.21, desk_top), rot_z=math.pi)
    ms = P.mouse('mouse', loc=(DX - 0.33, desk_front - 0.2, desk_top), rot_z=math.pi)
    cam_ = P.webcam('webcam', loc=(DX, WALL_Y + 0.14 - 0.035, desk_top + mon['top']), rot_z=math.pi)
    pad = P.rbox('mousepad', (0.26, 0.22, 0.003), 0.002, material=P.mat('pad', (0.05, 0.06, 0.08), 0.9),
                 loc=(DX - 0.33, desk_front - 0.2, desk_top + 0.0015))
    ms.location.z = desk_top + 0.003
    # 5) dressing: plant in the corner, mug, notepads, a framed picture (no text), armchair + lamp from the living-room model
    plant, _ = P.ph_model('potted_plant_02', 'plant', (ROOM['x1'] - 0.45, WALL_Y + 0.45, FLOOR), 0.6, 1.0)
    notes, _ = P.ph_model('office_notepads', 'notes', (DX + 0.62, desk_back + 0.35, desk_top), 0.3, 0.45)
    art = P.rbox('art_frame', (0.9, 0.03, 0.6), 0.008, material=P.mat('frame_dark', (0.05, 0.04, 0.03), 0.5),
                 loc=(DX - 1.35, WALL_Y + 0.015, 1.55))
    _art_canvas(art)
    return dict(res=res, info=info, desk=desk, chair=chair, monitor=mon, keyboard=kb, mouse=ms, webcam=cam_,
                desk_top=desk_top, seat_top=seat_top, plant=plant)


def _art_canvas(frame):
    """a painted landscape (made here, no text) inside the frame"""
    from PIL import Image, ImageDraw, ImageFilter
    p = sets.B + 'tex/art_landscape.png'
    W, H = 900, 600
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line((0, y, W, y), fill=(int(250 - 90 * t), int(190 - 60 * t), int(120 + 60 * t)))
    d.ellipse((560, 120, 700, 260), fill=(255, 235, 190))
    d.polygon([(0, 420), (200, 260), (380, 400), (560, 230), (900, 430), (900, 600), (0, 600)], fill=(70, 80, 110))
    d.polygon([(0, 500), (300, 420), (650, 480), (900, 450), (900, 600), (0, 600)], fill=(40, 60, 55))
    im = im.filter(ImageFilter.GaussianBlur(1.5)); im.save(p)
    m = P.mat('art_canvas', (1, 1, 1), 0.7, img=p)
    import bmesh
    me = bpy.data.meshes.new('canvas'); bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in [(-0.4, 0, -0.25), (0.4, 0, -0.25), (0.4, 0, 0.25), (-0.4, 0, 0.25)]]
    f = bm.faces.new(vs); uvl = bm.loops.layers.uv.new()
    for l, uv in zip(f.loops, [(1, 0), (0, 0), (0, 1), (1, 1)]): l[uvl].uv = uv
    bm.to_mesh(me); bm.free()
    o = P._obj('art_canvas', me); o.location = frame.location + Vector((0, 0.017, 0)); me.materials.append(m)
    return o

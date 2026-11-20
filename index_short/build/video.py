"""Index-fund Short - main scene. Builds the racetrack world, the 500-horse
pack, the characters (mocap) and the camera, then renders a frame range.

    python -I video.py <out_dir> <first> <last> <res_x> <res_y> <samples>
"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import lib
from lib import mocap

OUT, F0, F1, RX, RY, SAMPLES = sys.argv[-6], int(sys.argv[-5]), int(sys.argv[-4]), int(sys.argv[-3]), int(sys.argv[-2]), int(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
FPS = lib.FPS
END = 864                                   # 28.8 s
T = lambda s: int(round(s * FPS)) + 1       # seconds -> frame
WORDS = json.load(open(os.path.join(lib.ROOT, 'words.json')))

# ------------------------------------------------------------------ world
scn = lib.clear(); scn.frame_start, scn.frame_end = 1, END
lib.sky(); lib.setup_render('CYCLES', (RX, RY), SAMPLES)
setc = lib.racetrack()
stand = lib.grandstand(x0=0, length=120)
APRON_Y, APRON_Z = stand['apron_y'], stand['apron_z']
FINISH_X = 60.0
lib.finish_line(FINISH_X)
board, board_txt = lib.scoreboard((FINISH_X - 15, 2 * lib.TRACK['radius'] + 30, 0))
lib.starting_gate(-115)

# ------------------------------------------------------------------ the pack
masters, table = lib.build_masters(12, (1, END))
SPEED = table[1] * lib.HORSE_SCALE * lib.STRIDES_PER_S
CROSS_T = 4.85                               # leaders cross the finish line ("frustrated" beat)
front_x0 = FINISH_X + 1.6 - SPEED * (T(CROSS_T) - 1) / FPS
pack = lib.build_pack(masters, table, lanes=20, rows=25, front_x0=front_x0, frame0=1, frames=(1, END), lane_w=2.05)
PACK_EDGE = -20 * 2.05 / 2          # near-side edge of the pack (y)
print('horse speed m/s', round(SPEED, 2), 'pack front at f1', round(front_x0, 1))


def front_x(f):
    return front_x0 + SPEED * (f - 1) / FPS


# ------------------------------------------------------------------ rich dudes at the rail
RAIL_Y = -(lib.TRACK['width'] / 2 + 0.6)
DUDE_Y = RAIL_Y - 1.1
dudes = {}
# (x, heading [deg; 180 = facing the track], mocap items)
PLAN = {
    0: (24.0, 195, [('point', 3.4, 7.2, 0.3)]),                                      # red, cigar: points
    1: (26.2, 165, [('quarrel', 1.4, 7.0, 0.3)]),                                    # green beard: arms out arguing
    2: (28.6, 190, [('argue', 0.5, 4.2, 0.3), ('look_at_device', 1.6, 6.0, 0.5)]),   # bald: argues, then checks ticket
    3: (30.6, 170, [('argue', 4.0, 9.0, 0.3)]),                                      # purple: argues
}
for i, (x, hd, items) in PLAN.items():
    d = lib.rich_dude(i, at=(x, DUDE_Y, APRON_Z), heading=hd)
    seq = mocap.Sequence(FPS)
    for clip, a, b, bl in items:
        seq.add(clip, start=a, end=b, blend=bl)
    d['res'] = mocap.apply(d['arm'], seq, start_frame=1, heading=hd, floor_z=APRON_Z)
    dudes[i] = d
    print('dude', i, 'knee frames fixed', d['res'].info['knees_fixed'], 'floor lift cm', round(mocap.fix_floor(d['arm'], d['res'], every=2) * 100, 1))
lib.cigar(dudes[0])
for i, d in dudes.items():
    side = 'Left' if i == 0 else 'Right'                  # red points with the right hand
    t = lib.ticket(f'Ticket{i}', f'WIN #{(3, 7, 12, 5)[i]}')
    lib.in_hand(d, t, side, frame=1)

# bald dude: after reading the ticket he looks up at the scoreboard, then his head drops
d2 = dudes[2]
mocap.nod(d2['arm'], d2['res'], T(5.75), count=1, deg=-22, cycle=0.9)     # look up (negative = chin up)
mocap.nod(d2['arm'], d2['res'], T(6.3), count=1, deg=26, cycle=1.6)       # head drops

# ------------------------------------------------------------------ camera
cam = lib.camera('Cam', 24)


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def lerp(a, b, u):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u


SHOTS = []      # (first_frame, last_frame, fn(f) -> (pos, target, lens))


def shot(a, b):
    def deco(fn):
        SHOTS.append((T(a), T(b) - 1, fn)); return fn
    return deco


@shot(0.0, 1.5)        # A1: flying fast & low beside the pack, passing horses
def a1(f):
    u = (f - 1) / (T(1.5) - 1)
    fx = front_x(f)
    x = fx - 34 + 30 * u                              # overtakes ~30 m of pack in 1.5 s
    pos = (x, PACK_EDGE - 1.6, 1.35 + 0.25 * math.sin(u * 3))
    tgt = (x + 9, PACK_EDGE + 7, 1.1)
    return pos, tgt, 20


@shot(1.5, 2.9)        # A2: fast rise up and over the pack to the aerial
def a2(f):
    u = ease_out((f - T(1.5)) / (T(2.9) - T(1.5)))
    fx = front_x(f)
    p0 = (fx - 4, PACK_EDGE - 1.6, 1.6)
    p1 = (fx + 30, -38, 62)
    pos = lerp(p0, p1, u)
    tgt = lerp((fx + 8, -10, 1.2), (fx - 45, 2, 0), u)
    return pos, tgt, 20 + 2 * u


@shot(2.9, 4.4)        # A3: swoop down to the grandstand - rich dudes at the rail
def a3(f):
    u = ease((f - T(2.9)) / (T(4.4) - T(2.9)))
    pos = lerp((44, 2, 17), (32.6, DUDE_Y + 0.8, 1.75), u)
    tgt = lerp((26, -16, 2.0), (26.8, DUDE_Y + 0.9, 1.45), u)
    return pos, tgt, 24 + 4 * u


@shot(4.4, 5.3)        # B1: low at the finish line - horses flash across (fast pan following them)
def b1(f):
    u = ease((f - T(4.4)) / (T(5.3) - T(4.4)))
    pos = np.array([FINISH_X + 3.0, RAIL_Y - 0.4, 1.75])
    th = math.radians(-40 + 60 * u)
    return pos, pos + np.array([12 * math.sin(th), 12 * math.cos(th), -0.4]), 18


@shot(5.3, 6.4)        # B2: bald dude reads his ticket - slow push toward face & ticket
def b2(f):
    u = ease((f - T(5.3)) / (T(6.4) - T(5.3)))
    d = dudes[2]
    hd = d['arm'].matrix_world @ d['arm'].pose.bones[lib.bone_name(d['arm'], 'Head')].head
    head = np.array(hd)
    pos = np.array([28.6 + 1.2, DUDE_Y + 2.6 - 0.9 * u, 1.75])
    return pos, head - np.array([0, 0, 0.25 - 0.1 * u]), 40 + 10 * u


def camera_keys(first, last):
    for f in range(first, last + 1):
        for a, b, fn in SHOTS:
            if a <= f <= b:
                scn.frame_set(f)
                pos, tgt, lens = fn(f)
                lib.look(cam, pos, tgt, lens)
                cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
                cam.data.keyframe_insert('lens', frame=f)
                break
    for ad in (cam.animation_data, cam.data.animation_data):
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
    # euler continuity
    fcs = [fc for fc in cam.animation_data.action.fcurves if fc.data_path == 'rotation_euler']
    for fc in fcs:
        pts = fc.keyframe_points
        for k in range(1, len(pts)):
            d = pts[k].co[1] - pts[k - 1].co[1]
            if abs(d) > math.pi:
                pts[k].co[1] -= 2 * math.pi * round(d / (2 * math.pi))


camera_keys(F0, F1)

# ------------------------------------------------------------------ checks + render
if os.environ.get('CHECK'):
    for i, d in dudes.items():
        print('dude', i); mocap.check(d['arm'], d['res'], every=3)
if os.environ.get('SAVE_BLEND'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'scene.blend'))
times = []
for f in range(F0, F1 + 1):
    t0 = time.time()
    scn.frame_set(f)
    scn.render.filepath = os.path.join(OUT, f'f{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    times.append(time.time() - t0)
    print(f'frame {f} {times[-1]:.1f}s', flush=True)
print('RENDER TOTAL', round(sum(times), 1), 's', 'avg', round(np.mean(times), 2))

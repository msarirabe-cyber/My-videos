"""Index-fund Short - main scene: the racetrack world, the horse packs, all
characters (mocap only), props, the camera for every shot, then renders a
frame range.

    python -I video.py <out_dir> <first> <last> <res_x> <res_y> <samples>
env: CHECK=1 runs the mocap checks, FRAMES=a,b,c renders only those frames
"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, Matrix
import lib
from lib import mocap

OUT, F0, F1, RX, RY, SAMPLES = sys.argv[-6], int(sys.argv[-5]), int(sys.argv[-4]), int(sys.argv[-3]), int(sys.argv[-2]), int(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
FPS = lib.FPS
END = 864                                   # 28.8 s
T = lambda s: int(round(s * FPS)) + 1       # seconds -> frame
FACE = os.path.join(lib.ROOT, 'build', 'tex', 'face_portrait.png')
REPORT = {}

# ================================================================== world
scn = lib.clear(); scn.frame_start, scn.frame_end = 1, END
lib.sky(); lib.setup_render('CYCLES', (RX, RY), SAMPLES)
lib.racetrack()
stand = lib.grandstand(x0=0, length=120)
APRON_Y, APRON_Z = stand['apron_y'], stand['apron_z']
W_TRACK = lib.TRACK['width']
FINISH_X = 60.0
lib.finish_line(FINISH_X)
board, board_txt = lib.scoreboard((FINISH_X - 15, 2 * lib.TRACK['radius'] + 30, 0))
GATE_X = -115.0
stalls = lib.starting_gate(GATE_X)
BOOTH = (-50.0, -30.4, 0.0)
booth = lib.betting_window(BOOTH)
RAIL_Y = -(W_TRACK / 2 + 0.6)
DUDE_Y = RAIL_Y - 1.1

# ================================================================== horses
LANES, LANE_W = 20, 2.05
PACK_EDGE = -LANES * LANE_W / 2
plain, table = lib.build_masters(12, (1, END), prefix='M')
tagged, _ = lib.build_masters(12, (1, END), face_img=FACE, prefix='T')
COMPANY = [('SODA CO', (0.80, 0.05, 0.10)), ('BURGER CO', (0.75, 0.15, 0.05)), ('CAR CO', (0.15, 0.15, 0.17)),
           ('BANK CO', (0.05, 0.35, 0.18)), ('TECH CO', (0.05, 0.22, 0.60)), ('OIL CO', (0.05, 0.05, 0.05)),
           ('SHOE CO', (0.45, 0.10, 0.55)), ('PHONE CO', (0.10, 0.45, 0.75)), ('TOY CO', (0.95, 0.50, 0.05)),
           ('AIR CO', (0.25, 0.55, 0.85))]
company, _ = lib.build_masters(10, (1, END), company=COMPANY, prefix='C')
SPEED = table[1] * lib.HORSE_SCALE * lib.STRIDES_PER_S


def pack_at(name, masters, cross_t, rows=25, lanes=LANES, seed=3, lane_y0=0.0):
    """pack whose leading row crosses the finish line at time cross_t"""
    fx0 = FINISH_X + 1.6 - SPEED * (T(cross_t) - 1) / FPS
    em = lib.build_pack(masters, table, lanes=lanes, rows=rows, front_x0=fx0, frame0=1, frames=(1, END),
                        lane_w=LANE_W, name=name, seed=seed, lane_y0=lane_y0)
    return em, (lambda f: fx0 + SPEED * (f - 1) / FPS)


packA, frontA = pack_at('PackA', plain, 4.85)                 # A + B: race, finish at "frustrated"
packD, frontD = pack_at('PackD', tagged, 13.55, seed=11)      # D: "whichever horse wins"
packG, frontG = pack_at('PackG', company, 25.0, rows=12, seed=5)   # G: company signs (front near x=-10 at 20 s)
packI, frontI = pack_at('PackI', plain, 27.6, seed=17)        # I: the whole race passes the smart guy
lib.show(packA, [(1, T(8.45))])
lib.show(packD, [(T(12.6), T(15.75))])
lib.show(packG, [(T(19.2), T(21.8))])
lib.show(packI, [(T(24.4), END)])
# single TECH CO horse for F
solo = bpy.data.objects.new('SoloTech', None); lib.link(solo)
solo.instance_type = 'COLLECTION'; solo.instance_collection = company[4]['coll']
d0 = lib.gallop_dist(np.arange(1, END + 1), company[4]['strip_start'], table)
for f in range(1, END + 1):
    solo.location = (-60 + d0[f - 1] - d0[T(17.4) - 1], -4.0, 0); solo.keyframe_insert('location', frame=f)
lib.show([solo], [(T(17.4), T(18.25))])

# the D winner: front row, middle lane of PackD
winner = min([e for e in packD if e.name.startswith('PackD_0_')], key=lambda e: abs(e.location.y))
W_MASTER = tagged[winner['master']]

# horses standing in the starting gate (C3), tags pop on one after another
stall_horses, stall_tags = [], []
coats = list(lib.COATS)
for i, (sx, sy) in enumerate(stalls):
    h = lib.standing_horse(f'SH{i}', coats[i % 5], (sx + 1.0, sy, 0), 90, offset_frames=i * 37)
    stall_horses.append(h)
for i, h in enumerate(stall_horses):
    tg = lib.horse_tags(h, FACE, f'SH{i}_tag', frame=T(11.4))
    for t in tg:
        lib.pop_scale(t, T(11.55) + i * 2, dur=5)
    stall_tags += tg
lib.show([h['root'] for h in stall_horses], [(T(11.3), T(12.7))])
# low fill sun from the track side so the stall fronts are not in shadow (C3 only)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(72), 0, math.radians(90)))
gate_fill = bpy.context.object; gate_fill.name = 'GateFill'; gate_fill.data.energy = 2.2
gate_fill.data.color = (1.0, 0.97, 0.92)
lib.show([gate_fill], [(T(11.4), T(12.6))])

# ================================================================== people
def apply(ch, items, at=None, heading=None, floor=APRON_Z, name=''):
    seq = mocap.Sequence(FPS)
    for it in items:
        clip, a, b, bl = it[:4]
        seq.add(clip, start=a, end=b, blend=bl, hold=(it[4] if len(it) > 4 else 0.0))
    res = mocap.apply(ch['arm'], seq, start_frame=1, at=at, heading=heading, floor_z=floor)
    lift = mocap.fix_floor(ch['arm'], res, every=2)
    ch['res'] = res
    REPORT[name] = dict(frames=res.frames[1], knees_fixed=res.info['knees_fixed'], floor_lift_cm=round(lift * 100, 1))
    return res


def idle(sec, start=1.0):
    return ('idle_standing', start, start + sec, 0.4)


# ---------------- rich dudes at the rail (A3, B2, B3, D2, I1)
dudes = {}
# dude 0 (red, cigar): points -> tears his ticket -> idle -> stares at the smart guy
d = lib.rich_dude(0, at=(24.0, DUDE_Y, APRON_Z), heading=195)
apply(d, [('point', 3.4, 9.6, 0.3), ('two_hand_work', 1.2, 2.6, 0.35), idle(9.0), idle(15.0, 1.5)], heading=195, name='RichA')
dudes[0] = d
# dude 1 (green beard): quarrels -> tears his ticket -> idle -> stares
d = lib.rich_dude(1, at=(26.2, DUDE_Y, APRON_Z), heading=165)
apply(d, [('quarrel', 1.4, 6.6, 0.3), ('two_hand_work', 1.6, 3.8, 0.35), idle(9.0), idle(15.0, 2.0)], heading=165, name='RichB')
dudes[1] = d
# dude 2 (bald): argues, reads ticket, looks up, head drops ... binoculars at the end
d = lib.rich_dude(2, at=(28.6, DUDE_Y, APRON_Z), heading=190)
apply(d, [('argue', 0.5, 4.2, 0.3), ('look_at_device', 1.6, 6.6, 0.5), idle(9.0), idle(8.2, 2.0),
          ('binoculars', 1.0, 6.0, 0.4)], heading=190, name='RichC')
dudes[2] = d
# dude 3 (purple): argues, then walks away frustrated along the apron
d = lib.rich_dude(3, at=(30.6, DUDE_Y, APRON_Z), heading=170)
seq3 = [('argue', 4.0, 10.4, 0.3)]
apply(d, seq3 + [('walk_frustrated_2', 2.0, 5.2, 0.45)], heading=170, name='RichD')
dudes[3] = d
# turn dude 3 to walk away from the rail (re-apply with a turn on the walk)
seq = mocap.Sequence(FPS).add('argue', 4.0, 10.4, 0.3).add('walk_frustrated_2', 2.0, 5.2, 0.45, turn=150)
dudes[3]['res'] = mocap.apply(dudes[3]['arm'], seq, start_frame=1, heading=170, floor_z=APRON_Z)
mocap.fix_floor(dudes[3]['arm'], dudes[3]['res'], every=2)
mocap.head_turn(dudes[3]['arm'], dudes[3]['res'], T(7.6), 22, shake=2)          # shakes his head

lib.cigar(dudes[0])
tickets = {}
for i, dd in dudes.items():
    side = 'Left' if i == 0 else 'Right'
    t = lib.ticket(f'Ticket{i}', f'WIN #{(3, 7, 12, 5)[i]}')
    lib.in_hand(dd, t, side, frame=1)
    tickets[i] = t
lib.show([tickets[2]], [(1, T(23.5))])     # put away before the binoculars come out (off screen)
d2 = dudes[2]
mocap.nod(d2['arm'], d2['res'], T(5.75), count=1, deg=-22, cycle=0.9)      # looks up at the scoreboard
mocap.nod(d2['arm'], d2['res'], T(6.3), count=1, deg=26, cycle=1.6)        # head drops
# they stare at the smart guy (D2): he stands to their right (+X)
for i, dg in ((0, -55), (1, -50), (2, -45)):
    mocap.head_turn(dudes[i]['arm'], dudes[i]['res'], T(14.45) + 3 * i, dg, ramp=0.3, hold=1.0)

# tear the tickets (B3): whole ticket until TEAR, two halves (one per hand) until TOSS, then they fall
TEAR, TOSS = T(6.75), T(7.05)
paper = lib.mat('Paper', (0.96, 0.94, 0.86), 0.7)
for i in (0, 1):
    dd = dudes[i]
    lib.show([tickets[i]], [(1, TEAR - 1)])
    halves = []
    for s in ('Left', 'Right'):
        h = lib.box(f'Half{i}{s}', (0.085, 0.08, 0.0012), (0, 0, 0), paper)
        lib.in_hand(dd, h, s, frame=TEAR)
        halves.append(h)
    lib.show(halves, [(TEAR, TOSS - 1)])
    # falling copies: ballistic from the hand to the paving, then resting
    scn.frame_set(TOSS)
    for k, h in enumerate(halves):
        fall = lib.box(f'Fall{i}{k}', (0.085, 0.08, 0.0012), (0, 0, 0), paper)
        p0 = np.array(h.matrix_world.translation)
        v = np.array([0.6 * (k - 0.5), 0.9, 1.2])
        tland = None
        for f in range(TOSS, END + 1):
            t = (f - TOSS) / FPS
            p = p0 + v * t + np.array([0, 0, -4.9 * t * t])
            if p[2] <= APRON_Z + 0.0006:
                if tland is None:
                    tland = p.copy(); tland[2] = APRON_Z + 0.0006
                p = tland
            fall.location = p
            fall.rotation_euler = (min(t, 0.5) * 3 * (1 if tland is None else 0) if tland is None else 0, 0, 1.3 * k + t * 2 if tland is None else 1.3 * k + 1)
            fall.keyframe_insert('location', frame=f); fall.keyframe_insert('rotation_euler', frame=f)
            if tland is not None and f > TOSS + 40:
                break
        lib.show([fall], [(TOSS, T(8.5))])

# ---------------- smart guy (3 placements, same look): booth (C), rail (D2/E), finish line (I2)
SG_BOOTH_AT = (BOOTH[0], BOOTH[1] + 3.4)
sg1 = lib.smart_guy(at=(SG_BOOTH_AT[0], SG_BOOTH_AT[1], 0), heading=0)
apply(sg1, [idle(8.2, 1.0), ('walk', 0.3, 1.6, 0.4), ('pay_handover', 4.0, 5.4, 0.35), ('buy_handover', 2.6, 3.4, 0.3),
            ('look_at_device', 1.8, 7.0, 0.4)], heading=0, name='SmartGuy_booth')
sg2 = lib.smart_guy(at=(33.6, DUDE_Y + 0.2, 0), heading=0)
apply(sg2, [('look_at_device', 1.8, 7.0, 0.4, 25.0)], heading=0, name='SmartGuy_rail')
mocap.nod(sg2['arm'], sg2['res'], T(14.55), count=2, deg=11, cycle=0.42)
sg3 = lib.smart_guy(at=(FINISH_X - 1.5, RAIL_Y - 1.6, 0), heading=0)
apply(sg3, [('look_at_device', 1.8, 7.0, 0.4, 25.0)], heading=0, name='SmartGuy_finish')
lib.show(char_objs := lib.char_objs(sg1), [(T(8.2), T(11.45))])
lib.show(lib.char_objs(sg2), [(T(14.4), T(17.45))])
lib.show(lib.char_objs(sg3), [(T(25.8), END)])

# clerk behind the window (C2) and the rich dude betting everything (F2)
clerk = lib.import_char('mr', 'Clerk', 1.76, (BOOTH[0], BOOTH[1] - 0.75, 0.1), 180)
lib.tint(lib.M(clerk, 'Topmat'), (0.85, 0.85, 0.82), contrast=0.5); lib.tint(lib.M(clerk, 'Bottommat'), (0.05, 0.12, 0.06))
for o in clerk['meshes']:
    if o.data.materials and o.data.materials[0].name.split(':')[-1] in ('Beardmat', 'Moustachemat', 'Eyewearmat'):
        o.hide_render = True
lib.tint(lib.M(clerk, 'Hairmat'), (0.35, 0.18, 0.08))
apply(clerk, [idle(10.0, 1.0), ('buy_handover', 1.4, 5.0, 0.4), idle(6.0, 2.0), ('buy_handover', 1.4, 5.0, 0.4), idle(8.0, 1.0)],
      heading=180, floor=0.1, name='Clerk')
richF = lib.rich_dude(0, at=(BOOTH[0] + 0.1, BOOTH[1] + 1.25, 0), heading=0)
richF['root'].name = 'RichA_booth'
apply(richF, [idle(9.0, 1.0), idle(8.8, 2.0), ('buy_handover', 1.4, 5.0, 0.4), idle(9.0, 2.0)], heading=0, name='RichA_booth')
lib.cigar(richF)
lib.show(lib.char_objs(richF), [(T(18.2), T(19.25))])

# ================================================================== props
scn.frame_set(1)
# C: money from the smart guy's hand slides across the counter
cash = lib.cash_bundle('SGcash')
lib.in_hand(sg1, cash, 'Right', frame=T(10.3))
lib.show([cash], [(T(9.8), T(10.5))])
cash2 = lib.cash_bundle('SGcashCounter')
COUNTER_Z = BOOTH[2] + 1.06 + 0.0125
for f, y in ((T(10.5), BOOTH[1] + 0.6), (T(10.9), BOOTH[1] + 0.05)):
    cash2.location = (BOOTH[0] + 0.05, y, COUNTER_Z); cash2.keyframe_insert('location', frame=f)
lib.show([cash2], [(T(10.5), T(11.45))])
# C2: HUGE stack - clerk holds it, then the smart guy (stack in both hands)
stack_c = lib.huge_stack('StackClerk')
lib.in_hand(clerk, stack_c, 'Right', frame=T(10.9), along=0.0)
lib.show([stack_c], [(T(10.3), T(11.05))])
stack_s = lib.huge_stack('StackSG')
lib.in_hand(sg1, stack_s, 'Right', frame=T(11.1))
lib.show([stack_s], [(T(11.05), T(11.45))])
# D2/E: stack (rail) -> gold INDEX FUND folder; I2: giant stack at the finish line
def hold_low(ch, ob, frame, down=0.08, out=0.07, scale=0.62):
    """smaller stack held lower and a bit out from the chest, so it stays clear
    of the face when the head bows"""
    scn.frame_set(frame); bpy.context.view_layer.update()
    arm = ch['arm']; W = arm.matrix_world
    L = np.array(W @ arm.pose.bones[lib.bone_name(arm, 'LeftArm')].head)
    R = np.array(W @ arm.pose.bones[lib.bone_name(arm, 'RightArm')].head)
    fwd = np.cross(L - R, [0, 0, 1.0]); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    loc, rot, sc = ob.matrix_world.decompose()
    ob.matrix_world = Matrix.LocRotScale(loc + Vector((*(fwd * out)[:2], -down)), rot, sc * scale)
    bpy.context.view_layer.update()


stack_r = lib.huge_stack('StackRail'); lib.in_hand(sg2, stack_r, 'Right', frame=T(14.4)); hold_low(sg2, stack_r, T(14.4))
folder = lib.gold_folder('IndexFolder'); folder.scale = (1.4, 1.4, 1.4)
lib.in_hand(sg2, folder, 'Right', frame=T(16.3))
lib.show([stack_r], [(T(14.4), T(16.3))]); lib.show([folder], [(T(16.3), T(17.45))])
lib.pop_scale(folder, T(16.3), dur=6)
stack_f = lib.huge_stack('StackFinish'); lib.in_hand(sg3, stack_f, 'Right', frame=T(26.0)); hold_low(sg3, stack_f, T(26.0))
# F2: cash pile pushed across the window by the red rich dude
pile = lib.cash_pile('CashPile', 15)
for f, y in ((T(18.2), BOOTH[1] + 0.55), (T(18.55), BOOTH[1] + 0.55), (T(19.0), BOOTH[1] + 0.0)):
    pile.location = (BOOTH[0] + 0.05, y, BOOTH[2] + 1.06); pile.keyframe_insert('location', frame=f)
lib.show([pile], [(T(18.2), T(19.25))])
# I1: binoculars in the bald dude's hands
bino = lib.binoculars('Bino')


def bino_to_eyes(ch, ob, t_from):
    """the retargeted binocular clip lifts the hands only to the mouth: move both
    wrists (arm IK, hands keep their rotation) so the binoculars sit in front of
    the eyes while they are raised; tubes point forward"""
    res = ch['res']; T_ = res.T; f0 = res.frames[0]
    P = mocap.target_fk(T_, res.M, res.hips)
    iH, iR, iL = T_.map['Head'], T_.map['RightHand'], T_.map['LeftHand']
    up = np.array([0, 0, 1.0])
    fwd = np.cross(P[:, T_.map['LeftArm']] - P[:, T_.map['RightArm']], up); fwd[:, 2] = 0
    fwd /= np.linalg.norm(fwd, axis=1)[:, None]
    eye = P[:, iH] + up * 0.10 + fwd * 0.09
    want = eye + fwd * 0.12
    d = np.linalg.norm(P[:, iR] - eye, axis=1)
    k_from = T(t_from) - f0
    w = np.clip((0.42 - d) / 0.15, 0, 1); w = w * w * (3 - 2 * w); w[:k_from] = 0
    kr = k_from + int(np.argmin(d[k_from:]))
    print('BINO raised at frame', f0 + kr, 'hand-eye', round(float(d[kr]), 3), 'w>0.5:', int((w > 0.5).sum()), 'frames')
    lib.in_hand(ch, ob, 'Right', frame=f0 + kr)
    bpy.context.view_layer.update()
    loc, _, sc = ob.matrix_world.decompose()
    ob.matrix_world = Matrix.LocRotScale(loc, Vector((0, 1, 0)).rotation_difference(Vector(fwd[kr])), sc)
    rel = res.M[kr, iR].T @ (np.array(loc) - P[kr, iR])
    cur = P[:, iR] + np.einsum('fij,j->fi', res.M[:, iR], rel)
    delta = (want - cur) * w[:, None]
    M = mocap.arm_ik(T_, res.M, res.hips, 'Right', P[:, iR] + delta, P=P)
    M = mocap.arm_ik(T_, M, res.hips, 'Left', P[:, iL] + delta)
    res.M = M
    mocap.write_action(T_, M, res.hips, f0, res.action.name)
    bpy.context.view_layer.update()


bino_to_eyes(dudes[2], bino, 23.8)
lib.show([bino], [(T(24.3), END)])
# G: pie chart assembling in the sky above the track
PIE_C = np.array([30.0, -4.0, 15.0])
pie = lib.pie_chart('Pie', 48, 6.5)
rnd = np.random.default_rng(3)
for k, p in enumerate(pie):
    p.rotation_euler = (math.radians(75), 0, math.radians(-12))
    tgt = PIE_C.copy()
    off = rnd.normal(0, 1, 3) * 22 + np.array([0, 0, 15])
    f_in = T(20.35) + int(k * 0.5)
    for f, pos in ((T(19.2), tgt + off), (f_in, tgt + off), (f_in + 8, tgt)):
        p.location = pos; p.keyframe_insert('location', frame=f)
lib.show(pie, [(T(20.3), T(21.8))])
# H: USA map rising from the infield, giant glowing 500, company icons
MAP_C = (0.0, lib.TRACK['radius'], 0.0)
usa, usa_edge, (mx, my) = lib.usa_map('USA', MAP_C, 150)
for o in (usa, usa_edge):
    lib.pop_scale(o, T(21.85), dur=14, overshoot=1.03)
five = lib.text('Big500', '500', 34, (MAP_C[0], MAP_C[1], 1.0), (0, 0, 0),
                lib.mat('Gold500', (1, 0.7, 0.2), 0.3, 1.0, emit=(1, 0.65, 0.12), emit_strength=6), extrude=1.5)
lib.pop_scale(five, T(22.06), dur=8)
icons = []
rnd = np.random.default_rng(9)
for k in range(26):
    lab, col = COMPANY[k % len(COMPANY)]
    ic = lib.company_icon(f'Icon{k}', lab, col, size=8)
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(28, 62)
    ic.location = (MAP_C[0] + r * math.cos(a) * 1.15, MAP_C[1] + r * math.sin(a) * 0.55, 1.2)
    lib.pop_scale(ic, T(22.4) + k, dur=6)
    icons.append(ic)
lib.show([usa, usa_edge, five] + icons, [(T(21.8), T(24.45))])

# ================================================================== camera
cam = lib.camera('Cam', 24)


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def ease_in(u):
    u = min(max(u, 0.0), 1.0)
    return u ** 3


def lerp(a, b, u):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u


def head_pos(ch):
    a = ch['arm']
    return np.array(a.matrix_world @ a.pose.bones[lib.bone_name(a, 'Head')].head)


def hips_pos(ch):
    a = ch['arm']
    return np.array(a.matrix_world @ a.pose.bones[lib.bone_name(a, 'Hips')].head)


SHOTS = []


def shot(a, b):
    def deco(fn):
        SHOTS.append((T(a), T(b) - 1, fn)); return fn
    return deco


@shot(0.0, 1.5)        # A1: flying fast & low beside the pack, passing horses
def a1(f):
    u = (f - 1) / (T(1.5) - 1)
    x = frontA(f) - 34 + 30 * u
    return (x, PACK_EDGE - 2.5, 1.4 + 0.25 * math.sin(u * 3)), (x + 9, PACK_EDGE + 6, 1.1), 20


@shot(1.5, 2.9)        # A2: fast rise up and over the pack to the aerial
def a2(f):
    u = ease_out((f - T(1.5)) / (T(2.9) - T(1.5)))
    fx = frontA(f)
    return lerp((fx - 4, PACK_EDGE - 2.5, 1.6), (fx + 30, -38, 62), u), lerp((fx + 8, -10, 1.2), (fx - 45, 2, 0), u), 20 + 2 * u


@shot(2.9, 4.4)        # A3: swoop down onto the rich dudes (they are in frame from the first frame)
def a3(f):
    u = ease((f - T(2.9)) / (T(4.4) - T(2.9)))
    return lerp((37.5, DUDE_Y + 6.5, 6.5), (32.6, DUDE_Y + 0.8, 1.75), u), lerp((27.0, DUDE_Y, 1.0), (26.8, DUDE_Y + 0.9, 1.45), u), 30


@shot(4.4, 5.3)        # B1: at the finish line - horses flash across (fast pan following them)
def b1(f):
    u = ease((f - T(4.4)) / (T(5.3) - T(4.4)))
    pos = np.array([FINISH_X + 3.0, RAIL_Y - 0.4, 1.75])
    th = math.radians(-40 + 60 * u)
    return pos, pos + np.array([12 * math.sin(th), 12 * math.cos(th), -0.4]), 18


@shot(5.3, 6.4)        # B2: bald dude reads his ticket - slow push toward face & ticket
def b2(f):
    u = ease((f - T(5.3)) / (T(6.4) - T(5.3)))
    pos = np.array([28.6 + 1.2, DUDE_Y + 2.6 - 0.9 * u, 1.75])
    return pos, head_pos(dudes[2]) - np.array([0, 0, 0.25 - 0.1 * u]), 40 + 10 * u


@shot(6.4, 7.25)       # B3: two dudes tear up their tickets - small orbit
def b3(f):
    u = ease((f - T(6.4)) / (T(7.25) - T(6.4)))
    c = np.array([25.1, DUDE_Y, 1.2])
    pos = c + np.array([lerp(4.2, 3.4, u), 2.35, 0.55])            # between the rail and the pack
    return pos, c + np.array([-0.4, -0.2, 0.1]), 38


@shot(7.25, 8.45)      # B4: purple dude walks away frustrated - tracking with him
def b4(f):
    u = (f - T(7.25)) / (T(8.45) - T(7.25))
    hp = hips_pos(dudes[3])
    return hp + np.array([2.6 - 0.6 * u, 2.4, 0.55]), hp + np.array([0, 0, 0.45]), 30


@shot(8.45, 10.3)      # C1: crane down onto the smart guy stepping up to the window
def c1(f):
    u = ease_out((f - T(8.45)) / (T(10.3) - T(8.45)))
    hp = hips_pos(sg1)
    return lerp(hp + np.array([2.8, 1.2, 4.5]), hp + np.array([2.3, 0.4, 0.75]), u), lerp(hp + np.array([-0.3, -0.7, 0]), hp + np.array([-0.4, -0.9, 0.4]), u), 28


@shot(10.3, 11.4)      # C2: over the counter - clerk hands him the huge stack (slow side push)
def c2(f):
    u = ease((f - T(10.3)) / (T(11.4) - T(10.3)))
    c = np.array([BOOTH[0], BOOTH[1] + 0.85, 1.35])
    return c + np.array([3.4 - 0.5 * u, 0.5, 0.35]), c, 24


@shot(11.4, 12.6)      # C3: the horses in the stalls get their gold tags - fast lateral dolly
def c3(f):
    u = ease((f - T(11.4)) / (T(12.6) - T(11.4)))
    y = lerp(-8.5, 7.5, u)
    return (GATE_X + 7.0, y - 1.6, 2.1), (GATE_X + 2.0, y, 1.6), 28


@shot(12.6, 14.45)     # D1: race finish, then whip to the winner's gold tag and ride along
def d1(f):
    whip = T(13.35)
    w = winner.matrix_world.translation
    tag = np.array(w) + W_MASTER['tag_offset']
    if f < whip:
        u = (f - T(12.6)) / (whip - T(12.6))
        pos = np.array([FINISH_X + 6, RAIL_Y - 0.5, 2.2])
        return pos, lerp((FINISH_X - 10, -6, 1.5), (FINISH_X - 3, -4, 1.5), u), 20
    u = ease_out((f - whip) / 9)
    near = tag + np.array([1.4, -2.0, 0.25])
    far = np.array([FINISH_X + 6, RAIL_Y - 0.5, 2.2])
    return lerp(far, near, u), lerp((FINISH_X + 2, -4, 1.5), tag, u), lerp(20, 45, u)


@shot(14.45, 15.7)     # D2: smart guy nods; the rich dudes stare at him - slow orbit
def d2(f):
    u = ease((f - T(14.45)) / (T(15.7) - T(14.45)))
    c = head_pos(sg2)
    off = lerp((2.9, -3.4, -0.05), (2.3, -3.0, -0.1), u)
    return c + off, c + np.array([-1.6, 1.2, -0.35]), 26


@shot(15.7, 17.45)     # E: fast pull back from the smart guy holding the stack -> INDEX FUND folder
def e1(f):
    u = ease_out((f - T(15.7)) / (T(17.45) - T(15.7)))
    c = hips_pos(sg2) + np.array([0, 0, 0.35])
    return c + lerp((0.15, -1.1, 0.15), (2.0, -6.5, 1.6), u), c + np.array([0, 0, 0.1 * (1 - u)]), 35


@shot(17.45, 18.25)    # F1: one TECH CO horse alone - low tracking alongside
def f1(f):
    p = np.array(solo.matrix_world.translation)
    return p + np.array([1.6, -4.2, 1.3]), p + np.array([0.3, 0, 1.25]), 30


@shot(18.25, 19.25)    # F2: red rich dude pushes all his cash across the window - rising shot
def f2(f):
    u = ease((f - T(18.25)) / (T(19.25) - T(18.25)))
    c = np.array([BOOTH[0], BOOTH[1] + 0.7, 1.2])
    return c + np.array([1.7, 1.6, -0.1 + 1.0 * u]), c + np.array([0, -0.2, -0.05]), 30


@shot(19.25, 21.8)     # G: fly fast along the company horses, then tilt up to the pie chart
def g1(f):
    u = (f - T(19.25)) / (T(21.8) - T(19.25))
    fx = frontG(f)
    x = fx - 40 + 32 * ease(u)
    up = ease((u - 0.45) / 0.55)
    pos = np.array([x, PACK_EDGE - 2.0, 1.6 + 6 * up])
    tgt = lerp((x + 9, PACK_EDGE + 6, 1.2), PIE_C, up)
    return pos, tgt, 22


@shot(21.8, 24.4)      # H: high aerial over the map of the USA - orbit + slow descent
def h1(f):
    u = ease((f - T(21.8)) / (T(24.4) - T(21.8)))
    a = math.radians(-20 + 35 * u)
    r = 150 - 20 * u
    c = np.array(MAP_C)
    return c + np.array([r * math.sin(a), -r * math.cos(a), 170 - 40 * u]), c, 30


@shot(24.4, 25.85)     # I1: bald dude squints through binoculars, confused - push in
def i1(f):
    u = ease((f - T(24.4)) / (T(25.85) - T(24.4)))
    h = head_pos(dudes[2])
    return h + lerp((2.4, 2.0, 0.1), (1.2, 1.1, 0.05), u), h + np.array([0, 0.25, -0.12]), 40


@shot(25.85, 28.81)    # I2: smart guy at the finish line, the whole race behind him - slow arc
def i2(f):
    u = (f - T(25.85)) / (T(28.81) - T(25.85))
    c = hips_pos(sg3) + np.array([0, 0, 0.55])
    a = math.radians(-30 + 40 * u)
    return c + np.array([3.4 * math.sin(a), -3.4 * math.cos(a), 0.35 + 0.3 * u]), c + np.array([0, 2.0, 0.25]), 28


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
    for fc in [fc for fc in cam.animation_data.action.fcurves if fc.data_path == 'rotation_euler']:
        pts = fc.keyframe_points
        for k in range(1, len(pts)):
            dd = pts[k].co[1] - pts[k - 1].co[1]
            if abs(dd) > math.pi:
                pts[k].co[1] -= 2 * math.pi * round(dd / (2 * math.pi))


FR = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else list(range(F0, F1 + 1))
camera_keys(min(FR), max(FR))

# ================================================================== checks + render
if os.environ.get('CHECK'):
    props = {'SmartGuy_booth': [booth['counter']], 'RichA_booth': [booth['counter']], 'Clerk': [booth['counter']]}
    for name, ch in [('RichA', dudes[0]), ('RichB', dudes[1]), ('RichC', dudes[2]), ('RichD', dudes[3]),
                     ('SmartGuy_booth', sg1), ('SmartGuy_rail', sg2), ('SmartGuy_finish', sg3), ('Clerk', clerk), ('RichA_booth', richF)]:
        print('CHECK', name, REPORT.get(name))
        rep = mocap.check(ch['arm'], ch['res'], obstacles=props.get(name, []), every=int(os.environ.get('CHECK_EVERY', 3)))
        REPORT[name] = dict(REPORT.get(name, {}), floor=len(rep['floor']), props={k: len(v) for k, v in rep['props'].items()},
                            self={k: v[:2] for k, v in rep['self'].items()}, joints={k: len(v) for k, v in rep['joints'].items()})
    json.dump(REPORT, open(os.path.join(OUT, 'check_report.json'), 'w'), indent=1, default=str)
if os.environ.get('SAVE_BLEND'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'scene.blend'))
times = []
for f in FR:
    t0 = time.time()
    scn.frame_set(f)
    scn.render.filepath = os.path.join(OUT, f'f{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    times.append(time.time() - t0)
    print(f'frame {f} {times[-1]:.1f}s', flush=True)
print('RENDER TOTAL', round(sum(times), 1), 's', 'avg', round(float(np.mean(times)), 2))

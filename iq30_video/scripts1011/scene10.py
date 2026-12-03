"""iq30 scene 10 "2 PM - MONEY" (voice scene10_money_voice.mp3, 15.30 s). HARD CUTS between shots.
usage: python scene10.py -- OUT SHOT F0 F1 [MODE] [STEP]
1 (0.00-2.60) FOCUS the shoppers who can't count. Camera just inside the doors, pushing in. Three shoppers in the
  front aisle (palm_pilot clip = both hands in front of the chest, looking down at them): yellow counts on his
  fingers (index on the open other hand), blue stares at his open hands, dark stares at a can in his hand.
2 (2.60-6.90) FOCUS the money. Counter of register A. The customer (gum on the counter in front of him) hands ONE
  plain bill across (buy_handover reach) ~3.6, the cashier takes it (set_glass reach) on "ten", lays it on the fat
  stack in his other hand and thumbs it (two_hand_work), then hands the whole huge stack back (set_glass reach)
  on "hundred" 5.7; the customer takes it, looks down at it in his hands (palm_pilot) with a jaw-drop grin.
  Camera: high side view across the counter, slow sideways drift that ends on the customer's face.
  (Gum scan simplified: the gum lies on the counter, scanner beep at 2.9 s - no clip for a scan + a 2-hand count.)
3 (6.90-10.80) FOCUS the payments. Line at register A (queue along the counter end): payer 1 hands a fistful of
  leaves on "leaves" 8.0 (cashier takes them, set_glass; tosses them into his open drawer), payer 2 holds out a fan
  of plain play bills on "monopoly money" 8.8 (pay_handover reach), payer 3 lifts a toilet roll high on "toilet
  paper" 9.6-10.2 (pass_object). Camera starts close on the leaves hand-off and pulls back to reveal the line.
4a (10.80-12.70) FOCUS cashier A accepting: the roll in his left hand held over the register (scan beep 11.2,
  set_glass), then a thumbs-up toward the customer (point clip + thumb pose), nod, big grin. Slow push-in.
4b (12.70-15.30) FOCUS cashier B: pushes a toilet roll down into his overflowing drawer of leaves with both hands
  (two_hand_work), pleased smile. Slow sideways drift that creeps in to the last frame (voice ends 14.34)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s10lib import *
import s10lib
STORE_FLOOR = 0.03                     # the store's floor top (raycast), not z = 0
_Actor = Actor
def Actor(*a, **k):
    if len(a) < 6: k.setdefault('floor_z', STORE_FLOOR)
    return _Actor(*a, **k)
def clear_counter(ac, side, zmin=1.17, xmax=5.74):
    """cashier A: while a hand is over counter A or its open drawer (x < xmax) its wrist stays >= zmin (fingertips clear the top + register lip)."""
    W = np.array([ac.wrist(side, f) for f in range(ac.f0, ac.f0 + len(ac.res.M))])
    over = mocap.smooth((W[:, 0] < xmax).astype(float)[:, None], 2.0)[:, 0]
    lift = np.maximum(0, zmin - W[:, 2]) * np.clip(over * 1.5, 0, 1); W[:, 2] += mocap.smooth(lift[:, None], 1.5)[:, 0]
    ac.reach(side, ac.f0, ac.f0 + len(W) - 1, W, None, None, 1)
args = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
A0, A1 = shot_range(SHOTS10, SHOT, '4b'); NF = A1 - A0 + 1
sc = new_scene(A0, A1)
setm, lanes = build_store(); light_store()
def _flatten_mat():
    # the 1.8 cm mat in front of counter A (x 4.42-4.668) would put the customers' toes into its step; flatten it to 1 mm
    st = bpy.data.objects.get('STORE'); W = st.matrix_world; Wi = W.inverted()
    for v in st.data.vertices:
        p = W @ v.co
        if 0.040 < p.z < 0.056 and 4.38 < p.x < 4.70 and -0.62 < p.y < 1.2:
            p.z = STORE_FLOOR + 0.001; v.co = Wi @ p
    st.data.update()
_flatten_mat()
others, chars = [], []
OPEN = (0, 0, -1)

if SHOT == '1':
    # front aisle between shelf row 2 (y -1.48) and the doors (y -4.2); spaced > 1 m apart, each by the shelves
    yel = Actor('shopper_yellow', [dict(clip='palm_pilot', start=1.75, end=1.75 + NF / FPS + 0.1)], A0, (-2.2, -2.0), 30)
    blu = Actor('shopper_blue', [dict(clip='palm_pilot', start=2.4, end=2.4 + NF / FPS + 0.1)], A0, (-1.0, -2.12), -10)
    drk = Actor('shopper_dark', [dict(clip='palm_pilot', start=3.1, end=3.1 + NF / FPS + 0.1)], A0, (0.25, -1.98), -35)
    # open hands, palms up, fingers forward (blue stares at them; yellow's left hand is the one he counts on)
    def fwd(ac, deg):
        h = math.radians(ac_head[ac]); return (math.sin(h) * math.cos(math.radians(deg)), -math.cos(h) * math.cos(math.radians(deg)), math.sin(math.radians(deg)))
    ac_head = {yel: 30, blu: -10, drk: -35}
    for side in ('Left', 'Right'): blu.orient(side, A0, A1, fwd(blu, 10), (0, 0, 1.0), 1)
    yel.orient('Left', A0, A1, fwd(yel, 25), (0, 0, 1.0), 1)
    for ac, seed in ((yel, 3), (blu, 4), (drk, 5)):
        ac.nod(A0 + 10 + seed * 3, 1, 5, 0.7); ac.solve()
    # yellow counts: right index straight (others curled), left hand open; taps move with the clip's right hand
    for f in range(A0, A1 + 1, 4):
        finger_pose(yel.a, 'Right', f, {'Index': 0, 'Middle': 85, 'Ring': 90, 'Pinky': 90, 'Thumb': 40})
        k = ((f - A0) // 12) % 4                    # one more finger folded every half second: counting
        finger_pose(yel.a, 'Left', f, {'Index': 80 if k > 0 else 5, 'Middle': 80 if k > 1 else 5, 'Ring': 80 if k > 2 else 5, 'Pinky': 5, 'Thumb': 10})
        finger_pose(blu.a, 'Right', f, {'Index': 15, 'Middle': 18, 'Ring': 20, 'Pinky': 22, 'Thumb': 8})
        finger_pose(blu.a, 'Left', f, {'Index': 15, 'Middle': 18, 'Ring': 20, 'Pinky': 22, 'Thumb': 8})
    # dark: a soda can in his right hand
    can, cp = P.make_can('CAN')
    attach(can, drk.a, 'Right', A0, in_hand(drk.a, 'Right', A0, (0.0, 0.085, -0.04), 0, 90)); others += cp
    grip34.autogrip(drk.a, 'Right', cp, list(range(A0, A1 + 1, 3)) + [A1])
    seat(can, cp, drk.a, 'Right', A0, A1, target=0.0006, sigma=0.5, passes=6)
    set_qa(grips=[[drk.a.name, 'Right', [o.name for o in cp], A0, A1]], contacts=[[drk.a.name, o.name] for o in cp])
    for ac, fc, seed in ((yel, 'scared', 3), (blu, 'scared', 4), (drk, 'shocked', 5)):
        faces.key(ac.ms, A0, fc); faces.blinks(ac.ms, A0, A1, FPS, base=fc, seed=seed); chars += ac.ms + ac.ex
    mid = Vector((-0.95, -2.3, 1.25))
    def camfn(f, u):
        e = ease_out(u)
        pos = Vector((-0.8, -3.95, 1.64)).lerp(Vector((-0.95, -3.62, 1.58)), e)
        return pos, mid.lerp(Vector((-1.0, -2.0, 1.25)), e), 17 + 3 * e
    make_cam(camfn, A0, A1)

def drawer_open(k, f_open, d):
    dr = lanes[k][2]; x0 = dr.location.x
    key_obj(dr, max(A0, f_open - 1) if f_open > A0 else A0, (x0 + (0 if f_open > A0 else d), dr.location.y, dr.location.z))
    if f_open > A0: key_obj(dr, f_open + 5, (x0 + d, dr.location.y, dr.location.z))
    return Vector(((DRAWER_BOX[0][0] + DRAWER_BOX[0][1]) / 2 + d + (LANE_SHIFT if k == 'B' else 0), (DRAWER_BOX[1][0] + DRAWER_BOX[1][1]) / 2, COUNTER_Z + 0.006))

if SHOT == '2':
    MEET = Vector((5.215, 0.12, 1.31))               # above the low candy shelf, just past the register's end
    cust = Actor('gum_customer', [dict(clip='buy_handover', start=2.0, end=3.4),
                                  dict(clip='buy_handover', start=1.4, end=2.85, blend=0.35),
                                  dict(clip='buy_handover', start=2.85, end=3.35, blend=0.3),
                                  dict(clip='palm_pilot', start=1.9, end=4.2, blend=0.4)], A0, (4.45, 0.15), 90)
    cash = Actor('cashier_a', [dict(clip='set_glass', start=1.03, end=2.95),
                               dict(clip='two_hand_work', start=1.6, end=2.4, blend=0.35),
                               dict(clip='set_glass', start=3.95, end=6.3, blend=0.35)], A0, (5.84, 0.03), -90)
    # hand-off frames = where the two right wrists come closest in each reach
    def closest(lo, hi):
        d = [((cust.wrist('Right', f) - cash.wrist('Right', f)) ** 2).sum() for f in range(lo, hi)]
        return lo + int(np.argmin(d))
    S1 = closest(fr(3.3), fr(4.0)); S4 = closest(fr(5.4), fr(6.2)); print('HANDOFFS', S1, S4)
    u = np.array([1.0, 0, 0])                         # customer -> cashier
    for s, k in ((S1, 1), (S4, 4)):
        cust.reach('Right', s - 3, s + 3, np.array(MEET) - u * 0.155 + np.array([0, 0.0, -0.02]), u, (0, 0, -1), 7)
        cash.reach('Right', s - 3, s + 3, np.array(MEET) + u * 0.155 + np.array([0, 0.0, 0.0]), -u, (0, 0, -1), 7)
    clear_counter(cash, 'Left')     # the brick hand never dips into the counter
    DRB = drawer_open('A', A0, 0.17)                 # the change only comes out of the till AFTER he has been paid
    PK = S1 + 8
    cash.reach('Left', PK - 8, PK + 1, np.array(DRB + Vector((0.0, 0.0, 0.085))), (-1.0, 0, 0), (0, 0, -1.0), 6)
    cust.solve(); cash.solve()
    # inside the cashier's hands: the bill goes onto the stack (S2), the stack moves left -> right hand (S3)
    def near(lo, hi):
        d = [((cash.wrist('Right', f) - cash.wrist('Left', f)) ** 2).sum() for f in range(lo, hi)]
        return lo + int(np.argmin(d))
    S2 = near(PK + 4, PK + 18); S3 = near(S2 + 6, S4 - 6); print('IN-HAND', S2, S3)
    GREEN = (0.45, 0.68, 0.42)
    bill_c = P.make_bill('BILL_C', GREEN); bill_k = P.make_bill('BILL_K', GREEN)
    attach(bill_c, cust.a, 'Right', A0, in_hand(cust.a, 'Right', A0, (0.0, 0.155, -0.012)))
    grip34.autogrip(cust.a, 'Right', [bill_c], list(range(A0, S1, 3)) + [S1 - 1])
    seat(bill_c, [bill_c], cust.a, 'Right', A0, S1, sigma=0.5, passes=6)     # seated up to the hand-off frame, THEN copied
    sc.frame_set(S1); bpy.context.view_layer.update(); Wb = bill_c.matrix_world.copy()
    attach(bill_k, cash.a, 'Right', S1, Wb)
    show([bill_c], A0, S1); show([bill_k], S1, S2)
    stk = [P.make_stack('STACK_%d' % i, 700, GREEN)[0] for i in range(3)]     # a HUGE brick of bills (~7 cm)
    stk_d = P.make_stack('STACK_D', 700, GREEN)[0]                              # lies in the open till until he picks it up
    sc.frame_set(PK); bpy.context.view_layer.update()
    Wh = in_hand(cash.a, 'Left', PK, (0.0, 0.10, -0.012), 90, 180); rz = Wh.to_euler('XYZ').z
    stk_d.location = DRB + Vector((0, 0, 0.004)); stk_d.rotation_euler = (0, 0, rz); bpy.context.view_layer.update()
    Wd = stk_d.matrix_world.copy()
    take(stk[0], cash.a, 'Left', PK, Wd, (0.0, 0.10, -0.012), 90, 180)
    sc.frame_set(S3); bpy.context.view_layer.update(); W3 = stk[0].matrix_world.copy()
    attach(stk[1], cash.a, 'Right', S3, W3)
    sc.frame_set(S4); bpy.context.view_layer.update(); W4 = stk[1].matrix_world.copy()
    attach(stk[2], cust.a, 'Right', S4, W4)
    show([stk_d], A0, PK); show([stk[0]], PK, S3); show([stk[1]], S3, S4); show([stk[2]], S4)
    gum, gp = P.make_gum('GUM'); gum.location = (4.93, 0.16, COUNTER_Z); gum.rotation_euler.z = math.radians(75); gum.scale = (2.0, 2.0, 2.0)
    others += [bill_c, bill_k, stk_d] + stk + gp
    # fingers round what each hand holds
    grip34.autogrip(cust.a, 'Right', [stk[2]], list(range(S4, A1 + 1, 3)) + [A1])
    grip34.autogrip(cash.a, 'Right', [bill_k], list(range(S1, S2, 2)) + [S2 - 1])
    grip34.autogrip(cash.a, 'Right', [stk[1]], list(range(S3, S4, 2)) + [S4 - 1])
    grip34.autogrip(cash.a, 'Left', [stk[0]], list(range(PK, S3, 2)) + [S3 - 1])
    for f in (S2 + 2, S3 - 3):
        finger_pose(cash.a, 'Right', f, {'Index': 25, 'Middle': 28, 'Ring': 32, 'Pinky': 35, 'Thumb': 10})
    finger_pose(cash.a, 'Left', PK - 6, {'Index': 8, 'Middle': 8, 'Ring': 10, 'Pinky': 12, 'Thumb': 5})   # opens over the till
    for f in (S3 + 2, A1):
        finger_pose(cash.a, 'Left', f, {'Index': 25, 'Middle': 28, 'Ring': 32, 'Pinky': 35, 'Thumb': 10})
    for f in (S1 + 3, S4 - 6):
        finger_pose(cust.a, 'Right', f, {'Index': 25, 'Middle': 28, 'Ring': 32, 'Pinky': 35, 'Thumb': 10})
    seat(bill_k, [bill_k], cash.a, 'Right', S1, S2 - 1, fade=(2, 2))
    seat(stk[0], [stk[0]], cash.a, 'Left', PK, S3 - 1, fade=(3, 2)); seat(stk[1], [stk[1]], cash.a, 'Right', S3, S4 - 1, fade=(2, 2))
    seat(stk[2], [stk[2]], cust.a, 'Right', S4, A1, fade=(2, 0))
    set_qa(grips=[[cust.a.name, 'Right', ['BILL_C'], A0, S1 - 1], [cash.a.name, 'Right', ['BILL_K'], S1, S2 - 1],
                  [cash.a.name, 'Left', [stk[0].name], PK, S3 - 1], [cash.a.name, 'Right', [stk[1].name], S3, S4 - 1],
                  [cust.a.name, 'Right', [stk[2].name], S4, A1]],
           contacts=[[a.name, o] for a in (cust.a, cash.a) for o in ['BILL_C', 'BILL_K', 'GUM', 'STACK_D'] + [s.name for s in stk]])
    set_near([[cust.a.name, cash.a.name, S1 - 8, S1 + 8], [cust.a.name, cash.a.name, S4 - 8, S4 + 8]])   # hand-offs across the counter
    faces.key(cust.ms, A0, 'neutral'); faces.blinks(cust.ms, A0, S4 - 4, FPS, seed=6)
    faces.key(cust.ms, S4 + 4, 'shocked'); faces.key(cust.ms, S4 + 14, 'shocked'); faces.key(cust.ms, S4 + 22, 'smile')   # jaw drops, then a happy smile
    faces.key(cash.ms, A0, 'smile'); faces.blinks(cash.ms, A0, A1, FPS, base='smile', seed=7)
    chars += cust.ms + cust.ex + cash.ms + cash.ex
    custhead = lambda f: cust.P()[f - A0, cust.res.T.map['Head']]
    def camfn(f, uu):
        e = ease(uu)
        pos = Vector((5.0 + 0.3 * e, -1.28 + 0.2 * e, 1.8 - 0.06 * e)); look = MEET + Vector((0, 0, -0.07)); lens = 27 + 3 * e
        w = ease((f - (S4 - 2)) / 20.0)
        if w > 0:
            hd = Vector(custhead(min(f, A1)))
            pos = pos.lerp(Vector((5.45, -0.55, 1.66)), w); look = look.lerp(Vector((hd.x + 0.14, hd.y, hd.z - 0.16)), w); lens = lens + 2 * w   # whole head + the brick in frame
        return pos, look, lens
    make_cam(camfn, A0, A1)

GREEN = (0.45, 0.68, 0.42)
if SHOT == '3':
    MEET = Vector((5.17, 0.12, 1.30))   # payer's arm reaches ~5.05 from the mat; the leaves bridge the rest
    p1 = Actor('payer_leaves', [dict(clip='buy_handover', start=1.85, end=3.4), dict(clip='buy_handover', start=4.4, end=6.0, blend=0.4),
                                dict(clip='idle_standing', start=0.5, end=2.1, blend=0.4)], A0, (4.45, 0.15), 90, floor_z=STORE_FLOOR + 0.002)   # his left sole sat 2 mm low
    p2 = Actor('payer_bills', [dict(clip='pay_handover', start=3.05, end=7.2)], A0, (4.42, -0.47), 90)    # at the counter beside payer 1
    p3 = Actor('payer_roll', [dict(clip='idle_standing', start=0.6, end=3.0), dict(clip='pass_object', start=0.1, end=2.3, blend=0.4)], A0, (4.18, -1.22), 115)    # next in line, behind payer 2
    cash = Actor('cashier_a', [dict(clip='set_glass', start=0.85, end=4.9)], A0, (5.81, 0.03), -90)
    cb = Actor('cashier_b', [dict(clip='idle_standing', start=0.0, end=4.2)], A0, (3.66, -0.24), -90)
    cb.nod(A0 + 30, 1, 4, 0.8)
    def closest(lo, hi):
        d = [((p1.wrist('Right', f) - cash.wrist('Right', f)) ** 2).sum() for f in range(lo, hi)]
        return lo + int(np.argmin(d))
    S1 = closest(fr(7.6), fr(8.3)); print('HANDOFF', S1)
    u = np.array([1.0, 0, 0])
    MEET2 = Vector((5.08, -0.36, 1.30))             # the fan: payer 2's right hand -> the cashier's LEFT hand
    S2 = max(S1 + 10, fr(8.8)); print('HANDOFF2', S2)
    clear_counter(cash, 'Right'); clear_counter(cash, 'Left')   # the hand-off reach below overrides around S1
    p1.reach('Right', S1 - 3, S1 + 3, np.array(MEET) - u * 0.12, u, (0, 0, -1), 7)
    cash.reach('Right', S1 - 3, S1 + 3, np.array(MEET) + u * 0.10, -u, (0, 0, -1), 7)   # his fingers ON the leaves at the hand-off
    p2.reach('Right', S2 - 4, S2 + 2, np.array(MEET2) - u * 0.10, u, (0, 0, -1), 8)
    cash.reach('Left', S2 - 4, S2 + 2, np.array(MEET2) + u * 0.09, -u, (0, 0, -1), 8)
    FANUP = np.array(MEET2) + np.array((0.36, 0.02, -0.12))       # then he holds the fan in front of his chest
    cash.reach('Left', S2 + 3, A1 + 6, FANUP, (0, -0.4, 1.0), (-1.0, 0, 0), 8)
    p2.reach('Right', S2 + 3, A1 + 6, np.array((4.62, -0.62, 1.05)), (0.6, 0, -0.8), (0, 1.0, 0), 8)   # his hand drops back to his side
    ROLLUP = np.array((4.42, -1.02, 1.52))          # payer 3 holds the roll up on his open palm, offering it
    p3.reach('Left', fr(9.5), A1 + 6, ROLLUP, (0.9, 0.3, 0.0), (0, 0, 1.0), 8)
    for ac in (p1, p2, p3, cash): ac.solve()
    print('HANDS', S1, 'cash', np.round(cash.wrist('Right', S1), 3), 'sh', np.round(cash.shoulder('Right', S1), 3), 'p1', np.round(p1.wrist('Right', S1), 3), 'meet', tuple(round(x, 3) for x in MEET))
    for o in cb.ms + cb.ex: o.hide_render = True      # cashier B only matters in 4b (here he'd read as part of the queue)
    DR = drawer_open('A', A0, 0.17)
    # leaves: payer 1's right hand -> cashier's right hand (S1) -> tossed into the drawer when his hand is back at the chest
    lv = [P.make_leaves('LEAVES_%d' % i, 22, 11, 0.11) for i in range(3)]   # a big bunch: it bridges the counter between their hands
    LOFF = (0.0, 0.13, -0.03)                       # stems in the fist, the leaves stick out past the fingers
    attach(lv[0][0], p1.a, 'Right', A0, in_hand(p1.a, 'Right', A0, LOFF, 90))
    sc.frame_set(S1); bpy.context.view_layer.update(); W1 = lv[0][0].matrix_world.copy()
    take(lv[1][0], cash.a, 'Right', S1, W1, LOFF, 90)
    xs = [cash.wrist('Right', f)[0] for f in range(S1 + 6, S1 + 30)]
    SD = S1 + 6 + int(np.argmax(xs)); print('DROP', SD)
    sc.frame_set(SD); bpy.context.view_layer.update(); W2 = lv[1][0].matrix_world.copy()
    p0 = W2.translation.copy(); land = DR + Vector((0.0, 0.08, 0.0)); nfall = 7
    for i in range(nfall + 1):
        t_ = i / nfall; pos = p0.lerp(land, t_); pos.z = p0.z + (land.z - p0.z) * t_ * t_
        rot = W2.to_euler().copy(); rot.x *= (1 - t_); rot.y *= (1 - t_)
        key_obj(lv[2][0], SD + i, pos, rot)
    show(lv[0][1], A0, S1); show(lv[1][1], S1, SD); show(lv[2][1], SD)
    others += lv[0][1] + lv[1][1] + lv[2][1]
    # fan of play bills (payer 2, right hand); toilet roll (payer 3, left hand)
    fan, fp = P.make_fan('FAN'); attach(fan, p2.a, 'Right', A0, in_hand(p2.a, 'Right', A0, (0.0, 0.10, -0.02), 0)); others += fp
    fan1, fp1 = P.make_fan('FAN1'); others += fp1
    roll, rp = make_toilet_roll('ROLL3'); attach(roll, p3.a, 'Left', A0, in_hand(p3.a, 'Left', A0, (0.0, 0.08, 0.062), 0, 0)); others += rp   # stands upright ON his palm
    grip34.autogrip(p1.a, 'Right', lv[0][1][1:], list(range(A0, S1, 3)) + [S1 - 1])
    grip34.autogrip(cash.a, 'Right', lv[1][1][1:], list(range(S1, SD, 2)) + [SD - 1])
    for f in (S1 + 3, A1): finger_pose(p1.a, 'Right', f, {'Index': 25, 'Middle': 28, 'Ring': 32, 'Pinky': 35, 'Thumb': 10})
    for f in (SD + 2, A1): finger_pose(cash.a, 'Right', f, {'Index': 25, 'Middle': 28, 'Ring': 32, 'Pinky': 35, 'Thumb': 10})
    seat(lv[0][0], lv[0][1][1:], p1.a, 'Right', A0, S1 - 1, fade=(0, 2)); seat(lv[1][0], lv[1][1][1:], cash.a, 'Right', S1, SD - 1, fade=(2, 2))
    grip34.autogrip(p2.a, 'Right', fp[1:], list(range(A0, S2, 3)) + [S2 - 1])
    seat(fan, fp[1:], p2.a, 'Right', A0, S2, sigma=0.5, passes=6)                # seated up to the hand-off, THEN copied
    sc.frame_set(S2); bpy.context.view_layer.update(); Wf = fan.matrix_world.copy()
    take(fan1, cash.a, 'Left', S2, Wf, s10lib._mn(cash.a, 'Left', S2).inverted() @ Wf)
    grip34.autogrip(cash.a, 'Left', fp1[1:], list(range(S2, A1 + 1, 3)) + [A1])
    seat(fan1, fp1[1:], cash.a, 'Left', S2, A1, sigma=0.5, passes=6)
    show(fp, A0, S2); show(fp1, S2)
    for f in (S2 + 3, A1): finger_pose(p2.a, 'Right', f, {'Index': 25, 'Middle': 28, 'Ring': 32, 'Pinky': 35, 'Thumb': 10})
    for f in (A0, A1): finger_pose(p3.a, 'Left', f, {'Index': 10, 'Middle': 10, 'Ring': 12, 'Pinky': 14, 'Thumb': 8})   # open palm under the roll
    seat(roll, rp, p3.a, 'Left', A0, A1, sigma=0.5, passes=6)
    set_near([[p1.a.name, cash.a.name, S1 - 8, S1 + 8], [p2.a.name, cash.a.name, S2 - 8, S2 + 8], [p1.a.name, p2.a.name, A0, A1]])
    set_qa(grips=[[p1.a.name, 'Right', [o.name for o in lv[0][1][1:]], A0, S1 - 1], [cash.a.name, 'Right', [o.name for o in lv[1][1][1:]], S1, SD - 1],
                  [p2.a.name, 'Right', [o.name for o in fp[1:]], A0, S2 - 1], [cash.a.name, 'Left', [o.name for o in fp1[1:]], S2, A1], [p3.a.name, 'Left', [o.name for o in rp], A0, A1]])
    for ac, fc, seed in ((p1, 'neutral', 11), (p2, 'neutral', 12), (p3, 'neutral', 13)):
        faces.key(ac.ms, A0, fc); faces.blinks(ac.ms, A0, A1, FPS, seed=seed)
    faces.key(cash.ms, A0, 'smile'); faces.blinks(cash.ms, A0, A1, FPS, base='smile', seed=14)
    for ac in (p1, p2, p3, cash): chars += ac.ms + ac.ex
    rollpos = lambda f: (sc.frame_set(f), roll.matrix_world.translation.copy())[1]
    T_PB, T_RL = fr(8.3), fr(9.35)
    def camfn(f, uu):
        e = ease_out((f - T_PB) / (T_RL - T_PB)) if f > T_PB else 0.0
        e0 = (f - A0) / (T_PB - A0)
        pos = Vector((5.0, -0.95, 1.52)).lerp(Vector((5.12, -0.85, 1.55)), min(1, e0)).lerp(Vector((5.95, -2.55, 1.78)), e)
        look = Vector((4.98, 0.1, 1.32)).lerp(MEET + Vector((-0.08, 0, -0.02)), ease(min(1, e0))).lerp(Vector((4.7, -0.55, 1.28)), e)
        lens = 25 - 5 * e
        w = ease((f - T_RL) / (A1 - T_RL)) if f > T_RL else 0.0
        if w > 0:
            pos = pos.lerp(Vector((5.45, -2.7, 1.85)), w); look = look.lerp(Vector((4.98, -0.55, 1.30)), w); lens = lens + 1 * w   # cashier, the fan in his hand, the line and the roll held up
        return pos, look, lens
    make_cam(camfn, A0, A1)

if SHOT == '4a':
    cash = Actor('cashier_a', [dict(clip='set_glass', start=2.95, end=3.95), dict(clip='buy_handover', start=2.4, end=3.95, blend=0.4)], A0, (6.0, 0.03), -90)
    cb = Actor('cashier_b', [dict(clip='idle_standing', start=10.6, end=12.8)], A0, (3.66, -0.24), -90)
    T_UP = fr(11.75)
    cash.orient('Right', T_UP, A1 + 5, (-1.0, 0, 0.15), (0, -1.0, 0), 6)        # thumbs-up: palm to his left, thumb on top
    cash.nod(fr(12.0), 1, 7, 0.6); cash.solve(); cb.solve()
    DR = drawer_open('A', A0, 0.17)
    lv, lvp = P.make_leaves('LEAVES_A', 16, 11, 0.07); lv.location = DR + Vector((0, 0.08, 0)); others += lvp
    roll, rp = make_toilet_roll('ROLL4'); attach(roll, cash.a, 'Left', A0, in_hand(cash.a, 'Left', A0, (0.0, 0.10, -0.088), 0, 90)); others += rp
    grip34.autogrip(cash.a, 'Left', rp, list(range(A0, A1 + 1, 3)) + [A1])
    T_UP = fr(11.75)
    finger_pose(cash.a, 'Right', A0, {'Index': 20, 'Middle': 25, 'Ring': 30, 'Pinky': 35, 'Thumb': 8})
    for f in (T_UP, A1):        # thumbs-up: fist, thumb straight up
        finger_pose(cash.a, 'Right', f, {'Index': 95, 'Middle': 100, 'Ring': 100, 'Pinky': 100, 'Thumb': 0})
    seat(roll, rp, cash.a, 'Left', A0, A1)
    set_qa(grips=[[cash.a.name, 'Left', [o.name for o in rp], A0, A1]])
    faces.key(cash.ms, A0, 'smile'); faces.key(cash.ms, T_UP, 'big grin'); faces.blinks(cash.ms, A0, T_UP - 4, FPS, base='smile', seed=21)
    faces.key(cb.ms, A0, 'neutral'); faces.blinks(cb.ms, A0, A1, FPS, seed=22)
    chars += cash.ms + cash.ex + cb.ms + cb.ex
    head = lambda f: Vector(cash.P()[min(f, A1) - A0, cash.res.T.map['Head']])
    def camfn(f, uu):
        e = ease(uu); h = head(A0)
        pos = Vector((4.6, -0.8, 1.5)).lerp(Vector((4.85, -0.62, 1.5)), e)
        look = Vector((5.75, 0.0, 1.3)).lerp(Vector((h.x - 0.2, h.y - 0.04, h.z - 0.3)), e)
        return pos, look, 23 + 4 * e
    make_cam(camfn, A0, A1)

if SHOT == '4b':
    cb = Actor('cashier_b', [dict(clip='two_hand_work', start=1.2, end=4.0)], A0, (3.88, -0.24), -90)
    DR = drawer_open('B', A0, 0.17)
    # overflowing drawer: three layers of leaves, some spilling onto the counter; the roll is pushed into them
    for i, (dz, n, sp) in enumerate(((0.012, 30, 0.16), (0.05, 26, 0.15), (0.085, 18, 0.12))):
        lv, lvp = P.make_leaves('LEAVES_B%d' % i, n, 30 + i, sp); lv.location = DR + Vector((0, 0, dz)); others += lvp
    sp_, spp = P.make_leaves('LEAVES_SPILL', 8, 41, 0.2); sp_.location = DR + Vector((-0.32, 0.12, COUNTER_Z - DR.z + 0.0)); others += spp
    roll, rp = make_toilet_roll('ROLL4B'); others += rp
    RT0 = DR + Vector((0.02, 0.0, 0.22)); RT1 = DR + Vector((0.02, 0.0, 0.10))
    # his right palm presses down on top of the roll, pushing it into the leaves; left hand stays with the clip
    sc.frame_set(A0)
    tgt = np.array([list(RT0.lerp(RT1, ease((f - (A0 + 8)) / 30.0)) + Vector((0.065, 0.0, 0.0585 + 0.032))) for f in range(A0, A0 + len(cb.res.M))])
    cb.reqs.append(('Right', A0, A1 + 10, tgt, (-1.0, 0, -0.15), (0, 0, -1), 1))
    cb.solve(); sc.frame_set(A0)       # the roll rides under his palm (Child Of), so it goes down exactly with the push
    attach(roll, cb.a, 'Right', A0, Matrix.Translation(RT0) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
    grip34.autogrip(cb.a, 'Right', rp, list(range(A0, A1 + 1, 3)) + [A1])
    seat(roll, rp, cb.a, 'Right', A0, A1)
    set_qa(grips=[[cb.a.name, 'Right', [o.name for o in rp], A0, A1]],
           contacts=[[cb.a.name, o.name] for o in others if o.name.startswith('LEAVES_B')])   # palm pushing the roll into the loose leaves
    faces.key(cb.ms, A0, 'neutral'); faces.key(cb.ms, A0 + 30, 'smile'); faces.blinks(cb.ms, A0, A1, FPS, base='smile', seed=31)
    chars += cb.ms + cb.ex
    def camfn(f, uu):
        e = ease_out(uu)
        pos = Vector((3.55, -1.75, 1.9)).lerp(Vector((3.62, -1.42, 1.82)), e)
        look = (DR + Vector((0.12, 0.0, 0.2))).lerp(DR + Vector((0.16, 0.02, 0.26)), e)
        return pos, look, 22 + 5 * e
    make_cam(camfn, A0, A1)

ps1_set(setm)
finish(OUT, F0, F1, MODE, [], others, chars, STEP)

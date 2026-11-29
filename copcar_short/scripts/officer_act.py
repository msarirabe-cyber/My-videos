"""The officer for the whole video (CMU mocap only):
  0 .. T_STAND   seated in the driver seat (get_up_from_chair seated section), turned to the door, smiling, waving
  T_STAND ..     swivels to the door and stands up (get_up_from_chair stand-up section), steps round behind the idiot
The seat fit (buttocks on the cushion, back on the backrest, feet on the car floor, hand on the thigh) is
applied with a weight that eases out while he stands, so nothing pops."""
import math, bpy
import numpy as np
from mathutils import Vector
import cast, mocap, motion, officer_seat
from motion import F, ramp
from officer_seat import turn_chain, LOOK_SHARE


def build(rig, C, T_STAND, stand_spot, behind_spot, behind_heading):
    tree = officer_seat._bvh([C["interior"]])
    at = C.get("at", Vector((0, 0, 0)))
    seat_c = at + Vector((0.34, -0.25, 1.2))           # toward the centre: head clear of the roof rail
    top = officer_seat._ray(tree, seat_c, (0, 0, -1))
    back = officer_seat._ray(tree, at + Vector((0.415, -0.42, 0.8)), (0, 1, 0))
    car_floor = at.z + 0.24
    seq = mocap.Sequence(fps=30)
    seq.add("get_up_from_chair", start=0.0, end=0.8, hold=max(0.1, T_STAND - 0.8))
    seq.add("get_up_from_chair", start=3.2, end=4.9, blend=0.45, turn=90)        # swivel LEFT to the door + stand
    seq.add("walk", start=0.5, end=1.5, speed=0.75, blend=0.35)                    # two steps round to his back
    seq.add("idle_standing", start=0.4, end=5.0, blend=0.4, hold=8.0)
    res = cast.mocap_apply(rig, seq, start_frame=1, at=(seat_c.x, seat_c.y), heading=0,
                           floor_z=car_floor, plant_feet=False)
    T = res.T; n = len(res.M); fr = np.arange(n) + 1
    marks = res.info["marks"]
    t_up0, t_up1 = marks[1][0] / 30, marks[1][1] / 30
    t_w0, t_w1 = marks[2][0] / 30, marks[2][1] / 30
    print("OFFICER segments", [(round(a / 30, 2), round(b / 30, 2)) for a, b in marks])
    w_seat = 1 - ramp(n, F(T_STAND), F(T_STAND + 0.9))
    # --- seated fit at frame 1 (same as officer_seat.seat)
    dz = dy = 0.0
    for _ in range(3):
        cast.rewrite(rig, res)
        P = mocap.target_fk(T, res.M, res.hips)
        hp = P[0, T.map['Hips']]
        pts = officer_seat.body_points(rig, 1)
        near = pts[(np.abs(pts[:, 0] - hp[0]) < 0.2) & (pts[:, 2] < hp[2] + 0.05) & (pts[:, 1] > hp[1] - 0.12)]
        ddz = (top.z + 0.004) - near[:, 2].min()      # buttocks rest on the cushion (helper geometry masked)
        behind = pts[(np.abs(pts[:, 0] - hp[0]) < 0.2) & (pts[:, 2] > top.z + 0.1) & (pts[:, 2] < hp[2] + 0.45)]
        ddy = (back.y - 0.004) - behind[:, 1].max()
        res.hips = res.hips + np.outer(w_seat, [0, ddy, ddz])
        dz += ddz; dy += ddy
        if abs(ddz) < 0.002 and abs(ddy) < 0.002:
            break
    res.hips = res.hips - np.outer(w_seat, [0, 0, 0.044])  # the driver seat was lowered 5 cm (car._roomier_cabin)
    # standing on the street: the clip's floor was the car floor -> lower by its height once he is up
    res.hips = res.hips + np.outer(1 - w_seat, [0, 0, -car_floor])
    res.floor_z = 0.0
    print("OFFICER seat fit dz", round(dz, 3), "dy", round(dy, 3))
    # --- where he stands: just outside the driver seat, then behind the idiot
    motion.warp(res, [(F(T_STAND), None), (F(t_up1), stand_spot), (F(t_w0 + 0.1), stand_spot),
                      (F(t_w1), behind_spot)], replant=False)
    # facing after the steps -> behind_heading
    P = mocap.target_fk(T, res.M, res.hips)
    i = F(t_w1) - 1
    l = P[i, T.map['LeftUpLeg']]; r = P[i, T.map['RightUpLeg']]
    fv = np.cross(l - r, [0, 0, 1]); cur = math.degrees(math.atan2(fv[0], -fv[1]))
    d = (behind_heading - cur + 180) % 360 - 180
    motion.yaw_fix(res, F(t_w0), F(t_w1), d)
    # go out and around the idiot (never through him): via a point 0.6 m out from the car
    via = (behind_spot[0] + 0.05, (stand_spot[1] + behind_spot[1]) / 2 - 0.1)
    keep = res.hips.copy()
    motion.warp(res, [(F(t_w0), None), (F((t_w0 + t_w1) / 2), via), (F(t_w1), behind_spot)], replant=True)
    # foot planting must not move him while seated (it would lift him off the seat onto his feet)
    res.hips = res.hips * (1 - w_seat[:, None]) + keep * w_seat[:, None]
    # --- seated details, eased out while standing
    P = mocap.target_fk(T, res.M, res.hips)
    for s in ("Left", "Right"):
        hp = P[:, T.map[s + 'UpLeg']]
        tgt = hp.copy(); tgt[:, 1] -= 0.58; tgt[:, 2] = car_floor + 0.105
        tgt[:, 0] += (0.05 if s == 'Left' else 0.05)          # clear of the tunnel (right) and the kick panel          # knees apart, under the steering wheel
        cur = P[:, T.map[s + 'Foot']]
        res.M = mocap.leg_ik(T, res.M, res.hips, s, cur + (tgt - cur) * w_seat[:, None], P)
        P = mocap.target_fk(T, res.M, res.hips)
    # duck under the roof rail while getting out (lean forward toward the door = +X)
    duck = ramp(n, F(t_up0 + 0.05), F(t_up0 + 0.45), F(t_up1 - 0.35), F(t_up1 + 0.1))
    res.M = turn_chain(T, res.M, 30, (("Spine", 0.3), ("Spine1", 0.35), ("Spine2", 0.35)), ramp=duck, axis=(0, 1, 0))
    res.M = turn_chain(T, res.M, 18, (("Neck", 0.4), ("Head", 0.6)), ramp=duck, axis=(0, 1, 0))
    w_look = 1 - ramp(n, F(T_STAND - 0.25), F(T_STAND + 0.35))
    res.M = turn_chain(T, res.M, 100.0, LOOK_SHARE, ramp=w_look)
    P = mocap.target_fk(T, res.M, res.hips)
    knee = P[:, T.map['RightLeg']]; hipj = P[:, T.map['RightUpLeg']]
    rt = hipj + (knee - hipj) * 0.55; rt[:, 2] += 0.075
    motion.reach(res, 'Right', rt, w_seat)
    P = mocap.target_fk(T, res.M, res.hips)
    sh = P[:, T.map['LeftArm']]
    w_wave = ramp(n, F(5.0), F(5.3), F(T_STAND - 0.35), F(T_STAND + 0.1))
    # friendly wave: forearm up from a bent elbow, hand at face height in front of his shoulder (below the
    # headliner), the forearm rocks side to side from the elbow (~2 Hz, +-5 cm), wrist straight, hand open
    tsec = (fr - 1) / 30.0
    osc = np.sin(2 * np.pi * 2.0 * (tsec - 5.3)) * ramp(n, F(5.3), F(5.6))
    side = np.array([-0.17, 0.98, 0.0])                      # his left while turned to the door
    base = sh + np.array([0.16, 0.10, 0.06])
    motion.reach(res, 'Left', base + osc[:, None] * side * 0.05, w_wave)
    cast.rewrite(rig, res)
    res.w_wave = w_wave
    res.times = dict(up0=t_up0, up1=t_up1, w0=t_w0, w1=t_w1)
    return res

def wave_keys(rig, res):
    """straight wrist + open hand while waving (call after the LAST rewrite)"""
    w_wave = res.w_wave
    n = len(w_wave); fr = np.arange(n) + 1
    frames = [int(f) for f in fr if w_wave[f - 1] > 0]
    from mathutils import Quaternion
    pb = rig.pose.bones["LeftHand"]; pb.rotation_mode = 'QUATERNION'
    for f in frames:                                         # straight wrist: hand in line with the forearm
        q0 = motion._bone_q(rig, "LeftHand", f)
        q = q0.slerp(Quaternion(), float(w_wave[f - 1]))
        pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f, group="wave")
    flat = {f"LeftHand{F_}{k}": 2.0 for F_ in ("Index", "Middle", "Ring", "Pinky") for k in (1, 2, 3)}
    motion.finger_blend(rig, "Left", frames, flat, [w_wave[f - 1] for f in frames])   # open hand


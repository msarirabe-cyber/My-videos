"""seated idle from gator_short/scripts/core.py"""
import math
import numpy as np
import mocap
from core_lite import rewrite, P_of

def seat_person(arm, at, heading, seat_top, floor_z, start_frame, dur, t0=0.45, speed=0.5, back=0.0, foot_fwd=0.48, foot_w=0.11):
    """seated idle (CMU get_up_from_chair, seated part) on a seat whose top is seat_top.
    at = seat centre (x, y); heading as mocap (0 = facing -Y)."""
    seq = mocap.Sequence()
    seg = (t0, 2.7)
    tot = 0.0
    while tot < dur + 0.3:
        seq.add('get_up_from_chair', seg[0], seg[1], speed=speed, blend=0.5)
        tot += (seg[1] - seg[0]) / speed
    res = mocap.apply(arm, seq, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z, plant_feet=False)
    F = len(res.M); T = res.T
    h = math.radians(heading)
    fwd = np.array([math.sin(h), -math.cos(h), 0.0])
    left = np.array([-fwd[1], fwd[0], 0.0])
    tgt = np.array([at[0], at[1], seat_top + 0.085]) - fwd * back
    res.hips = res.hips + (tgt - res.hips.mean(0))
    P = P_of(res)
    for s, sg in (('Left', 1), ('Right', -1)):
        hip = P[:, T.map[s + 'UpLeg']].mean(0)
        ft = np.array([hip[0], hip[1], floor_z + 0.08]) + fwd * foot_fwd + left * sg * 0.02
        res.M = mocap.leg_ik(T, res.M, res.hips, s, np.tile(ft, (F, 1)), P_of(res))
    rewrite(res)
    return res


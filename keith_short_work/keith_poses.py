import os
"""shared poses for the Keith Short"""
import math, random
from mathutils import Vector, Matrix
from keith_chars import *


def make_baby_helpers(PK):
    legsK = (PK.world_len(BABY_MAP['thigh.L']), PK.world_len(BABY_MAP['shin.L']))
    return legsK


LEGS_K = (0.2, 0.2)


def baby_toddle(t, y0, freq=1.8, speed=0.45):
    phi = 2 * math.pi * freq * t
    dirs, rots, drop = gait(phi, 1.0, 0.0, 0.0, LEGS_K)
    for sd, sx in (('L', 1), ('R', -1)):                          # toddler: arms out for balance, wide stance
        dirs[f'upper_arm.{sd}'] = nz((sx * 0.8, -0.15, -0.55)); dirs[f'forearm.{sd}'] = nz((sx * 0.5, -0.5, -0.3)); dirs[f'hand.{sd}'] = dirs[f'forearm.{sd}']
        d = dirs[f'thigh.{sd}']; dirs[f'thigh.{sd}'] = nz((sx * 0.18, d.y * 0.6, d.z))
    rots['spine'] = Rz(0.12 * math.sin(phi)); rots['hips'] = Rz(-0.08 * math.sin(phi)) @ Ry(0.06 * math.sin(phi))
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, y0 - speed * t, 0)))
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 0.25, 0.1))
    return pose


def baby_facedown(t, y, shiver=1.0, yaw=0.0, x=0.0):
    r = random.Random(int(t * 30))
    sh = lambda a: a * shiver * math.sin(t * 2 * math.pi * 11 + r.uniform(0, 0.6))
    dirs = {}
    for sd, sx in (('L', 1), ('R', -1)):
        dirs[f'upper_arm.{sd}'] = nz((sx * 0.55, -0.6, -0.15)); dirs[f'forearm.{sd}'] = nz((-sx * 0.35, -0.6, -0.12)); dirs[f'hand.{sd}'] = nz((-sx * 0.3, -0.7, -0.1))
        dirs[f'thigh.{sd}'] = nz((sx * 0.25, 1, -0.05)); dirs[f'shin.{sd}'] = nz((sx * 0.15, 1, 0.25)) if os.environ.get('KEITH_OLDFEET') else nz((sx * 0.15, 1, -0.1)); dirs[f'foot.{sd}'] = nz((sx * 0.1, 0.3, 1)) if os.environ.get('KEITH_OLDFEET') else nz((sx * 0.1, 1, -0.72))  # toes back along the leg, tops of feet on the snow
    Ry_ = Rz(yaw); dirs = {k_: Ry_ @ v for k_, v in dirs.items()}
    rots = {'hips': Ry_ @ Rx(math.pi / 2), 'spine': Rx(sh(0.04)) @ Rz(sh(0.03)), 'chest': Rz(sh(0.03)), 'neck': Rz(math.radians(70)) @ Rx(sh(0.05)),
            'head': Rx(sh(0.06))}
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((x, y, 0)))
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 0.9 + sh(0.2), 0.4))
    return pose



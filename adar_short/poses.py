"""Poses shared by the stills and the shots of the Adar Short."""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion
import kit, lib
from kit import fwd, left

def sit(a, seat, yaw, hands='thighs', lean=0.0):
    """Seated on a bench: seat = point on the seat top under the hips (world). Feet flat on the floor."""
    F, L = fwd(yaw), left(yaw)
    a.reset()
    hip_up = 0.085
    hips = seat + Vector((0, 0, hip_up)) + F * 0.02
    a.place(hips, yaw, -0.06 + lean)
    for s, sg in (('L', 1), ('R', -1)):
        th = a.P(s + 'thigh')
        tl = (a.P(s + 'shin') - a.P(s + 'thigh')).length
        knee = th + F * tl * 0.97 + L * sg * 0.03
        ank = Vector((knee.x, knee.y, 0)) + F * 0.06 + Vector((0, 0, a.ankle_h[s] + 0.012))
        a.leg(s, ank, F, knee_dir=F + Vector((0, 0, 0.3)))
    if hands == 'thighs':
        for s, sg in (('L', 1), ('R', -1)):
            knee = a.P(s + 'shin')
            w = a.P(s + 'thigh').lerp(knee, 0.62) + Vector((0, 0, 0.075)) + L * sg * 0.0
            a.arm_ik(s, w, L * sg * 0.8 - F * 0.3 + Vector((0, 0, -0.3)))
            a.hand(s, (F + Vector((0, 0, -0.35))).normalized(), Vector((0, 0, -1)))
            a.curl(s, 0.3, thumb=0.2)

def hold_book(a, yaw, book_center, book_rot, W, curl=0.55):
    """Both hands hold the open book at its outer edges: palms on the back covers, fingers under,
    thumbs over the page edges. book_rot: 3x3 rotation of the book (x across, y up the page, z out)."""
    F, L = fwd(yaw), left(yaw)
    bx = book_rot.col[0].normalized(); by = book_rot.col[1].normalized(); bz = book_rot.col[2].normalized()
    for s, sg in (('L', 1), ('R', -1)):
        # actor's left hand on the side of the book toward the actor's left
        ex = bx if bx.dot(L) * sg > 0 else -bx
        edge = book_center + ex * (W * 0.95) - bz * 0.03 - by * 0.01
        a.arm_ik(s, edge + ex * 0.02 - F * 0.0, L * sg * 0.9 + Vector((0, 0, -0.6)))
        fdir = (-ex * 0.75 + by * 0.25).normalized()      # fingers reach in across the back cover
        palm = bz.copy()                                  # palm faces the cover (toward the reader)
        a.hand(s, fdir, palm)
        a.curl(s, curl, thumb=0.75)
        print('HOLD', s, 'target', tuple(round(x, 3) for x in edge + ex * 0.02), 'got', tuple(round(x, 3) for x in a.P(s + 'hand')), 'ex', tuple(round(x, 2) for x in ex))

def shrug(a, yaw, u):
    """Hands out, palms up, shoulders lifted (u in 0..1)."""
    F, L = fwd(yaw), left(yaw)
    for s, sg in (('L', 1), ('R', -1)):
        hang = a.P('hips') + L * sg * 0.24 + Vector((0, 0, -0.12))
        out = a.P('hips') + L * sg * 0.42 + F * 0.22 + Vector((0, 0, 0.08))
        a.arm_ik(s, hang.lerp(out, u), L * sg + Vector((0, 0, -0.6)))
        if u > 0.05:
            a.hand(s, (L * sg * 0.6 + F * 0.8).normalized(), Vector((0, 0, 1)).lerp(-L * sg, 1 - u).normalized())
        a.curl(s, 0.15, thumb=0.1)
        a.move(s + 'clav', Vector((0, 0, 0.025 * u)))

def run_upper(a, f, yaw, sw):
    """Running arms: elbows bent ~90 degrees, pumping opposite to the legs, loose fists."""
    F, L = fwd(yaw), left(yaw)
    for s, sg, k in (('L', 1, -1), ('R', -1, 1)):
        ph = sw * k
        sh = a.P(s + 'arm')
        w = sh + Vector((0, 0, -0.33)) + F * (0.22 * ph + 0.12) + L * sg * 0.06 + Vector((0, 0, 0.12 * max(0, ph)))
        a.arm_ik(s, w, -F * 0.6 + L * sg * 0.5 + Vector((0, 0, -0.3)))
        a.hand(s, (F + Vector((0, 0, 0.4))).normalized(), -L * sg)
        a.curl(s, 0.75, thumb=0.5)

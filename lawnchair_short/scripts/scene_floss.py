"""Larry flossing on his lawn chair in the sky (5 s)."""
import sys, math; sys.path.insert(0, '.')
from lib import *; import chars, sets, props, mocap
from mathutils import Vector, Matrix
FPS = 30; FRAMES = (1, 150); Z = 4800.0
def build():
    clear(); S = bpy.context.scene
    sets.hdri(strength=1.1, rot=1.0)
    cd = sets.cloud_layer(z=2300); cd.visible_shadow = False
    ch = sets.lawn_chair(); bpy.context.view_layer.update()
    ch.location = (0, 0, Z); bpy.context.view_layer.update()
    # seat height: ray down onto the chair at its middle
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, *_ = S.ray_cast(dg, Vector((0, 0, Z + 3)), Vector((0, 0, -1)))
    seat = loc.z if hit else Z + .4
    lo, hi = wbounds(meshes(ch)); cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; seat = lo[2] + .42
    for dy in (0, .05, -.05, .1):
        hit, loc, *_ = S.ray_cast(dg, Vector((cx, cy + dy, hi[2] + 1)), Vector((0, 0, -1)))
        if hit and lo[2] < loc.z < lo[2] + .7: seat = loc.z; cy = cy + dy; break
    print('SEAT', seat - Z, cx, cy, lo, hi)
    r, arm, ms = chars.make_larry((cx, cy, seat))
    seq = mocap.Sequence(fps=30); seq.add('idle_standing', start=0.5, end=6.0)
    res = mocap.apply(arm, seq, start_frame=1, at=(cx, cy), heading=0, floor_z=seat)
    s = 1.0
    import inspect
    src = inspect.getsource(props.balloon_cluster).replace('2.05)', '4.4)').replace("knot = Vector((p[0], p[1], p[2] - r * 1.22))", "knot = Vector((p[0], p[1], p[2] - r * 1.22 + 2.4))")
    ns = dict(vars(props)); exec(src, ns)
    cl, bl, rp = ns['balloon_cluster'](45, anchors=[(-.36, -.06, .70), (.36, -.06, .70), (-.25, .3, .9), (.25, .3, .9)])
    cl.location = (ch.location.x, ch.location.y, Z)
    # FLOSS on top of the standing idle: arms swing side to side, crossing front / back
    names = {mocap.canonical(pb.name): pb for pb in arm.pose.bones}

    T0, T1 = 16, 150
    CLEAR = []
    W = lambda n, tail=False: arm.matrix_world @ (names[n].tail if tail else names[n].head)
    def segd(p, a, b):
        ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared)); return (p - (a + ab * t)).length
    def arm_pen(side):
        """deepest overlap (m) of this arm's elbow/forearm/hand points with torso and thigh capsules"""
        pts = []; e = W(side + 'ForeArm'); h = W(side + 'Hand'); ht = W(side + 'Hand', True)
        for k in range(5): pts.append(e.lerp(h, k / 4))
        pts.append(ht)
        caps = [(W('Hips'), W('Spine2', True), .19)]
        for lg in ('LeftUpLeg', 'RightUpLeg'): caps.append((W(lg), W(lg.replace('UpLeg', 'Leg')), .11))
        return max(r + .04 - segd(p, a, b) for p in pts for a, b, r in caps)
    def setdir(pb, d):
        dl = (arm.matrix_world.inverted().to_3x3() @ d).normalized()
        m = pb.matrix.copy(); y = m.to_3x3().col[1].normalized()
        q = y.rotation_difference(dl); R = q.to_matrix().to_4x4()
        loc = m.to_translation(); m2 = Matrix.Translation(loc) @ R @ Matrix.Translation(-loc) @ m
        pb.matrix = m2; pb.keyframe_insert('rotation_quaternion', frame=S.frame_current); bpy.context.view_layer.update()
    for f in range(T0, T1 + 1):
        S.frame_set(f); bpy.context.view_layer.update()
        t = (f - T0) / FPS; ramp = min(1.0, t / .5); ramp = ramp * ramp * (3 - 2 * ramp)
        sw = math.sin(2 * math.pi * t / .62)
        for side, sgn in (('Right', -1), ('Left', 1)):
            ua = names.get(side + 'Arm'); fa = names.get(side + 'ForeArm')
            if not ua: continue
            y = (-.55 if side == 'Right' else .55) * sw     # one arm in front, the other behind
            d = Vector((.62 * sw + sgn * .12, y, -.85)).normalized()
            rest = (ua.matrix.to_3x3().col[1]).normalized()
            dw = (arm.matrix_world.to_3x3() @ rest).normalized()
            push = 0.0
            for tries in range(8):
                dd = dw.lerp((d + Vector((0, (-1 if y < 0 else 1) * push, 0))).normalized(), ramp).normalized()
                setdir(ua, dd)
                if fa: setdir(fa, (dd + Vector((0, -.08, 0))).normalized())
                pen = arm_pen(side)
                if pen <= 0: break
                push += .12
            CLEAR.append(pen)
        hp = names.get('Spine')
        if hp:
            hp.rotation_quaternion = hp.rotation_quaternion @ Matrix.Rotation(math.radians(-6 * sw * ramp), 4, 'Z').to_quaternion()
            hp.keyframe_insert('rotation_quaternion', frame=f)
    print('ARMCHECK worst overlap (m):', round(max(CLEAR), 3), 'frames with contact:', sum(1 for c in CLEAR if c > 0))
    # camera: slow arc in front, slightly low, looking up at Larry and balloons
    cam = camera((0, -1, Z), (0, 0, Z), 30); tgt = bpy.data.objects.new('tgt', None); S.collection.objects.link(tgt); S.camera = cam
    [cam.constraints.remove(k) for k in list(cam.constraints)]; c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    for f, ang, dist, zz, tz in ((1, -20, 3.4, 1.0, 1.2), (150, 16, 2.9, .9, 1.2)):
        a = math.radians(ang); cam.location = (cx + dist * math.sin(a), cy - dist * math.cos(a), seat + zz); cam.keyframe_insert('location', frame=f)
        tgt.location = (cx, cy, seat + tz); tgt.keyframe_insert('location', frame=f)
    S.frame_start, S.frame_end = FRAMES; S.render.fps = FPS
    return S

"""The gorilla (from gorilla_short: "Gorilla" by Player 1 The SFM Animator, CC BY 4.0, mouth/teeth added in code there)
kissing its elbow (shot 9), from the start.
Body: CMU 'ape_hunch' (gorilla-like monkey take) for the legs and hips; chest and the kissing (right) arm follow the
owner's phone video (my_elbow_kiss) for timing and feel. The gorilla's arms are much longer than a person's, so the
right upper arm is then aimed (one-bone IK) so the elbow lands on its lips, and the forearm folds back to the same
shoulder - like a person kissing their elbow. Constraint influence ramps in and out with the phone clip's timing.
The gorilla rig has no finger bones: its hands keep the modeled shape."""
import bpy, sys, math
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/My-videos/gorilla_short/scripts')
import g_gorilla, mocap, mixseq

P = 'mixamorig:'


def KISS_ARM(name):       # spine + right arm from the phone clip
    return name in ('Spine1', 'Spine2') or (mixseq.ARMS(name) and name.startswith('Right'))


def _empty(name, size=0.03):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; bpy.context.scene.collection.objects.link(e); return e


def _bone_child(e, arm, bone):
    mw = e.matrix_world.copy(); e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone
    bpy.context.view_layer.update(); e.matrix_world = mw


def load(at=(0, 0), heading=0.0):
    arm, me = g_gorilla.load()
    g_gorilla.build_mouth(arm, me)
    # lips marker (before scaling: g_gorilla's mouth numbers are in the loaded model's units)
    # the mouth numbers are inside the snout: put the marker on the front of the lips (front-most skin in that band)
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get(); e = me.evaluated_get(dg); m = e.to_mesh()
    vs = np.array([e.matrix_world @ v.co for v in m.vertices]); e.to_mesh_clear()
    x0, z0 = g_gorilla.HINGE[0], g_gorilla.LIP_Z
    band = vs[(abs(vs[:, 0] - x0) < 0.06) & (abs(vs[:, 2] - z0) < 0.05)]
    y0 = float(band[:, 1].min()) if len(band) else -0.405
    lips = _empty('Gorilla_lips'); lips.location = (x0, y0, z0)
    print('GORILLA lips front at y', round(y0, 3), flush=True)
    bpy.context.view_layer.update(); _bone_child(lips, arm, g_gorilla.FACE_BONE)
    s = g_gorilla.HEIGHT / 2.587
    arm.scale = arm.scale * s; bpy.context.view_layer.update()
    return arm, me, lips


def animate(arm, lips, fps, t0, dur, at=(0, 0), heading=0.0, kiss=(0.55, 1.05, 2.3, 2.75)):
    """t0: video time (s) the shot starts; dur: seconds. kiss: (start rise, elbow at lips, start lower, down) in clip time
    of the phone video. Returns mocap result."""
    A = mocap.Sequence(fps=fps); B = mocap.Sequence(fps=fps)
    A.add('idle_still', start=0.0, end=0.01)
    pre = max(0.0, t0)
    A = mocap.Sequence(fps=fps); B = mocap.Sequence(fps=fps)
    A.add('ape_hunch', start=0.3, end=0.3 + pre + dur)
    B.add('ape_hunch', start=0.3, end=0.3 + pre, blend=0.3) if pre > 0.05 else None
    B.add('my_elbow_kiss', start=0.0, end=min(3.0, dur), blend=0.3)
    if dur > 3.0: B.add('my_elbow_kiss', start=2.9, end=2.9 + 0.01 + (dur - 3.0) * 0.02, speed=0.02, blend=0.2)
    res = mocap.apply(arm, mixseq.MixSeq(A, B, KISS_ARM), start_frame=1, at=at, heading=heading)
    mocap.fix_floor(arm, res, tol=0.008)
    # head locked to the chest (see g_gorilla.animate: turning neck/head tears the skull mesh)
    act = arm.animation_data.action
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith(f'pose.bones["{P}{n}"]') for n in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
    # the gorilla's shoulder tears if the arm goes above it, so instead it curls its chest down to the elbow:
    # Spine1/Spine2 bend forward (keyed on top of the mocap) while the elbow comes up to chest height
    bend(arm, fps, pre, kiss, BEND_DEG)
    # elbow target: just in front of the lips; hand target: back over the same (right) shoulder
    tgt = _empty('Gorilla_elbow_target'); tgt.parent = lips; tgt.location = (0, 0, 0)
    sh = arm.pose.bones[P + 'RightShoulder']
    htg = _empty('Gorilla_hand_target'); htg.parent = arm; htg.parent_type = 'BONE'; htg.parent_bone = P + 'RightShoulder'
    bpy.context.view_layer.update()
    ua = arm.pose.bones[P + 'RightArm']; fa = arm.pose.bones[P + 'RightForeArm']
    ik = ua.constraints.new('IK'); ik.target = tgt; ik.chain_count = 2; ik.use_tail = True; ik.name = 'kiss_ik'
    dt = fa.constraints.new('DAMPED_TRACK'); dt.target = htg; dt.track_axis = 'TRACK_Y'; dt.name = 'kiss_fold'
    def F(t): return int(round((pre + t) * fps)) + 1
    k0, k1, k2, k3 = kiss
    for c in (ik, dt):
        for t, v in ((k0, 0.0), (k1, 1.0), (k2, 1.0), (k3, 0.0)):
            if pre + t <= pre + dur + 0.5: c.influence = v; c.keyframe_insert('influence', frame=F(t))
    res.lips, res.elbow_target, res.hand_target = lips, tgt, htg
    return res


BEND_DEG = 24.0
BEND_AXIS = 'X'


def bend(arm, fps, pre, kiss, deg):
    from mathutils import Quaternion
    act = arm.animation_data.action
    k0, k1, k2, k3 = kiss
    def w(t):
        if t <= k0 or t >= k3: return 0.0
        if t < k1: u = (t - k0) / (k1 - k0)
        elif t > k2: u = (k3 - t) / (k3 - k2)
        else: return 1.0
        return u * u * (3 - 2 * u)
    for bn, share in (('Spine', 0.25), ('Spine1', 0.40), ('Spine2', 0.35)):
        pb = arm.pose.bones[P + bn]; pb.rotation_mode = 'QUATERNION'
        dp = f'pose.bones["{P}{bn}"].rotation_quaternion'
        fcs = [act.fcurves.find(dp, index=i) for i in range(4)]
        if any(f is None for f in fcs): continue
        frames = sorted({int(round(k.co[0])) for k in fcs[0].keyframe_points})
        ax = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}[BEND_AXIS]
        for f in frames:
            t = (f - 1) / fps - pre; ww = w(t)
            if ww <= 0: continue
            q = Quaternion([fc.evaluate(f) for fc in fcs])
            q = q @ Quaternion(ax, math.radians(deg * share * ww))
            for i, fc in enumerate(fcs): fc.keyframe_points.insert(f, q[i], options={'REPLACE', 'FAST'})
        for fc in fcs: fc.update()


def place_targets(arm, res, frame, elbow_gap=0.06, hand_up=0.45):
    """put the elbow target a gap in front of the lips (the elbow joint is inside the arm; its skin then touches the lips)
    and the hand target above/behind the right shoulder, measured on `frame`"""
    bpy.context.scene.frame_set(frame)
    lips = res.lips; W = lips.matrix_world
    # forward = direction the gorilla faces (its -Y in the rest pose turned with the chest)
    neck = arm.matrix_world @ arm.pose.bones[P + 'Spine2'].head
    fwd = W.translation - neck; fwd.z = 0; fwd.normalize()
    right = Vector((0, 0, 1)).cross(fwd).normalized() * -1.0
    res.elbow_target.matrix_world = Matrix.Translation(W.translation + fwd * (elbow_gap - 0.04) + right * 0.10 + Vector((0, 0, -0.03)))
    # forearm folds up and back toward its right shoulder (elbow points at the mouth), like a person kissing their elbow
    sh = arm.matrix_world @ arm.pose.bones[P + 'RightArm'].head
    res.hand_target.matrix_world = Matrix.Translation(sh + Vector((0, 0, 0.25)) + fwd * 0.05)
    # keep them fixed relative to their parents from now on
    bpy.context.view_layer.update()

"""Animation helpers: seated mocap composites (legs from a real seated clip, upper body from any other clip), camera keys."""
from lib import *
import mocap, sets
UPPER = ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'Shoulder', 'Arm', 'ForeArm', 'Hand')

def _is_upper(name):
    c = mocap.canonical(name)
    return c in ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'HeadTop_End') or 'Shoulder' in c or 'Arm' in c or 'Hand' in c

def seated_mix(arm, upper_seq, frames, start_frame=1, at=(0, 0, 0), sit_clip='sit_down_get_up', sit_t=2.0, lean=0.35, name='seated'):
    """Seated character for `frames` frames: hips + legs = one real seated mocap pose (CMU sit clip) held still on the seat,
    spine / head / arms = the mocap clip(s) in `upper_seq`, carried over relative to the hips. Character must face -Y. Returns Result."""
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    if arm.animation_data: arm.animation_data.action = None
    bpy.context.view_layer.update()
    T = mocap.Target(arm)
    sa = mocap.Sequence(fps=30); sa.add(sit_clip, start=sit_t, end=sit_t + 2 / 30)
    src, local, root, _ = sa.build(); MA, hA, sc = mocap.retarget(T, src, local, root)
    src, local, root, _ = upper_seq.build(); MB, hB, sc = mocap.retarget(T, src, local, root)
    F = frames; nb = MB.shape[0]
    idx = np.minimum(np.arange(F), nb - 1)
    M = np.repeat(MA[:1], F, axis=0).copy(); hips = np.repeat(hA[:1], F, axis=0).copy()
    ih = T.map['Hips']; Rh = MA[0, ih] @ T.R[ih].T          # seated hips orientation (delta from rest)
    Rl = mocap.slerp_mats(np.eye(3)[None], Rh[None], np.array([lean]))[0] if lean > 0 else np.eye(3)
    for f in range(F):
        DB = MB[idx[f], ih] @ T.R[ih].T
        rel = Rl @ mocap.rot_axis('Z', -mocap.yaw_of(DB))      # keep the clip's own posture, drop its travel / turning, add part of the seat's recline
        for i, n in enumerate(T.bnames):
            if _is_upper(n): M[f, i] = rel @ MB[idx[f], i]
    base = T.head('Hips')
    hips[:, 0] = at[0]; hips[:, 1] = at[1]; hips[:, 2] = hA[0, 2]
    act = mocap.write_action(T, M, hips, start_frame, name)
    r = mocap.Result(); r.action, r.M, r.hips, r.T, r.info, r.rad = act, M, hips, T, {}, None
    r.frames = (start_frame, start_frame + F - 1); r.floor_z = at[2]
    return r

def fit_chair(arm, chair, frame, at, squash=.012):
    """real lawn chair scaled / placed under the seated body at `frame`"""
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    hb = [pb for pb in arm.pose.bones if mocap.canonical(pb.name) == 'Hips'][0]; H = arm.matrix_world @ hb.head; butt = 1e9
    for o in mocap.body_meshes(arm):
        e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
        near = p[(np.linalg.norm(p[:, :2] - np.array(H)[:2], axis=1) < .13) & (p[:, 2] > H.z - .25)]
        if len(near): butt = min(butt, near[:, 2].min())
    s = (butt - at[2] + squash) / chair['seat_top']; chair.scale = (s, s, s); chair.location = (H.x, H.y + .10 * s, at[2]); return s

def key_cam(cam, tgt, keys, lens_keys=None):
    """keys: [(frame, cam_xyz, target_xyz)], smooth eased (bezier, auto-clamped) between keys; camera always aims at the target empty"""
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    for f, cl, tl in keys:
        cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
    for o in (cam, tgt):
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.handle_left_type = 'AUTO_CLAMPED'; k.handle_right_type = 'AUTO_CLAMPED'
    if lens_keys:
        for f, l in lens_keys:
            cam.data.lens = l; cam.data.keyframe_insert('lens', frame=f)

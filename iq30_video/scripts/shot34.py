"""shared helpers for the iq30 scenes 3-4 shot scripts: timing, people from mocap, cameras, PS1 pass + render loop."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json
import numpy as np
from mathutils import Vector, Matrix
from sets34 import *
from cast34 import load_role, fit_watch
from build import level_head, look_at, upright
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mocap'))
import mocap
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def ease_out(u): u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 2.2

SHOTS = {   # name: (start s, end s) - hard cuts between them
    '1': (0.00, 3.30), '2': (3.30, 6.10), '3': (6.10, 9.55), '4a': (9.55, 12.45), '4b': (12.45, 16.50), '5': (16.50, 18.60),
    '6': (18.60, 22.55), '7a': (22.55, 26.90), '7b': (26.90, 28.70), '8': (28.70, 33.40), '9': (33.40, 37.40),
    '10a': (37.40, 38.60), '10b': (38.60, 43.50), '11': (43.50, 47.30), '12': (47.30, 49.90)}
def shot_frames(n):
    a, b = SHOTS[n]; return fr(a), fr(b) - 1 if n != '12' else fr(b)

def new_scene(f0, f1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = f0; sc.frame_end = f1
    return sc

def ground_z(x, y):
    dg = bpy.context.evaluated_depsgraph_get()
    hit = bpy.context.scene.ray_cast(dg, Vector((x, y, 50)), Vector((0, 0, -1)))
    return hit[1].z if hit[0] else 0.0

def person(role, items, start_frame, at, heading, floor_z=None, smooth=1.5, fix_upright=True):
    """items: list of dicts for mocap.Sequence.add. Returns (arm, meshes, extra, res)."""
    floor_z = ground_z(*at) if floor_z is None else floor_z
    arm, ms, ex = load_role(role)
    arm.location = (at[0], at[1], floor_z); bpy.context.view_layer.update()
    seq = mocap.Sequence(fps=FPS)
    for it in items: seq.add(**it)
    res = mocap.apply(arm, seq, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z)
    if smooth:
        res.M = mocap.smooth(res.M, smooth)
        for k in range(len(res.M)):
            for j in range(res.M.shape[1]):
                u, _, vt = np.linalg.svd(res.M[k, j]); res.M[k, j] = u @ vt
        res.hips = mocap.smooth(res.hips, smooth); mocap.write_action(res.T, res.M, res.hips, start_frame, res.action.name)
    clamp_wrists(res); mocap.write_action(res.T, res.M, res.hips, start_frame, res.action.name)
    res.floor_z = floor_z; mocap.fix_floor(arm, res, tol=0.002)          # nothing of the body below the floor (toe dips on steps)
    if fix_upright and not os.environ.get('NO_UPRIGHT'): upright(arm, range(res.frames[0], res.frames[1] + 1))
    sc = bpy.context.scene; sl = json.loads(sc.get('slides', '{}'))
    sl[arm.name] = {s: round(float(res.info.get(s + '_slide_after_cm', 0.0)), 1) for s in ('Left', 'Right')}; sc['slides'] = json.dumps(sl)
    return arm, ms, ex, res

def person_travel(role, items, start_frame, at, want_dir, f_a, f_b, floor_z=None, iters=3):
    """like person(), but solves the heading so the hips TRAVEL along want_dir (x, y) between frames f_a..f_b
    (a clip's facing and its root path can differ)."""
    hd = math.degrees(math.atan2(want_dir[0], -want_dir[1]))
    arm, ms, ex, res = person(role, items, start_frame, at, hd, floor_z)
    for _ in range(iters):
        h = res.hips; fb = min(f_b - start_frame, len(h) - 1); d = h[fb, :2] - h[f_a - start_frame, :2]
        err = math.degrees(math.atan2(d[0] * want_dir[1] - d[1] * want_dir[0], d[0] * want_dir[0] + d[1] * want_dir[1]))
        print('TRAVEL', role, 'err', round(err, 1))
        if abs(err) < 3: break
        hd += err
        for o in ms + ex + [arm]: bpy.data.objects.remove(o)
        arm, ms, ex, res = person(role, items, start_frame, at, hd, floor_z)
    return arm, ms, ex, res

def clamp_wrists(res, max_deg=70.0):
    """CLAUDE.md 10.2: the hand never bends more than ~70-80 deg off the forearm - rotate it (and the fingers)
    back toward the forearm direction where the clip/IK exceeds max_deg."""
    T, M = res.T, res.M
    for s in ('Left', 'Right'):
        ih, ie = T.map[s + 'Hand'], T.map[s + 'ForeArm']
        desc = {ih}
        for j in T.order:
            if T.parent[j] in desc: desc.add(j)
        for f in range(len(M)):
            yh, yf = M[f, ih][:, 1], M[f, ie][:, 1]
            ang = math.degrees(math.acos(max(-1, min(1, float(yh @ yf) / (np.linalg.norm(yh) * np.linalg.norm(yf))))))
            if ang > max_deg:
                ax = np.cross(yh, yf); n = np.linalg.norm(ax)
                if n < 1e-6: continue
                R = mocap.rot_axis(ax / n, math.radians(ang - max_deg))
                for j in desc: M[f, j] = R @ M[f, j]
    return res

def key_cam(cam, f, pos, look, lens, roll=0.0):
    cam.location = pos; q = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y')
    if roll: q = q @ Matrix.Rotation(math.radians(roll), 4, 'Z').to_quaternion()
    cam.rotation_euler = q.to_euler(); cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)

def make_cam(fn, f0, f1):
    sc = bpy.context.scene
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.02; cam.data.clip_end = 900
    for f in range(f0, f1 + 1):
        pos, look, lens = fn(f, (f - f0) / max(1, f1 - f0)); key_cam(cam, f, pos, look, lens)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return cam

def light_day():
    world((0.62, 0.72, 0.9), 0.9); return sun((48, 0, 150), 3.2, (1.0, 0.94, 0.84))

def smooth_heads(sigma=1.6):
    sc = bpy.context.scene
    for arm in [o for o in sc.objects if o.type == 'ARMATURE' and o.animation_data and o.animation_data.action]:
        act = arm.animation_data.action
        for pb in arm.pose.bones:
            if mocap.canonical(pb.name) not in ('Head', 'Neck', 'Spine', 'Spine1', 'Spine2'): continue
            fcs = [act.fcurves.find('pose.bones["%s"].rotation_quaternion' % pb.name, index=i) for i in range(4)]
            if any(fc is None for fc in fcs): continue
            f0 = int(min(fc.keyframe_points[0].co[0] for fc in fcs)); f1 = int(max(fc.keyframe_points[-1].co[0] for fc in fcs))
            q = np.array([[fc.evaluate(f) for fc in fcs] for f in range(f0, f1 + 1)])
            for t in range(1, len(q)):
                if (q[t] * q[t - 1]).sum() < 0: q[t] *= -1
            r = int(3 * sigma) + 1; pad = np.concatenate([2 * q[:1] - q[r:0:-1], q, 2 * q[-1:] - q[-2:-r - 2:-1]])
            qs = mocap.smooth(pad, sigma)[r:r + len(q)]; qs /= np.linalg.norm(qs, axis=1, keepdims=True)
            for i, fc in enumerate(fcs):
                fc.keyframe_points.clear(); fc.keyframe_points.add(len(qs))
                fc.keyframe_points.foreach_set('co', np.stack([np.arange(f0, f1 + 1, dtype=float), qs[:, i]], 1).ravel())
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
                fc.update()

def finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP=1, samples=1):
    sc = bpy.context.scene
    smooth_heads()
    if MODE in ('ps1', 'blend'):
        ps1_apply([o for o in set_objs if o.type == 'MESH'], 128, 0.5)
        oo = [o for o in other_objs if o.type == 'MESH']
        ps1.textures(oo, 64); ps1.wobble(oo + char_meshes)
    if MODE == 'blend':
        sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'shot.blend')); os._exit(0)
    samples = int(os.environ.get('EEVEE_SAMPLES', samples))   # 1 = fast drafts; more removes the shadow speckle
    sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = samples; sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
    W, H = (480, 270) if MODE == 'ps1' else (960, 540)
    sc.render.resolution_x, sc.render.resolution_y = W, H
    os.makedirs(os.path.join(OUT, 'lo'), exist_ok=True); os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
    for f in range(F0, F1 + 1, STEP):
        sc.frame_set(f); p = os.path.join(OUT, 'lo', '%04d.png' % f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        if MODE == 'ps1': ps1.post(p, os.path.join(OUT, 'frames', '%04d.png' % f), (960, 540))
    os._exit(0)

def dress_street(st):
    props = []
    for i, y in enumerate(range(-20, 120, 14)):
        if abs(y - CROSS_Y) < 8: continue
        for lx in (-1.75, 1.75): props.append(make_arrow('ARROW_%d_%g' % (i, lx), (lx, y, 0.0), math.radians(180), 3.6, 1.0))
    sign, sp = make_stop_sign('STOPSIGN', (ROAD_W / 2 + 0.6, CROSS_Y + ROAD_W / 2 + 0.6, CURB_H), math.radians(180)); props += sp
    props += place_bank(st)
    return props

def set_qa(grips=(), contacts=()):
    sc = bpy.context.scene
    sc['grips'] = json.dumps(json.loads(sc.get('grips', '[]')) + [list(g) for g in grips])
    sc['contacts'] = json.dumps(json.loads(sc.get('contacts', '[]')) + [list(c) for c in contacts])

def key_obj(o, f, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)

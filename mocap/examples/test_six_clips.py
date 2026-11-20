"""Render test: 6 mocap clips on Mr Man Walking and Cool Man.

    python -I test_six_clips.py <dir with mr/scene.gltf and cool/scene.gltf> <out dir>

(run with Blender's python / the `bpy` module). Writes PNG stills and
report.json into <out dir>; make_sheets.py then builds the contact sheets.
"""
import sys, os, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import bpy, numpy as np
import mocap, scene_utils as su

CH, OUT = sys.argv[-2], sys.argv[-1]
os.makedirs(OUT, exist_ok=True)
CHARS = {'mr_man': 'mr/scene.gltf', 'cool_man': 'cool/scene.gltf'}

# name: (sequence items, still times in seconds, camera yaw, prop)
TESTS = {
    'walk': ([('walk', 0.0, 2.6, 0.3)], [0.2, 0.9, 1.5, 2.3], 35, None),
    'run': ([('walk', 0.2, 1.4, 0.3), ('run', 0.3, 2.6, 0.4)], [0.5, 1.2, 1.9, 2.8], 60, None),
    'sit_down': ([('sit_down_get_up', 0.3, 3.3, 0.3)], [0.2, 0.9, 1.6, 2.7], 55, 'chair'),
    'climb': ([('climb_ladder', 0.0, 4.5, 0.3)], [0.4, 1.3, 2.1, 3.3], 70, 'ladder'),
    'wave': ([('walk_casual', 0.2, 1.6, 0.3), ('wave', 0.6, 3.2, 0.5)], [0.6, 1.6, 2.3, 3.0], 25, None),
    'fall': ([('walk', 0.2, 1.3, 0.3), ('fall_rug_pull', 0.2, 3.3, 0.3)], [0.5, 1.2, 1.5, 3.4], 75, None),
}

report = {}
for tname, (items, times, yaw, prop) in TESTS.items():
    for cname, cpath in CHARS.items():
        t0 = time.time()
        su.clear()
        cam = su.stage((360, 480), 20)
        root, arm, meshes = su.import_character(os.path.join(CH, cpath), 1.8, (0, 0, 0))
        seq = mocap.Sequence(30)
        for clip, a, b, bl in items:
            seq.add(clip, start=a, end=b, blend=bl)
        res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
        lifted = mocap.fix_floor(arm, res)
        obstacles = []
        wood = su.mat('wood', (0.45, 0.28, 0.15), 0.7)
        if prop == 'chair':
            obstacles = mocap.fit_chair(arm, res, wood)
        elif prop == 'ladder':
            obstacles = mocap.fit_ladder(arm, res, su.mat('metal', (0.6, 0.6, 0.62), 0.35))
        hand_fix = mocap.fix_hands(arm, res, obstacles)
        print(f'== {tname} / {cname}  (hands lifted out of props by up to {hand_fix * 100:.1f} cm)')
        rep = mocap.check(arm, res, obstacles=obstacles)
        rep['floor_lift_cm'] = round(lifted * 100, 1)
        rep['frames'] = res.frames
        report[f'{tname}/{cname}'] = rep
        # stills
        T = res.T
        P = mocap.target_fk(T, res.M, res.hips)
        for t in times:
            f = min(int(round(t * 30)), len(P) - 1)
            bpy.context.scene.frame_set(res.frames[0] + f)
            c = P[f].mean(0) * 0 + (P[f, T.map['Hips']] * 0.6 + P[f, T.map['Head']] * 0.4)
            c[2] = max(c[2], 0.7) if tname != 'fall' else max(0.35, c[2])
            fy = math.degrees(mocap.yaw_of(res.M[f, T.map['Hips']] @ T.R[T.map['Hips']].T))
            su.aim(cam, c, 4.6 if tname != 'climb' else 5.2, fy + yaw, 10, 40)
            bpy.context.scene.render.filepath = os.path.join(OUT, f'{tname}_{cname}_{f:03d}.png')
            bpy.ops.render.render(write_still=True)
        print(f'   {time.time() - t0:.1f}s')

def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)): return o.item()
    return o
json.dump(clean(report), open(os.path.join(OUT, 'report.json'), 'w'), indent=1)

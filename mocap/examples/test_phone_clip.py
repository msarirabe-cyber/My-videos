"""Test a phone-video clip (made by ../phone_mocap.py) on the teen boy (Mixamo
rig, ARKit face shape keys), the Rocketbox mom (Biped rig, ARKit face shape keys)
and the PSX stubble man (psx_male_02, Mixamo rig, faces are swapped textures from
psx/approved_faces/sheet_dark_hair_stubble_man.jpg), alone and blended after a
CMU walk.

    python -I test_phone_clip.py <clip.bvh> <out dir> [t0 t1 ...]

(run with Blender's python / the `bpy` module). Writes workbench stills
(<test>_<character>_<frame>.png, front view) and report.json with mocap.check()
results plus a jitter number per character (95th percentile of bone rotation
acceleration, deg/frame^2, head/spine/hands) next to a CMU clip for comparison.
"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import bpy, numpy as np
import mocap, scene_utils as su

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
CLIP, OUT = args[0], args[1]
TIMES = [float(t) for t in args[2:]] or [0.5, 2.0, 3.5, 5.0, 6.5, 8.0]
os.makedirs(OUT, exist_ok=True)
CHARS = {'teen_boy': os.path.join(REPO, 'assets/characters/teen_boy/source/protagonist.fbx'),
         'mom': os.path.join(REPO, 'assets/characters/rocketbox_woman/source/Female_Adult_01_facial.fbx'),
         'stubble_man': os.path.join(REPO, 'assets/characters/psx/psx_male_02/source/Walking.fbx')}
HEIGHT = {'teen_boy': 1.72, 'mom': 1.68, 'stubble_man': 1.80}


def import_any(path, height):
    if not path.endswith('.fbx'):
        return su.import_character(path, height)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes)
    s = height / (hi[2] - lo[2])
    root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes)
    c = (lo + hi) / 2
    from mathutils import Vector
    root.location = root.location + Vector((-c[0], -c[1], -lo[2]))
    bpy.context.view_layer.update()
    return root, arm, meshes


def jitter(T, M):
    """95th percentile rotation acceleration (deg/frame^2) on head, spine, hands"""
    vals = []
    for c in ('Head', 'Spine1', 'Spine2', 'LeftHand', 'RightHand', 'LeftShoulder', 'RightShoulder'):
        i = T.j(c)
        if i is None:
            continue
        R = M[:, i]
        d1 = np.einsum('fji,fjk->fik', R[:-1], R[1:])            # frame-to-frame rotation
        ang = np.arccos(np.clip((np.trace(d1, axis1=1, axis2=2) - 1) / 2, -1, 1))
        vals.append(np.abs(np.diff(np.degrees(ang))))
    return float(np.percentile(np.concatenate(vals), 95))


def stage():
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_WORKBENCH'
    scn.display.shading.light = 'STUDIO'
    scn.display.shading.color_type = 'MATERIAL'
    scn.render.resolution_x, scn.render.resolution_y = 360, 480
    bpy.ops.mesh.primitive_plane_add(size=40)
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    scn.collection.objects.link(cam); scn.camera = cam
    return cam


TESTS = {
    'phone': ([(CLIP, 0.0, None, 0.3)], TIMES),
    'walk_then_phone': ([('walk', 0.0, 2.0, 0.3), (CLIP, 0.5, 6.0, 0.5)], [0.5, 1.5, 2.2, 3.0, 4.5, 6.5]),
}
report = {}
for tname, (items, times) in TESTS.items():
    for cname, cpath in CHARS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        cam = stage()
        root, arm, meshes = import_any(cpath, HEIGHT[cname])
        seq = mocap.Sequence(30)
        for clip, a, b, bl in items:
            seq.add(clip, start=a, end=b, blend=bl)
        res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
        lifted = mocap.fix_floor(arm, res)
        print(f'== {tname} / {cname}')
        rep = mocap.check(arm, res)
        rep['floor_lift_cm'] = round(lifted * 100, 1)
        rep['jitter_p95_deg'] = round(jitter(res.T, res.M), 2)
        rep['frames'] = res.frames
        report[f'{tname}/{cname}'] = rep
        T = res.T
        P = mocap.target_fk(T, res.M, res.hips)
        for t in times:
            f = min(int(round(t * 30)), len(P) - 1)
            bpy.context.scene.frame_set(res.frames[0] + f)
            c = P[f, T.map['Hips']].copy(); c[2] = 0.9
            su.aim(cam, c, 3.4, 0, 4, 45)
            bpy.context.scene.render.filepath = os.path.join(OUT, f'{tname}_{cname}_{f:03d}.png')
            bpy.ops.render.render(write_still=True)

# CMU reference for the jitter number
bpy.ops.wm.read_factory_settings(use_empty=True)
root, arm, meshes = import_any(CHARS['teen_boy'], HEIGHT['teen_boy'])
seq = mocap.Sequence(30); seq.add('wave', 0.3, 4.0)
res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
report['cmu_wave_reference/teen_boy'] = {'jitter_p95_deg': round(jitter(res.T, res.M), 2)}


def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)): return o.item()
    return o
json.dump(clean(report), open(os.path.join(OUT, 'report.json'), 'w'), indent=1)
print(json.dumps(clean({k: {kk: v for kk, v in r.items() if kk in ('jitter_p95_deg', 'floor_lift_cm')} for k, r in report.items()}), indent=1))

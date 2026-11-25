"""helpers shared by stills and shots: scene setup, cameras, rim lights, pose helpers"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import chars, mocap, set as S, props as P


def scene(res=(540, 960), samples=32):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
    scn.cycles.samples = samples; scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 6; scn.cycles.diffuse_bounces = 3; scn.cycles.glossy_bounces = 2; scn.cycles.transparent_max_bounces = 8
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.fps = 30
    scn.render.use_motion_blur = False
    scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam)
    scn.camera = cam; cam.data.sensor_width = 36
    return scn, cam


def aim(cam, loc, tgt, lens=35, roll=0.0):
    cam.location = loc; cam.data.lens = lens
    q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
    e = q.to_euler(); cam.rotation_euler = e
    if roll:
        cam.rotation_euler.rotate_axis('Z', math.radians(roll))


def rim(loc, tgt, energy=80, color=(0.6, 0.7, 1.0), size=1.0, name='rim'):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L = bpy.context.object; L.name = name; L.data.energy = energy; L.data.color = color; L.data.size = size
    L.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return L


def tag_new(before, key):
    for o in bpy.data.objects:
        if o not in before:
            o[key] = 1


def hands_to(res, f0, f1, targets, ease=6):
    """arm IK (mocap.arm_ik) so the wrists reach target points over frames [f0, f1]
    (relative to res.frames[0]); targets: {'Left': xyz, 'Right': xyz}. eased in/out."""
    T = res.T
    Pk = mocap.target_fk(T, res.M, res.hips)
    F = len(res.M)
    for side, tgt in targets.items():
        cur = Pk[:, T.map[side + 'Hand']]
        w = np.zeros(F)
        for f in range(F):
            if f0 <= f <= f1:
                w[f] = min(1.0, (f - f0 + 1) / ease, (f1 - f + 1) / ease) if ease else 1.0
        w = 0.5 - 0.5 * np.cos(np.pi * np.clip(w, 0, 1))
        goal = cur * (1 - w[:, None]) + to_local(res, tgt)[None] * w[:, None]
        res.M = mocap.arm_ik(T, res.M, res.hips, side, goal, Pk)
        Pk = mocap.target_fk(T, res.M, res.hips)
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)




# ------------------------------------------------------------------ placement
# mocap.apply(at=..., heading != 0) rotates the start position around the world origin and
# floor_z does not lift the body, so every character is retargeted at the origin facing -Y
# and then placed with a parent 'holder' empty (translation + heading + floor height).
from mathutils import Matrix


def holder(c):
    if getattr(c, 'holder', None) is None:
        h = bpy.data.objects.new(c.name + '_holder', None); bpy.context.scene.collection.objects.link(h)
        c.root.parent = h
        c.holder = h
    return c.holder


def apply(c, seq, at=(0, 0), heading=0.0, floor_z=0.038, start_frame=1):
    h = holder(c)
    h.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    res = mocap.apply(c.arm, seq, start_frame=start_frame, at=(0, 0), heading=0)
    h0 = res.hips[0]
    # put the first-frame hips exactly at `at`
    h.matrix_world = Matrix.Translation((at[0], at[1], floor_z)) @ Matrix.Rotation(math.radians(heading), 4, 'Z') @ Matrix.Translation((-h0[0], -h0[1], 0))
    bpy.context.view_layer.update()
    res.holder = h
    return res


def W(res):
    return np.array(res.holder.matrix_world) if getattr(res, 'holder', None) else np.eye(4)


def joint(res, name, f):
    Pk = mocap.target_fk(res.T, res.M, res.hips)
    p = Pk[f, res.T.map[name]]
    m = W(res)
    return m[:3, :3] @ p + m[:3, 3]


def to_local(res, p):
    m = np.linalg.inv(W(res))
    return m[:3, :3] @ np.array(p) + m[:3, 3]

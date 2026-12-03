"""scene 14 (night) helpers: extra crowd roles, night street + grass verge, salad bowls (linked copies of
props1215/salad_bowl.blend), glow sticks lying on the ground, rim light, a shooting star, a fungus bite for the hand."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, HERE + '/../scripts1011'); sys.path.insert(0, HERE + '/../scripts68')
import cast1215                                   # noqa - registers 12-15 roles (argue_a/b, friend_a/b)
import cast34
from s10lib import *                              # noqa
import sets1215 as S1215
from props1215 import make_glowstick, make_candle
from build import mat, noise_image
import bmesh

ROLES14 = {
    'night_red':    ('hs', None, 1.78, False, 'Night diner - psx_high_school, original red jacket'),
    'night_blue':   ('male02', 'driver', 1.77, False, 'Night diner - psx_male_02, blue jacket, red tee'),
    'night_dark':   ('man', None, 1.78, False, 'Night diner - psx_man, own dark clothes'),
    'night_purple': ('hs', 'purple', 1.78, False, 'Night diner - psx_high_school, purple jacket'),
    'night_green':  ('male02', 'walker', 1.77, False, 'Night diner - psx_male_02, green jacket'),
    'night_navy':   ('hs', 'suit', 1.79, False, 'Night diner - psx_high_school, navy jacket'),
    'night_black':  ('man', 'suit', 1.79, False, 'Night diner - psx_man, black jacket'),
    'night_teal':   ('hs', 'driver', 1.78, False, 'Night diner - psx_high_school, teal jacket'),
    'night_grey':   ('male02', 'suit', 1.77, False, 'Night diner - psx_male_02, grey suit'),
}
cast34.CAST.update(ROLES14)

GRASS_X = (3.6, 6.2)        # grass verge on the right sidewalk (x), top z = CURB_H + 0.01
GRASS_Z = CURB_H + 0.01

def build_night_street():
    st, bld = build_street11()
    m = mat('grass14', (0.12, 0.22, 0.07), rough=0.95, img=noise_image('grass14_n', (0.12, 0.22, 0.07), 0.05, 64, 14))
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts: v.co.x = GRASS_X[0] if v.co.x < 0 else GRASS_X[1]; v.co.y = -40 if v.co.y < 0 else 40
    me = bpy.data.meshes.new('GRASS14'); bm.to_mesh(me); bm.free()
    g = bpy.data.objects.new('GRASS14', me); bpy.context.scene.collection.objects.link(g); g.location.z = GRASS_Z
    sol = g.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.01; sol.offset = -1
    uv = me.uv_layers.new()
    for li, l in enumerate(me.loops):
        co = me.vertices[l.vertex_index].co; uv.data[li].uv = (co.x / 2.0, co.y / 2.0)
    me.materials.append(m)
    return st + [g], bld

def night_light():
    bg, moon, rim = S1215.look_night()
    bpy.context.scene.view_settings.exposure = 1.9
    moon.data.energy = 0.55
    return bg, moon, rim

_BOWL = []
def bowl(name, loc, rz=0.0):
    """linked copy of the baked salad bowl (BOWL + SALAD meshes share data)."""
    if not _BOWL:
        P = os.path.join(HERE, '..', 'props1215', 'salad_bowl.blend')
        with bpy.data.libraries.load(P) as (a, b): b.objects = list(a.objects)
        _BOWL.extend(b.objects)
        for o in _BOWL: bpy.context.scene.collection.objects.link(o)
        root = [o for o in _BOWL if o.type == 'EMPTY'][0]; root.location = (0, 0, -50)
    src = {o.name.split('.')[0]: o for o in _BOWL}
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    out = [root]
    for k in ('BOWL', 'SALAD'):
        o = bpy.data.objects.new(name + '_' + k, src[k].data); bpy.context.scene.collection.objects.link(o)
        o.parent = root; o.matrix_parent_inverse = Matrix(); o.location = src[k].location; o.rotation_euler = src[k].rotation_euler
        out.append(o)
    root.location = loc; root.rotation_euler.z = rz
    return out

def glow(name, loc, rz, color=(0.3, 1.0, 0.35)):
    g = make_glowstick(name, color); g.location = (loc[0], loc[1], loc[2] + 0.006); g.rotation_euler = (0, math.radians(90), rz)
    for c in g.children:
        if c.type == 'LIGHT':
            c.data.energy = 22; c.data.shadow_soft_size = 0.01   # tiny source: no speckled soft-shadow noise at 1 sample
    return g

def bite(name):
    """one toe-fungus chunk (same generator as the scene 7 salad) for a hand to carry to the mouth."""
    import toeprops as T
    c, parts = T.fungus_chunk(name, seed=7, size=0.022)
    return c, parts

def shooting_star(f0, f1, p0, p1):
    """thin emissive streak crossing the sky between frames f0..f1 (fades in and out); built 'particle'."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.35, depth=40.0)
    o = bpy.context.object; o.name = 'SHOOTING_STAR'
    d = Vector(p1) - Vector(p0); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    m = bpy.data.materials.new('star_streak'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (0.85, 0.92, 1.0, 1)
    o.data.materials.append(m); s = b.inputs['Emission Strength']
    s.default_value = 9.0   # constant: a fading emission over a black base read as a dark streak
    for f, t in ((f0, 0.0), (f1, 1.0)):
        o.location = Vector(p0).lerp(Vector(p1), t); o.keyframe_insert('location', frame=f)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 - 2); o.hide_render = False; o.keyframe_insert('hide_render', frame=f0 - 1)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f1 + 1)
    return o

def _mesh_pts(ms, f):
    sc = bpy.context.scene; sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in ms:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = np.array(e.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
        P.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
    return np.concatenate(P)

def seat_ground(ac, z, tol=0.004):
    """sitting on the ground: the retarget leaves the butt ~12-15 cm above the floor (feet are what touch).
    Lower the hips so the seat touches the floor; leg IK keeps the feet where they were; the hands are held where
    the clip puts them (so a hand resting on the ground stays ON the ground). Call before any reach()."""
    T = ac.res.T; n = len(ac.res.M); f0 = ac.res.frames[0]
    fs = list(range(f0, f0 + n, 4)) + [f0 + n - 1]; ds = []
    hb = [b.name for b in ac.a.pose.bones if mocap.canonical(b.name) == 'Hips'][0]
    for f in fs:
        P = _mesh_pts(ac.ms, f); bpy.context.view_layer.update()
        hp = np.array(ac.a.matrix_world @ ac.a.pose.bones[hb].head)
        near = P[np.linalg.norm(P[:, :2] - hp[:2], axis=1) < 0.17]
        ds.append(near[:, 2].min() - z - tol)
    drop = np.interp(np.arange(f0, f0 + n), fs, ds)
    drop = mocap.smooth(drop[:, None], 3.0)[:, 0]
    print('SEAT', ac.role, 'drop %.3f..%.3f' % (drop.min(), drop.max()))
    if drop.max() < 0.01: return 0.0
    drop = np.maximum(drop, 0.0)
    P0 = ac.P().copy()
    ac.res.hips = ac.res.hips.copy(); ac.res.hips[:, 2] -= drop
    for side in ('Left', 'Right'):
        ac.res.M = mocap.leg_ik(T, ac.res.M, ac.res.hips, side, P0[:, T.map[side + 'Foot']])
    ac._P = None
    for side in ('Left', 'Right'):
        ac.reach(side, f0 - 1000, f0 + n + 1000, P0[:, T.map[side + 'Hand']], None, None, 1)
    mocap.write_action(T, ac.res.M, ac.res.hips, f0, ac.res.action.name)
    return drop

def finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP=1, samples=1):
    """shot34.finish with the engine picked by env ENGINE14 (EEVEE default; CYCLES: 12 samples + OpenImageDenoise,
    Standard view, no motion blur - software GL makes EEVEE slow in this container)."""
    if os.environ.get('ENGINE14', 'EEVEE') != 'CYCLES':
        return shot34.finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP, samples)
    import bpy as _b
    orig = _b.ops.render.render
    sc = _b.context.scene
    class _R:
        def __call__(self, *a, **k):
            sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES14', 12)); sc.cycles.use_denoising = True
            sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.render.use_motion_blur = False; sc.view_settings.view_transform = 'Standard'
            sc.render.film_transparent = False; sc.cycles.device = 'CPU'
            return orig(*a, **k)
    _b.ops.render.render = _R()
    return shot34.finish(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP, samples)

def pinch_off(a, side, f, r=0.011):
    """offset (hand-bone frame, for in_hand(..., rz=0)) that puts a small round bite of radius r between the thumb tip
    and the index fingertip of a gentle pinch pose, so autogrip closes the fingers ONTO it (no gap, no sinking)."""
    from mathutils import Quaternion
    sc = bpy.context.scene; sc.frame_set(f)
    pose = {'Index': (35, 35, 25), 'Thumb': (15, 25, 25)}; tips = {}; set_ = []
    for F, ch in __import__('grip34').bones(a, side):
        if F not in pose: continue
        for k, bn in enumerate(ch):
            pb = a.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(pose[F][k])); set_.append(pb)
        bpy.context.view_layer.update(); tips[F] = a.matrix_world @ a.pose.bones[ch[-1]].tail
    mid = (tips['Index'] + tips['Thumb']) / 2
    Mh = hand_mat(a, side, f); Mn = Matrix.LocRotScale(Mh.translation, Mh.to_quaternion(), None)
    loc = Mn.inverted() @ mid
    loc.z -= r * 0.5                                    # a touch toward the palm: the pads close on it
    for pb in set_: pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    print('PINCH', a.name, f, tuple(round(v, 3) for v in loc), 'tips %.3f apart' % (tips['Index'] - tips['Thumb']).length)
    return tuple(loc)

def snug(c, parts, ms, hand_p, f, gap=0.0015):
    """after autogrip: slide the held bite (Child-Of the hand, root c) toward the nearest skin point so it rests ON the
    fingers (gap ~1.5 mm) instead of hanging in the air between them. hand_p = world hand position at f."""
    from scipy.spatial import cKDTree
    H = _mesh_pts(ms, f); H = H[np.linalg.norm(H - np.array(hand_p), axis=1) < 0.25]
    B = _mesh_pts(parts, f)
    d, i = cKDTree(H).query(B, k=1); j = int(np.argmin(d))
    if d[j] <= gap: return 0.0
    dw = Vector(H[i[j]] - B[j]); dw = dw.normalized() * (d[j] - gap)
    P3 = (c.matrix_world @ c.matrix_basis.inverted()).to_3x3()       # parent-side transform the local offset goes through
    c.location = c.location + P3.inverted() @ dw
    bpy.context.view_layer.update(); print('SNUG', c.name, f, '%.1f mm' % (d[j] * 1000))
    return float(d[j])

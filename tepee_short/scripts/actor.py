"""Awinita: load the cast character and drive her 100% from CMU mocap (see ../ACTIONS.md)."""
import bpy, sys, os, math
import numpy as np
from common import *
AW = os.path.join(REPO, "assets/characters/cast/awinita")
sys.path[:0] = [os.path.join(AW, "scripts"), os.path.join(REPO, "mocap")]
import mocap, posefix, face
_fp = mocap.foot_plant
mocap.foot_plant = lambda *a, **k: _fp(*a, **{**k, 'blend': 8})
posefix.foot_plant = mocap.foot_plant

# (segment start time s, at (x, y), heading deg (0 = towards -Y, 90 = towards +X), [(clip, start, end, turn)])
SEGMENTS = [
    (0.85, (-5.55, -2.4), 90, [("walk", 0.5, 2.35, 0), ("point", 9.6, 12.0, 0), ("idle_still", 1.0, 3.8, 0),
                                ("point", 4.9, 6.7, 0), ("point_direct_traffic", 20.1, 21.0, 0),
                                ("point_direct_traffic", 17.9, 18.75, 0), ("idle_still", 4.0, 4.8, 0), ("point_direct_traffic", 6.0, 8.4, 0),
                                ("idle_still", 3.0, 11.0, 0, 0.7)]),
    (18.9, (1.30, 0.0), -90, [("idle_still", 1.0, 4.95, 0), ("walk", 3.0, 5.6, 25), ("walk", 3.0, 4.1, 0), ("idle_still", 1.0, 2.2, 0),
                                ("point", 4.9, 6.5, 0), ("idle_still", 1.0, 11.4, 0, 0.7)]),
    (40.0, None, -90, [("walk", 3.0, 4.1, 0), ("idle_still", 2.0, 11.4, 0), ("walk", 0.4, 3.0, 0)]),
]
NODS = [15.3, 21.0, 44.9]


def load():
    path = os.path.join(AW, "awinita.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for im in bpy.data.images:                       # textures are relative to the character's .blend
        if im.source == 'FILE' and im.filepath:
            cand = os.path.join(AW, "textures", os.path.basename(bpy.path.abspath(im.filepath)))
            if os.path.isfile(cand):
                im.filepath = cand; im.reload()
    coll = bpy.data.collections.new("Awinita"); bpy.context.scene.collection.children.link(coll)
    for o in objs:
        coll.objects.link(o)
    return bpy.data.objects["Awinita.rig"], objs


def merge_into(master, act, last_frame):
    for fc in act.fcurves:
        m = master.fcurves.find(fc.data_path, index=fc.array_index)
        if m is None:
            m = master.fcurves.new(fc.data_path, index=fc.array_index, action_group=fc.group.name if fc.group else "")
        n0 = len(m.keyframe_points)
        co = np.empty(len(fc.keyframe_points) * 2); fc.keyframe_points.foreach_get("co", co)
        co = co.reshape(-1, 2); co = co[co[:, 0] <= last_frame].ravel()
        m.keyframe_points.add(len(co) // 2)
        allco = np.empty(len(m.keyframe_points) * 2); m.keyframe_points.foreach_get("co", allco)
        allco[n0 * 2:] = co
        m.keyframe_points.foreach_set("co", allco)
        for k in m.keyframe_points:
            k.interpolation = 'LINEAR'
        m.update()


def animate(rig):
    master = bpy.data.actions.new("awinita_tepee")
    results = []
    for si, (t0, at, hd, items) in enumerate(SEGMENTS):
        t_next = SEGMENTS[si + 1][0] if si + 1 < len(SEGMENTS) else DUR + 0.2
        seq = mocap.Sequence()
        for it in items:
            clip, a, b, turn = it[:4]; sp = it[4] if len(it) > 4 else 1.0
            seq.add(clip, start=a, end=b, blend=0.4, turn=turn, speed=sp)
        if at is None:                      # continue exactly where the previous segment ended
            h = results[-1].hips[F(t0) - results[-1].frames[0]]
            at = (float(h[0]), float(h[1]))
        res = posefix.apply_clean(rig, seq, start_frame=F(t0), at=at, heading=hd, name=f"seg_{t0}", sigma=1.8, sigma2=2.4)
        posefix.smooth_action_upper(rig, res.action, 1.6, 2.8)
        for tn in NODS:
            if res.frames[0] + 10 < F(tn) < res.frames[1] - 30:
                mocap.nod(rig, res, F(tn), count=1, deg=8.0, cycle=0.6)
        posefix.relax_hands(rig, frame=None)
        results.append(res)
        print("SEG", t0, "frames", res.frames, "marks", res.info.get('marks'))
        assert res.frames[1] >= F(t_next) - 1, ("segment too short", t0, res.frames, F(t_next))
        merge_into(master, res.action, F(t_next) - 1)
    rig.animation_data.action = master
    ground_moccasins(rig)
    # strip finger keys (mocap has none useful) and set the relaxed hand pose
    posefix.relax_hands(rig)
    # visibility: hidden before the first segment
    return results


def ground_moccasins(rig):
    """per frame, raise/lower her so the lowest moccasin point rests ON the ground (0-3 mm): the mocap plants the
    body's soles, but the moccasins are a little thicker and the toes roll below the floor during steps"""
    import bpy
    from scipy.ndimage import gaussian_filter1d
    sh = [o for o in bpy.data.objects if o.parent == rig and "shoes" in o.name][0]
    sc = bpy.context.scene; lows = []
    for f in range(1, NF + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        e = sh.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        c = np.empty(n * 3); me.vertices.foreach_get("co", c)
        mw = np.array(e.matrix_world); z = c.reshape(n, 3) @ mw[2, :3] + mw[2, 3]
        lows.append(float(z.min())); e.to_mesh_clear()
    lows = np.array(lows)
    off = 0.0015 - lows                                    # lowest point to +1.5 mm
    # gentle smoothing, but never let a smoothed value push a foot below the floor
    from scipy.ndimage import maximum_filter1d
    sm = gaussian_filter1d(off, 2.0)
    deficit = np.maximum(off - sm, 0.0)                       # where smoothing would leave a foot below the floor
    off = sm + gaussian_filter1d(maximum_filter1d(deficit, 5), 1.5) * 1.1
    z0 = rig.location.z
    for f in range(1, NF + 1):
        rig.location.z = z0 + off[f - 1]; rig.keyframe_insert("location", index=2, frame=f)
    print("GROUND offset range mm", round(off.min() * 1000, 1), round(off.max() * 1000, 1))


def hips_at(results, t):
    f = F(t)
    best = None
    for r in results:
        if r.frames[0] <= f <= r.frames[1]:
            return r.hips[f - r.frames[0]]
        if f > r.frames[1]:
            best = r.hips[-1]
    return best if best is not None else results[0].hips[0]

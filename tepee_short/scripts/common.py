"""Shared helpers for tepee_short (timing, materials, keying, meshes)."""
import bpy, math, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PH = os.environ.get("PH_DIR", "/tmp/claude-0/ph")
FPS = 30
DUR = 51.6
NF = int(round(DUR * FPS))


def F(t):
    return int(round(t * FPS)) + 1


def T(f):
    return (f - 1) / FPS


def ss(x):                       # smoothstep 0..1
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_out(x):                 # fast start, soft landing
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ramp(t, t0, t1, f=ss):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return f((t - t0) / (t1 - t0))


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def mesh_obj(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    link(o)
    if mat:
        me.materials.append(mat)
    return o


def node(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = node(nt, 'ShaderNodeOutputMaterial', (600, 0))
    return m, nt, out


def key_series(owner, path, values, frames, index=-1):
    """insert keys (LINEAR) for a sequence of values at frames; values scalar or tuple"""
    for f, v in zip(frames, values):
        setattr(owner, path, v) if index < 0 else getattr(owner, path).__setitem__(index, v)
        owner.keyframe_insert(path, frame=f, index=index)
    linearize(owner)


def linearize(idblock):
    ad = getattr(idblock, "animation_data", None)
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'


def key_value(sock, pairs):
    """pairs: [(t, value)], smooth BEZIER keys on a node socket default_value"""
    for t, v in pairs:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=F(t))


def vis(obj, ranges):
    """visible only inside [(t0, t1), ...] (render + viewport), constant keys"""
    obj.hide_render = True; obj.hide_viewport = True
    obj.keyframe_insert("hide_render", frame=1); obj.keyframe_insert("hide_viewport", frame=1)
    for t0, t1 in ranges:
        for t, h in ((t0, False), (t1, True)):
            obj.hide_render = h; obj.hide_viewport = h
            obj.keyframe_insert("hide_render", frame=F(t)); obj.keyframe_insert("hide_viewport", frame=F(t))
    for fc in obj.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


def quat_from_z(d):
    return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())

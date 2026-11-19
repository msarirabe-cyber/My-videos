"""Animation helpers: rig reset, baking keys (no quaternion flips), camera keys with hard cuts, object lists for checks."""
import bpy, math
from mathutils import Vector, Matrix
import lib_char as C

_last_q = {}


def reset(arm):
    for p in arm.pose.bones:
        p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0); p.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def key_all(arm, root, f, bones=True):
    if bones:
        for p in arm.pose.bones:
            k = (arm.name, p.name); q = p.rotation_quaternion.copy()
            if k in _last_q and _last_q[k].dot(q) < 0:
                q.negate(); p.rotation_quaternion = q
            _last_q[k] = q.copy()
            p.keyframe_insert("rotation_quaternion", frame=f)
            if p.name.split(":")[-1].startswith("Hips"): p.keyframe_insert("location", frame=f)
    if root.rotation_mode != 'XYZ': root.rotation_mode = 'XYZ'
    root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
    root.keyframe_insert("scale", frame=f)


def key_obj(o, f, rot=True):
    if o.rotation_mode not in ('XYZ',): o.rotation_mode = 'XYZ'
    o.keyframe_insert("location", frame=f)
    if rot: o.keyframe_insert("rotation_euler", frame=f)


def key_hide(objs, f, hidden):
    for o in objs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=f)
        o.hide_viewport = hidden; o.keyframe_insert("hide_viewport", frame=f)


def fcurves_of(obj):
    ad = obj.animation_data
    if not ad or not ad.action: return []
    try:
        return list(ad.action.fcurves)
    except AttributeError:
        out = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out


def set_interp(obj, frames, interp='CONSTANT'):
    for fc in fcurves_of(obj):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in frames: kp.interpolation = interp


def objs_of(name):
    return [o for o in bpy.data.objects if o.name.startswith(name)]


def meshes_of(name, exclude=("Footwear", "Shoesmat"), only_visible=True):
    out = []
    for o in objs_of(name):
        if o.type != 'MESH': continue
        if only_visible and o.hide_render: continue
        mn = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else ""
        if any(k in mn for k in exclude): continue
        out.append(o)
    return out


class Cam:
    """One camera for a shot: keyframes on location / look-at target / lens; cut() makes the jump instant."""
    def __init__(self, sc, name="Cam"):
        self.cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(self.cam); sc.camera = self.cam
        self.cam.data.clip_end = 8000; self.cam.data.clip_start = 0.02; self.cam.data.sensor_width = 36
        self.tgt = bpy.data.objects.new(name + "Tgt", None); sc.collection.objects.link(self.tgt)
        c = self.cam.constraints.new('TRACK_TO'); c.target = self.tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        self.cuts = []

    def key(self, f, loc, look, lens=None):
        self.cam.location = Vector(loc); self.cam.keyframe_insert("location", frame=f)
        self.tgt.location = Vector(look); self.tgt.keyframe_insert("location", frame=f)
        if lens is not None:
            self.cam.data.lens = lens; self.cam.data.keyframe_insert("lens", frame=f)

    def cut(self, f_before):
        """A hard cut between f_before and f_before + 1."""
        self.cuts.append(f_before)

    def finish(self):
        # every cut needs a key ON the last frame before it, or the camera glides into the next shot
        for o in (self.cam, self.tgt, self.cam.data):
            for fc in fcurves_of(o):
                have = {int(round(k.co.x)) for k in fc.keyframe_points}
                for f in self.cuts:
                    if f not in have:
                        prev = [k for k in fc.keyframe_points if k.co.x < f]
                        if prev:   # hold the shot's last keyed value up to the cut (no glide toward the next shot)
                            fc.keyframe_points.insert(f, max(prev, key=lambda k: k.co.x).co.y, options={'FAST'})
                fc.update()
        for o in (self.cam, self.tgt, self.cam.data):
            set_interp(o, set(self.cuts), 'CONSTANT')

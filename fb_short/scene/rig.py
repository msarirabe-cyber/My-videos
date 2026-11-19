"""Rig-agnostic posing for the two Mixamo-rigged glTF characters.

A Pose holds per-bone local basis transforms (loc, quat) for the deform bones.
It can be filled from a built-in action, then edited with armature-space
operations (aim a bone, 2-bone IK, rotate about a world axis, finger curl).
Poses are baked into a fresh action at the end.
"""
import bpy, re, math
from mathutils import Vector, Matrix, Quaternion


def short(n):
    return re.sub(r'_\d+$', '', n).replace('mixamorig:', '')


FINGERS = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']


class Rig:
    def __init__(self, arm, root):
        self.arm = arm
        self.root = root  # top empty we animate
        self.names = []
        self.pb = {}
        self.parent = {}
        self.rest = {}
        for b in arm.data.bones:
            if not b.name.startswith('mixamorig:'):
                continue
            n = short(b.name)
            self.names.append(n)
            self.pb[n] = arm.pose.bones[b.name]
            self.rest[n] = b.matrix_local.copy()
            p = b.parent
            self.parent[n] = short(p.name) if (p and p.name.startswith('mixamorig:')) else None
        self.relrest = {}
        for n in self.names:
            p = self.parent[n]
            self.relrest[n] = (self.rest[p].inverted() @ self.rest[n]) if p else self.rest[n].copy()
        # order parents first
        order, seen = [], set()

        def visit(n):
            if n in seen:
                return
            if self.parent[n]:
                visit(self.parent[n])
            seen.add(n)
            order.append(n)
        for n in self.names:
            visit(n)
        self.order = order
        for n in self.names:
            self.pb[n].rotation_mode = 'QUATERNION'
        # root->armature fixed offset (import hierarchy)
        bpy.context.view_layer.update()
        self.root_base = root.matrix_world.copy()
        self.root_scale = root.scale.copy()
        self.root_rot = root.matrix_basis.to_quaternion().to_euler("XYZ")
        root.rotation_mode = "XYZ"
        root.rotation_euler = self.root_rot
        self.arm_off = root.matrix_world.inverted() @ arm.matrix_world
        self.fcache = {}
        self.frames = {}

    # ------------------------------------------------------------ actions
    def _fcurves(self, action):
        if action.name in self.fcache:
            return self.fcache[action.name]
        d = {}
        for l in action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for f in cb.fcurves:
                        m = re.match(r'pose\.bones\["(.+)"\]\.(\w+)', f.data_path)
                        if not m or not m.group(1).startswith('mixamorig:'):
                            continue
                        d[(short(m.group(1)), m.group(2), f.array_index)] = f
        self.fcache[action.name] = d
        return d

    def sample(self, action, frame, inplace=None):
        """Pose from an action at a (float) frame. inplace=(axis_index, cycle_len_frames, start)
        removes root drift on that hips-local axis."""
        fc = self._fcurves(action)
        p = Pose(self)
        for n in self.names:
            loc = Vector([fc[(n, 'location', i)].evaluate(frame) if (n, 'location', i) in fc else 0.0 for i in range(3)])
            if (n, 'rotation_quaternion', 0) in fc:
                q = Quaternion([fc[(n, 'rotation_quaternion', i)].evaluate(frame) for i in range(4)])
                q.normalize()
            else:
                q = Quaternion()
            p.basis[n] = [loc, q]
        return p

    def rest_pose(self):
        p = Pose(self)
        for n in self.names:
            p.basis[n] = [Vector((0, 0, 0)), Quaternion()]
        return p

    # ------------------------------------------------------------ root
    def root_matrix(self, loc, yaw):
        """World matrix of root empty: yaw=0 means facing -Y (import default)."""
        from mathutils import Euler
        e = Euler((self.root_rot.x, self.root_rot.y, yaw), 'XYZ')
        return Matrix.Translation(loc) @ e.to_matrix().to_4x4() @ Matrix.Diagonal(self.root_scale.to_4d())

    def arm_matrix(self, loc, yaw):
        return self.root_matrix(loc, yaw) @ self.arm_off

    # ------------------------------------------------------------ baking
    def store(self, frame, pose, loc, yaw, hide=False):
        self.frames[frame] = (pose, Vector(loc), yaw, hide)

    def bake(self, extra_objects=()):
        arm, root = self.arm, self.root
        if arm.animation_data is None:
            arm.animation_data_create()
        for t in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(t)
        act = bpy.data.actions.new(arm.name + '_baked')
        arm.animation_data.action = act
        frames = sorted(self.frames)
        prevq = {}
        data = {}
        rdata = {'location': [[], [], []], 'rotation_euler': [[], [], []]}
        hide = []
        for f in frames:
            pose, loc, yaw, h = self.frames[f]
            for n in self.names:
                l, q = pose.basis[n]
                q = q.copy()
                if n in prevq:
                    q.make_compatible(prevq[n])
                prevq[n] = q
                for i in range(3):
                    data.setdefault((n, 'location', i), []).append((f, l[i]))
                for i in range(4):
                    data.setdefault((n, 'rotation_quaternion', i), []).append((f, q[i]))
            for i in range(3):
                rdata['location'][i].append((f, loc[i]))
            rdata['rotation_euler'][2].append((f, yaw))
            hide.append((f, h))
        for (n, prop, i), pts in data.items():
            path = 'pose.bones["%s"].%s' % (self.pb[n].name, prop)
            fc = act.fcurve_ensure_for_datablock(arm, path, index=i)
            fc.keyframe_points.add(len(pts))
            fc.keyframe_points.foreach_set('co', [c for p in pts for c in p])
            fc.keyframe_points.foreach_set('interpolation', [1] * len(pts))  # LINEAR
            fc.update()
        if root.animation_data is None:
            root.animation_data_create()
        ract = bpy.data.actions.new(root.name + '_path')
        root.animation_data.action = ract
        root.rotation_mode = 'XYZ'
        root.rotation_euler = (math.radians(90), 0, 0) if False else root.rotation_euler
        for prop, arrs in rdata.items():
            for i, pts in enumerate(arrs):
                if not pts:
                    continue
                fc = ract.fcurve_ensure_for_datablock(root, prop, index=i)
                fc.keyframe_points.add(len(pts))
                fc.keyframe_points.foreach_set('co', [c for p in pts for c in p])
                fc.keyframe_points.foreach_set('interpolation', [1] * len(pts))
                fc.update()
        # visibility: hide_render on every mesh under the root (+extras)
        objs = [o for o in all_children(root) if o.type == 'MESH' and not o.name.endswith('_removed')] + list(extra_objects)
        for o in objs:
            if o.animation_data is None:
                o.animation_data_create()
            a = o.animation_data.action or bpy.data.actions.new(o.name + '_vis')
            o.animation_data.action = a
            for path in ('hide_render', 'hide_viewport'):
                fc = a.fcurve_ensure_for_datablock(o, path)
                fc.keyframe_points.add(len(hide))
                fc.keyframe_points.foreach_set('co', [c for f, h in hide for c in (f, float(h))])
                fc.keyframe_points.foreach_set('interpolation', [0] * len(hide))  # CONSTANT
                fc.update()


def all_children(o):
    out = [o]
    for c in o.children:
        out += all_children(c)
    return out


class Pose:
    def __init__(self, rig):
        self.rig = rig
        self.basis = {}
        self._M = None

    def copy(self):
        p = Pose(self.rig)
        p.basis = {n: [l.copy(), q.copy()] for n, (l, q) in self.basis.items()}
        return p

    # armature-space pose matrices
    @property
    def M(self):
        if self._M is None:
            r = self.rig
            M = {}
            for n in r.order:
                l, q = self.basis[n]
                B = Matrix.Translation(l) @ q.to_matrix().to_4x4()
                p = r.parent[n]
                M[n] = (M[p] @ r.relrest[n] @ B) if p else (r.relrest[n] @ B)
            self._M = M
        return self._M

    def dirty(self):
        self._M = None

    def head(self, n):
        return self.M[n].translation.copy()

    def axis(self, n, i):
        return self.M[n].to_3x3().col[i].normalized()

    def set_rot(self, n, R):
        """Set bone so its armature-space rotation equals R (3x3)."""
        r = self.rig
        p = r.parent[n]
        PM = (self.M[p] @ r.relrest[n]) if p else r.relrest[n]
        q = (PM.to_3x3().normalized().inverted() @ R).to_quaternion()
        self.basis[n][1] = q
        self.dirty()

    def rot_world(self, n, axis, ang):
        R = Matrix.Rotation(ang, 3, Vector(axis).normalized()) @ self.M[n].to_3x3().normalized()
        self.set_rot(n, R)

    def aim(self, n, d, up=None):
        """Point bone Y along d (armature space). If up given, bone Z goes toward up."""
        d = Vector(d).normalized()
        cur = self.M[n].to_3x3().normalized()
        if up is None:
            q = cur.col[1].rotation_difference(d)
            self.set_rot(n, q.to_matrix() @ cur)
        else:
            z = Vector(up)
            z = (z - d * z.dot(d)).normalized()
            x = d.cross(z)
            R = Matrix((x, d, z)).transposed()
            self.set_rot(n, R)

    def ik(self, a, b, c, target, pole, soft=0.999):
        """Two-bone IK: bones a (upper) b (lower), end bone c head reaches target.
        pole: direction the middle joint should bend toward (armature space)."""
        A = self.head(a)
        l1 = (self.head(b) - A).length
        l2 = (self.head(c) - self.head(b)).length
        T = Vector(target)
        d = T - A
        dist = d.length
        dist = min(dist, (l1 + l2) * soft)
        dist = max(dist, abs(l1 - l2) * 1.01 + 1e-6)
        dn = d.normalized()
        cosA = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
        cosA = max(-1, min(1, cosA))
        ang = math.acos(cosA)
        pl = Vector(pole)
        pl = (pl - dn * pl.dot(dn))
        if pl.length < 1e-6:
            pl = dn.orthogonal()
        pl.normalize()
        elbow = A + dn * (l1 * math.cos(ang)) + pl * (l1 * math.sin(ang))
        self.aim(a, elbow - A)
        self.aim(b, (A + dn * dist) - self.head(b))
        return elbow

    def curl(self, side, amt, thumb=None, spread=0.0):
        """Curl fingers of 'Left'/'Right' hand. amt in radians per joint (or dict per finger)."""
        for f in FINGERS:
            a = amt.get(f, 0) if isinstance(amt, dict) else amt
            if f == 'Thumb':
                a = thumb if thumb is not None else a * 0.5
            for j in (1, 2, 3):
                n = '%sHand%s%d' % (side, f, j)
                if n not in self.basis:
                    continue
                k = 0.8 if j == 1 else 1.0
                if f == 'Thumb' and j == 1:
                    k = 0.4
                q = Quaternion((1, 0, 0), a * k)
                self.basis[n][1] = q
        self.dirty()

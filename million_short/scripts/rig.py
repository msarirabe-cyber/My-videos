"""IK posing, hand framing, finger curls and mocap retargeting for the three mixamo rigs."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion
from common import *

def upd(): bpy.context.view_layer.update()

def empty(name, loc=(0, 0, 0), size=0.05):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size
    bpy.context.scene.collection.objects.link(e); e.location = loc
    e.rotation_mode = 'QUATERNION'
    return e

def anim_curves(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return []
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out

def obj_matrix_at(o, f):
    """World matrix of an unparented object at frame f, from its own fcurves (no depsgraph needed)."""
    loc = o.location.copy(); rot = o.rotation_euler.copy(); scl = o.scale.copy()
    for fc in anim_curves(o):
        if fc.data_path == "location": loc[fc.array_index] = fc.evaluate(f)
        elif fc.data_path == "rotation_euler": rot[fc.array_index] = fc.evaluate(f)
    return Matrix.LocRotScale(loc, rot, scl)

class Rig:
    def __init__(self, c):
        self.c = c; self.arm = c.arm; self.b = c.bones
        self.mw = c.arm.matrix_world
        upd()
        self.rest_world = {n: (self.arm.matrix_world @ pb.matrix).copy() for n, pb in self.b.items()}
        R0 = (Matrix.Translation(c.root.matrix_world.translation) @ c.root.matrix_world.to_quaternion().to_matrix().to_4x4()).inverted()   # unscaled char frame
        self.restp = {n: R0 @ (self.arm.matrix_world @ pb.head) for n, pb in self.b.items()}   # char frame (root space)
        self.rest_world_tail = {n: R0 @ (self.arm.matrix_world @ pb.tail) for n, pb in self.b.items()}
        self.side = {}
        self._calib_hands()
        self._calib_fingers()

    def wpos(self, n, tail=False):
        pb = self.b[n]
        return self.arm.matrix_world @ (pb.tail if tail else pb.head)

    def wrot(self, n):
        return (self.arm.matrix_world @ self.b[n].matrix).to_quaternion().normalized()

    # ---------- hand frame ----------
    def _calib_hands(self):
        self.palm_local = {}
        for s in ("Left", "Right"):
            h = self.wpos(s + "Hand"); fwd = (self.wpos(s + "HandMiddle1") - h).normalized()
            across = (self.wpos(s + "HandIndex1") - self.wpos(s + "HandPinky1")).normalized()
            n = fwd.cross(across).normalized()
            if s == "Right": n = -n
            # palm should point roughly toward the thumb side down; check vs thumb
            th = (self.wpos(s + "HandThumb2") - h)
            # palm normal: the side the fingers curl toward. thumb sits slightly palm-side
            if n.dot(th) < 0: n = -n
            R = self.wrot(s + "Hand").to_matrix().inverted()
            self.palm_local[s] = (R @ n).normalized()
            self.fwd_local = Vector((0, 1, 0))
            self.side[s] = R @ across   # index side, local

    def hand_quat(self, s, fwd, palm):
        """World rotation for hand bone so fingers point along fwd and palm faces 'palm'."""
        fwd = Vector(fwd).normalized(); palm = Vector(palm)
        palm = (palm - fwd * palm.dot(fwd)).normalized()
        y = Vector((0, 1, 0)); pl = self.palm_local[s]
        pl = (pl - y * pl.dot(y)).normalized()
        L = Matrix((y, pl, y.cross(pl))).transposed()
        W = Matrix((fwd, palm, fwd.cross(palm))).transposed()
        return (W @ L.inverted()).to_quaternion()

    # ---------- fingers ----------
    def _calib_fingers(self):
        """Find, for each finger bone, the local axis+sign that curls it toward the palm."""
        self.curl = {}
        for s in ("Left", "Right"):
            pn_world = self.wrot(s + "Hand") @ self.palm_local[s]
            for f in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
                for i in (1, 2, 3):
                    n = s + "Hand" + f + str(i)
                    if n not in self.b: continue
                    pb = self.b[n]
                    best = None
                    tgt = pn_world if f != "Thumb" else (pn_world + (self.wpos(s + "HandMiddle1") - self.wpos(s + "HandThumb1")).normalized()).normalized()
                    for ax in ((1, 0, 0), (0, 0, 1)):
                        for sg in (1, -1):
                            q0 = pb.rotation_quaternion.copy()
                            nxt = n[:-1] + str(i + 1)
                            tipf = (lambda: self.wpos(nxt)) if nxt in self.b else (lambda: self.wpos(n, True))
                            t0 = tipf()
                            pb.rotation_quaternion = Quaternion(ax, sg * 0.5); upd()
                            d = (tipf() - t0).dot(tgt)
                            pb.rotation_quaternion = q0; upd()
                            if best is None or d > best[0]: best = (d, ax, sg)
                    self.curl[n] = (best[1], best[2])

    def key_fingers(self, s, frame, curl=0.0, thumb=None, spread=0.0, per=None):
        """curl in 0..1 (1 = fist). per: dict finger->curl override."""
        per = per or {}
        for f in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
            cv = per.get(f, curl if f != "Thumb" else (thumb if thumb is not None else curl * 0.6))
            for i in (1, 2, 3):
                n = s + "Hand" + f + str(i)
                if n not in self.b: continue
                ax, sg = self.curl[n]
                ang = cv * (math.radians(75) if i == 1 else math.radians(85) if i == 2 else math.radians(60))
                if f == "Thumb": ang = cv * math.radians(35)
                pb = self.b[n]
                pb.rotation_quaternion = Quaternion(ax, sg * ang)
                pb.keyframe_insert("rotation_quaternion", frame=frame)

    # ---------- IK ----------
    def setup_ik(self):
        c = self.c
        self.tg = {}
        for s in ("Left", "Right"):
            # arm
            ht = empty(c.name + "_hand" + s, self.wpos(s + "Hand"))
            ht.rotation_quaternion = self.wrot(s + "Hand")
            ep = empty(c.name + "_elbow" + s, self.wpos(s + "ForeArm") + Vector((0, 0.5, -0.2)))
            fa = self.b[s + "ForeArm"]
            ik = fa.constraints.new('IK'); ik.target = ht; ik.pole_target = ep; ik.chain_count = 2
            ik.use_rotation = False; ik.name = "IK"
            cr = self.b[s + "Hand"].constraints.new('COPY_ROTATION'); cr.target = ht; cr.name = "HandRot"
            # leg
            ft = empty(c.name + "_foot" + s, self.wpos(s + "Foot"))
            ft.rotation_quaternion = self.wrot(s + "Foot")
            kp = empty(c.name + "_knee" + s, self.wpos(s + "Leg") + Vector((0, -0.6, 0)))
            lg = self.b[s + "Leg"]
            ik2 = lg.constraints.new('IK'); ik2.target = ft; ik2.pole_target = kp; ik2.chain_count = 2; ik2.name = "IK"
            cr2 = self.b[s + "Foot"].constraints.new('COPY_ROTATION'); cr2.target = ft; cr2.name = "FootRot"
            for e in (ht, ep, ft, kp):
                e.parent = c.root
                e.location = c.root.matrix_world.inverted() @ e.location
            self.tg[s] = dict(hand=ht, elbow=ep, foot=ft, knee=kp)
        upd()
        self._calib_poles()

    def _calib_poles(self):
        """Bend each limb toward a test target and pick the pole_angle that makes the
        elbow/knee point at the pole target (robust for any rest pose / bone roll)."""
        for s in ("Left", "Right"):
            sg = 1 if s == "Left" else -1
            for limb, bone, upper, endn in (("elbow", "ForeArm", "Arm", "Hand"), ("knee", "Leg", "UpLeg", "Foot")):
                con = self.b[s + bone].constraints["IK"]
                tgt = self.tg[s]["hand" if limb == "elbow" else "foot"]
                pole = con.pole_target
                P = tgt.parent.matrix_world
                root = self.wpos(s + upper); L1 = (self.wpos(s + bone) - root).length; L2 = (self.wpos(s + endn) - self.wpos(s + bone)).length
                if limb == "elbow":
                    tpos = root + Vector((sg * 0.05, -0.05, -(L1 + L2) * 0.55))
                    ppos = root + Vector((sg * 0.6, 0.3, -0.2))
                else:
                    tpos = root + Vector((0, 0.05, -(L1 + L2) * 0.75))
                    ppos = root + Vector((0, -0.8, -0.3))
                t_loc0, p_loc0 = tgt.location.copy(), pole.location.copy()
                tgt.location = P.inverted() @ tpos; pole.location = P.inverted() @ ppos
                best = None
                for a in range(-180, 180, 2):
                    con.pole_angle = math.radians(a); upd()
                    mid = self.wpos(s + bone)
                    base = (root + self.wpos(s + endn)) / 2
                    d = (mid - base)
                    if d.length < 1e-6: continue
                    want = ppos - base
                    score = d.normalized().dot(want.normalized())
                    if best is None or score > best[0]: best = (score, a)
                con.pole_angle = math.radians(best[1])
                tgt.location = t_loc0; pole.location = p_loc0; upd()

    def set_influence(self, part, val, frame):
        """part: 'arms','legs','LeftArm' etc"""
        for s in ("Left", "Right"):
            if part in ("arms", s + "Arm"):
                for con in (self.b[s + "ForeArm"].constraints["IK"], self.b[s + "Hand"].constraints["HandRot"]):
                    con.influence = val; con.keyframe_insert("influence", frame=frame)
            if part in ("legs", s + "Leg"):
                for con in (self.b[s + "Leg"].constraints["IK"], self.b[s + "Foot"].constraints["FootRot"]):
                    con.influence = val; con.keyframe_insert("influence", frame=frame)

    # ---------- keying helpers (world space) ----------
    def key_hand(self, s, frame, pos, fwd=None, palm=None, quat=None, elbow=None):
        t = self.tg[s]["hand"]; P = obj_matrix_at(t.parent, frame)
        t.location = P.inverted() @ Vector(pos)
        q = quat or self.hand_quat(s, fwd, palm)
        t.rotation_quaternion = P.to_quaternion().inverted() @ q
        t.keyframe_insert("location", frame=frame); t.keyframe_insert("rotation_quaternion", frame=frame)
        if elbow is not None:
            e = self.tg[s]["elbow"]; e.location = P.inverted() @ Vector(elbow); e.keyframe_insert("location", frame=frame)

    def key_foot(self, s, frame, pos, yaw=0.0, pitch=0.0, knee=None):
        t = self.tg[s]["foot"]; P = obj_matrix_at(t.parent, frame)
        t.location = P.inverted() @ Vector(pos)
        q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ self.rest_world[s + "Foot"].to_quaternion()
        t.rotation_quaternion = P.to_quaternion().inverted() @ q
        t.keyframe_insert("location", frame=frame); t.keyframe_insert("rotation_quaternion", frame=frame)
        if knee is not None:
            k = self.tg[s]["knee"]; k.location = P.inverted() @ Vector(knee); k.keyframe_insert("location", frame=frame)

    def key_bone_world_rot(self, n, frame, axis_angles):
        """Set bone local rotation from a list of (world_axis, angle) applied relative to rest orientation."""
        pb = self.b[n]
        q = Quaternion()
        for ax, ang in axis_angles:
            q = Quaternion(ax, ang) @ q
        # convert world delta to local: local = R_rest^-1 * q * R_rest  (parents assumed in rest-ish orientation)
        R = self.rest_world[n].to_quaternion()
        pb.rotation_quaternion = R.inverted() @ q @ R
        pb.keyframe_insert("rotation_quaternion", frame=frame)

    def key_rest(self, n, frame):
        pb = self.b[n]; pb.rotation_quaternion = (1, 0, 0, 0); pb.keyframe_insert("rotation_quaternion", frame=frame)

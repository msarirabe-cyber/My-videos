"""People on the first platform (policeman, two friends, cameraman with his hand-crank camera) for shots G, H, I3, K."""
import bpy, math
from mathutils import Vector, Matrix
import lib_char as C, lib_people as P, lib_set as L, lib_anim as A

FZ = L.FLOOR_Z
FRANZ_XY = Vector((0.0, L.RAIL_Y, 0))
PO_XY = Vector((-1.2, -36.0, 0))   # off the film camera line to Franz and off the G1 camera path
F1_XY = Vector((2.3, -38.4, 0)); F2_XY = Vector((3.1, -38.9, 0))
CAM_POS = Vector((-3.4, -37.4, FZ))


def face(frm, to):
    v = Vector(to[:2]) - Vector(frm[:2]); return math.atan2(v.x, -v.y)


def build(coll, with_camera=True):
    out = {}
    PO = P.make_mrman(coll, "Police", (0.012, 0.016, 0.04), (0.012, 0.016, 0.04), 1.78, "kepi", (0.008, 0.011, 0.03), solid=True)
    P.add_buttons_and_belt(PO, coll, P.find_mesh(PO, "Topmat")); P.make_collar(PO, coll, (0.012, 0.016, 0.04), P.find_mesh(PO, "Topmat"))
    F1 = P.make_mrman(coll, "Friend1", (0.035, 0.035, 0.038), (0.03, 0.03, 0.032), 1.82, "bowler", (0.01, 0.01, 0.01), beard=False, solid=True)
    F2 = P.make_mrman(coll, "Friend2", (0.06, 0.04, 0.025), (0.035, 0.03, 0.025), 1.70, "bowler", (0.015, 0.012, 0.01), solid=True)
    for ch in (F1, F2): P.add_buttons_and_belt(ch, coll, P.find_mesh(ch, "Topmat"), n=4, brass=False, belt=False)
    for ch, xy in ((PO, PO_XY), (F1, F1_XY), (F2, F2_XY)):
        A.reset(ch["arm"]); C.place_on(ch, xy.x, xy.y, FZ, face(xy, FRANZ_XY))
        P.arms_down(ch["arm"]); P.relax_fingers(ch["arm"])
        ch["M"] = ch["root"].matrix_world.copy()
        ch["rest"] = {p.name: (p.location.copy(), p.rotation_quaternion.copy()) for p in ch["arm"].pose.bones}
    out.update(PO=PO, F1=F1, F2=F2)
    if with_camera:
        CM = P.make_mrman(coll, "Cameraman", (0.07, 0.05, 0.032), (0.035, 0.032, 0.03), 1.70, "flatcap", (0.045, 0.04, 0.032), beard=False, solid=True)
        P.add_buttons_and_belt(CM, coll, P.find_mesh(CM, "Topmat"), n=4, brass=False, belt=False)
        camroot, crank, handle = P.make_film_camera(coll)
        cr = face(CAM_POS, FRANZ_XY)
        camroot.location = CAM_POS; camroot.rotation_euler = (0, 0, cr); bpy.context.view_layer.update()
        fwd = Matrix.Rotation(cr, 3, 'Z') @ Vector((0, -1, 0)); right = Matrix.Rotation(cr, 3, 'Z') @ Vector((1, 0, 0))
        op = CAM_POS - fwd * 0.45 + right * 0.22
        A.reset(CM["arm"]); C.place_on(CM, op.x, op.y, FZ, cr)
        P.arms_down(CM["arm"]); P.relax_fingers(CM["arm"])
        CM["M"] = CM["root"].matrix_world.copy()
        CM["rest"] = {p.name: (p.location.copy(), p.rotation_quaternion.copy()) for p in CM["arm"].pose.bones}
        legs = [o for o in bpy.data.objects if o.name.startswith("TripodLeg")]
        low = min((o.matrix_world @ Vector(c)).z for o in legs for c in o.bound_box)
        camroot.location.z += FZ + 0.001 - low; bpy.context.view_layer.update()
        out.update(CM=CM, camroot=camroot, crank=crank, handle=handle, cam_fwd=fwd, cam_right=right, op=op,
                   lens=camroot.matrix_world @ Vector((0, -0.25, 1.30 + 0.18)))
    return out


def rest(ch):
    ch["root"].matrix_world = ch["M"]
    for p in ch["arm"].pose.bones:
        p.rotation_mode = 'QUATERNION'; p.location, p.rotation_quaternion = ch["rest"][p.name]
    bpy.context.view_layer.update()


_ROLL = {}
_CACHE = {}


def cameraman_pose(pp, f, cranking=True):
    """Right fist on the crank handle (turning 2 rev/s while cranking), left hand flat on the camera's side panel.
    The crank turns 2 rev/s = one revolution every 15 frames, so solved poses are cached per crank phase."""
    CM = pp["CM"]; arm = CM["arm"]; fwd = pp["cam_fwd"]; right = pp["cam_right"]
    phase = (f % 15) if cranking else -1
    ang = math.radians(35) + (2 * math.pi * 2.0 * f / 30.0 if cranking else 0.0)
    pp["crank"].rotation_euler = (ang, 0, 0); bpy.context.view_layer.update()
    A.key_obj(pp["crank"], f)
    if phase in _CACHE:
        CM["root"].matrix_world = CM["M"]
        for p in arm.pose.bones:
            p.rotation_mode = 'QUATERNION'; p.location, p.rotation_quaternion = _CACHE[phase][p.name]
        bpy.context.view_layer.update(); return
    rest(CM)
    hpos = pp["handle"].matrix_world.translation.copy()
    hax = (pp["handle"].matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    out = {}
    P.grip_bar(arm, "Right", hpos, hax, fwd, Vector((0, 0, -1)), hpos + right * 0.35 - fwd * 0.25 + Vector((0, 0, -0.45)), -1,
               amount=0.95, fixed_roll=_ROLL.get("crank"), iters=8, out=out)
    _ROLL.setdefault("crank", out.get("roll"))
    side_pt = CAM_POS + Vector((0, 0, 1.30 + 0.27)) + right * 0.10 - fwd * 0.07
    pp["camroot"].matrix_world.translation.z  # (camera z already set)
    side_pt.z = pp["camroot"].matrix_world.translation.z + 1.30 + 0.27
    out = {}
    P.flat_hand_on(arm, "Left", side_pt, (fwd + Vector((0, 0, 0.35))).normalized(), side_pt + right * 0.3 - fwd * 0.35 + Vector((0, 0, -0.45)),
                   1, palm_dir=-right, lift=0.03, fixed_roll=_ROLL.get("side"), iters=6, out=out)
    _ROLL.setdefault("side", out.get("roll"))
    P.aim(arm, C.pb(arm, "Head"), fwd * 0.3 + Vector((0, 0, 1)))
    _CACHE[phase] = {p.name: (p.location.copy(), p.rotation_quaternion.copy()) for p in arm.pose.bones}


def friend_reach(ch, target, amount, f):
    """Worried friend: both arms reaching out toward `target` (amount 0..1), head turned to it."""
    rest(ch); arm = ch["arm"]
    Lf, Fw = P.body_frame(arm)
    for side, s in (("Left", 1), ("Right", -1)):
        sh = P.wpos(arm, C.pb(arm, f"{side}Arm"))
        d = (target - sh); dist = d.length; d.normalize()
        reach = sh + d * min(0.52, dist - 0.15) * (0.35 + 0.65 * amount) + Vector((0, 0, -0.25 * (1 - amount)))
        P.two_bone_ik(arm, C.pb(arm, f"{side}Arm"), C.pb(arm, f"{side}ForeArm"), C.pb(arm, f"{side}Hand"), reach,
                      sh + Lf * (s * 0.35) + Vector((0, 0, -0.5)))
        P.aim(arm, C.pb(arm, f"{side}Hand"), d + Vector((0, 0, 0.15)))
    P.relax_fingers(arm)
    hd = P.wpos(arm, C.pb(arm, "Head")); look = (target - hd).normalized()
    P.aim(arm, C.pb(arm, "Head"), look * 0.5 + Vector((0, 0, 1)))

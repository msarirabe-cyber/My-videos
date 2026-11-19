"""Crowd of onlookers on the Champ de Mars (Mr Man copies only), behind a rope around the landing spot."""
import bpy, bmesh, math, random
from mathutils import Vector
import lib_char as C, lib_people as P, lib_anim as A

COATS = [((0.035, 0.035, 0.038), (0.03, 0.03, 0.032)), ((0.06, 0.04, 0.025), (0.035, 0.03, 0.025)),
         ((0.025, 0.03, 0.045), (0.02, 0.02, 0.025)), ((0.08, 0.07, 0.06), (0.04, 0.035, 0.03)),
         ((0.045, 0.02, 0.018), (0.03, 0.025, 0.02)), ((0.10, 0.09, 0.075), (0.05, 0.045, 0.04))]
HATS = ["bowler", "flatcap", "bowler", None, "flatcap", "bowler"]


def face(frm, to):
    v = Vector(to[:2]) - Vector(frm[:2]); return math.atan2(v.x, -v.y)


def build_crowd(coll, centre, n=10, radius=6.0, arc=(200, 340), seed=3, ground=0.0, prefix="Crowd"):
    rnd = random.Random(seed); people = []
    for i in range(n):
        a = math.radians(arc[0] + (arc[1] - arc[0]) * (i + rnd.uniform(-0.3, 0.3)) / max(1, n - 1))
        r = radius + rnd.uniform(-0.3, 0.6)
        pos = Vector((centre.x + r * math.cos(a), centre.y + r * math.sin(a), ground))
        top, bot = COATS[i % len(COATS)]
        ch = P.make_mrman(coll, f"{prefix}{i}", top, bot, rnd.uniform(1.62, 1.86), HATS[i % len(HATS)],
                          (0.012, 0.011, 0.01) if HATS[i % len(HATS)] == "bowler" else (0.045, 0.04, 0.032),
                          beard=rnd.random() < 0.4, moustache=rnd.random() < 0.8, solid=True)
        A.reset(ch["arm"]); C.place_on(ch, pos.x, pos.y, ground, face(pos, centre) + rnd.uniform(-0.25, 0.25))
        P.arms_down(ch["arm"], out=rnd.uniform(0.08, 0.16)); P.relax_fingers(ch["arm"])
        ch["pos"] = pos; ch["M"] = ch["root"].matrix_world.copy()
        ch["rest"] = {p.name: (p.location.copy(), p.rotation_quaternion.copy()) for p in ch["arm"].pose.bones}
        people.append(ch)
    return people


def build_rope(coll, centre, radius=4.6, arc=(195, 345), ground=0.0, n_posts=9):
    wood = bpy.data.materials.get("Oak") or P.mat("Post", (0.12, 0.07, 0.03), 0.6)
    rope_m = P.mat("Rope", (0.35, 0.28, 0.18), 0.9)
    posts = []; pts = []
    for k in range(n_posts):
        a = math.radians(arc[0] + (arc[1] - arc[0]) * k / (n_posts - 1))
        p = Vector((centre.x + radius * math.cos(a), centre.y + radius * math.sin(a), ground))
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.04, radius2=0.035, depth=0.95)
        me = bpy.data.meshes.new(f"RopePost{k}"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f"RopePost{k}", me); o.location = p + Vector((0, 0, 0.475)); coll.objects.link(o); o.data.materials.append(wood)
        posts.append(o); pts.append(p + Vector((0, 0, 0.88)))
    cu = bpy.data.curves.new("Rope", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.012
    sp = cu.splines.new('POLY'); seg = []
    for a, b in zip(pts[:-1], pts[1:]):
        for t in range(6):
            u = t / 6; seg.append(a.lerp(b, u) + Vector((0, 0, -0.10 * math.sin(math.pi * u))))
    seg.append(pts[-1]); sp.points.add(len(seg) - 1)
    for p_, q in zip(sp.points, seg): p_.co = (q.x, q.y, q.z, 1)
    ro = bpy.data.objects.new("Rope", cu); coll.objects.link(ro); ro.data.materials.append(rope_m)
    return posts + [ro]


def lean_in(ch, target, amount, shocked=True):
    """Lean toward `target` (bend at the spine), look at it; shocked: hands up near the face."""
    arm = ch["arm"]; ch["root"].matrix_world = ch["M"]
    for p in arm.pose.bones: p.rotation_mode = 'QUATERNION'; p.location, p.rotation_quaternion = ch["rest"][p.name]
    bpy.context.view_layer.update()
    Lf, Fw = P.body_frame(arm)
    for b, k in (("Spine", 0.15), ("Spine1", 0.25), ("Spine2", 0.3)):
        P.aim(arm, C.pb(arm, b), Vector((0, 0, 1)) + Fw * (k * 2.0 * amount))
    hd = P.wpos(arm, C.pb(arm, "Head")); look = (target - hd).normalized()
    P.aim(arm, C.pb(arm, "Neck"), Vector((0, 0, 1)) + Fw * 0.6 * amount)
    P.aim(arm, C.pb(arm, "Head"), look * 0.9 + Vector((0, 0, 0.6)))
    if shocked and amount > 0.2:
        for side, s in (("Left", 1), ("Right", -1)):
            face_pt = P.wpos(arm, C.pb(arm, "Head")) + Fw * 0.12 + Lf * (s * 0.07) + Vector((0, 0, -0.06))
            sh = P.wpos(arm, C.pb(arm, f"{side}Arm"))
            tgt = sh.lerp(face_pt, min(1.0, amount * 1.2))
            P.two_bone_ik(arm, C.pb(arm, f"{side}Arm"), C.pb(arm, f"{side}ForeArm"), C.pb(arm, f"{side}Hand"), tgt,
                          sh + Lf * (s * 0.3) + Vector((0, 0, -0.5)))
            P.aim(arm, C.pb(arm, f"{side}Hand"), Vector((0, 0, 1)) + Fw * 0.3)
        P.relax_fingers(arm)

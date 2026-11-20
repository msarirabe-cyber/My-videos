"""Assembles the full production scene: set, characters, cart, props + pose helpers."""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Quaternion
from common import *
import set_build as SB
import chars as CH
from rig import Rig, upd, empty

def yawq(deg): return Quaternion((0, 0, 1), math.radians(deg))
def R2(deg, v): return yawq(deg) @ Vector(v)

class Scene: pass

def make_purse_and_strap(c, r):
    """Shoulder bag hanging at Alice's back-left hip; strap over her left shoulder, lying on
    the surface of her back. Skinned to the rig so it never floats or cuts through her."""
    body = c.meshes[0]
    upd()
    dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg)
    mw = be.matrix_world; mi = mw.inverted()
    def surf(p, d):
        hit, loc, n, i = be.ray_cast(mi @ (p - d * 0.6), (mi.to_3x3() @ d).normalized())
        return mw @ loc if hit else None
    sh = r.wpos("LeftArm"); nk = r.wpos("Neck"); hip = r.wpos("LeftUpLeg")
    sx = sh.x - 0.005                                    # strap crosses the shoulder between neck and arm
    top = surf(Vector((sx, sh.y, sh.z + 0.6)), Vector((0, 0, -1)))   # ray starts 0.6 below the start point
    bag_x = 0.10; bag_zc = hip.z + 0.02; bw, bd, bh = 0.22, 0.065, 0.16
    # back surface bulge over the bag's height range -> bag sits against it
    hits = [surf(Vector((bag_x + dx, 0.5, bag_zc + dz)), Vector((0, -1, 0))) for dx in (-0.1, -0.05, 0, 0.05) for dz in (-0.08, 0, 0.08)]
    by = max(h.y for h in hits if h is not None)
    bag_c = Vector((bag_x, by + bd / 2 + 0.006, bag_zc))
    pm = SB.col_mat("PurseLeather", (0.42, 0.20, 0.10), 0.45)
    bag = SB.box("Purse", (bw, bd, bh), bag_c, pm, bevel=0.012)
    me = bpy.data.meshes.new("Strap"); bm = bmesh.new()
    rows = []
    for run, dx in ((0, -0.06), (1, 0.06)):
        a = Vector((bag_x + dx, bag_c.y - 0.01, bag_zc + bh / 2))      # strap end on bag top
        pts = []
        n = 20
        for i in range(n + 1):
            t = i / n
            x = a.x + (sx - a.x) * t; z = a.z + (top.z - a.z) * t
            if z > top.z - 0.05:
                # over the shoulder: follow the top surface
                p = surf(Vector((x, top.y, top.z + 0.06 - 0.6)), Vector((0, 0, -1)))
                p = p + Vector((0, 0, 0.006)) if p else Vector((x, top.y, z))
            else:
                p = surf(Vector((x, -0.4, z)), Vector((0, -1, 0)))
                p = Vector((x, max(p.y + 0.006, a.y if z < bag_zc + bh else -1), z)) if p else Vector((x, a.y, z))
            pts.append(p)
        rows.append(pts)
    # front run goes over the shoulder and down the front a little (to the collarbone) and back:
    pts_all = rows[0] + list(reversed(rows[1]))
    w = 0.018
    vs = []
    for p in pts_all:
        vs.append((bm.verts.new(p + Vector((-w / 2, 0, 0))), bm.verts.new(p + Vector((w / 2, 0, 0)))))
    for i in range(len(vs) - 1):
        bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
    bm.to_mesh(me); bm.free()
    strap = SB.put(bpy.data.objects.new("Strap", me)); me.materials.append(pm)
    sol = strap.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
    for o in (bag, strap):
        vg_s = o.vertex_groups.new(name=c.bones["Spine"].name)
        vg_u = o.vertex_groups.new(name=c.bones["Spine2"].name)
        ow = o.matrix_world
        for v in o.data.vertices:
            z = (ow @ v.co).z
            t = max(0.0, min(1.0, (z - (bag_zc + bh / 2)) / (top.z - bag_zc - bh / 2)))
            vg_s.add([v.index], 1 - t, 'REPLACE'); vg_u.add([v.index], t, 'REPLACE')
        upd(); mwc = o.matrix_world.copy(); o.parent = c.arm; o.matrix_world = mwc
        m = o.modifiers.new("arm", 'ARMATURE'); m.object = c.arm
        o.modifiers.move(len(o.modifiers) - 1, 0)
    return bag, strap

def build():
    S = Scene()
    S.set = SB.build_all()
    T = S.set["T"]
    S.alice = CH.make_alice(); S.cashier = CH.make_mr("cashier", "cashier")
    S.cop1 = CH.make_mr("cop1", "cop1"); S.cop2 = CH.make_mr("cop2", "cop2")
    S.manager = CH.make_manager()
    # second officer slightly shorter & stockier so they read as different people
    S.cop2.root.scale = tuple(v * k for v, k in zip(S.cop2.root.scale, (1.04, 1.04, 0.97)))
    S.cop1.root.scale = tuple(v * k for v, k in zip(S.cop1.root.scale, (1.0, 1.0, 1.03)))
    upd()
    for ch in (S.alice, S.cashier, S.cop1, S.cop2, S.manager):
        ch.rig = Rig(ch); ch.rig.setup_ik()
        ch.root.rotation_mode = 'XYZ'
    S.alice.purse, S.alice.strap = make_purse_and_strap(S.alice, S.alice.rig)
    S.cart = SB.make_cart("Cart")
    S.bill = SB.make_bill(T)
    S.tv = SB.tv_box(T); S.mw = SB.microwave(); S.tp = SB.tp_pack(T); S.tp2 = SB.tp_pack(T, "TPPack2")
    S.lamp = SB.lamp()
    S.groceries = []
    S.handset = SB.make_phone_handset(); S.phone = SB.make_smartphone(); S.clip = SB.make_clipboard()
    S.trash = SB.make_trash((9.05, -0.35))
    S.cuffs = SB.make_cuffs()
    return S

# ---------------- cart loading ----------------
def load_cart(S, stage=4):
    """Parent items into cart at stacked positions. stage: 0 groceries+lamp, 1 +TV, 2 +MW, 3 +TP, 4 +TP2"""
    cart = S.cart
    fz = SB.CART_FLOOR_Z + 0.004
    rnd = __import__("random").Random(2)
    if not S.groceries:
        protos = S.set["protos"]
        spots = [(-0.14, 0.22), (0.13, 0.24), (-0.13, -0.02), (0.14, 0.02), (0.0, 0.12), (-0.13, 0.33)]
        for i, (x, y) in enumerate(spots):
            o, s = protos[(i * 5 + 1) % len(protos)]
            g = bpy.data.objects.new("Groc%d" % i, o.data); SB.put(g)
            g.parent = cart; g.location = (x, y, fz); g.rotation_euler = (0, 0, rnd.uniform(-0.3, 0.3))
            S.groceries.append(g)
        S.lamp.parent = cart; S.lamp.location = (0.13, -0.30, fz); S.lamp.rotation_euler = (0, 0, 0)
    R = SB.CART_RIM_Z + 0.01
    items = [(S.tv, (0.0, -0.155, R + 0.07), (-math.pi / 2, 0, 0)),     # lying flat across the rims
             (S.mw, (0.0, 0.14, R + 0.14), (0, 0, math.pi)),
             (S.tp, (0.0, 0.16, R + 0.14 + 0.29), (0, 0, 0)),
             (S.tp2, (0.0, 0.16, R + 0.14 + 0.29 + 0.24), (0, 0, math.radians(8)))]
    for k, (o, loc, rot) in enumerate(items):
        if k < stage:
            o.parent = cart; o.location = loc; o.rotation_euler = rot
    upd()

# ---------------- grip helpers ----------------
def knuckle_len(r, s): return (r.wpos(s + "HandMiddle1") - r.wpos(s + "Hand")).length

def grip_target(r, s, point, fwd, palm, radius=0.017):
    """Wrist position so that the palm wraps an object of 'radius' at 'point'."""
    fwd = Vector(fwd).normalized(); palm = Vector(palm).normalized()
    k = knuckle_len(r, s)
    return Vector(point) - fwd * (0.75 * k) - palm * (radius + 0.022)

def pose_push_cart(S, f, yaw_deg, cart_pos=None, curl=0.62):
    """Alice gripping the handle with both hands (overhand)."""
    a = S.alice; r = a.rig; cart = S.cart
    hl = Vector(cart["handle_local"])
    hw = cart.matrix_world
    for s, sx in (("Left", 1), ("Right", -1)):
        # in cart local space: x=+ is cart's left when facing -Y? character facing -Y has her left at +x
        p_local = Vector((sx * 0.20, hl.y, hl.z))
        p = hw @ p_local
        fwd = R2(yaw_deg, (0, -0.55, -0.83))
        palm = R2(yaw_deg, (0, 0.2, -1))
        wrist = grip_target(r, s, p, fwd, palm)
        elbow = wrist + R2(yaw_deg, (sx * 0.35, 0.45, -0.4))
        r.key_hand(s, f, wrist, fwd=fwd, palm=palm, elbow=elbow)
        r.key_fingers(s, f, curl=curl, thumb=0.7)
    r.set_influence("arms", 1.0, f)

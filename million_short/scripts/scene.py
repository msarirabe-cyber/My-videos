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
    """Shoulder bag at Alice's left hip, strap over her left shoulder. Skinned to the rig (no floating)."""
    body = c.meshes[0]
    upd()
    sh = r.wpos("LeftArm"); sp = r.wpos("LeftShoulder"); hip = r.wpos("LeftUpLeg")
    # find shoulder top surface by raycast down
    dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); mi = be.matrix_world.inverted()
    def surf(p, d):
        hit, loc, n, i = be.ray_cast(mi @ (p - d * 0.5), mi.to_3x3() @ d)
        return be.matrix_world @ loc if hit else None
    top = surf(Vector(((sh.x + sp.x) / 2, sh.y, sh.z + 0.3)), Vector((0, 0, -1)))
    side = surf(Vector((hip.x + 0.5, hip.y, hip.z + 0.05)), Vector((-1, 0, 0)))
    bag_c = Vector((side.x + 0.045, hip.y + 0.0, hip.z - 0.02))
    pm = SB.col_mat("PurseLeather", (0.42, 0.20, 0.10), 0.45)
    bag = SB.box("Purse", (0.07, 0.24, 0.17), bag_c, pm, bevel=0.012)
    # strap: front and back runs from bag top to shoulder top
    me = bpy.data.meshes.new("Strap"); bm = bmesh.new()
    pts_f = []; pts_b = []
    n = 14
    for i in range(n + 1):
        t = i / n
        for arr, dy in ((pts_f, -0.07), (pts_b, 0.07)):
            a = Vector((bag_c.x - 0.01, bag_c.y + dy, bag_c.z + 0.085))
            b = Vector((top.x, top.y + dy * 0.5, top.z + 0.008))
            p = a.lerp(b, t)
            arr.append(p)
    # push strap points out of the body surface
    def outside(p):
        best = None
        for d in (Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), Vector((0, -1, 0))):
            s = surf(p + d * 0.4, -d)
            if s is not None and (s - p).dot(d) > -0.001:
                q = s + d * 0.008
                if best is None or (q - p).length < (best - p).length: best = q
        return best if best is not None else p
    w = 0.012
    verts = []
    for arr in (pts_f, pts_b):
        row = []
        for p in arr:
            p2 = outside(p) if (p - top).length < 0.35 else p
            row.append((bm.verts.new(p2 + Vector((0, 0, 0))), bm.verts.new(p2 + Vector((0.004, 0, 0)))))
        verts.append(row)
    for row in verts:
        for i in range(len(row) - 1):
            bm.faces.new((row[i][0], row[i + 1][0], row[i + 1][1], row[i][1]))
    # join over the shoulder
    bm.faces.new((verts[0][-1][0], verts[1][-1][0], verts[1][-1][1], verts[0][-1][1]))
    bm.to_mesh(me); bm.free()
    strap = SB.put(bpy.data.objects.new("Strap", me)); me.materials.append(pm)
    sol = strap.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = 0.004
    # skin bag+strap: lower part follows Spine/hips, upper part follows Spine2/shoulder
    for o in (bag, strap):
        vg_s = o.vertex_groups.new(name=c.bones["Spine"].name)
        vg_u = o.vertex_groups.new(name=c.bones["LeftShoulder"].name)
        mw = o.matrix_world
        for v in o.data.vertices:
            z = (mw @ v.co).z
            t = max(0.0, min(1.0, (z - (bag_c.z + 0.1)) / (top.z - bag_c.z - 0.1)))
            vg_s.add([v.index], 1 - t, 'REPLACE'); vg_u.add([v.index], t, 'REPLACE')
        # convert to armature-space parenting: parent to armature w/ modifier
        mwc = o.matrix_world.copy()
        o.parent = c.arm; o.matrix_world = mwc
        m = o.modifiers.new("arm", 'ARMATURE'); m.object = c.arm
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

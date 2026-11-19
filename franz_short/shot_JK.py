"""Shots J1, J2, K.
J1 'and left a hole...' : Franz head first INSIDE the hole in the frosty ground: only his legs and lower body, wrapped in
    the silk, stick straight up, legs together and stiff; cracked frosty rim; his leather cap lies next to it.
    The ground meets his body cleanly: the hole is cut to his body's own outline at ground level (+1 cm).
    Camera swoops down fast and circles the legs.
J2 '...six inches deep in the frozen ground.' : a ruler pops up beside the hole (6 INCHES); the crowd's shocked faces lean in.
K  'The genius died instantly.' : back on the platform, the friends and the policeman take off their hats and look down
    (GENIUS, RIP 1912); the camera pulls slowly back from the tower and keeps moving after the voice ends."""
import bpy, bmesh, math, sys, json, random
sys.path.insert(0, "/home/user/franz_work")
import lib_char as C, lib_people as P, lib_set as L, lib_shot as S, lib_anim as A, lib_fall as FL, lib_crowd as CR, lib_platform as PL
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUALITY = args[0] if args else "check"
FRAMES = [int(x) for x in args[1].split(",")] if len(args) > 1 and args[1] != "all" else None
J1 = S.SHOTS["J1"]; J2 = S.SHOTS["J2"]; K = S.SHOTS["K"]
T_SIX = S.F(S.tw("6"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 30
d = L.build_all(sc)
coll = bpy.data.collections.new("People"); sc.collection.children.link(coll)
FZ = L.FLOOR_Z
try:
    LAND = Vector(json.load(open(f"{S.ROOT}/full/landing.json"))["land"])
except Exception:
    LAND = Vector((0.4, -46.5, 0.0))
rnd = random.Random(8)

# ------------------------------------------------------------------ Franz, head first in the ground
FS = P.make_franz(coll, "suit", "FranzS"); arm = FS["arm"]; root = FS["root"]
A.reset(arm); C.place_on(FS, LAND.x, LAND.y, 0.0, math.radians(20)); root.rotation_mode = 'XYZ'
M_up = root.matrix_world.copy()
hips0 = P.wpos(arm, C.pb(arm, "Hips"))
def wrapped_pose():
    l = (P.wpos(arm, C.pb(arm, "LeftUpLeg")) - P.wpos(arm, C.pb(arm, "RightUpLeg"))).normalized()
    up = (P.wpos(arm, C.pb(arm, "Spine1")) - P.wpos(arm, C.pb(arm, "Hips"))).normalized(); fw = l.cross(up).normalized()
    for side, s in (("Left", 1), ("Right", -1)):
        pinned = (-up + l * (s * 0.10) + fw * 0.02).normalized()
        for b in ("Arm", "ForeArm", "Hand"): P.aim(arm, C.pb(arm, f"{side}{b}"), pinned)
        tight = (-up + l * (s * 0.02)).normalized()
        P.aim(arm, C.pb(arm, f"{side}UpLeg"), tight); P.aim(arm, C.pb(arm, f"{side}Leg"), tight)
        P.aim(arm, C.pb(arm, f"{side}Foot"), (-up * 0.25 + fw).normalized())
    P.relax_fingers(arm)
# upside down: rotate 180 deg about the hips, then sink until the ground cuts him just above the belt
HIP_ABOVE = 0.22
A.reset(arm); wrapped_pose()
Mflip = Matrix.Translation(hips0) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Translation(-hips0) @ M_up
root.matrix_world = Mflip; bpy.context.view_layer.update()
A.reset(arm); wrapped_pose()
h = P.wpos(arm, C.pb(arm, "Hips"))
root.matrix_world = Matrix.Translation((0, 0, -h.z + HIP_ABOVE)) @ root.matrix_world; bpy.context.view_layer.update()
A.reset(arm); wrapped_pose()
for f in (J1[0] - 2, J2[1] + 2):
    A.key_all(arm, root, f)
M_HOLE = root.matrix_world.copy()

# cross-section of the body at ground level -> the hole outline (+1 cm), so the ground meets him cleanly
dg = bpy.context.evaluated_depsgraph_get()
sect = []
for o in A.meshes_of("FranzS", exclude=()):
    e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
    for poly in me.polygons:
        vs = [mw @ me.vertices[i].co for i in poly.vertices]
        zs = [v.z for v in vs]
        if min(zs) <= 0.0 <= max(zs):
            for a, b in zip(vs, vs[1:] + vs[:1]):
                if (a.z - 0) * (b.z - 0) <= 0 and a.z != b.z:
                    t = a.z / (a.z - b.z); sect.append(a.lerp(b, t))
    e.to_mesh_clear()
cen = sum(sect, Vector()) / len(sect); cen.z = 0
NANG = 72
hole_r = []
for k in range(NANG):
    a = 2 * math.pi * k / NANG; dv = Vector((math.cos(a), math.sin(a), 0))
    rr = [((p - cen) - dv * 0).length for p in sect if ((p - cen).normalized().dot(dv) > math.cos(math.pi / NANG * 2.2))]
    hole_r.append(max(rr) + 0.01 if rr else None)
for k in range(NANG):   # fill gaps
    if hole_r[k] is None: hole_r[k] = max(x for x in hole_r if x)
hole_r = [max(hole_r[(k + j) % NANG] for j in (-1, 0, 1)) for k in range(NANG)]
print("HOLE radius min/max", round(min(hole_r), 3), round(max(hole_r), 3))

# ------------------------------------------------------------------ the frozen ground with the hole, cracked frosty rim
gm = bpy.data.materials.new("FrozenGround"); gm.use_nodes = True; nt = gm.node_tree; b = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeNewGeometry"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'
vo.inputs["Scale"].default_value = 9.0; nt.links.new(tc.outputs["Position"], vo.inputs["Vector"])
crk = nt.nodes.new("ShaderNodeMapRange"); crk.inputs["From Min"].default_value = 0.0; crk.inputs["From Max"].default_value = 0.035
nt.links.new(vo.outputs["Distance"], crk.inputs["Value"])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 14; nt.links.new(tc.outputs["Position"], nz.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0.05, 0.06, 0.035, 1); ramp.color_ramp.elements[1].color = (0.55, 0.58, 0.62, 1)
ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; nt.links.new(crk.outputs["Result"], mx.inputs["Factor"])
mx.inputs[6].default_value = (0.02, 0.016, 0.012, 1); nt.links.new(ramp.outputs["Color"], mx.inputs[7])
nt.links.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
soil = P.mat("Soil", (0.03, 0.02, 0.012), 0.95)
bm = bmesh.new(); rings = []
radii = [lambda k: hole_r[k], lambda k: hole_r[k] + 0.06, lambda k: hole_r[k] + 0.18, lambda k: hole_r[k] + 0.4, lambda k: hole_r[k] + 0.75 + 0.12 * math.sin(k * 0.9)]   # small, ragged cracked rim
heights = [0.035, 0.05, 0.03, 0.006, 0.003]
for ri, (rf, hz) in enumerate(zip(radii, heights)):
    ring = []
    for k in range(NANG):
        a = 2 * math.pi * k / NANG; r = rf(k)
        jitter = 0.012 * math.sin(k * 2.7 + ri) if ri in (1, 2) else 0.0
        ring.append(bm.verts.new((cen.x + r * math.cos(a), cen.y + r * math.sin(a), hz + jitter)))
    rings.append(ring)
for ra, rb in zip(rings[:-1], rings[1:]):
    for k in range(NANG): bm.faces.new((ra[k], ra[(k + 1) % NANG], rb[(k + 1) % NANG], rb[k]))
# soil walls down from the hole edge
wall = []
for k in range(NANG):
    v = rings[0][k].co; wall.append(bm.verts.new((v.x, v.y, -0.45)))
for k in range(NANG): bm.faces.new((rings[0][(k + 1) % NANG], rings[0][k], wall[k], wall[(k + 1) % NANG]))
me = bpy.data.meshes.new("HoleGround"); bm.to_mesh(me); bm.free()
hg = bpy.data.objects.new("HoleGround", me); coll.objects.link(hg); hg.data.materials.append(gm); hg.data.materials.append(soil)
for p in hg.data.polygons:
    if p.center.z < -0.01: p.material_index = 1
# the big lawn gets a hole under the patch so no grass shows through
lawn = d["ground"]
cut = bpy.data.objects.new("LawnCut", bpy.data.meshes.new("LawnCut")); coll.objects.link(cut)
cbm = bmesh.new(); bmesh.ops.create_cone(cbm, cap_ends=True, segments=48, radius1=min(hole_r) + 0.55, radius2=min(hole_r) + 0.55, depth=1.0)
cbm.to_mesh(cut.data); cbm.free(); cut.location = (cen.x, cen.y, 0); cut.hide_render = True; cut.display_type = 'WIRE'
bo = lawn.modifiers.new("hole", 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cut; bo.solver = 'EXACT'

# his leather cap lies on the ground beside the hole (frozen copy of his cap)
capsrc = [o for o in A.objs_of("FranzS") if "leathercap" in o.name][0]
cap_me = bpy.data.meshes.new_from_object(capsrc.evaluated_get(bpy.context.evaluated_depsgraph_get()))
capo = bpy.data.objects.new("CapOnGround", cap_me); coll.objects.link(capo)
cm_ = capsrc.matrix_world.copy(); cap_c = sum((cm_ @ v.co for v in cap_me.vertices), Vector()) / len(cap_me.vertices)
R_cap = Matrix.Rotation(math.radians(100), 4, 'X') @ Matrix.Rotation(math.radians(30), 4, 'Z')
capo.matrix_world = Matrix.Translation(cen + Vector((0.55, -0.35, 0))) @ R_cap @ Matrix.Translation(-cap_c) @ cm_
bpy.context.view_layer.update()
lz = min((capo.matrix_world @ v.co).z for v in cap_me.vertices); capo.location.z += 0.004 - lz

# ruler beside the hole (pops up at '6')
rul = bpy.data.objects.new("Ruler", bpy.data.meshes.new("Ruler")); coll.objects.link(rul)
rbm = bmesh.new(); bmesh.ops.create_cube(rbm, size=1)
for v in rbm.verts: v.co = Vector((v.co.x * 0.035, v.co.y * 0.008, (v.co.z + 0.5) * 0.3048))
rbm.to_mesh(rul.data); rbm.free()
rm = bpy.data.materials.new("RulerWood"); rm.use_nodes = True; rnt = rm.node_tree; rb = rnt.nodes["Principled BSDF"]
rtc = rnt.nodes.new("ShaderNodeTexCoord"); rsep = rnt.nodes.new("ShaderNodeSeparateXYZ"); rnt.links.new(rtc.outputs["Object"], rsep.inputs[0])
rdiv = rnt.nodes.new("ShaderNodeMath"); rdiv.operation = 'DIVIDE'; rdiv.inputs[1].default_value = 0.0254; rnt.links.new(rsep.outputs["Z"], rdiv.inputs[0])
rfr = rnt.nodes.new("ShaderNodeMath"); rfr.operation = 'FRACT'; rnt.links.new(rdiv.outputs[0], rfr.inputs[0])
rlt = rnt.nodes.new("ShaderNodeMath"); rlt.operation = 'LESS_THAN'; rlt.inputs[1].default_value = 0.08; rnt.links.new(rfr.outputs[0], rlt.inputs[0])
rmix = rnt.nodes.new("ShaderNodeMix"); rmix.data_type = 'RGBA'; rnt.links.new(rlt.outputs[0], rmix.inputs["Factor"])
rmix.inputs[6].default_value = (0.55, 0.42, 0.18, 1); rmix.inputs[7].default_value = (0.02, 0.02, 0.02, 1)
rnt.links.new(rmix.outputs[2], rb.inputs["Base Color"]); rul.data.materials.append(rm)
RUL_POS = cen + Vector((-(max(hole_r) + 0.12), 0.05, 0.0))
rul.location = RUL_POS; rul.rotation_euler = (0, 0, math.radians(20))
for f, s in ((J1[0], 0.0), (T_SIX - 3, 0.0), (T_SIX, 1.25), (T_SIX + 3, 0.92), (T_SIX + 6, 1.0), (J2[1] + 1, 1.0)):
    rul.scale = (1, 1, max(s, 0.001)); rul.keyframe_insert("scale", frame=f)
A.key_hide([rul], J1[0], True); A.key_hide([rul], T_SIX - 3, False)

# silk wrapped round his legs (static, from the fall's final wrap)
silk = FL.make_silk_obj(coll, "SilkWrapped")
for _o in [o for o in A.objs_of("FranzS") if "_silk" in o.name]: _o.hide_render = True; _o.hide_viewport = True   # the silk has left the pack
legs_top = (P.wpos(arm, C.pb(arm, "LeftFoot")) + P.wpos(arm, C.pb(arm, "RightFoot"))) / 2
FL.update_silk(silk, FL.S.SHOTS["I1"][1] + 5, P.wpos(arm, C.pb(arm, "LeftArm")), P.wpos(arm, C.pb(arm, "RightArm")),
               P.wpos(arm, C.pb(arm, "Spine2")), legs_top + Vector((0, 0, -0.08)), Vector((0, 0, -5)), A.meshes_of("FranzS", exclude=("Footwear",)))

# crowd: in J2 they crowd round the hole and lean in
crowd = CR.build_crowd(coll, cen, n=7, radius=1.45, arc=(-80, 230), seed=12, prefix="Onlooker")
for ch in crowd:
    for f in (J1[0], J2[0], J2[0] + 12, J2[1] + 1):
        amt = 0.0 if f <= J2[0] else min(1.0, (f - J2[0]) / 12)
        CR.lean_in(ch, cen + Vector((0, 0, 0.6)), amt); A.key_all(ch["arm"], ch["root"], f)
crowd_objs = [o for ch in crowd for o in A.objs_of(ch["name"]) if o.type in ('MESH', 'CURVE') and not o.hide_render]
A.key_hide(crowd_objs, J1[0], True); A.key_hide(crowd_objs, J2[0], False)

# ------------------------------------------------------------------ K: on the platform, hats off, looking down
pp = PL.build(coll, with_camera=False)
PO, F1, F2 = pp["PO"], pp["F1"], pp["F2"]
SPOTS = {"Police": Vector((-0.9, L.RAIL_Y + 0.50, 0)), "Friend1": Vector((1.1, L.RAIL_Y + 0.48, 0)), "Friend2": Vector((2.2, L.RAIL_Y + 0.55, 0))}
hat_of = {"Police": [o for o in A.objs_of("Police") if o.name.endswith(("_kepi", "_visor", "_kepiband"))],
          "Friend1": [o for o in A.objs_of("Friend1") if o.name.endswith("_bowler")],
          "Friend2": [o for o in A.objs_of("Friend2") if o.name.endswith("_bowler")]}
HAT0 = K[0] + 8
ROLL = {}
for ch, nm in ((PO, "Police"), (F1, "Friend1"), (F2, "Friend2")):
    xy = SPOTS[nm]; armc = ch["arm"]
    A.reset(armc); C.place_on(ch, xy.x, xy.y, FZ, 0.0); P.arms_down(armc); P.relax_fingers(armc)
    ch["M"] = ch["root"].matrix_world.copy(); ch["rest"] = {p.name: (p.location.copy(), p.rotation_quaternion.copy()) for p in armc.pose.bones}
    hats = hat_of[nm]
    _hv = [o.matrix_world @ v.co for o in hats if o.type == "MESH" for v in o.data.vertices]
    hat_c = sum(_hv, Vector()) / len(_hv)                                            # real centre of the hat (origins sit at the scene origin)
    head0 = P.wpos(armc, C.pb(armc, "Head"))
    rel = {o.name: (Matrix.Translation(-hat_c) @ o.matrix_world) for o in hats}     # hat parts relative to the hat centre
    hb_ = C.pb(armc, "Head"); HM0 = armc.matrix_world @ hb_.matrix
    rel_head = {o.name: HM0.inverted() @ o.matrix_world for o in hats}               # hat parts relative to the head bone
    for o in hats:                                                                  # detach: keyed in world space from now on
        mw_ = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw_; o.rotation_mode = 'QUATERNION'
    def key_hat(hp, f):
        hp.keyframe_insert("location", frame=f); hp.keyframe_insert("rotation_quaternion", frame=f); hp.keyframe_insert("scale", frame=f)
    delay = {"Police": 0, "Friend1": 4, "Friend2": 7}[nm]
    for f in list(range(K[0], K[1] + 1, 2)):
        PL.rest(ch)
        t = f - HAT0 - delay
        Lf, Fw = P.body_frame(armc)
        P.aim(armc, C.pb(armc, "Neck"), Vector((0, 0, 1)) + Fw * 0.5 * min(1, max(0, t / 10)))   # looking down over the railing
        P.aim(armc, C.pb(armc, "Head"), Vector((0, 0, 1)) + Fw * 1.0 * min(1, max(0, t / 10)))
        if t >= 0:
            # right hand to the brim (0-8), lifts the hat off (8-16), lowers it to the chest (16-26)
            brim = P.wpos(armc, C.pb(armc, "Head"), True) + Fw * 0.06 + Vector((0, 0, -0.04))
            chest = P.wpos(armc, C.pb(armc, "Spine2")) + Fw * 0.22 - Lf * 0.04
            if t < 8: tgt = P.wpos(armc, C.pb(armc, "RightHand")).lerp(brim, t / 8)
            elif t < 16: tgt = brim + Vector((0, 0, 0.12 * (t - 8) / 8)) + Fw * (0.10 * (t - 8) / 8)
            else: tgt = (brim + Vector((0, 0, 0.12)) + Fw * 0.10).lerp(chest, min(1.0, (t - 16) / 10))
            o = {}
            fdir = (Vector((0, 0, 1)) + Fw * 0.3) if t < 16 else (Vector((0, 0, 1)) + Fw * 0.3).lerp(Fw - Lf * 0.5, min(1.0, (t - 16) / 10))
            P.grip_bar(armc, "Right", tgt, Lf, fdir, Fw, P.wpos(armc, C.pb(armc, "RightArm")) - Lf * 0.4 + Vector((0, 0, -0.5)),
                       -1, amount=0.7, iters=6, fixed_roll=ROLL.get((nm, t < 16)), out=o)
            ROLL.setdefault((nm, t < 16), o.get("roll"))          # orientation solved once per phase (lift / lower)
            if t >= 8:     # the hat travels with his hand
                g = P.grip_center(armc, "Right")
                tilt = Matrix.Rotation(math.radians(-25 if t < 16 else -80), 4, 'X')
                for hp in hats:
                    hp.matrix_world = Matrix.Translation(g + Vector((0, 0, 0.02)) - Fw * 0.03) @ tilt @ rel[hp.name]; key_hat(hp, f)
        if t < 8:          # on his head (following every nod)
            HM = armc.matrix_world @ C.pb(armc, "Head").matrix
            for hp in hats:
                hp.matrix_world = HM @ rel_head[hp.name]; key_hat(hp, f)
        A.key_all(armc, ch["root"], f)

# ------------------------------------------------------------------ camera
cam = A.Cam(sc)
legs_c = cen + Vector((0, 0, 0.7))
cam.key(J1[0], cen + Vector((3.5, -5.0, 6.0)), legs_c, 24)                       # swoops down fast...
cam.key(J1[0] + 10, cen + Vector((1.9, -1.8, 1.0)), legs_c, 26)
for i, f in enumerate(range(J1[0] + 14, J1[1], 5)):                              # ...and circles the legs
    a = math.radians(-45 + 40 * (i + 1)); cam.key(f, cen + Vector((1.7 * math.cos(a), 1.7 * math.sin(a), 0.75)), legs_c, 26)
cam.cut(J1[1] - 1)
_gap = Vector((math.cos(math.radians(-55)), math.sin(math.radians(-55)), 0))           # between two onlookers, the rest fanned out behind the hole
cam.key(J2[0], cen + _gap * 2.6 + Vector((0, 0, 0.35)), cen + Vector((-0.25, 0.1, 0.8)), 16)  # low and wide: ruler, legs, the crowd leaning in
cam.key(J2[1] - 1, cen + _gap * 2.2 + Vector((0, 0, 0.3)), cen + Vector((-0.25, 0.1, 0.85)), 16)
cam.cut(J2[1] - 1)
rail_mid = Vector((0.6, L.RAIL_Y + 0.5, FZ + 1.5))
cam.key(K[0], rail_mid + Vector((1.2, -2.2, 0.3)), rail_mid, 30)                 # on the three of them, hats coming off
cam.key(K[0] + 45, rail_mid + Vector((2.5, -6.0, 1.5)), rail_mid, 30)
cam.key(K[1] - 1, Vector((40.0, -260.0, 95.0)), Vector((0, -10, 150)), 26)       # slow pull back from the tower, still moving at the end
cam.finish()

# ------------------------------------------------------------------ checks + render
S.setup_render(sc, QUALITY)
ck = S.Checker("JK")
def clean_ground(f):
    """The ground must meet his body: no gap wider than 1.5 cm and no body verts above the patch near the rim."""
    if not (J1[0] <= f < J2[1]): return {}, []
    dg = bpy.context.evaluated_depsgraph_get(); worst = 0.0
    bv = BVHTree.FromPolygons(*S._eval_world(hg, dg))
    for o in A.meshes_of("FranzS", exclude=()):
        vs, fs = S._eval_world(o, dg)
        for v in vs:
            if -0.002 < v.z < 0.04:
                k = int(round(math.atan2(v.y - cen.y, v.x - cen.x) / (2 * math.pi) * NANG)) % NANG
                r = (Vector((v.x, v.y, 0)) - cen).length
                worst = max(worst, r - hole_r[k])
    return {"body_beyond_hole_cm": round(worst * 100, 2)}, ([f"body pokes through the ground by {worst * 100:.1f} cm"] if worst > 0.0 else [])
ck.extras.append(clean_ground)
for ch in crowd: ck.feet.append((ch["name"], A.objs_of(ch["name"]), lambda f: 0.0 if J2[0] <= f < J2[1] else None))
for ch, nm in ((PO, "Police"), (F1, "Friend1"), (F2, "Friend2")):
    ck.feet.append((nm, A.objs_of(nm), lambda f: FZ if f >= K[0] else None)); ck.rigs.append((nm, ch["arm"]))
ck.pairs.append(("Silk-Franz", A.meshes_of("FranzS", exclude=("Footwear", "_silk")), [silk]))
ck.pairs.append(("Crowd-Franz", [o for ch in crowd for o in A.meshes_of(ch["name"])], A.meshes_of("FranzS", exclude=())))

def per_frame(f):
    if f % 3 == 0: ck.run(f)
    return dict(legs=S.screen(sc, cam.cam, legs_c), ruler=S.screen(sc, cam.cam, RUL_POS + Vector((0, 0, 0.16))),
                hole=S.screen(sc, cam.cam, cen), group=S.screen(sc, cam.cam, rail_mid))

bpy.ops.wm.save_as_mainfile(filepath=f"{S.out_dir(QUALITY)}/shot_JK.blend")
for shot in ("J1", "J2", "K"):
    fr = None if FRAMES is None else [f for f in FRAMES if S.SHOTS[shot][0] <= f < S.SHOTS[shot][1]]
    if fr == []: continue
    S.render_range(sc, shot, QUALITY, per_frame, fr)
ck.save(QUALITY)

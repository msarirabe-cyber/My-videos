"""Step 2 stills: Franz (suit / normal), policeman, cameraman, dummy, first platform."""
import bpy, addon_utils, math, sys, time, json
sys.path.insert(0, "/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C, lib_people as P, lib_set as L
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "/home/user/franz_work/out"
ONLY = sys.argv[sys.argv.index("--")+2].split(",") if "--" in sys.argv and len(sys.argv) > sys.argv.index("--")+2 else None
import os; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
d = L.build_all(sc)
coll = bpy.data.collections.new("People"); sc.collection.children.link(coll)
FZ = L.FLOOR_Z
report = {}

def face(frm, to):  # rot_z so the character's front (-Y) looks from frm toward to
    v = Vector(to[:2]) - Vector(frm[:2]); return math.atan2(v.x, -v.y)

# --- Franz in the suit, near the railing gap
FS = P.make_franz(coll, "suit", "FranzSuit")
fs_pos = (0.4, -39.2)
report["FranzSuit"] = C.place_on(FS, *fs_pos, FZ, face(fs_pos, (-1.2, -37.6)))
# --- Franz normal clothes (own still only)
FN = P.make_franz(coll, "normal", "FranzNormal")
report["FranzNormal"] = C.place_on(FN, *fs_pos, FZ, face(fs_pos, (-1.2, -37.6)))
# --- Policeman with white baton in right fist
PO = P.make_mrman(coll, "Police", (0.012, 0.016, 0.04), (0.012, 0.016, 0.04), 1.78, "kepi", (0.008, 0.011, 0.03), solid=True)
P.add_buttons_and_belt(PO, coll, P.find_mesh(PO, "Topmat")); P.make_collar(PO, coll, (0.012, 0.016, 0.04), P.find_mesh(PO, "Topmat"))
po_pos = (-1.4, -38.1)
C.place_on(PO, *po_pos, FZ, face(po_pos, fs_pos))
arm = PO["arm"]
P.fist(arm, "Right", 0.95, sign=-1)
bat = P.make_baton(coll)
gc = P.grip_center(arm, "Right"); ax = P.knuckle_axis(arm, "Right")
if ax.z > 0: ax = -ax      # longer end hangs down out of the pinky side
z = ax; x = z.orthogonal().normalized(); y = z.cross(x)
bat.matrix_world = Matrix.Translation(gc + z * 0.17) @ Matrix((x, y, z)).transposed().to_4x4()
P.parent_to_bone(bat, arm, P.C.pb(arm, "RightHand").name)
report["Police"] = C.place_on(PO, *po_pos, FZ, face(po_pos, fs_pos))
# --- Friends (bowler hats)
F1 = P.make_mrman(coll, "Friend1", (0.035, 0.035, 0.038), (0.03, 0.03, 0.032), 1.82, "bowler", (0.01, 0.01, 0.01), beard=False, solid=True)
F2 = P.make_mrman(coll, "Friend2", (0.06, 0.04, 0.025), (0.035, 0.03, 0.025), 1.70, "bowler", (0.015, 0.012, 0.01), moustache=True, solid=True)
for ch in (F1, F2): P.add_buttons_and_belt(ch, coll, P.find_mesh(ch, "Topmat"), n=4, brass=False, belt=False)
report["Friend1"] = C.place_on(F1, 2.5, -37.9, FZ, face((2.5, -37.9), fs_pos))
report["Friend2"] = C.place_on(F2, 3.3, -38.7, FZ, face((3.3, -38.7), fs_pos))
# --- Cameraman + film camera on tripod, pointed at Franz
CM = P.make_mrman(coll, "Cameraman", (0.07, 0.05, 0.032), (0.035, 0.032, 0.03), 1.70, "flatcap", (0.045, 0.04, 0.032), beard=False, solid=True)
camroot, crank, handle = P.make_film_camera(coll)
cam_pos = Vector((-3.4, -37.4, FZ))
cr = face(cam_pos, fs_pos)
camroot.location = cam_pos; camroot.rotation_euler = (0, 0, cr); bpy.context.view_layer.update()
fwd = Matrix.Rotation(cr, 3, 'Z') @ Vector((0, -1, 0)); right = Matrix.Rotation(cr, 3, 'Z') @ Vector((1, 0, 0))
op_pos = cam_pos - fwd * 0.40 + right * 0.30
C.place_on(CM, op_pos.x, op_pos.y, FZ, cr)
arm = CM["arm"]
crank.rotation_euler = (math.radians(35), 0, 0) ; bpy.context.view_layer.update()
hpos = handle.matrix_world.translation.copy()
hax = (handle.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
err_r = P.grip(arm, "Right", hpos, (fwd * 0.6 + Vector((0, 0, -0.8))).normalized(), hax, hpos + right * 0.5 - fwd * 0.3 + Vector((0, 0, -0.4)), sign=-1, amount=0.9)
top_back = cam_pos + Vector((0, 0, 1.30 + 0.32 + 0.012)) - fwd * 0.15 + right * 0.04
err_l = 0.0   # left arm hangs relaxed (arms_down from the character builder)
report["Cameraman"] = C.place_on(CM, op_pos.x, op_pos.y, FZ, cr)
# re-solve grips after the final height placement (feet snap can move the body by a few mm)
err_r = P.grip(arm, "Right", hpos, (fwd * 0.6 + Vector((0, 0, -0.8))).normalized(), hax, hpos + right * 0.5 - fwd * 0.3 + Vector((0, 0, -0.4)), sign=-1, amount=0.9)
report["crank_grip_err_m"] = err_r
# tripod feet on the floor
legs = [o for o in bpy.data.objects if o.name.startswith("TripodLeg")]
low = min((o.matrix_world @ Vector(c)).z for o in legs for c in o.bound_box)
camroot.location.z += FZ + 0.001 - low; bpy.context.view_layer.update()
report["tripod_low"] = min((o.matrix_world @ Vector(c)).z for o in legs for c in o.bound_box) - FZ
# --- Dummy seated on the floor
DR, DP = P.make_dummy(coll)
DR.location = (-0.9, -36.7, FZ); DR.rotation_euler = (0, 0, face((-0.9, -36.7), (0.4, -39.2))); bpy.context.view_layer.update()
dl = min((o.matrix_world @ v.co).z for o in DP for v in o.data.vertices)
DR.location.z += FZ + 0.002 - dl; bpy.context.view_layer.update()
report["Dummy"] = min((o.matrix_world @ v.co).z for o in DP for v in o.data.vertices) - FZ

# --- render settings
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x = 720; sc.render.resolution_y = 1280
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = 0.15
camo = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(camo); sc.camera = camo
camo.data.clip_end = 6000; camo.data.sensor_width = 36

BASE_HIDDEN = {o.name: o.hide_render for o in bpy.data.objects}
def hide(objs, h):
    for o in objs: o.hide_render = h or BASE_HIDDEN.get(o.name, False)
def char_objs(ch):
    return [o for o in bpy.data.objects if o.name.startswith(ch["name"])]
franz_normal = char_objs(FN)
hide(franz_normal, True)

def shot(name, loc, tgt, lens):
    if ONLY and name not in ONLY: return
    camo.location = loc; camo.data.lens = lens
    camo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{OUT}/{name}.png"; t = time.time(); bpy.ops.render.render(write_still=True)
    report["render_s_" + name] = round(time.time() - t, 1)

def at(p, dz): return Vector((p[0], p[1], FZ + dz))
for ch in (FS, FN):
    C.place_on(ch, fs_pos[0], -38.4, FZ, face((fs_pos[0], -38.4), (fs_pos[0] + 3.0, -38.9)))
shot("01a_franz_parachute_suit_front", at((2.6, -36.3), 1.5), at((fs_pos[0], -38.4), 1.0), 40)
shot("01b_franz_parachute_suit_back", at((-1.9, -39.7), 1.6), at((fs_pos[0], -38.4), 1.05), 40)
hide(char_objs(FS), True); hide(franz_normal, False)
shot("02_franz_normal_clothes", at((2.4, -40.0), 1.5), at((fs_pos[0], -38.4), 1.0), 40)
hide(franz_normal, True); hide(char_objs(FS), False)
shot("03_policeman", at((0.3, -39.6), 1.5), at(po_pos, 1.0), 40)
cpos = cam_pos + right * 1.25 + fwd * 1.35
shot("04_cameraman", Vector((cpos.x, cpos.y, FZ + 1.6)), Vector((op_pos.x, op_pos.y, FZ + 1.25)) + fwd * 0.3, 35)
shot("05_dummy", at((-0.2, -38.3), 1.0), at((-0.9, -36.75), 0.35), 35)
shot("06_first_platform", at((5.8, -35.9), 3.6), at((-1.2, -40.6), -1.4), 20)
json.dump(report, open(f"{OUT}/report.json", "w"), indent=1)
print("REPORT", json.dumps(report))
bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/stills.blend")

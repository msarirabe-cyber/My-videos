"""Scene H (30.8 - 36.4 s):
H1 "Put one thousand dollars somewhere that grows ten percent a year": the inventor drops a bundle of
   notes into a glass jar on "one thousand dollars"; the money in the jar starts to grow;
H2 "and in fifty years": calendar pages flip fast (no numbers), the jar filling behind;
H3 "it's over one hundred thousand dollars": the jar overflows with notes and coins."""
from lib_c_scene import *
import lib_anim as LA, bmesh

quality, only = args()
F, wn = SH.F, SH.wn
Z = Vector((0, 0, 1))
f0, f1 = SH.SHOTS['H1'][0], SH.SHOTS['H3'][1]
sc, coll = new_scene(quality, f0 - 12, f1)
sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 10; sc.cycles.transparent_max_bounces = 10   # light reaches inside the glass jar
R, cs = room(sc, coll, treasure=False, pieces=False)
cs['board'].hide_render = True
for o in [cs['root']] + list(cs['root'].children): o.hide_render = True
TABLE_Z = max((o.matrix_world @ Vector(c)).z for o in cs['table_meshes'] for c in o.bound_box)
JAR = Vector((0.08, 6.44, TABLE_Z))           # near the front edge, within the inventor's reach
jar = PR.glass_jar(coll); jar.location = JAR
rnd = random.Random(8)

# ------------------------------------------------------------------ money inside the jar (grows)
fill = bpy.data.objects.new('Fill', None); coll.objects.link(fill); fill.location = JAR + Z * 0.008
bundles = []
for k in range(26):
    b = PR.note_bundle(coll, f'In{k}', 10, (rnd.uniform(-0.004, 0.004), rnd.uniform(-0.004, 0.004), 0.0058 * k), rnd.uniform(-0.6, 0.6))
    b.parent = fill; bundles.append(b); b.scale = (0.86, 0.86, 1.0)      # corners stay inside the glass (inner radius 8.4 cm)
T_DROP = F(wn('dollars', 31.42))
T_GROW = F(wn('grows', 32.18)); T_OVER = F(wn('over', 34.54))
for k, b in enumerate(bundles):
    # bundle 0 is the dropped one; 1..4 appear while it 'grows'; the rest fill up during H2/H3
    if k == 0: t = T_DROP + 1
    elif k <= 4: t = T_GROW + (k - 1) * 8
    else: t = SH.SHOTS['H2'][0] + int((k - 5) * (T_OVER - SH.SHOTS['H2'][0]) / 21)
    b.hide_render = True; b.keyframe_insert('hide_render', frame=f0 - 12)
    b.hide_render = False; b.keyframe_insert('hide_render', frame=t)
    for ch_ in b.children: ch_.hide_render = True; ch_.keyframe_insert('hide_render', frame=f0 - 12); ch_.hide_render = False; ch_.keyframe_insert('hide_render', frame=t)
# overflow: notes and coins heaping over the rim and spilling onto the table
over = []
for k in range(40):
    a = rnd.random() * 6.28; r = rnd.uniform(0.0, 0.07)
    p = JAR + Vector((r * math.cos(a), r * math.sin(a), 0.262 + 0.02 * rnd.random()))
    if k > 22:
        r = rnd.uniform(0.11, 0.22); p = JAR + Vector((r * math.cos(a), r * math.sin(a), 0.0005))
    o = PR.note_bundle(coll, f'Over{k}', rnd.randint(3, 8), p, rnd.uniform(0, 6.3)) if k % 3 else PR.coin(coll, f'OC{k}', p + Z * 0.001, (0, 0, rnd.uniform(0, 6)))
    if k % 3 and k <= 22: o.rotation_euler = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.3))
    t = T_OVER + int(k * 1.3)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 - 12); o.hide_render = False; o.keyframe_insert('hide_render', frame=t)
    for ch_ in o.children: ch_.hide_render = True; ch_.keyframe_insert('hide_render', frame=f0 - 12); ch_.hide_render = False; ch_.keyframe_insert('hide_render', frame=t)
    if k > 22:      # slides off the top and lands on the table
        top = JAR + Vector((0, 0, 0.27)); o.location = top; o.keyframe_insert('location', frame=t)
        o.location = p; o.keyframe_insert('location', frame=t + 6)
    over.append(o)

# ------------------------------------------------------------------ inventor drops the bundle in
inv = CP.make_inventor(coll); arm = inv['arm']
seq = mocap.Sequence(30)
# standing upright, feet planted, left arm reaching out over the table (clip time 2.4 s = the release)
_s0 = 2.4 - ((T_DROP - 7) - (f0 - 12)) / 30.0
seq.add('pass_object', start=_s0, end=3.3)
seq.add('idle_still', start=2.0, end=5.0, blend=0.4)
AN.apply_at(inv, seq, at=(0, 0), heading=0, floor_z=0.15, start_frame=f0 - 12)
LOW = T_DROP - 9
align_hand(inv, LOW, 'Left', (JAR.x - 0.02, JAR.y), back=-0.06)
ground_fix(inv, f0 - 12, f1); clear_of(inv, cs['table_meshes'], list(range(f0 - 12, f1, 2)), max_back=0.7)
REL = T_DROP - 7
drop = PR.note_bundle(coll, 'Drop', 10, (0, 0, 0), 0); drop.scale = (0.86, 0.86, 1.0)
def over_jar(f):
    k = min(1.0, max(0.0, (f - (f0 - 4)) / max(1, REL - (f0 - 4))))
    return JAR + Z * (0.50 + 0.08 * (1 - k)) + Vector((0, -0.03, 0))      # ~25 cm above the jar mouth
AN.overlay(arm, list(range(f0 - 12, REL + 10)), AN.ease_window(f0 - 6, REL, 9), lambda f: pinch_at(arm, 'Left', over_jar, f),
           AN.ARM_BONES[:4] + [b for b in AN.FINGERS if b.startswith('Left')])
for f in range(f0 - 12, T_DROP + 2):
    sc.frame_set(f)
    if f <= REL:
        pp = pinch_point(arm, 'Left'); drop.location = pp - Z * 0.07; drop.rotation_euler = (0, math.radians(90), 0)     # hangs from the fingers by its top end
        REL_P = drop.location.copy()
    else:
        t = (f - REL) / (T_DROP + 1 - REL)
        drop.location = REL_P.lerp(JAR + Z * 0.012, t * t)              # falls (gravity: t^2) through the mouth into the jar
        drop.rotation_euler = (0, math.radians(90 * (1 - min(1.0, max(0.0, (t - 0.85) / 0.15)))), 0)   # tips flat only inside, near the bottom
    drop.keyframe_insert('location', frame=f); drop.keyframe_insert('rotation_euler', frame=f)
drop.hide_render = False; drop.keyframe_insert('hide_render', frame=T_DROP)
drop.hide_render = True; drop.keyframe_insert('hide_render', frame=T_DROP + 1)       # becomes bundle 0 in the jar
CP.blink_track(inv, f0 - 12, f1, seed=12)

# ------------------------------------------------------------------ calendar (pages flip, no numbers)
CAL = JAR + Vector((-0.36, 0.02, 0.0))
paper = bpy.data.materials.new('CalPage'); paper.use_nodes = True
nt = paper.node_tree; bsdf = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
hdr = nt.nodes.new('ShaderNodeMapRange'); hdr.inputs['From Min'].default_value = 0.80; hdr.inputs['From Max'].default_value = 0.81
nt.links.new(sep.outputs['Z'], hdr.inputs['Value'])
grid_x = nt.nodes.new('ShaderNodeMath'); grid_x.operation = 'PINGPONG'; grid_x.inputs[1].default_value = 1 / 14
nt.links.new(sep.outputs['X'], grid_x.inputs[0])
gl = nt.nodes.new('ShaderNodeMapRange'); gl.inputs['From Min'].default_value = 0.004; gl.inputs['From Max'].default_value = 0.006
nt.links.new(grid_x.outputs[0], gl.inputs['Value'])
mix1 = nt.nodes.new('ShaderNodeMix'); mix1.data_type = 'RGBA'; mix1.inputs[6].default_value = (0.55, 0.5, 0.45, 1); mix1.inputs[7].default_value = (0.95, 0.92, 0.85, 1)
nt.links.new(gl.outputs[0], mix1.inputs['Factor'])
mix2 = nt.nodes.new('ShaderNodeMix'); mix2.data_type = 'RGBA'; mix2.inputs[7].default_value = (0.6, 0.06, 0.05, 1)
nt.links.new(hdr.outputs[0], mix2.inputs['Factor']); nt.links.new(mix1.outputs[2], mix2.inputs[6]); nt.links.new(mix2.outputs[2], bsdf.inputs['Base Color'])
# desk flip-calendar: an A-frame stand, pages hang on the front, flip toward the camera, over the top, down the back
RING_H, PAGE_H, PAGE_W, LEAN = 0.25, 0.20, 0.19, math.radians(18)
wood = CP.cloth('CalWood', (0.3, 0.15, 0.06), 0.5)
ring = bpy.data.objects.new('CalRing', None); coll.objects.link(ring); ring.location = CAL + Z * RING_H
for nm, th in (('CalBack', -LEAN), ('CalFront', LEAN)):          # the two boards of the A-frame
    bb = bmesh.new(); bmesh.ops.create_cube(bb, size=1.0)
    for v in bb.verts: v.co = Vector((v.co.x * (PAGE_W + 0.02), v.co.y * 0.006, (v.co.z - 0.5) * (RING_H / math.cos(LEAN))))
    bo = P.new_obj(nm, bb, wood, coll); bo.parent = ring; bo.rotation_euler = (th, 0, 0)
    bo.location = (0, (-0.004 if th > 0 else 0.0), 0)
rod = bmesh.new(); bmesh.ops.create_cone(rod, cap_ends=True, segments=12, radius1=0.006, radius2=0.006, depth=PAGE_W + 0.03)
ro = P.new_obj('CalRod', rod, PR.M('CalBrass', (0.8, 0.6, 0.25), 0.3, 1.0), coll); ro.parent = ring; ro.rotation_euler = (0, math.radians(90), 0)
pages = []
for k in range(36):
    pb = bmesh.new(); bmesh.ops.create_grid(pb, x_segments=8, y_segments=8, size=0.5)
    for v in pb.verts: v.co = Vector((v.co.x * PAGE_W * 2, 0.0, -(v.co.y + 0.5) * PAGE_H))
    pg = P.new_obj(f'Page{k}', pb, paper, coll); pg.parent = ring
    pg.location = (0, 0, 0); pg.rotation_euler = (LEAN + math.radians(0.25 * (35 - k)), 0, 0)   # stacked on the front board
    bm_ = pg.modifiers.new('bend', 'SIMPLE_DEFORM'); bm_.deform_method = 'BEND'; bm_.deform_axis = 'X'; bm_.angle = 0
    pages.append(pg)
h2a, h2b = SH.SHOTS['H2']
N_FLIP = 9                                  # few, clearly readable flips: one every 3 frames, 6 frames each
for j in range(N_FLIP):                     # the top page (k = 35) flips first
    k = 35 - j; pg = pages[k]
    t = h2a - 3 + j * 3
    pg.keyframe_insert('rotation_euler', frame=t)
    pg.modifiers['bend'].angle = 0; pg.modifiers['bend'].keyframe_insert('angle', frame=t)
    pg.rotation_euler.x = math.radians(105); pg.keyframe_insert('rotation_euler', frame=t + 3)
    pg.modifiers['bend'].angle = math.radians(-25); pg.modifiers['bend'].keyframe_insert('angle', frame=t + 3)
    pg.rotation_euler.x = 2 * math.pi - LEAN - math.radians(0.25 * k); pg.keyframe_insert('rotation_euler', frame=t + 6)
    pg.modifiers['bend'].angle = 0; pg.modifiers['bend'].keyframe_insert('angle', frame=t + 6)

# ------------------------------------------------------------------ camera
cam = LA.Cam(sc); cam.cam.data.dof.use_dof = True; cam.cam.data.dof.aperture_fstop = 4.0
dof = bpy.data.objects.new('Dof', None); coll.objects.link(dof); cam.cam.data.dof.focus_object = dof
a, b = SH.SHOTS['H1']
cam.key(a, JAR + Vector((0.55, 0.75, 0.55)), JAR + Vector((-0.05, -0.15, 0.30)), 32)     # sees the inventor and the jar
cam.key(T_DROP - 4, JAR + Vector((0.42, 0.55, 0.42)), JAR + Vector((0, -0.05, 0.22)), 35)
cam.key(b - 1, JAR + Vector((0.30, 0.40, 0.30)), JAR + Vector((0, 0, 0.14)), 45)
cam.cut(b - 1)
a, b = SH.SHOTS['H2']
cam.key(a, CAL + Vector((0.52, 0.50, 0.24)), CAL + Vector((0.02, 0, 0.17)), 40)          # 3/4 side view: each page arcs over the top
cam.key(b - 1, CAL + Vector((0.40, 0.58, 0.20)), CAL + Vector((0.03, 0, 0.16)), 42)
cam.cut(b - 1)
a, b = SH.SHOTS['H3']
cam.key(a, JAR + Vector((0.0, 0.55, 0.20)), JAR + Vector((0, 0, 0.16)), 40)              # low on the jar, rising as it overflows
cam.key(b - 1, JAR + Vector((-0.12, 0.75, 0.55)), JAR + Vector((0, 0, 0.20)), 38)
cam.finish()
for f, p in [(SH.SHOTS['H1'][0], JAR + Z * 0.25), (SH.SHOTS['H2'][0] - 1, JAR + Z * 0.2), (SH.SHOTS['H2'][0], CAL + Z * 0.15), (SH.SHOTS['H3'][0] - 1, CAL + Z * 0.15), (SH.SHOTS['H3'][0], JAR + Z * 0.18), (f1, JAR + Z * 0.2)]:
    dof.location = p; dof.keyframe_insert('location', frame=f)
LA.set_interp(dof, {SH.SHOTS['H2'][0] - 1, SH.SHOTS['H3'][0] - 1}, 'CONSTANT')

render_shots(sc, ['H1', 'H2', 'H3'], quality, only)

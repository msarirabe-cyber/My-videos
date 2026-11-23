"""HOME scene (living room), t 1.23 s - 17.4 s. Builds and saves selfie_short/blend/home.blend"""
import sys; sys.path.insert(0, '/home/user/My-videos/selfie_short/scripts')
from sets import *
from timeline import *
from PIL import Image
from mathutils import Euler

OUT = SS + 'blend/'; os.makedirs(OUT, exist_ok=True)
F0 = fr(1.23)
reset(); render_setup(540, 960, 16)
sky(0.9, sun=4.0, sun_rot=(math.radians(40), 0, math.radians(200)))
bpy.context.scene.frame_start = F0; bpy.context.scene.frame_end = fr(17.4)

d = donald()
low = mocap.Sequence(30)
for i in range(6):
    low.add('sit_down_get_up', start=1.35, end=2.35, speed=0.3, blend=0.6)
def chain(items):
    q = mocap.Sequence(30)
    for c, a0, a1, bl, sp in items:
        q.add(c, start=a0, end=a1, blend=bl, speed=sp)
    return q
A = ('look_at_device', 2.6, 7.0, 0.3, 1); B = ('look_at_device', 2.9, 7.0, 0.5, 1)
# spine / neck / head: steady look, the shock jolt of 'surprised' at ~11.4 s, steady look
up = chain([A, B, ('look_at_device', 3.0, 5.35, 0.5, 1), ('surprised', 4.3, 4.9, 0.25, 0.7),
            ('look_at_device', 3.5, 6.0, 0.3, 1), ('look_at_device', 3.2, 6.2, 0.35, 1), ('look_at_device', 3.2, 5.2, 0.35, 1)])
# both arms: the same steady hold all the way (phone stays in the left hand)
arms = chain([A, B, ('look_at_device', 3.0, 7.0, 0.5, 1), ('look_at_device', 3.2, 6.2, 0.35, 1), ('look_at_device', 3.2, 6.2, 0.35, 1)])
# right arm: up to his hair ~14.2-14.6 s, back to the phone
upR = chain([A, B, ('look_at_device', 3.0, 7.0, 0.5, 1), ('look_at_device', 3.5, 5.2, 0.35, 1), ('phone_answer', 1.4, 2.7, 0.35, 1),
             ('look_at_device', 3.2, 6.2, 0.35, 1)])
# seat height first (probe), then the room scaled to it
res0 = mocap.apply(d['arm'], low, start_frame=F0, at=(0, 0), heading=0)
h0, top = seat_of(d, res0)
room, objs, sofa, s = living_set(top)
HX = (1.93 * s, -0.62 * s)
res = layered(d, low, up, at=(HX[0] - h0[0], HX[1] - h0[1]), heading=0, start_frame=F0, right_seq=upR, arms_seq=arms)
print('marks', res.info.get('marks'))
bpy.context.scene['room_scale'] = s

# ---------------- phone: keyed in the left hand
F1 = fr(17.4)
ph, scr = phone('Phone')
grip(d, res, 'Left', (F0, F1), kind='phone', ease=1, amount=0.8, thumb_swing=float(os.environ.get('TSW', '-20')))
eyes_obj = [o for o in d['meshes'] if len(o.data.vertices) == 804][0]

def eyes_at(f):
    bpy.context.scene.frame_set(f)
    return mesh_points(eyes_obj).mean(0)

def hand_M(f):
    bpy.context.scene.frame_set(f)
    arm = d['arm']; pb = [p for p in arm.pose.bones if p.name.startswith('mixamorig:LeftHand_')][0]
    return arm.matrix_world @ pb.matrix

LHIDX = hand_verts_idx(d['body'], d['arm'], 'Left', 0.2)

def offset_at(f, back=0.0):
    """phone lying flat on the palm: screen normal = palm normal (facing the eyes), long axis along the
    fingers, back face resting on the highest palm/finger skin under it"""
    bpy.context.scene.frame_set(f)
    arm = d['arm']; bn = lambda n: [p for p in arm.pose.bones if p.name.startswith('mixamorig:Left' + n + '_')][0]
    W = arm.matrix_world
    h = np.array(W @ bn('Hand').head); i1 = np.array(W @ bn('HandIndex1').head)
    p1 = np.array(W @ bn('HandPinky1').head); m1 = np.array(W @ bn('HandMiddle1').head)
    E = eyes_at(f)
    y = m1 - h; y /= np.linalg.norm(y)                     # long axis along the hand
    nrm = E - (h + m1) / 2; nrm -= y * (nrm @ y); nrm /= np.linalg.norm(nrm)   # screen faces his eyes
    x = np.cross(y, nrm)
    dg = bpy.context.evaluated_depsgraph_get(); e = d['body'].evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mw = np.array(e.matrix_world); e.to_mesh_clear()
    c0 = (h + m1) / 2
    V = co[LHIDX] @ mw[:3, :3].T + mw[:3, 3] - c0
    B0 = np.stack([x, y, nrm], 1)                      # palm frame
    best = None
    for rx in range(-30, 31, 6):
        for ry in range(-30, 31, 6):
            Rl = np.array(Euler((math.radians(rx), math.radians(ry), 0)).to_matrix())
            B = B0 @ Rl
            L = V @ B                                   # skin in the candidate phone frame (before shifting)
            for dx in np.arange(-0.03, 0.031, 0.01):
                for dy in np.arange(-0.02, 0.061, 0.01):
                    fp = (np.abs(L[:, 0] - dx) < 0.0385) & (np.abs(L[:, 1] - dy) < 0.0795)
                    if fp.sum() < 20: continue
                    lz = L[fp, 2]
                    dz = lz.max() + 0.0042 + 0.0012
                    sup = int((lz > lz.max() - 0.004).sum())
                    cost = -sup + 400 * (abs(dx) + abs(dy - 0.02)) + 0.3 * (abs(rx) + abs(ry)) + 2000 * max(0, dz - 0.03)
                    if best is None or cost < best[0]:
                        best = (cost, B, dx, dy, dz, sup, rx, ry)
    _, B, dx, dy, dz, sup, rx, ry = best
    print('phone fit f', f, 'normal', np.round(B[:, 2], 2), 'tilt', rx, ry, 'shift', round(dx, 3), round(dy, 3), round(dz, 3), 'support verts', sup)
    c = c0 + B @ np.array([dx, dy, dz])
    R = Matrix(B.tolist())
    P = Matrix.LocRotScale(Vector(c), R.to_quaternion(), Vector((1, 1, 1)))
    return hand_M(f).inverted() @ P

OA = offset_at(fr(5.0))
OB = OA
F1 = fr(17.4)
ph.rotation_mode = 'QUATERNION'
def wgt(f):
    return ease_io((f - fr(14.75)) / (fr(15.2) - fr(14.75))) - ease_io((f - fr(15.9)) / (fr(16.3) - fr(15.9)))
la, ra, sa = OA.decompose(); lb, rb, sb = OB.decompose()
offs = {}
for f in range(F0, F1 + 1):
    w = wgt(f)
    O = Matrix.LocRotScale(la.lerp(lb, w), ra.slerp(rb, w), sa)
    if 0.0 < w < 1.0:
        tr = [g for g in range(F0, F1 + 1) if 0.0 < wgt(g) < 1.0 and abs(g - f) < 40]
        al = min(1.0, (f - min(tr) + 1) / 6, (max(tr) - f + 1) / 6)
        al = al * al * (3 - 2 * al)
        Of = offset_at(f)                                  # fitted on this very frame
        l1, r1, _ = O.decompose(); l2, r2, _ = Of.decompose()
        O = Matrix.LocRotScale(l1.lerp(l2, al), r1.slerp(r2, al), sa)
    offs[f] = O
# smooth the fitted transition offsets (loc gaussian, rot neighbour slerp)
fs = sorted(offs)
for it in range(3):
    new = {}
    for f in fs:
        if f - 1 in offs and f + 1 in offs and 0.0 < wgt(f) < 1.0:
            l0, r0, s0 = offs[f].decompose(); l1, r1, _ = offs[f - 1].decompose(); l2, r2, _ = offs[f + 1].decompose()
            new[f] = Matrix.LocRotScale((l0 * 2 + l1 + l2) / 4, r0.slerp(r1.slerp(r2, 0.5), 0.5), s0)
    offs.update(new)
for f in fs:
    ph.matrix_world = hand_M(f) @ offs[f]
    ph.keyframe_insert('location', frame=f); ph.keyframe_insert('rotation_quaternion', frame=f)

hand_off_prop(d, res, ph, 'Right')
grip(d, res, 'Left', (F0, F1), kind='phone', ease=1, amount=0.8, thumb_swing=float(os.environ.get('TSW', '-20')))

# ---------------- phone screen: chat / feed (scrolling) / camera, switched by keyed mixes
G = GEN
fim = Image.open(G + 'feed_tall.png'); FW, FH = fim.size
a = np.array(fim.convert('RGB')).astype(int)
red = (np.abs(a[:, :, 0] - 212) < 12) & (np.abs(a[:, :, 1] - 38) < 12) & (np.abs(a[:, :, 2] - 38) < 12)
rows = np.where(red.sum(1) > 50)[0]
btn_y = rows[0]; wanted_y = rows[rows > btn_y + 300][0]
wanted_bottom = rows[rows > wanted_y][-1]
print('button y', btn_y, 'wanted', wanted_y, wanted_bottom)
WIN = FW / (0.0675 / 0.1475)          # window height in feed pixels
def top_for_center(yc):
    return yc - WIN / 2
scroll = [(fr(3.6), 0), (fr(6.3), 420), (fr(7.6), top_for_center(btn_y + 40) + 520),
          (fr(8.25), top_for_center((wanted_y + wanted_bottom) / 2) - 30), (fr(8.6), top_for_center((wanted_y + wanted_bottom) / 2))]
# button passes centre at ~7.0 s
m = bpy.data.materials.new('screen'); m.use_nodes = True; nt = m.node_tree
b = nt.nodes['Principled BSDF']
def timg(p, mapping=None):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.extension = 'CLIP'
    if mapping: nt.links.new(mapping.outputs['Vector'], t.inputs['Vector'])
    return t
uv = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])
mp.inputs['Scale'].default_value[1] = WIN / FH
t_cam = timg(G + 'phone_camera.png'); t_feed = timg(G + 'feed_tall.png', mp); t_chat = timg(G + 'phone_chat.png')
m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'
nt.links.new(t_chat.outputs['Color'], m1.inputs[6]); nt.links.new(t_feed.outputs['Color'], m1.inputs[7])
nt.links.new(m1.outputs[2], m2.inputs[6]); nt.links.new(t_cam.outputs['Color'], m2.inputs[7])
nt.links.new(m2.outputs[2], b.inputs['Emission Color'])
b.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1)
b.inputs['Emission Strength'].default_value = 0.85
b.inputs['Specular IOR Level'].default_value = 0.0; b.inputs['Roughness'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.15
scr.data.materials.append(m)
def keyv(sock, f, v):
    sock.default_value = v; sock.keyframe_insert('default_value', frame=f)
# m1 factor: 0 chat, 1 feed ; m2 factor: 1 camera
for f, v in ((F0, 0), (fr(3.62), 0), (fr(3.66), 1), (fr(15.88), 1), (fr(15.92), 0)): keyv(m1.inputs['Factor'], f, v)
for f, v in ((F0, 0), (fr(14.6), 0), (fr(14.64), 1), (fr(15.88), 1), (fr(15.92), 0)): keyv(m2.inputs['Factor'], f, v)
loc = mp.inputs['Location']
for i, (f, top) in enumerate(scroll):
    v = 1 - (top + WIN) / FH
    loc.default_value[1] = v; loc.keyframe_insert('default_value', index=1, frame=f)
for fc in nt.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'BEZIER' if 'Mapping' in fc.data_path else 'CONSTANT'
bpy.context.scene['feed_marks'] = [int(btn_y), int(wanted_y), int(wanted_bottom)]

# ---------------- face
key_face(d, F0, smile=1.0, squint=0, mouth_open=0, frown=0)
key_face(d, fr(3.4), smile=1.0)
key_face(d, fr(3.9), smile=0.0)
key_face(d, fr(11.25), mouth_open=0, squint=0, frown=0)
key_face(d, fr(11.42), mouth_open=1.0, frown=0.4)            # offended gasp
key_face(d, fr(12.3), mouth_open=0.8, frown=0.6)
key_face(d, fr(12.7), mouth_open=0.0, frown=1.0, squint=0.3)
key_face(d, fr(14.0), frown=1.0, squint=0.3)
key_face(d, fr(14.4), frown=0.0, squint=0.0, smile=0.0)
key_face(d, fr(14.9), smile=1.3)
key_face(d, fr(16.0), smile=1.3)
key_face(d, fr(16.6), smile=0.7)
# blinks (4 frames) every 2-6 s
for t in (2.6, 5.3, 7.4, 10.1, 16.9):
    key_face(d, fr(t) - 2, squint=0); key_face(d, fr(t), squint=1.0); key_face(d, fr(t) + 2, squint=0)

# ---------------- lights: rim behind, warm key from the balcony side
area_light('rim', (HX[0] + 0.9, 0.0, 1.9), (HX[0], HX[1], 1.0), 260, 1.5, (1, 0.95, 0.85))
area_light('rimL', (HX[0] - 1.0, 0.0, 1.9), (HX[0], HX[1], 1.0), 160, 1.5, (0.9, 0.95, 1.0))
area_light('fill', (HX[0] + 0.4, -2.6, 1.7), (HX[0], HX[1], 1.0), 120, 2.5, (1, 0.97, 0.93))
bpy.context.scene['HX'] = HX
bpy.context.scene['F0'] = F0
bpy.context.scene.frame_set(F0)
bpy.ops.wm.save_as_mainfile(filepath=OUT + 'home.blend')
print('saved home.blend; seat scale', s)

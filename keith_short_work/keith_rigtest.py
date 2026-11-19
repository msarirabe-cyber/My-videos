"""Keith checkpoint-1 rig test (3 s): toddling / face down shivering / father lifts him. usage: python keith_rigtest.py OUTDIR [samples] [W H]"""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix, Quaternion
from keith_chars import *

OUT = sys.argv[1]; SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 12
RES = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (540, 960)
ONLY = [int(x) for x in os.environ['ONLY'].split(',')] if os.environ.get('ONLY') else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; FPS = 30
K, Kobjs = load_keith(); PK = Poser(K, BABY_MAP['hips'])
A, Aobjs, PA = load_allen('allen'); Aleg = leg_meshes(Aobjs); AHAT = put_hat(A, PA, 'head', 'rancher', (0.2, 0.13, 0.07))
B = lambda pose: remap(pose, BABY_MAP)
legsK = (PK.world_len(BABY_MAP['thigh.L']), PK.world_len(BABY_MAP['shin.L']))


def baby_toddle(t, y0):
    phi = 2 * math.pi * 1.8 * t
    dirs, rots, drop = gait(phi, 1.0, 0.0, 0.0, legsK)
    for sd, sx in (('L', 1), ('R', -1)):                          # toddler: arms out for balance, wide stance
        dirs[f'upper_arm.{sd}'] = nz((sx * 0.8, -0.15, -0.55)); dirs[f'forearm.{sd}'] = nz((sx * 0.5, -0.5, -0.3)); dirs[f'hand.{sd}'] = dirs[f'forearm.{sd}']
        d = dirs[f'thigh.{sd}']; dirs[f'thigh.{sd}'] = nz((sx * 0.18, d.y * 0.6, d.z))
    rots['spine'] = Rz(0.12 * math.sin(phi)); rots['hips'] = Rz(-0.08 * math.sin(phi)) @ Ry(0.06 * math.sin(phi))
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, y0 - 0.45 * t, 0)))
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 0.25, 0.1))
    return pose


def baby_facedown(t, y, shiver=1.0, yaw=0.0, x=0.0):
    r = random.Random(int(t * 30))
    sh = lambda a: a * shiver * math.sin(t * 2 * math.pi * 11 + r.uniform(0, 0.6))
    dirs = {}
    for sd, sx in (('L', 1), ('R', -1)):
        dirs[f'upper_arm.{sd}'] = nz((sx * 0.55, -0.6, -0.15)); dirs[f'forearm.{sd}'] = nz((-sx * 0.35, -0.6, -0.12)); dirs[f'hand.{sd}'] = nz((-sx * 0.3, -0.7, -0.1))
        dirs[f'thigh.{sd}'] = nz((sx * 0.25, 1, -0.05)); dirs[f'shin.{sd}'] = nz((sx * 0.15, 1, 0.25)); dirs[f'foot.{sd}'] = nz((sx * 0.1, 0.3, 1))
    Ry_ = Rz(yaw); dirs = {k_: Ry_ @ v for k_, v in dirs.items()}
    rots = {'hips': Ry_ @ Rx(math.pi / 2), 'spine': Rx(sh(0.04)) @ Rz(sh(0.03)), 'chest': Rz(sh(0.03)), 'neck': Rz(math.radians(70)) @ Rx(sh(0.05)),
            'head': Rx(sh(0.06))}
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((x, y, 0)))
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, 0.9 + sh(0.2), 0.4))
    return pose


def father_pickup(k, pose_baby_world):
    """kneel (k in 0..1 = lift progress). returns pose (canonical facing -Y, then yaw)."""
    p = stand_pose(); yaw = 0.0
    p['dirs'].update({'thigh.L': nz((0.1, -0.55, -1)), 'shin.L': nz((0.02, 1, -0.02)), 'foot.L': nz((0, 1, 0.15)),
                      'thigh.R': nz((-0.1, -0.55, -1)), 'shin.R': nz((-0.02, 1, -0.02)), 'foot.R': nz((0, 1, 0.15))})
    st = ss(0.55, 1.0, k)
    if st > 0:
        sp = stand_pose()['dirs']
        for kk in ('thigh.L', 'shin.L', 'thigh.R', 'shin.R'):
            p['dirs'][kk] = (p['dirs'][kk] * (1 - st) + sp[kk] * st).normalized()
        for kk in ('foot.L', 'foot.R'):                               # tucked toes -> flat sole, smoothly
            flat = (PA.Rarm @ PA.d0[kk]).normalized()
            p['dirs'][kk] = (Vector(p['dirs'][kk]) * (1 - st) + flat * st).normalized()
    p['rots'] = {'hips': Rx(0.55 * (1 - k)), 'spine': Rx(0.6 * (1 - k) + 0.1), 'chest': Rx(0.55 * (1 - k)), 'neck': Rx(-0.35 * (1 - k) - 0.1), 'head': Rx(-0.1 - 0.15 * k)}
    return p


frames = list(range(1, 91))
g = 0
for f in frames:
    t = (f - 1) / FPS
    if t < 1.0:                                                     # 1) toddling
        A.location = (0, 50, 0)
        pose = baby_toddle(t, 0.4); pose = B(pose); snap(PK, pose, Kobjs, 0.0, frame=f)
        K.location = (0, 0, 0); K.keyframe_insert('location', frame=f); A.keyframe_insert('location', frame=f)
        cam_loc = Vector((1.2 - 0.6 * t, -1.6, 0.6)); tgt = Vector((0, 0.3 - 0.45 * t, 0.4))
    elif t < 2.0:                                                   # 2) face down in the snow, shivering
        lt = t - 1.0
        A.location = (0, 50, 0); A.keyframe_insert('location', frame=f)
        pose = B(baby_facedown(lt, 0.12)); snap(PK, pose, Kobjs, 0.0, frame=f)
        a = 0.6 + 1.2 * lt
        cam_loc = Vector((math.sin(a) * 1.4, -math.cos(a) * 1.4, 0.55 + 0.15 * lt)); tgt = Vector((0, 0.0, 0.08))
    else:                                                           # 3) father kneels and lifts him (arm under bottom, hand on back/head)
        lt = t - 2.0; k = ss(0.15, 0.85, lt)
        A.location = (0, 0.42, 0); A.keyframe_insert('location', frame=f)
        pa = father_pickup(k, None); snap(PA, pa, Aleg, 0.0)
        chest = PA.bone_world_head('chest'); hipA = PA.bone_world_head('hips')
        # baby: from face down on the snow to held upright against the chest (facing the father)
        if f == 61 or 'REACH' not in globals():
            p0 = father_pickup(0.0, None); snap(PA, p0, Aleg, 0.0)
            Sh = (PA.bone_world_head('upper_arm.L') + PA.bone_world_head('upper_arm.R')) / 2
            Larm = PA.world_len('upper_arm.L') + PA.world_len('forearm.L')
            dz = Sh.z - 0.12; dh = math.sqrt(max(0.01, (0.92 * Larm) ** 2 - dz ** 2))
            REACH = Vector((Sh.x, Sh.y - dh, 0.0)); print('REACH', REACH, 'shoulder', Sh, 'arm', Larm)
        pb = B(baby_facedown(1.0 + lt, 0.0, shiver=1 - k, yaw=math.pi / 2))
        if k > 0:
            lying = (Matrix.Rotation(math.pi / 2, 3, 'Z') @ Matrix.Rotation(math.pi / 2, 3, 'X')).to_quaternion(); held = (Matrix.Rotation(math.pi, 3, 'Z') @ Matrix.Rotation(-0.3, 3, 'X')).to_quaternion()
            q = lying.slerp(held, k)
            pb['rots'][BABY_MAP['hips']] = q.to_matrix()
            for kk in list(pb['dirs']):
                if 'Thigh' in kk:      # legs hang below his bottom, slightly away from the father
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.9 if '_L_' in kk else -0.9, -0.38, -0.3)).normalized(), k)).normalized()
                elif 'Calf' in kk or 'Foot' in kk:
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.2 if '_L_' in kk else -0.2, -0.3, -1)).normalized(), k)).normalized()
                if 'Upperarm' in kk:     # held: his arms reach up onto his father's chest/shoulders
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.45 if '_L_' in kk else -0.45, -0.75, 0.45)).normalized(), k)).normalized()
                elif 'Forearm' in kk or 'Hand' in kk:
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.1 if '_L_' in kk else -0.1, -0.55, 0.85)).normalized(), k)).normalized()
            pb['rots'][BABY_MAP['neck']] = Rz(math.radians(70) * (1 - k)) @ Rx(-0.2 * k)
        ground = REACH + Vector((0, 0, 0.07)); held_at = chest + Vector((0, -0.36, -0.45))
        target_hip = ground.lerp(held_at, k)
        PK.apply(pb); bpy.context.view_layer.update()
        cur = PK.bone_world_head(BABY_MAP['hips'])
        if k <= 0.001:
            pb['loc'] = Vector(pb.get('loc', (0, 0, 0))) + Vector((target_hip.x - cur.x, target_hip.y - cur.y, 0))
            snap(PK, pb, Kobjs, 0.0); PK.apply(pb, frame=f)
        else:
            pb['loc'] = Vector(pb.get('loc', (0, 0, 0))) + (target_hip - cur); PK.apply(pb, frame=f)
        bH = PK.bone_world_head(BABY_MAP['hips']); bC = PK.bone_world_head(BABY_MAP['chest']); bN = PK.bone_world_head(BABY_MAP['head'])
        # father's arms: right forearm under the bottom, left hand on the back/head
        q_b = (K.matrix_world.to_3x3().normalized() @ K.pose.bones[BABY_MAP['hips']].matrix.to_3x3().normalized())
        back = (bC - (chest + Vector((0, -0.05, 0)))).normalized() if k > 0 else Vector((0, 0.5, 1)).normalized()
        up_k = 1 - k                                                  # 0: baby face down on the snow (palms on top), 1: held
        side = Vector((1, 0, 0))                                      # Allen's left (+X) - his left arm wraps round the outside
        # left hand: on the upper back (shoulder blades), forearm coming from Allen's side above the body; once held it wraps round Keith's side
        tL_lie = bC + Vector((-0.02, 0.07, 0.065))
        tL_hold = bC + back * 0.075 + side * 0.1 + Vector((0, 0, 0.03))
        tL = tL_lie * up_k + tL_hold * k
        dL = (Vector((-0.3, -0.85, -0.2)) * up_k + (-side * 0.85 + Vector((0, 0, 0.45))) * k).normalized()
        poleL = Vector((1.0, 0.3, 0.4)) * up_k + Vector((1.0, 0.2, -0.6)) * k
        # right hand: palm on the bottom while he lies; forearm under the bottom from Allen's right side once held
        tR_lie = bH + Vector((-0.09, 0.03, 0.1))
        tR_hold = bH + Vector((-0.09, 0.03, -0.13))
        tR = tR_lie * up_k + tR_hold * k
        dR = (Vector((1, -0.2, -0.15)) * up_k + Vector((1, -0.1, 0.05)) * k).normalized()
        reach(PA, pa, 'R', tR, Vector((-1, -0.3, -0.6)), dR)
        reach(PA, pa, 'L', tL, poleL, dL)
        pa.setdefault('wup', {})['hand.L'] = (back * k + Vector((0, 0, 1)) * up_k).normalized()   # palm on his back
        pa['wup']['hand.R'] = (Vector((0, 0, -1)) * k + Vector((0, 0, 1)) * up_k).normalized()     # palm on top while he lies, palm up under him once held
        pa['local'] = {}
        pa['local'].update(finger_curl('L', 0.15 + 0.3 * k, 0.2)); pa['local'].update(finger_curl('R', 0.15 + 0.5 * k, 0.3))
        PA.apply(pa, frame=f)
        a = math.radians(-50 + 40 * lt)
        cam_loc = Vector((math.sin(a) * 2.0 + 0.3, -math.cos(a) * 2.0, 0.7 + 0.35 * lt)); tgt = (bH + chest) / 2
    cam_tgt = tgt
    if f == 1:
        cd = bpy.data.cameras.new('Cam'); cd.lens = 32; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
        cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = cam_loc; cam.rotation_euler = (cam_tgt - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
# snowy ground + soft daylight
bpy.ops.mesh.primitive_plane_add(size=40); gnd = bpy.context.object
sm = bpy.data.materials.new('Snow'); sm.use_nodes = True; sb = sm.node_tree.nodes['Principled BSDF']
sb.inputs['Base Color'].default_value = (0.82, 0.85, 0.9, 1); sb.inputs['Roughness'].default_value = 0.6
try: sb.inputs['Subsurface Weight'].default_value = 0.3; sb.inputs['Subsurface Radius'].default_value = (0.5, 0.6, 0.9)
except Exception: pass
gnd.data.materials.append(sm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.66, 0.72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = 1.6; ld.angle = math.radians(10); so = bpy.data.objects.new('Sun', ld); sc.collection.objects.link(so); so.rotation_euler = (math.radians(55), 0, math.radians(30))
if os.environ.get('QC'):
    import qc
    ROLE = {k: k for k in ['foot.L', 'foot.R', 'shin.L', 'shin.R', 'forearm.L', 'forearm.R', 'hand.L', 'hand.R'] + [f'{f}{j}.{sd}' for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for j in (1, 2, 3) for sd in 'LR']}
    qc.char('Keith', K, Kobjs, BABY_MAP, ground=lambda f: f < 66, radii=qc.CHILD_R)
    qc.char('Allen', A, [o for o in Aobjs if o.type == 'MESH'], ROLE, feet=Aleg)
    heads = [o for o in Aobjs if o.type == 'MESH' and ('Hair' in o.name or o.name == '__1')]
    qc.hat(AHAT, heads, 'Allen')
    qc.allow('Allen', 'Keith')
    qc.grip(64, 90, 'Allen', 'R', Kobjs); qc.grip(64, 90, 'Allen', 'L', Kobjs)
    qc.run(list(range(1, 91)), out=os.path.join(OUT, 'qc.json'))
    sys.exit(0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = RES; sc.view_settings.view_transform = 'AgX'
sc.render.image_settings.file_format = 'JPEG'; sc.render.use_persistent_data = True
for f in frames:
    if ONLY and f not in ONLY: continue
    fn = os.path.join(OUT, f'f{f:04d}.jpg')
    if os.path.exists(fn): continue
    sc.frame_set(f); sc.render.filepath = fn; bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')

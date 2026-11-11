"""Checkpoint 1 stills: front + side of each dressed character.  usage: python stills.py OUTDIR CHAR [samples]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
import numpy as np
from chars import *
from chars import _box

OUT, CH = sys.argv[1], sys.argv[2]
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 32
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
os.makedirs(OUT, exist_ok=True)
label = CH
focus_z = 0.95

if CH in ('A', 'B'):
    arm, meshes, col = load_marine('young' if CH == 'A' else 'old', CH)
    P = Poser(arm, 'hips')
    rifle = build_rifle()
    pose = stand_pose()
    pose['rots'] = {'head': Rx(math.radians(-3))}
    rifle_grip_pose(P, pose, grip=(-0.13, -0.22, 0.98), fwd=(0.55, -0.55, 0.62), up=(-0.25, -0.55, 0.6), rifle=rifle)
    P.apply(pose)
elif CH in ('C1', 'C2'):
    arm, objs = load_dave('cardigan' if CH == 'C1' else 'suit')
    P = Poser(arm, 'Hips')
    pose = stand_pose()
    if CH == 'C2':                                     # holding the order in both hands
        pose = remap(pose, DAVE_MAP); P.apply(pose)
        paper = bpy.data.objects.new('Order', bpy.data.meshes.new('Order'))
        import bmesh as _bm
        bm = _bm.new(); _box(bm, (0, 0, 0), (0.21, 0.004, 0.28)); bm.to_mesh(paper.data); bm.free()
        paper.data.materials.append(mat('Paper', (0.85, 0.82, 0.72), 0.8)); sc.collection.objects.link(paper)
        place_on(paper, (0, -0.33, 1.2), (0, 0.45, 1), (0, -1, 0.45))
        pose = stand_pose()
        for sd, sx in (('L', 1), ('R', -1)):
            reach(P, pose, sd, Vector((sx * 0.1, -0.33, 1.13)), Vector((sx, 0.3, -1)), nz((-sx * 0.3, -0.4, 0.6)),
                  names=(DAVE_MAP[f'upper_arm.{sd}'], DAVE_MAP[f'forearm.{sd}'], DAVE_MAP[f'hand.{sd}']))
            pose['dirs'] = {k: v for k, v in pose['dirs'].items()}
        pose['local'] = {}
    pose = remap(pose, DAVE_MAP)
    P.apply(pose)
elif CH == 'D':
    arm, meshes = import_usd_char(os.path.join(ASSETS, 'Man_Player.usdz'), 1.78, 'Rig_D')
    P = Poser(arm, 'hips')
    pose = stand_pose(); P.apply(pose)
    bpy.context.view_layer.update()
    ch = arm.matrix_world @ arm.pose.bones['chest'].head
    V = np.concatenate([np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in meshes])
    band = V[(np.abs(V[:, 2] - (ch.z + 0.05)) < 0.04) & (np.abs(V[:, 0]) < 0.12)]
    backy = band[:, 1].max()
    pack = build_backpack()
    attach_to_bone(pack, arm, 'chest', Matrix.Translation((0, backy + 0.01, ch.z + 0.08)))
elif CH == 'E':
    arm, meshes = import_usd_char(os.path.join(ASSETS, 'Army_Officer.usdz'), 1.80, 'Rig_E')
    P = Poser(arm, 'hips')
    pose = stand_pose(); P.apply(pose)
    head = P.bone_world_head('head')
    brow = head + Vector((-0.08, -0.10, 0.15))
    hd = nz((0.8, -0.15, 0.55))
    reach(P, pose, 'R', brow - hd * P.world_len('hand.R'), Vector((-1, -0.35, -0.6)), hd)
    upv = [float(x) for x in os.environ.get('E_UP', '-1,0,0').split(',')]
    hdv = [float(x) for x in os.environ.get('E_HD', '0.8,-0.15,0.55').split(',')]
    hd = nz(hdv)
    reach(P, pose, 'R', brow - hd * P.world_len('hand.R'), Vector((-1, -0.35, -0.6)), hd)
    pose['up'] = {'hand.R': nz(upv)}
    P.apply(pose)

# ---------- studio
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.25, 0.27, 0.3, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); fl = bpy.context.object
fl.data.materials.append(mat('Floor', (0.12, 0.12, 0.125), 0.8))
def light(n, loc, e, size):
    ld = bpy.data.lights.new(n, 'AREA'); ld.energy = e; ld.size = size
    o = bpy.data.objects.new(n, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('Key', (-2.2, -2.6, 3.0), 900, 2.0); light('Fill', (2.6, -2.0, 1.6), 250, 2.5); light('Rim', (1.5, 2.5, 2.8), 600, 1.5)
cd = bpy.data.cameras.new('c'); cd.lens = 45; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
bpy.context.view_layer.update()
headw = P.bone_world_head(P_HEAD) if 'P_HEAD' in dir() else None
for view, loc, tgt, lens in (('front', (0, -4.4, 1.05), Vector((0, 0, focus_z)), 45), ('side', (4.4, 0, 1.05), Vector((0, 0, focus_z)), 45),
                             ('face', None, None, 85)):
    if view == 'face':
        hz = max((o.matrix_world @ Vector(c)).z for o in bpy.data.objects if o.type == 'MESH' and o.name not in ('Plane',) for c in o.bound_box)
        tgt = Vector((0, -0.05, hz - 0.14)); loc = tgt + Vector((-0.35, -1.0, 0.03))
    cd.lens = lens
    cam.location = loc; cam.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'{CH}_{view}.png'); bpy.ops.render.render(write_still=True)
print('DONE', CH)

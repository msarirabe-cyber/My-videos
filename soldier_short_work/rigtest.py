"""Checkpoint 1 rig test: marine walks, sprints (fists), stops and salutes (flat hand). 3 s @ 30 fps.
usage: python rigtest.py OUTDIR [frames] [samples]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from chars import *

OUT = sys.argv[1]; FR = sys.argv[2] if len(sys.argv) > 2 else '1-90'; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 16
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
arm, meshes, col = load_marine('young', 'A')
P = Poser(arm, 'hips')
legs = (P.world_len('thigh.L'), P.world_len('shin.L'))
FPS, NF = 30, 90
phi, y = 0.0, 0.0
for f in range(NF):
    t = f / FPS
    w_sp = ss(0.85, 1.15, t) * (1 - ss(1.85, 2.2, t)); w_st = ss(1.9, 2.3, t); w_wk = max(0.0, 1 - w_sp - w_st)
    if f:
        phi += 2 * math.pi * (0.95 * w_wk + 1.55 * w_sp) / FPS; y -= (1.45 * w_wk + 5.6 * w_sp) / FPS
    dirs, rots, drop = gait(phi, w_wk, w_sp, w_st, legs)
    pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, y, drop)))
    curl = 0.35 * w_wk + 1.35 * w_sp + 0.15 * w_st
    for sd in ('L', 'R'): pose['local'].update(finger_curl(sd, curl, 0.25 + 0.5 * w_sp))
    s = ss(2.2, 2.6, t)
    if s > 0:
        P.apply(pose)
        head = P.bone_world_head('head')
        brow = head + Vector((-0.06, -0.115, 0.115))
        hd = nz((0.8, -0.15, 0.55))
        tmp = dict(dirs=dict(pose['dirs']), rots=pose['rots'], local=pose['local'], loc=pose['loc'])
        reach(P, tmp, 'R', brow - hd * P.world_len('hand.R'), Vector((-1, -0.35, -0.6)), hd)
        for k in ('upper_arm.R', 'forearm.R', 'hand.R'):
            pose['dirs'][k] = (pose['dirs'][k] * (1 - s) + tmp['dirs'][k] * s).normalized()
        pose['local'].update({k: tuple(v * (1 - s) for v in val) for k, val in finger_curl('R', curl, 0.25).items()})
        pose['local'].update({f'thumb{j}.R': (0, 0, -0.15 * s) for j in (1, 2, 3)})
        if s > 0.5: pose['up'] = {'hand.R': nz((-0.45, -0.55, 0.7))}       # back of the hand faces out/away from him
    P.apply(pose, frame=f + 1)

sc.frame_start, sc.frame_end = 1, NF; sc.render.fps = FPS
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, -6, 0)); gnd = bpy.context.object
gnd.data.materials.append(mat('Ground', (0.1, 0.09, 0.06), 0.95))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.6, 0.75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
sd_ = bpy.data.lights.new('Sun', 'SUN'); sd_.energy = 3.0; sd_.angle = math.radians(3)
sun = bpy.data.objects.new('Sun', sd_); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(35))
cd = bpy.data.cameras.new('Cam'); cd.lens = 40; cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
for f in range(NF):
    sc.frame_set(f + 1); bpy.context.view_layer.update()
    yy = arm.pose.bones['hips'].head; hy = (arm.matrix_world @ yy).y
    cam.location = (3.0, hy - 1.9, 1.3)
    tgt = Vector((0, hy - 0.3, 0.95)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_euler', frame=f + 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.6
sc.render.image_settings.file_format = 'JPEG'
frames = range(int(FR.split('-')[0]), int(FR.split('-')[1]) + 1) if '-' in FR else [int(x) for x in FR.split(',')]
for fr in frames:
    fn = os.path.join(OUT, f'f{fr:04d}.jpg')
    if os.path.exists(fn): continue
    sc.frame_set(fr); sc.render.filepath = fn; bpy.ops.render.render(write_still=True); print('FRAME', fr, flush=True)
print('DONE')

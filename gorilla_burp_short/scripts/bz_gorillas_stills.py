"""test stills of the gorillas (HOW-TO story): python bz_gorillas_stills.py -- gorillas.blend OUTDIR [samples]
plain grass plane + sky + the wall (x=1.0, doorway y 5.4-6.6) + a grey stand-in for Jake where he is at that moment"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bz_layout as L
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out = a[1]; samp = int(a[2]) if len(a) > 2 else 24
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samp; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.7, 0.95, 1); bg.inputs[1].default_value = 0.9
def mat(n, c):
    m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = c; return m
bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.active_object.data.materials.append(mat('grass', (0.12, 0.2, 0.06, 1)))
stone = mat('wall', (0.45, 0.42, 0.38, 1)); grey = mat('jake', (0.5, 0.5, 0.5, 1))
for y0, y1 in ((-25, L.GATE_Y[0]), (L.GATE_Y[1], 25)):
    bpy.ops.mesh.primitive_cube_add(location=(L.WALL_X + 0.2, (y0 + y1) / 2, L.WALL_TOP / 2)); o = bpy.context.active_object
    o.scale = (0.2, (y1 - y0) / 2, L.WALL_TOP / 2); o.data.materials.append(stone)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(30))); bpy.context.active_object.data.energy = 4
bpy.ops.object.camera_add(); cam = bpy.context.active_object; sc.camera = cam
def jake(t):
    """stand-in: lying cylinder until 2.3 s, crouched (1.0 m) 7.7-11.9, standing otherwise"""
    for o in [o for o in bpy.data.objects if o.name.startswith('JakeStandIn')]: bpy.data.objects.remove(o)
    if t < 2.3:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=1.75, location=(0, -0.05, 0.16), rotation=(math.radians(90), 0, 0))
    else:
        if t < 11.9: p = L.JAKE_STOP
        elif t < 13.9: w_ = (t - 11.9) / 2.0; p = (L.JAKE_STOP[0] * (1 - w_) + L.GATE_IN[0] * w_, L.JAKE_STOP[1] * (1 - w_) + L.GATE_IN[1] * w_)
        else: p = L.GATE_IN
        h = 1.0 if 7.7 <= t < 11.9 else 1.74
        bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=h, location=(p[0], p[1], h / 2))
    o = bpy.context.active_object; o.name = 'JakeStandIn'; o.data.materials.append(grey)
def look(pos, tgt, lens):
    cam.location = pos; d = V(tgt) - V(pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
def shot(name, t, pos, tgt, lens):
    sc.frame_set(int(round(t * 24)) + 1); jake(t); look(pos, tgt, lens)
    sc.render.filepath = os.path.join(out, name); bpy.ops.render.render(write_still=True); print('STILL', name)
which = os.environ.get('SHOTS', 'a,b,c,d').split(',')
if 'a' in which: shot('a_t1.0_three_ahead.png', 1.0, (0, 1.1, 0.35), (0, -8, 0.8), 26)
if 'b' in which:      # the requested camera (-3.0,4.5,0.8) is inside G5 (hips at (-3.45,4.69)): moved 0.9 m toward the arc's open side
    shot('b_t8.8_arc_side.png', 8.8, (-2.3, 5.1, 0.8), (-0.8, 1.0, 0.5), 22)
if 'c' in which:
    t = float(os.environ.get('CT', 11.3)); sc.frame_set(int(round(t * 24)) + 1)
    arm = bpy.data.objects['Gorilla_G3']
    jw = arm.matrix_world @ arm.pose.bones['Jaw'].head; hp = arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head
    fw = V((jw.x - hp.x, jw.y - hp.y, 0)).normalized()
    eye = jw + V((0, 0, 0.1))
    shot('c_t%.1f_G3_face.png' % t, t, eye + fw * 1.2, jw + V((0, 0, 0.05)), 40)
    # the hunched head faces down: a lower camera (chest height, looking up at the muzzle) shows the open mouth
    shot('c2_t%.1f_G3_face_low.png' % t, t, jw + fw * 1.15 + V((0, 0, -0.45)), jw + V((0, 0, -0.03)), 40)
if 'd' in which: shot('d_t14.0_from_behind.png', 14.0, (0.5, 4.5, 2.2), (-1.5, 0, 0.5), 22)

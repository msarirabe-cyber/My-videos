"""lineup stills: front / side / back of every swing_short character in a mocap idle pose
usage: python render_char_stills.py -- SAMPLES WIDTH OUTPREFIX"""
import bpy, sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import chars
sys.path.insert(0, os.path.join(chars.REPO, 'mocap')); import mocap
from mathutils import Vector, Matrix
SAMPLES = int(sys.argv[-3]); RES = int(sys.argv[-2]); OUT = sys.argv[-1]
LINE = ['idiot', 'friend1', 'friend2', 'friend3', 'worker', 'ffA', 'ffB', 'medic0', 'medic1']
for view, hd in (('front', 0), ('side', 90), ('back', 180)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    x = 0
    for n in LINE:
        root, arm, meshes = chars.MAKERS[n]()
        seq = mocap.Sequence(fps=30); seq.add('idle_still', end=3.0)
        root.location = (0, 0, 0); bpy.context.view_layer.update()
        res = mocap.apply(arm, seq, at=(0, 0), heading=0)
        import handpose as hp
        res.M = hp.upright(res.T, res.M, res.hips)
        mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
        root.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(hd), 4, 'Z') @ root.matrix_world
        bpy.context.view_layer.update()
        x += 0.85
    scn = bpy.context.scene; scn.frame_set(45)
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
    scn.render.resolution_x = RES; scn.render.resolution_y = int(RES * 0.30)
    scn.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.85, 0.95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.5
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(-25))); bpy.context.object.data.energy = 2.0
    bpy.ops.object.light_add(type='AREA', location=(x / 2, -4, 3)); L = bpy.context.object; L.data.energy = 600; L.data.size = 8
    L.rotation_euler = (Vector((x / 2, 0, 1)) - L.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=80); fl = bpy.context.object
    m = bpy.data.materials.new('fl'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.55, 0.55, 0.53, 1); fl.data.materials.append(m)
    cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); scn.collection.objects.link(cam); scn.camera = cam
    cx = (x - 0.85) / 2; cam.data.lens = 50
    cam.location = (cx, -15.0, 1.0); cam.rotation_euler = (math.radians(90), 0, 0)
    scn.render.filepath = f'{OUT}_{view}.png'; bpy.ops.render.render(write_still=True)

"""grip / walk test for one searcher. usage: keith_crowdtest.py OUT KIND [frames]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from keith_chars import *
from keith_crowd import Person, walk
import qc
OUT, KIND = sys.argv[1], sys.argv[2]; FR = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '1,8,15').split(',')]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
pp = Person(KIND, 'S'); fl = pp.give_flashlight('R')
h0 = lambda x, y: 0.0
for g in range(1, 31):
    t = (g - 1) / 30; walk(pp, t, Vector((0, -1.3 * t, 0)), Vector((0, -1, 0)), g, h0)
qc.char('S', pp.arm, pp.meshes, pp.map, feet=pp.feet); qc.prop(fl); qc.allow('S', fl.name)
qc.grip(1, 30, 'S', 'R', fl)
if pp.hat: qc.hat(pp.hat, pp.heads, 'S')
sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 480, 480; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(mat('Snow', (0.8, 0.82, 0.86), 0.7))
ld = bpy.data.lights.new('K', 'SUN'); ld.energy = 3; so = bpy.data.objects.new('K', ld); sc.collection.objects.link(so); so.rotation_euler = (0.7, 0.2, 0.5)
cd = bpy.data.cameras.new('c'); cd.lens = 50; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
qc.run(list(range(1, 31)), out=os.path.join(OUT, 'qc.json'))
for g in FR:
    sc.frame_set(g); bpy.context.view_layer.update()
    c = fl.matrix_world.translation
    for v, off in (('side', Vector((-0.55, -0.15, 0.1))), ('front', Vector((-0.1, -0.6, 0.15))), ('full', Vector((-2.2, -2.6, 0.2)))):
        tgt = c if v != 'full' else Vector((c.x + 0.2, c.y, 0.95))
        cam.location = c + off if v != 'full' else tgt + off; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'{KIND}_{g:02d}_{v}.png'); bpy.ops.render.render(write_still=True)
print('DONE')

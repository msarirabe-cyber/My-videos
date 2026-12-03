"""bake the toe-fungus salad bowl of scene 7 (scripts68: same bowl, chunks, frills, rigid-body pile) into
props1215/salad_bowl.blend (one BOWL object + one SALAD mesh) so scene 14 can append many copies; also renders a
night still with a glow stick (raw + PS1). usage: python bake_salad.py -- OUTDIR"""
import sys, os; sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
import bpy, math, random
from mathutils import Vector
from common import *
import toeprops as T
OUT = sys.argv[sys.argv.index('--') + 1]
HERE = os.path.dirname(os.path.abspath(__file__))
reset()
sc = bpy.context.scene
if True:
    bw=T.bowl(r=0.095,h=0.065)
    bw=T.bowl(r=0.095,h=0.065)
    # pile: fungus chunks + loose frills dropped into the bowl with rigid-body physics
    bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.substeps_per_frame=20
    sc.rigidbody_world.solver_iterations=20
    bpy.context.view_layer.objects.active=bw; bw.select_set(True)
    bpy.ops.rigidbody.object_add(); bw.rigid_body.type='PASSIVE'; bw.rigid_body.collision_shape='MESH'; bw.rigid_body.collision_margin=0.0005
    rnd=random.Random(1); objs=[]
    N=60
    for k in range(N):
        if k%3!=2:
            c,parts=T.fungus_chunk('Ch%d'%k,seed=k,size=rnd.uniform(0.022,0.03))
            for p in parts[1:]:
                p.parent=None; p.matrix_world=c.matrix_world@p.matrix_parent_inverse@p.matrix_basis if False else p.matrix_world
            # join chunk + its frills into one rigid piece
            bpy.ops.object.select_all(action='DESELECT')
            for p in parts:
                bpy.context.view_layer.objects.active=p; 
            for p in parts:
                for m in list(p.modifiers): 
                    bpy.context.view_layer.objects.active=p; bpy.ops.object.modifier_apply(modifier=m.name)
            for p in parts: p.select_set(True)
            bpy.context.view_layer.objects.active=c; bpy.ops.object.join(); o=c
        else:
            o=T.frill('L%d'%k,radius=rnd.uniform(0.03,0.045),spread=2.2,ruffles=6,amp=0.0,seed=100+k,thick=0.0008)
            bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='so')
        a=rnd.uniform(0,6.28); r=rnd.uniform(0,0.045)
        o.location=(math.cos(a)*r,math.sin(a)*r,0.05+k*0.012)
        o.rotation_euler=(rnd.uniform(0,6.28),rnd.uniform(0,6.28),rnd.uniform(0,6.28))
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.rigidbody.object_add(); o.rigid_body.collision_shape='CONVEX_HULL'; o.rigid_body.mass=0.01; o.rigid_body.friction=0.9
        o.rigid_body.collision_margin=0.0003; o.rigid_body.linear_damping=0.4; o.rigid_body.angular_damping=0.6
        objs.append(o)
    sc.frame_start=1; sc.frame_end=200; sc.rigidbody_world.point_cache.frame_end=200
    for f in range(1,201): sc.frame_set(f)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.visual_transform_apply()
    for o in objs: bpy.context.view_layer.objects.active=o; bpy.ops.rigidbody.object_remove()
    print('top of pile',max((o.matrix_world@v.co).z for o in objs for v in o.data.vertices))

    # join the pile into one mesh, bowl separate, both under an empty SALAD_BOWL
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); pile = bpy.context.object; pile.name = 'SALAD'
    dm = pile.modifiers.new("dec", "DECIMATE"); dm.ratio = 0.08; bpy.ops.object.modifier_apply(modifier="dec")
    for p in pile.data.polygons: p.use_smooth = False
    if bw.rigid_body: bpy.context.view_layer.objects.active = bw; bpy.ops.rigidbody.object_remove()
    bw.name = 'BOWL'
    root = bpy.data.objects.new('SALAD_BOWL', None); sc.collection.objects.link(root); bw.parent = root; pile.parent = root
    bpy.ops.rigidbody.world_remove()
    for o in list(sc.objects):
        if o not in (root, bw, pile): bpy.data.objects.remove(o)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, '..', 'props1215', 'salad_bowl.blend'))
    # night still: a hand-size glow stick beside the bowl, moonlight
    sys.path.insert(0, HERE); from props1215 import make_glowstick
    bpy.ops.mesh.primitive_plane_add(size=3); bpy.context.object.data.materials.append(mat('Asphalt', (0.06, 0.06, 0.065), rough=0.9))
    g = make_glowstick(); g.location = (0.14, 0.02, 0.006); g.rotation_euler = (0, math.radians(90), math.radians(30))
    w = bpy.data.worlds.new('n'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.03, 0.06, 1)
    L = bpy.data.objects.new('MOON', bpy.data.lights.new('MOON', 'SUN')); sc.collection.objects.link(L); L.data.energy = 0.4; L.data.color = (0.55, 0.65, 1.0); L.rotation_euler = (0.9, 0, 3.5)
    camera((0.0, -0.26, 0.24), (0.02, 0, 0.045), lens=45)
    render(OUT + '/salad_night.png', samples=32)
os._exit(0)

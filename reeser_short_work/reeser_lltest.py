import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
from reeser_chars import Landlady, arms_out, skirt_pokes
from keith_crowd import walk
from chars import mat
OUT=sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
L=Landlady()
h0=lambda x,y:0.0
for g in range(1,31):
    walk(L, (g-1)/30, Vector((0,-1.2*(g-1)/30,0)), Vector((0,-1,0)), g, h0, w_wk=0.85, extra=arms_out)
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(mat('Fl',(0.5,0.45,0.4),0.6))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.6
ld=bpy.data.lights.new('K','SUN'); ld.energy=3; so=bpy.data.objects.new('K',ld); sc.collection.objects.link(so); so.rotation_euler=(0.8,0.2,0.6)
cd=bpy.data.cameras.new('c'); cd.lens=45; cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.render.resolution_x=360; sc.render.resolution_y=640; sc.view_settings.view_transform='AgX'
for g in (1,8,15):
    sc.frame_set(g); bpy.context.view_layer.update()
    hp=L.arm.matrix_world @ L.arm.pose.bones['Hips'].head
    for v,off in (('front',Vector((0.4,-3.2,0.3))),('side',Vector((3.2,-0.3,0.3)))):
        tgt=Vector((hp.x,hp.y,0.85)); cam.location=tgt+off; cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=os.path.join(OUT,f'll_{g:02d}_{v}.png'); bpy.ops.render.render(write_still=True)
print('DIMS', L.skirt_dims)
for g in range(1,31):
    sc.frame_set(g); bpy.context.view_layer.update(); print('POKE', g, skirt_pokes(L))

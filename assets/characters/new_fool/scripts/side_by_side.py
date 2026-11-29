"""New Fool next to the original Fool (aligned at the eyes, same scale), same cameras."""
import bpy, sys, os, json, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import rig_common as rc, look_nf
a=sys.argv[sys.argv.index('--')+1:]; blend,out,tag=a[0],a[1],a[2]; views=a[3].split(',')
bpy.ops.wm.open_mainfile(filepath=blend); look_nf.apply()
P=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fool_parts','fool_parts.json')))['f2n']
bpy.ops.import_scene.fbx(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","the_fool")+"/source/The Fool Character Model.fbx")
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","the_fool")+"/textures/"
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image and not os.path.exists(bpy.path.abspath(n.image.filepath)):
            fn=n.image.filepath
            for k,c in (('BaseColor','Base'),('Normal','Norm'),('Roughness','Roug'),('Metallic','Meta')):
                if k in fn: n.image.filepath=T+'The_Fool_Character_Model_(1)_Material_'+c+'.png'
            if fn.endswith('.'): n.image.filepath=T+'Teeth_Base_Color.png'
fa=bpy.data.objects['metarig']
for o in bpy.data.objects:
    if o.animation_data and (o==fa or o.parent==fa): o.animation_data_clear()
for pb in fa.pose.bones: pb.matrix_basis.identity()
Hf=Vector(P['H_f']); Rf=Matrix(P['R_f']); Hn=Vector(P['H_nf']); Rn=Matrix(P['R_nf']); s=P['s']
OFF=float(os.environ.get('SBS_OFF','0.42'))
M=Matrix.Translation(Hn+Vector((OFF,0,0)))@(Rn@Rf.transposed()).to_4x4()@Matrix.Scale(s,4)@Matrix.Translation(-Hf)
fa.matrix_world=M@fa.matrix_world
for o in bpy.data.objects:
    if o.type=='MESH':
        for md in o.modifiers:
            if md.type=='SUBSURF': md.levels=1; md.render_levels=2
rc.setup_render((960,720),32)
eye=Vector(Hn)
YAW={'front':0,'34':35,'side':90,'back':180}
for v in views:
    if v.startswith('head_'):
        rc.camera((eye.x+OFF/2,eye.y,eye.z+0.0),1.15 if OFF else 0.8,YAW[v[5:]],eye.z+0.04,50)
    else:
        rc.camera((0.21,0,0.95),5.4,YAW[v],1.0,45)
    if OFF==0:
        nf=[o for o in bpy.data.objects if o.name.startswith('NewFool')]; fo=[o for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith('NewFool') and o.name!='Floor']
        for grp,nm in ((nf,'nf'),(fo,'fool')):
            for o in nf+fo: o.hide_render = o not in grp
            bpy.context.scene.render.filepath=f"{out}/{tag}_{v}_{nm}.png"; bpy.ops.render.render(write_still=True)
    else:
        bpy.context.scene.render.filepath=f"{out}/{tag}_{v}.png"; bpy.ops.render.render(write_still=True)

"""New Fool = The Fool's own model (CC BY 4.0, GrocLet), made smooth: custom normals cleared, Catmull-Clark x2,
facing -Y, 1.78 m, bones renamed for mocap.py, idle action removed."""
import bpy, os, sys, math
out=sys.argv[sys.argv.index('--')+1]
REPO=os.environ.get('REPO',os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..')))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=REPO+"/assets/characters/the_fool/source/The Fool Character Model.fbx")
T=REPO+"/assets/characters/the_fool/textures/"
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            fn=n.image.filepath
            for k,c in (('BaseColor','Base'),('Normal','Norm'),('Roughness','Roug'),('Metallic','Meta')):
                if k in fn: n.image.filepath=T+'The_Fool_Character_Model_(1)_Material_'+c+'.png'
            if fn.endswith('.') or fn.endswith('/'): n.image.filepath=T+'Teeth_Base_Color.png'
arm=bpy.data.objects['metarig']
for o in bpy.data.objects:
    if o.animation_data: o.animation_data_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for pb in arm.pose.bones: pb.matrix_basis.identity()
arm.name='NewFool'; arm.data.name='NewFool'
REN={'spine':'Hips','spine.001':'Spine','spine.002':'Spine1','spine.003':'Spine2','spine.004':'Neck','spine.006':'Head'}
for a_,b_ in REN.items(): arm.data.bones[a_].name=b_
names={'LP':'NewFool.body','Sphere':'NewFool.eye_R','Sphere.001':'NewFool.eye_L','Sphere.002':'NewFool.grin'}
for a_,b_ in names.items(): bpy.data.objects[a_].name=b_
# face -Y, 1.78 m tall
arm.rotation_euler=(0,0,0); s=1.78/3.471; arm.scale=(s,s,s)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type=='MESH':
        me=o.data
        if me.has_custom_normals:
            bpy.context.view_layer.objects.active=o; bpy.ops.mesh.customdata_custom_splitnormals_clear()
        for p in me.polygons: p.use_smooth=True
        bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=0.0005); bpy.ops.object.mode_set(mode='OBJECT')
        md=o.modifiers.new('Subdivision','SUBSURF'); md.levels=1; md.render_levels=2; md.uv_smooth='PRESERVE_BOUNDARIES'
bpy.ops.wm.save_as_mainfile(filepath=out)
# report height / facing
import mathutils
mn=min((o.matrix_world@mathutils.Vector(c)).z for o in bpy.data.objects if o.type=='MESH' for c in o.bound_box)
mx=max((o.matrix_world@mathutils.Vector(c)).z for o in bpy.data.objects if o.type=='MESH' for c in o.bound_box)
eL=bpy.data.objects['NewFool.eye_L'].matrix_world.translation; eR=bpy.data.objects['NewFool.eye_R'].matrix_world.translation
print('HEIGHT',round(mn,3),round(mx,3),'eyeL',eL,'eyeR',eR)

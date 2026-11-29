import bpy, sys, math, mathutils, os
sys.path.insert(0,os.path.dirname(__file__)); import rig_common as rc
out=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","the_fool")+"/source/The Fool Character Model.fbx")
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","the_fool")+"/textures/"
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image and not os.path.exists(bpy.path.abspath(n.image.filepath)):
            fn=n.image.filepath
            for k,c in (('BaseColor','Base'),('Normal','Norm'),('Roughness','Roug'),('Metallic','Meta')):
                if k in fn: n.image.filepath=T+'The_Fool_Character_Model_(1)_Material_'+c+'.png'
            if fn.endswith('.') or fn.endswith('/'): n.image.filepath=T+'Teeth_Base_Color.png'
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
arm.animation_data_clear() if arm.animation_data else None
for o in bpy.data.objects:
    if o.animation_data: o.animation_data_clear()
s=1.78/3.47; arm.scale=(s*arm.scale[0],s*arm.scale[1],s*arm.scale[2])
for m in bpy.data.materials:
    print(m.name,[ (n.type, n.image.filepath if n.type=='TEX_IMAGE' and n.image else '') for n in m.node_tree.nodes] if m.use_nodes else '')
rc.setup_render((720,1280),24)
for view,yaw in (('front',0),('34',35),('side',90),('back',180)):
    rc.camera((0,0,0.95),5.2,yaw,1.0,50)
    bpy.context.scene.render.filepath=f"{out}/fool_{view}.png"; bpy.ops.render.render(write_still=True)
    rc.camera((0,0,1.62),1.0,yaw,1.64,60)
    bpy.context.scene.render.filepath=f"{out}/fool_head_{view}.png"; bpy.ops.render.render(write_still=True)

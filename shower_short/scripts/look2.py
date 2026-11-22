import bpy, sys
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); import rutil
R="/home/user/My-videos/assets/"; OUT="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=R+"characters/muscular_man/source/Surprised_Stretch_0418080342_texture_obj/Surprised_Stretch_0418080342_texture.obj")
rutil.setup(); rutil.sun()
rutil.cam((0,-5,0.2),(0,0,0),50); rutil.render(OUT+"man_front.png")
rutil.look(bpy.context.scene.camera,(5,0,0.2),(0,0,0)); rutil.render(OUT+"man_side.png")
rutil.look(bpy.context.scene.camera,(0,5,0.2),(0,0,0)); rutil.render(OUT+"man_back.png")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=R+"animals/german_shepherd/German_Shepherd.usdz")
for o in bpy.data.objects:
    print(o.type,o.name,'parent',o.parent.name if o.parent else None,[round(x,2) for x in o.matrix_world.translation],[round(x,2) for x in o.matrix_world.to_euler()],[round(x,3) for x in o.matrix_world.to_scale()])
for m in bpy.data.materials:
    print(m.name,[ (n.type, n.image.filepath if n.type=='TEX_IMAGE' and n.image else '') for n in m.node_tree.nodes] if m.use_nodes else '')
rutil.setup(); rutil.sun()
rutil.cam((400,-20,60),(0,-20,50),50); bpy.context.scene.camera.data.clip_end=5000; rutil.render(OUT+"dog_side.png")
rutil.look(bpy.context.scene.camera,(250,300,150),(0,-20,50)); rutil.render(OUT+"dog_34.png")

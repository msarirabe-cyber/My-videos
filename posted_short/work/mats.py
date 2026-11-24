import bpy,sys
f=sys.argv[sys.argv.index('--')+1]
if f.endswith('fbx'): bpy.ops.import_scene.fbx(filepath=f)
else: bpy.ops.wm.usd_import(filepath=f)
for m in bpy.data.materials:
    if not m.use_nodes: continue
    ims=[n.image.name+" "+str(tuple(n.image.size)) for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    print(m.name, ims)

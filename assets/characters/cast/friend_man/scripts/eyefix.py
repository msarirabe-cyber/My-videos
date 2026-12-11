import bpy, sys
f=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=f)
n=0
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for nd in m.node_tree.nodes:
        if nd.bl_idname=='ShaderNodeBsdfPrincipled' and nd.inputs['Transmission Weight'].default_value>0.9 and nd.inputs['IOR'].default_value<1.01:
            nd.inputs['Specular IOR Level'].default_value=0.12; nd.inputs['Alpha'].default_value=0.0; n+=1
        if nd.bl_idname=='ShaderNodeBsdfPrincipled' and 'high-poly' in m.name and nd.inputs['Transmission Weight'].default_value<0.1:
            nd.inputs['Coat Weight'].default_value=0.3; nd.inputs['Coat Roughness'].default_value=0.05
print("EYEFIX",f,n)
bpy.ops.wm.save_as_mainfile(filepath=f, compress=True)

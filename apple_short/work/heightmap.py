import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='assets/manhattan/scene.usdc')
s = bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=1; s.cycles.use_denoising=False
m = bpy.data.materials.new('h'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
g=nt.nodes.new('ShaderNodeNewGeometry'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange')
mr.inputs[2].default_value=float(sys.argv[6])
cr=nt.nodes.new('ShaderNodeValToRGB'); e=nt.nodes.new('ShaderNodeEmission'); o=nt.nodes.new('ShaderNodeOutputMaterial')
cr.color_ramp.elements[0].color=(0,0,0.3,1); cr.color_ramp.elements[1].color=(1,0.2,0,1); el=cr.color_ramp.elements.new(0.08); el.color=(0.1,0.8,0.2,1)
nt.links.new(g.outputs['Position'],sep.inputs[0]); nt.links.new(sep.outputs[2],mr.inputs[0]); nt.links.new(mr.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],o.inputs[0])
for ob in s.objects:
    if ob.type=='MESH': ob.data.materials.clear(); ob.data.materials.append(m)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
X0,X1,Y0,Y1 = map(float, sys.argv[2:6])
cam.data.type='ORTHO'; cam.data.ortho_scale=max(X1-X0,Y1-Y0); cam.location=((X0+X1)/2,(Y0+Y1)/2,50)
W=2000; s.render.resolution_x=W; s.render.resolution_y=int(W*(Y1-Y0)/(X1-X0))
s.render.filepath=sys.argv[1]; bpy.ops.render.render(write_still=True)

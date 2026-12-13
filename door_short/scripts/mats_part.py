# ---------------- materials
def mat(name,col,rough=0.5,metal=0.0,trans=0.0,ior=1.45):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal; b.inputs['Transmission Weight'].default_value=trans; b.inputs['IOR'].default_value=ior
    return m
def noise_mat(name,c1,c2,scale=8,rough=0.8,bump=0.3):
    m=mat(name,c1,rough); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=10
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(*c1,1); cr.color_ramp.elements[1].color=(*c2,1)
    nt.links.new(n.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],b.inputs['Base Color'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump
    nt.links.new(n.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
def brick_mat():
    m=mat('brick',(0.5,0.2,0.12),0.85); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexBrick'); t.inputs['Scale'].default_value=3.4
    t.inputs['Color1'].default_value=(0.42,0.16,0.1,1); t.inputs['Color2'].default_value=(0.55,0.24,0.14,1); t.inputs['Mortar'].default_value=(0.6,0.58,0.55,1)
    t.inputs['Mortar Size'].default_value=0.012; t.inputs['Brick Width'].default_value=0.22; t.inputs['Row Height'].default_value=0.075
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp_=nt.nodes.new('ShaderNodeSeparateXYZ'); cb=nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(tc.outputs['Generated'],sp_.inputs[0]); nt.links.new(sp_.outputs['Y'],cb.inputs['X']); nt.links.new(sp_.outputs['Z'],cb.inputs['Y']); nt.links.new(cb.outputs[0],t.inputs['Vector'])
    nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.4
    nt.links.new(t.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
alu=mat('aluminium',(0.75,0.76,0.78),0.28,1.0)
steel=mat('steel',(0.6,0.6,0.62),0.18,1.0)
glass=mat('glass',(0.55,0.78,0.74),0.03,0.0,1.0,1.52)
blk=mat('rubber',(0.03,0.03,0.03),0.6)
conc=noise_mat('concrete',(0.36,0.35,0.33),(0.5,0.49,0.46),14,0.85,0.15)
def bevel(o,w=0.006,s=3):
    m=o.modifiers.new('bev','BEVEL'); m.width=w; m.segments=s; m.limit_method='ANGLE'
def box(name,size,loc,m,par=None,bw=0.006):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name
    o.scale=size; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); bevel(o,bw)
    for p in o.data.polygons: p.use_smooth=True
    if par: o.parent=par
    return o

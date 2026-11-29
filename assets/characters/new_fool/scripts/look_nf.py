"""Material fixes for the New Fool: brown hair with alpha cards, plain tee, brown eyes, clear cornea."""
import bpy
HAIR_BROWN=(0.16,0.085,0.04)
def _nodes(m): return m.node_tree.nodes, m.node_tree.links
def tint_texture(m, color, use_alpha=True, rough=None):
    n,l=_nodes(m); tex=n.get('diffuseTexture'); bsdf=n.get('Principled BSDF')
    if not tex or not bsdf: return
    mix=n.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs['Factor'].default_value=1.0
    # luminance of texture * colour (keeps strand detail)
    bw=n.new('ShaderNodeRGBToBW'); l.new(tex.outputs['Color'],bw.inputs[0])
    ramp=n.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value=0.0; ramp.inputs['From Max'].default_value=0.6
    ramp.inputs['To Min'].default_value=0.35; ramp.inputs['To Max'].default_value=1.6
    l.new(bw.outputs[0],ramp.inputs['Value'])
    l.new(ramp.outputs['Result'],mix.inputs['A']); mix.inputs['B'].default_value=(*color,1)
    l.new(mix.outputs['Result'],bsdf.inputs['Base Color'])
    if use_alpha: l.new(tex.outputs['Alpha'],bsdf.inputs['Alpha']); m.blend_method='HASHED'
    if rough is not None:
        for lk in list(bsdf.inputs['Roughness'].links): l.remove(lk)
        bsdf.inputs['Roughness'].default_value=rough
def solid(m, color, rough=0.8):
    n,l=_nodes(m); bsdf=n.get('Principled BSDF')
    for lk in list(bsdf.inputs['Base Color'].links): l.remove(lk)
    bsdf.inputs['Base Color'].default_value=(*color,1); bsdf.inputs['Roughness'].default_value=rough
def apply(prefix='NewFool', tee=(0.07,0.09,0.04), fuzz=False, strands=True):
    hairs=[]
    if bpy.data.objects.get(prefix+'.hair'): return [bpy.data.objects[prefix+'.hair']]   # already finalized
    for o in bpy.data.objects:
        if not o.name.startswith(prefix) or o.type!='MESH': continue
        m=o.active_material
        if not m or not m.use_nodes: continue
        nm=o.name.split('.',1)[1]
        if nm.startswith('short') or 'hair' in nm:
            hair_shader(m, HAIR_BASE, HAIR_TIP)
            hairs.append(o)
        elif nm.startswith('male_casualsuit05'):
            import fool_cartoon, os; fool_cartoon.outfit_suit05(o, os.path.join(os.path.dirname(os.path.abspath(__file__)),'fool_parts','suit05_classes.png'))
            hide_body_under(bpy.data.objects[prefix+'.body'], o)
        elif nm.startswith('male_casualsuit06'):
            recolor_tee(o, tee)
            hide_body_under(bpy.data.objects[prefix+'.body'], o)
        elif nm=='high-poly':
            eye_fix(m)
        elif nm.startswith('eyebrow'):
            tint_texture(m,(0.10,0.055,0.03),True)
        elif nm.startswith('eyelash'):
            n,l=_nodes(m); bsdf=n['Principled BSDF']; tex=n['diffuseTexture']; l.new(tex.outputs['Alpha'],bsdf.inputs['Alpha']); m.blend_method='HASHED'
    body=bpy.data.objects.get(prefix+'.body')
    skin_fix(body)
    if strands:
        import strand_hair, os, json, numpy as np
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        arm=bpy.data.objects[prefix]
        PD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fool_parts')
        shell=None
        if os.path.exists(os.path.join(PD,'fool_parts.json')):
            import fool_cartoon
            parts=json.load(open(os.path.join(PD,'fool_parts.json'))); sh=np.load(os.path.join(PD,'fool_shell.npz'))
            shell=BVHTree.FromPolygons([Vector(p) for p in sh['V']],[tuple(t) for t in sh['T']])
            fool_cartoon.make_eyes(prefix,parts,body.users_collection[0])
            fool_cartoon.paint_grin(body,None,os.path.join(PD,'grin_mask.png'),os.path.join(PD,'grin_mask.json'))
        if shell is not None: hairs.append(strand_hair.grow_to_shell(body,arm,sh['V'],sh['T']))
        else: hairs.append(strand_hair.grow(body,arm))
        scalp_from_group(body)
        return hairs
    for h in hairs:
        scalp_paint(body,h)
        if fuzz: hair_fuzz(h)
    return hairs

def hair_shader(m, base=(0.085,0.045,0.022), tip=(0.17,0.095,0.05)):
    """Replace a sculpted-hair material with a strand-streak shader (anisotropic noise along the front-back flow)."""
    nt=m.node_tree; n=nt.nodes; l=nt.links
    keep_alpha=None
    for x in list(n):
        if x.type!='OUTPUT_MATERIAL': n.remove(x)
    out=[x for x in n if x.type=='OUTPUT_MATERIAL'][0]
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value=(260,18,200)
    l.new(tc.outputs['Object'],mp.inputs['Vector'])
    nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.0; nz.inputs['Detail'].default_value=6; nz.inputs['Roughness'].default_value=0.6
    l.new(mp.outputs['Vector'],nz.inputs['Vector'])
    big=n.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value=9.0; l.new(tc.outputs['Object'],big.inputs['Vector'])
    cr=n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=0.35; cr.color_ramp.elements[1].position=0.7
    cr.color_ramp.elements[0].color=(*base,1); cr.color_ramp.elements[1].color=(*tip,1)
    mx=n.new('ShaderNodeMath'); mx.operation='MULTIPLY_ADD'; mx.inputs[1].default_value=0.75
    l.new(nz.outputs['Fac'],mx.inputs[0]); bm=n.new('ShaderNodeMath'); bm.operation='MULTIPLY'; bm.inputs[1].default_value=0.25
    l.new(big.outputs['Fac'],bm.inputs[0]); l.new(bm.outputs[0],mx.inputs[2])
    l.new(mx.outputs[0],cr.inputs['Fac'])
    bsdf=n.new('ShaderNodeBsdfPrincipled')
    l.new(cr.outputs['Color'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=0.42
    bsdf.inputs['Specular IOR Level'].default_value=0.35
    bsdf.inputs['Sheen Weight'].default_value=0.0; bsdf.inputs['Sheen Tint'].default_value=(0.6,0.45,0.3,1)
    bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.35; bump.inputs['Distance'].default_value=0.002
    l.new(nz.outputs['Fac'],bump.inputs['Height']); l.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    l.new(bsdf.outputs['BSDF'],out.inputs['Surface'])

HAIR_BASE=(0.040,0.020,0.009); HAIR_TIP=(0.10,0.055,0.026)
def scalp_paint(body, hair, dist=0.02):
    """Paint the scalp under the hair shell hair-coloured (attribute 'nf_hairmask'), so gaps never show bald skin."""
    from mathutils.bvhtree import BVHTree
    import bmesh
    dg=bpy.context.evaluated_depsgraph_get()
    bm=bmesh.new(); bm.from_mesh(hair.data); bm.transform(hair.matrix_world)
    tree=BVHTree.FromBMesh(bm)
    me=body.data
    if 'nf_hairmask' in me.attributes: me.attributes.remove(me.attributes['nf_hairmask'])
    at=me.attributes.new('nf_hairmask','FLOAT','POINT')
    # use the shape-keyed rest positions (basis + active targets)
    ev=body.evaluated_get(dg); 
    co=[body.matrix_world@v.co for v in me.vertices]
    sk=me.shape_keys
    if sk:
        import numpy as np
        base=np.array([v.co for v in sk.key_blocks[0].data]); acc=base.copy()
        for kb in sk.key_blocks[1:]:
            if kb.value: acc+= (np.array([v.co for v in kb.data])-base)*kb.value
        co=[body.matrix_world@__import__('mathutils').Vector(c) for c in acc]
    zmin=min((hair.matrix_world@v.co).z for v in hair.data.vertices)
    for i,c in enumerate(co):
        w=0.0
        if c.z>zmin-0.01:
            hit=tree.find_nearest(c)
            if hit[0] is not None and hit[3]<dist: w=1.0 if hit[3]<dist*0.6 else (dist-hit[3])/(dist*0.4)
        at.data[i].value=w
    m=body.active_material; nt=m.node_tree; n=nt.nodes; l=nt.links
    outn=[x for x in n if x.type=='OUTPUT_MATERIAL'][0]
    src=outn.inputs['Surface'].links[0].from_socket
    a=n.new('ShaderNodeAttribute'); a.attribute_name='nf_hairmask'
    hb=n.new('ShaderNodeBsdfPrincipled'); hb.inputs['Base Color'].default_value=(*HAIR_BASE,1); hb.inputs['Roughness'].default_value=0.6
    ms=n.new('ShaderNodeMixShader'); l.new(a.outputs['Fac'],ms.inputs[0]); l.new(src,ms.inputs[1]); l.new(hb.outputs[0],ms.inputs[2])
    l.new(ms.outputs[0],outn.inputs['Surface'])

def hair_fuzz(hair, count=60000, length=0.012):
    """Short particle strands on the hair shell: breaks up the sculpted look into real-looking hair."""
    ps=hair.modifiers.new('fuzz','PARTICLE_SYSTEM').particle_system
    # particle system must evaluate on the deformed shell: move it after the armature, before subsurf
    mods=hair.modifiers
    bpy.context.view_layer.objects.active=hair
    while mods[-1].type=='PARTICLE_SYSTEM' and mods.find('fuzz')>1 and mods[mods.find('fuzz')-1].type=='SUBSURF':
        bpy.ops.object.modifier_move_up(modifier='fuzz')
    st=ps.settings; st.type='HAIR'; st.count=count; st.hair_length=length; st.use_advanced_hair=True
    st.emit_from='FACE'; st.use_emit_random=True
    st.normal_factor=0.25; st.tangent_factor=1.0; st.tangent_phase=0.0; st.factor_random=0.02
    st.child_type='INTERPOLATED'; st.child_percent=1; st.rendered_child_count=3; st.clump_factor=0.3; st.roughness_1=0.003
    st.root_radius=0.6; st.tip_radius=0.0; st.radius_scale=0.012; st.display_step=3; st.render_step=4
    st.material=1
    if len(hair.data.materials)<1: return
    return ps

def scalp_from_group(body):
    """Darken the scalp skin under the strands (dark-brown roots), from the MakeHuman 'scalp' group, feathered."""
    import strand_hair, numpy as np
    w=strand_hair.vgroup_weights(body,'scalp')
    me=body.data
    if 'nf_hairmask' in me.attributes: me.attributes.remove(me.attributes['nf_hairmask'])
    at=me.attributes.new('nf_hairmask','FLOAT','POINT'); at.data.foreach_set('value',np.clip(w,0,1).astype(np.float32))
    m=body.active_material; nt=m.node_tree; n=nt.nodes; l=nt.links
    outn=[x for x in n if x.type=='OUTPUT_MATERIAL'][0]
    src=outn.inputs['Surface'].links[0].from_socket
    a=n.new('ShaderNodeAttribute'); a.attribute_name='nf_hairmask'
    mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=0.3; mr.inputs['From Max'].default_value=0.9
    l.new(a.outputs['Fac'],mr.inputs['Value'])
    hb=n.new('ShaderNodeBsdfPrincipled'); hb.inputs['Base Color'].default_value=(0.055,0.032,0.016,1); hb.inputs['Roughness'].default_value=0.7
    ms=n.new('ShaderNodeMixShader'); l.new(mr.outputs['Result'],ms.inputs[0]); l.new(src,ms.inputs[1]); l.new(hb.outputs[0],ms.inputs[2])
    l.new(ms.outputs[0],outn.inputs['Surface'])

def recolor_tee(obj, color=(0.20,0.24,0.13), split_v=0.57):
    """male_casualsuit06: everything that is not blue denim (tee, logo, print) becomes one plain solid colour; keeps cloth shading (AO)."""
    m=obj.active_material; nt=m.node_tree; n=nt.nodes; l=nt.links
    bsdf=n['Principled BSDF']; src=bsdf.inputs['Base Color'].links[0].from_socket
    tex=n['diffuseTexture']
    sep=n.new('ShaderNodeSeparateColor'); l.new(tex.outputs['Color'],sep.inputs[0])
    dif=n.new('ShaderNodeMath'); dif.operation='SUBTRACT'; l.new(sep.outputs['Blue'],dif.inputs[0]); l.new(sep.outputs['Red'],dif.inputs[1])
    gt=n.new('ShaderNodeMapRange'); gt.inputs['From Min'].default_value=0.10; gt.inputs['From Max'].default_value=0.04  # denim -> 0, rest -> 1
    l.new(dif.outputs[0],gt.inputs['Value'])
    uv=n.new('ShaderNodeUVMap'); sepu=n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs['UV'],sepu.inputs[0])
    up=n.new('ShaderNodeMath'); up.operation='GREATER_THAN'; up.inputs[1].default_value=split_v-0.08; l.new(sepu.outputs['Y'],up.inputs[0])
    both=n.new('ShaderNodeMath'); both.operation='MAXIMUM'; l.new(gt.outputs['Result'],both.inputs[0])
    upm=n.new('ShaderNodeMath'); upm.operation='MULTIPLY'; l.new(up.outputs[0],upm.inputs[0]); upm.inputs[1].default_value=1.0
    l.new(upm.outputs[0],both.inputs[1])
    ao=n.get('aomapTexture')
    shade=n.new('ShaderNodeMix'); shade.data_type='RGBA'; shade.blend_type='MULTIPLY'; shade.inputs['Factor'].default_value=1.0
    shade.inputs['A'].default_value=(*color,1)
    if ao: l.new(ao.outputs['Color'],shade.inputs['B'])
    else: shade.inputs['B'].default_value=(1,1,1,1)
    # the logo is also embossed in the normal map: drop the normal map on this garment
    for lk in list(bsdf.inputs['Normal'].links): l.remove(lk)
    mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(gt.outputs['Result'],mx.inputs['Factor']); l.new(src,mx.inputs['A']); l.new(shade.outputs['Result'],mx.inputs['B'])
    l.new(mx.outputs['Result'],bsdf.inputs['Base Color'])

def eye_fix(m):
    """Less bloodshot sclera: desaturate the eye texture slightly; glossy wet look."""
    n,l=_nodes(m); tex=n.get('diffuseTexture'); bsdf=n.get('Principled BSDF')
    if not tex or not bsdf: return
    hs=n.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=0.45; hs.inputs['Value'].default_value=1.05
    l.new(tex.outputs['Color'],hs.inputs['Color'])
    bw=n.new('ShaderNodeRGBToBW'); l.new(tex.outputs['Color'],bw.inputs[0])
    mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=0.42; mr.inputs['From Max'].default_value=0.6
    l.new(bw.outputs[0],mr.inputs['Value'])
    mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(mr.outputs['Result'],mx.inputs['Factor'])
    hi=n.new('ShaderNodeHueSaturation'); hi.inputs['Saturation'].default_value=0.9; hi.inputs['Value'].default_value=0.7
    hi.inputs['Hue'].default_value=0.51
    l.new(tex.outputs['Color'],hi.inputs['Color'])
    l.new(hi.outputs['Color'],mx.inputs['A']); l.new(hs.outputs['Color'],mx.inputs['B'])
    for lk in list(bsdf.inputs['Base Color'].links): l.remove(lk)
    l.new(mx.outputs['Result'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=0.08

def skin_fix(body):
    """Matte natural skin: no shiny patches (rougher, almost no clearcoat), a touch more subsurface."""
    m=body.active_material
    g=[x for x in m.node_tree.nodes if x.type=='GROUP'][0]
    g.inputs['Roughness'].default_value=0.6; g.inputs['Clearcoat'].default_value=0.02
    g.inputs['SSS strength'].default_value=0.3
    g.inputs['Pore strength'].default_value=0.04

def hide_body_under(body, cloth, reach=0.005):
    """Add body vertices that are covered by the garment (a ray along the skin normal hits the cloth within `reach`)
    to the garment's MPFB Delete group, so skin can never poke through the cloth when posed."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    import bmesh
    dg=bpy.context.evaluated_depsgraph_get()
    bm=bmesh.new(); bm.from_object(cloth,dg); bm.transform(cloth.matrix_world); tree=BVHTree.FromBMesh(bm)
    import strand_hair
    co=strand_hair.rest_coords(body)
    vg=body.vertex_groups.get('Delete.'+cloth.name.split('.',1)[1])
    hg={body.vertex_groups[g].index for g in ('HelperGeometry','JointCubes')}
    neckhead={body.vertex_groups[g].index for g in ('mixamorig:Neck','mixamorig:Head')}
    add=[]; rem=[]
    for v in body.data.vertices:
        if any(g.group in hg and g.weight>0.5 for g in v.groups): continue
        if any(g.group in neckhead and g.weight>0.3 for g in v.groups): continue
        p=Vector(co[v.index]); nrm=(body.matrix_world.to_3x3()@v.normal).normalized()
        # covered only if the normal ray AND four rays tilted 35 deg all hit the cloth (no hole at open collars)
        t1=nrm.orthogonal().normalized(); t2=nrm.cross(t1)
        dirs=[nrm]+[(nrm*0.82+d*0.57).normalized() for d in (t1,-t1,t2,-t2)]
        if all(tree.ray_cast(p,d_,reach*1.6)[0] is not None for d_ in dirs): add.append(v.index)
        elif tree.ray_cast(p,nrm,0.03)[0] is None: rem.append(v.index)   # visibly uncovered (open collar)
    vg.add(add,1.0,'REPLACE')
    # uncovered skin must stay (MPFB's own delete group cut a visible hole at the open collar)
    gi_=vg.index
    rem=[i for i in rem if any(g.group==gi_ and g.weight>0 for g in body.data.vertices[i].groups)]
    if rem and 'jacket' not in cloth.name: vg.remove(rem)
    print('hide_body_under',cloth.name,len(add),'unhidden',len(rem))

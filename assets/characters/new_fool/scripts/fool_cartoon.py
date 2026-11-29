"""Cartoon parts copied from The Fool (CC BY 4.0, GrocLet): big round orange eyes with sliding lids (driven by the
ARKit eye shape keys), pink grin band (where the Fool's teeth ball breaks through his muzzle), Fool outfit colours."""
import bpy, bmesh, json, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

IRIS=(0.96,0.30,0.05); PINK=(0.80,0.10,0.70); SKIN_LID=(0.62,0.40,0.30)

def _drv(obj, path, index, expr, vars_):
    fc=obj.driver_add(path,index); d=fc.driver; d.type='SCRIPTED'
    for name,key,dp in vars_:
        v=d.variables.new(); v.name=name; v.type='SINGLE_PROP'
        v.targets[0].id_type='KEY'; v.targets[0].id=key; v.targets[0].data_path=dp
    d.expression=expr

def eye_material(name, iris_ang, pupil_ang):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; n=nt.nodes; l=nt.links
    bs=n['Principled BSDF']
    tc=n.new('ShaderNodeTexCoord'); nm=n.new('ShaderNodeVectorMath'); nm.operation='NORMALIZE'; l.new(tc.outputs['Object'],nm.inputs[0])
    dp=n.new('ShaderNodeVectorMath'); dp.operation='DOT_PRODUCT'; dp.inputs[1].default_value=(0,-1,0); l.new(nm.outputs[0],dp.inputs[0])
    cr=n.new('ShaderNodeValToRGB'); r=cr.color_ramp; r.interpolation='EASE'
    ci=math.cos(math.radians(iris_ang+5)); cp=math.cos(math.radians(pupil_ang+2))
    r.elements[0].position=0.0; r.elements[0].color=(0.92,0.92,0.90,1)
    r.elements[1].position=ci-0.004; r.elements[1].color=(0.92,0.92,0.90,1)
    e=r.elements.new(ci); e.color=(0.35,0.12,0.03,1)                # dark iris rim
    e=r.elements.new(ci+0.01); e.color=(*IRIS,1)
    e=r.elements.new(cp-0.006); e.color=(IRIS[0]*0.8,IRIS[1]*0.7,IRIS[2]*0.6,1)
    e=r.elements.new(cp); e.color=(0.01,0.01,0.01,1)
    e=r.elements.new(1.0); e.color=(0.01,0.01,0.01,1)
    l.new(dp.outputs['Value'],cr.inputs['Fac']); l.new(cr.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=0.25; bs.inputs['Coat Weight'].default_value=1.0; bs.inputs['Coat Roughness'].default_value=0.03
    return m

def skin_lid_material(body):
    m=bpy.data.materials.new('NewFool.lid'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*SKIN_LID,1); b.inputs['Roughness'].default_value=0.55
    b.inputs['Subsurface Weight'].default_value=0.2; b.inputs['Subsurface Radius'].default_value=(1.0,0.2,0.1)
    b.inputs['Subsurface Scale'].default_value=0.01
    return m

def make_eyes(prefix, parts, coll):
    arm=bpy.data.objects[prefix]; body=bpy.data.objects[prefix+'.body']; key=body.data.shape_keys
    R=np.array(parts['frame']); fwd=Vector(-R[:,1]); up=Vector(R[:,2]); x=Vector(R[:,0])
    # local frame: -Y forward, +Z up, +X right (char's left)
    rot=Matrix((x, -fwd, up)).transposed().to_4x4()
    lidm=skin_lid_material(body); out=[]
    lidm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*skin_colour(body),1)
    for s,side in (('L','Left'),('R','Right')):
        e=parts['eyes'][s]; c=Vector(e['center']); r=e['radius']
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r)
        eye=bpy.context.object; eye.name=f'{prefix}.eye_{s}'; bpy.ops.object.shade_smooth()
        eye.data.materials.append(eye_material(f'{prefix}.eye_{s}.mat',e['iris_ang'],e['pupil_ang']))
        piv=bpy.data.objects.new(f'{prefix}.eye_{s}_pivot',None); coll.objects.link(piv); piv.empty_display_size=r
        piv.matrix_world=Matrix.Translation(c)@rot
        mw=piv.matrix_world.copy(); piv.parent=arm; piv.parent_type='BONE'; piv.parent_bone='mixamorig:Head'
        bpy.context.view_layer.update(); piv.matrix_world=mw
        # lid: dome = sphere part with local z > -0.18 r, radius 1.045 r, pivot at the eye centre
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r*1.045)
        lid=bpy.context.object; lid.name=f'{prefix}.lid_{s}'; bpy.ops.object.shade_smooth()
        bm=bmesh.new(); bm.from_mesh(lid.data)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z< -0.18*r*1.045],context='VERTS')
        bm.to_mesh(lid.data); bm.free(); lid.data.materials.append(lidm)
        sol=lid.modifiers.new('thick','SOLIDIFY'); sol.thickness=0.0012; sol.offset=-1
        for o in (eye,lid):
            for cc in list(o.users_collection): cc.objects.unlink(o)
            coll.objects.link(o); o.parent=piv; o.matrix_parent_inverse.identity(); o.matrix_basis.identity(); o.rotation_mode='XYZ'
        sgn= 1 if s=='L' else -1
        K=lambda nm:f'key_blocks["{nm}"].value'
        _drv(eye,'rotation_euler',0,'-radians(22)*(up-dn)',[('up',key,K(f'eyeLookUp{side}')),('dn',key,K(f'eyeLookDown{side}'))])
        _drv(eye,'rotation_euler',2,f'{sgn}*radians(28)*(o-i)',[('o',key,K(f'eyeLookOut{side}')),('i',key,K(f'eyeLookIn{side}'))])
        # lid: open = dome behind the eye (-100 deg), closed = over the front (+90 deg); follows the eye's up/down a little
        _drv(lid,'rotation_euler',0,'radians(-100+190*min(1,max(0,max(b,0.35*q)-0.25*w)))-radians(10)*(up-dn)',
             [('b',key,K(f'eyeBlink{side}')),('q',key,K(f'eyeSquint{side}')),('w',key,K(f'eyeWide{side}')),('up',key,K(f'eyeLookUp{side}')),('dn',key,K(f'eyeLookDown{side}'))])
        # fully open = hidden (scaled to nothing) so it never sits inside the head
        for ax in range(3):
            _drv(lid,'scale',ax,'1.0 if max(b,0.35*q)-0.25*w>0.02 else 0.0001',[('b',key,K(f'eyeBlink{side}')),('q',key,K(f'eyeSquint{side}')),('w',key,K(f'eyeWide{side}'))])
        out+= [eye,lid]
    return out

def paint_grin(body, w, mask_png=None, mask_json=None):
    """Crisp pink grin: the Fool's visible teeth-ball crescent, as a mask image projected along the face's forward
    axis in the body's REST space (attribute rest_position stored by a Geometry Nodes modifier before the armature),
    so it stays put on the face in every pose. Also hides the MakeHuman lips outside the grin (plain skin)."""
    import json as _j
    me=body.data; info=_j.load(open(mask_json))
    # rest_position attribute (before armature)
    if not any(m.type=='NODES' and m.name=='rest_position' for m in body.modifiers):
        gm=body.modifiers.new('rest_position','NODES'); ng=bpy.data.node_groups.new('NF_rest_position','GeometryNodeTree')
        ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        gi=ng.nodes.new('NodeGroupInput'); go=ng.nodes.new('NodeGroupOutput'); pos=ng.nodes.new('GeometryNodeInputPosition')
        st=ng.nodes.new('GeometryNodeStoreNamedAttribute'); st.data_type='FLOAT_VECTOR'; st.domain='POINT'; st.inputs['Name'].default_value='rest_position'
        ng.links.new(gi.outputs[0],st.inputs['Geometry']); ng.links.new(pos.outputs[0],st.inputs['Value']); ng.links.new(st.outputs[0],go.inputs[0])
        gm.node_group=ng
        bpy.context.view_layer.objects.active=body
        while body.modifiers.find('rest_position')>0: bpy.ops.object.modifier_move_up(modifier='rest_position')
    m=body.active_material; nt=m.node_tree; n=nt.nodes; l=nt.links
    outn=[x for x in n if x.type=='OUTPUT_MATERIAL'][0]; src=outn.inputs['Surface'].links[0].from_socket
    rp=n.new('ShaderNodeAttribute'); rp.attribute_name='rest_position'
    sub=n.new('ShaderNodeVectorMath'); sub.operation='SUBTRACT'; l.new(rp.outputs['Vector'],sub.inputs[0]); sub.inputs[1].default_value=info['H']
    def dot(v):
        d=n.new('ShaderNodeVectorMath'); d.operation='DOT_PRODUCT'; l.new(sub.outputs[0],d.inputs[0]); d.inputs[1].default_value=v; return d.outputs['Value']
    def lin(x,lo,size):
        mr=n.new('ShaderNodeMapRange'); mr.clamp=False; l.new(x,mr.inputs['Value']); mr.inputs['From Min'].default_value=lo; mr.inputs['From Max'].default_value=lo+size; return mr.outputs['Result']
    u=lin(dot(info['x']),info['min'][0],info['size_m'][0]); v=lin(dot(info['z']),info['min'][1],info['size_m'][1])
    cmb=n.new('ShaderNodeCombineXYZ'); l.new(u,cmb.inputs['X']); l.new(v,cmb.inputs['Y'])
    tx=n.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(mask_png); tx.image.colorspace_settings.name='Non-Color'; tx.extension='CLIP'
    l.new(cmb.outputs[0],tx.inputs['Vector'])
    fr=n.new('ShaderNodeMath'); fr.operation='GREATER_THAN'; l.new(dot(info['fwd']),fr.inputs[0]); fr.inputs[1].default_value=info['front_min']
    mk=n.new('ShaderNodeMath'); mk.operation='MULTIPLY'; l.new(tx.outputs['Color'],mk.inputs[0]); l.new(fr.outputs[0],mk.inputs[1])
    pb=n.new('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value=(*PINK,1); pb.inputs['Roughness'].default_value=0.35
    ms=n.new('ShaderNodeMixShader'); l.new(mk.outputs[0],ms.inputs[0]); l.new(src,ms.inputs[1]); l.new(pb.outputs[0],ms.inputs[2])
    # the MakeHuman lips outside the grin get plain skin colour
    import strand_hair
    lw=np.clip(strand_hair.vgroup_weights(body,'lips')*1.6,0,1)
    if 'nf_lipskin' in me.attributes: me.attributes.remove(me.attributes['nf_lipskin'])
    me.attributes.new('nf_lipskin','FLOAT','POINT').data.foreach_set('value',lw.astype(np.float32))
    col=skin_colour(body)
    a2=n.new('ShaderNodeAttribute'); a2.attribute_name='nf_lipskin'
    inv=n.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0; l.new(mk.outputs[0],inv.inputs[1])
    f2=n.new('ShaderNodeMath'); f2.operation='MULTIPLY'; l.new(a2.outputs['Fac'],f2.inputs[0]); l.new(inv.outputs[0],f2.inputs[1])
    sb=n.new('ShaderNodeBsdfPrincipled'); sb.inputs['Base Color'].default_value=(*col,1); sb.inputs['Roughness'].default_value=0.55
    sb.inputs['Subsurface Weight'].default_value=0.2; sb.inputs['Subsurface Radius'].default_value=(1.0,0.2,0.1); sb.inputs['Subsurface Scale'].default_value=0.01
    ms2=n.new('ShaderNodeMixShader'); l.new(f2.outputs[0],ms2.inputs[0]); l.new(ms.outputs[0],ms2.inputs[1]); l.new(sb.outputs[0],ms2.inputs[2])
    l.new(ms2.outputs[0],outn.inputs['Surface'])
    print('grin mask applied; lip-skin colour',col)

def skin_colour(body):
    """Mean skin texture colour of the cheeks/forehead (linear), for lids and the covered lips."""
    import strand_hair
    m=body.active_material
    img=None
    for nd in m.node_tree.nodes:
        if nd.type=='GROUP':
            for x in nd.node_tree.nodes:
                if x.type=='TEX_IMAGE' and x.image and 'diffuse' in x.image.name.lower(): img=x.image
        if nd.type=='TEX_IMAGE' and nd.image and 'diffuse' in nd.image.name.lower(): img=nd.image
    if img is None: return SKIN_LID
    W,H=img.size; px=np.empty(W*H*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H,W,4)
    wh=strand_hair.vgroup_weights(body,'mixamorig:Head'); lips=strand_hair.vgroup_weights(body,'lips'); sc=strand_hair.vgroup_weights(body,'scalp')
    ok=set(np.nonzero((wh>0.9)&(lips<0.01)&(sc<0.01))[0].tolist())
    uv=body.data.uv_layers.active.data; cols=[]
    for poly in body.data.polygons:
        if all(v in ok for v in poly.vertices):
            u,v=uv[poly.loop_start].uv; cols.append(px[min(H-1,int(v*H)),min(W-1,int(u*W)),:3])
    c=np.median(np.array(cols),0)
    c=np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)   # sRGB -> linear
    return tuple(float(x) for x in c)

def outfit_suit05(obj, classes_png, jacket=(0.045,0.10,0.28), shirt=(0.10,0.13,0.05), pants=(0.022,0.022,0.026)):
    """male_casualsuit05 recoloured to the Fool's outfit: blue denim jacket, olive shirt, dark trousers.
    classes_png: R=jacket, G=shirt, B=trousers (made from the blurred diffuse texture, same UVs)."""
    m=obj.active_material; nt=m.node_tree; n=nt.nodes; l=nt.links
    bs=n['Principled BSDF']; tex=n['diffuseTexture']
    for lk in list(bs.inputs['Normal'].links): l.remove(lk)
    ct=n.new('ShaderNodeTexImage'); ct.image=bpy.data.images.load(classes_png); ct.image.colorspace_settings.name='Non-Color'; ct.interpolation='Closest'
    for lk in tex.inputs['Vector'].links: l.new(lk.from_socket,ct.inputs['Vector'])
    sep=n.new('ShaderNodeSeparateColor'); l.new(ct.outputs['Color'],sep.inputs[0])
    bw=n.new('ShaderNodeRGBToBW'); l.new(tex.outputs['Color'],bw.inputs[0])
    det=n.new('ShaderNodeMapRange'); det.inputs['From Min'].default_value=0.0; det.inputs['From Max'].default_value=0.5; det.inputs['To Min'].default_value=0.55; det.inputs['To Max'].default_value=1.3
    l.new(bw.outputs[0],det.inputs['Value'])
    # denim: fine diagonal noise
    tc=n.new('ShaderNodeTexCoord'); nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=900; nz.inputs['Detail'].default_value=2
    l.new(tc.outputs['Object'],nz.inputs['Vector'])
    dn=n.new('ShaderNodeMapRange'); dn.inputs['To Min'].default_value=0.75; dn.inputs['To Max'].default_value=1.25; l.new(nz.outputs['Fac'],dn.inputs['Value'])
    def col(c,extra=None):
        x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs['Factor'].default_value=1
        x.inputs['A'].default_value=(*c,1); cc=n.new('ShaderNodeCombineColor')
        src=det.outputs['Result']
        if extra is not None:
            mm=n.new('ShaderNodeMath'); mm.operation='MULTIPLY'; l.new(det.outputs['Result'],mm.inputs[0]); l.new(extra,mm.inputs[1]); src=mm.outputs[0]
        for ch in ('Red','Green','Blue'): l.new(src,cc.inputs[ch])
        l.new(cc.outputs[0],x.inputs['B']); return x.outputs['Result']
    a_=n.new('ShaderNodeMix'); a_.data_type='RGBA'; l.new(sep.outputs['Red'],a_.inputs['Factor']); l.new(col(shirt),a_.inputs['A']); l.new(col(jacket,dn.outputs['Result']),a_.inputs['B'])
    b_=n.new('ShaderNodeMix'); b_.data_type='RGBA'; l.new(sep.outputs['Blue'],b_.inputs['Factor']); l.new(a_.outputs['Result'],b_.inputs['A']); l.new(col(pants),b_.inputs['B'])
    for lk in list(bs.inputs['Base Color'].links): l.remove(lk)
    l.new(b_.outputs['Result'],bs.inputs['Base Color']); bs.inputs['Roughness'].default_value=0.85

"""Real strand hair for a MakeHuman body: Cycles hair curves grown on the 'scalp' vertex group,
combed into The Fool's style (short sides/back, longer top swept up and back, a small forelock),
and parented to the Head bone so it moves rigidly with the skull (no deformation needed)."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

def rest_coords(body):
    me=body.data; sk=me.shape_keys
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    if sk:
        base=np.empty(len(me.vertices)*3); sk.key_blocks[0].data.foreach_get('co',base); base=base.reshape(-1,3)
        acc=base.copy(); tmp=np.empty_like(base.ravel())
        for kb in sk.key_blocks[1:]:
            if kb.value and not kb.mute:
                kb.data.foreach_get('co',tmp); acc+=(tmp.reshape(-1,3)-base)*kb.value
        co=acc
    M=np.array(body.matrix_world)
    return co@M[:3,:3].T+M[:3,3]

def vgroup_weights(body, name):
    gi=body.vertex_groups[name].index; w=np.zeros(len(body.data.vertices))
    for v in body.data.vertices:
        for g in v.groups:
            if g.group==gi: w[v.index]=g.weight
    return w

def smoothstep(a,b,x):
    t=min(max((x-a)/(b-a),0.0),1.0); return t*t*(3-2*t)

def grow(body, arm, head_bone='mixamorig:Head', count=110000, seed=7, segs=10, name='NewFool.hair',
         melanin=0.78, redness=0.32, shell=None):
    rnd=random.Random(seed)
    co=rest_coords(body)
    scalp=vgroup_weights(body,'scalp')
    hb=arm.data.bones[head_bone]
    hw=vgroup_weights(body,head_bone)+vgroup_weights(body,'mixamorig:Neck')
    ears=vgroup_weights(body,'ears')
    me=body.data
    # surface for projection: head+neck without ears
    tris=[];roots=[];areas=[]
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        vs=t.vertices
        if all(hw[i]>0.3 for i in vs) and not any(ears[i]>0.2 for i in vs):
            tris.append(vs)
        if all(scalp[i]>0.5 for i in vs):
            a,b,c=(Vector(co[i]) for i in vs); ar=((b-a).cross(c-a)).length/2
            roots.append((a,b,c)); areas.append(ar)
    verts=[Vector(c) for c in co]
    bvh=BVHTree.FromPolygons(verts,tris)
    sc=np.array([co[i] for i in range(len(co)) if scalp[i]>0.5])
    C=Vector(sc.mean(0)); C.z-=0.03; C.y+=0.005
    top=Vector(sc[sc[:,2].argmax()])
    cum=np.cumsum(areas); cum/=cum[-1]
    pts=[];radii=[]
    for k in range(count):
        i=int(np.searchsorted(cum,rnd.random()))
        a,b,c=roots[i]; r1,r2=rnd.random(),rnd.random()
        if r1+r2>1: r1,r2=1-r1,1-r2
        p=a+(b-a)*r1+(c-a)*r2
        u=(p-C).normalized()
        front=smoothstep(0.15,0.75,-u.y)          # forward part of the head (face is -Y)
        topw=smoothstep(0.25,0.8,u.z)
        side=smoothstep(0.45,0.85,abs(u.x))*(1-topw)
        # length: short back/sides, long top, longest quiff at the front-top
        L=0.014+0.040*topw+0.020*topw*front
        L*=0.85+0.3*rnd.random()
        # flow direction: top goes back (+Y) and slightly up at the front; sides back+down; back down
        f=Vector((0,1.0,0))*(0.35+0.65*topw) + Vector((0,0,-1.0))*(1-topw)*0.9
        # sides swept slightly back towards the ears' top, never over the ears
        f+=Vector((math.copysign(0.15,u.x),0,0))*side*smoothstep(0.3,-0.2,u.y)
        forelock=False
        if front>0.6 and topw>0.3 and -0.045<p.x-C.x<-0.01 and rnd.random()<0.12:
            forelock=True; f=Vector((-0.35,-1.0,-0.9)); L=0.05+0.02*rnd.random()
        lift=(0.010+0.024*front*topw)*topw if not forelock else 0.014
        # clumping: low-frequency noise rotates the flow a little
        nv=noise.noise_vector(p*30.0)*0.15+noise.noise_vector(p*140.0)*0.05
        f=(f.normalized()+nv).normalized()
        sp=p.copy(); line=[]
        hit=bvh.find_nearest(sp); n=hit[1] if hit[0] else u
        if shell is not None: L*=1.6
        for s in range(segs+1):
            t=s/segs
            h=0.0012+lift*math.sin(math.pi*min(t*1.1,1.0))*(1-0.3*t)+(0.05+0.12*front*topw)*L*t
            if shell is not None:
                sh=shell.ray_cast(sp+n*0.001,n,0.09)
                Hs=sh[3] if sh[0] is not None else 0.004
                prof=min(1.0,0.25+2.0*t)
                h=0.0012+max(0.0,Hs-0.0015)*prof*(0.88+0.12*((k*0.618)%1.0))
            fr=noise.noise_vector(sp*900.0+Vector((k*0.37,0,0)))*0.0007*t
            line.append(sp+n*h+fr)
            if s==segs: break
            ff=f.copy()
            if forelock: ff=(f+Vector((0,0,-1.5))*t).normalized()
            tan=(ff-n*ff.dot(n))
            if tan.length<1e-6: tan=Vector((0,1,0))
            sp=sp+tan.normalized()*(L/segs)
            hit=bvh.find_nearest(sp)
            if hit[0] is not None: sp=hit[0]; n=hit[1].normalized()
        pts.append(line)
    # drop any strand with a point inside the skin anywhere (ears, forehead...): zero-penetration rule
    hg={body.vertex_groups[g].index for g in ('HelperGeometry','JointCubes')}
    helper={v.index for v in me.vertices if any(g.group in hg and g.weight>0.5 for g in v.groups)}
    full=BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in me.polygons if not any(i in helper for i in p.vertices)])
    keep=[]
    for line in pts:
        ok=True
        for q in line:
            hit=full.find_nearest(q)
            if hit[0] is not None and hit[3]<0.02 and (q-hit[0]).dot(hit[1])<0.0004: ok=False; break
        if ok: keep.append(line)
    print('strands kept',len(keep),'of',len(pts))
    pts=keep
    # curves object
    cv=bpy.data.hair_curves.new(name)
    cv.add_curves([segs+1]*len(pts))
    P=np.array([[tuple(q) for q in l] for l in pts],dtype=np.float32).reshape(-1,3)
    cv.attributes['position'].data.foreach_set('vector',P.ravel())
    if 'radius' not in cv.attributes: cv.attributes.new('radius','FLOAT','POINT')
    R=np.tile(np.linspace(0.00014,0.00004,segs+1),len(pts)).astype(np.float32)
    cv.attributes['radius'].data.foreach_set('value',R)
    ob=bpy.data.objects.new(name,cv)
    for coll in body.users_collection: coll.objects.link(ob)
    # material
    m=bpy.data.materials.new(name+'.mat'); m.use_nodes=True; nt=m.node_tree
    for x in list(nt.nodes):
        if x.type!='OUTPUT_MATERIAL': nt.nodes.remove(x)
    hb_=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb_.parametrization='MELANIN'
    hb_.inputs['Melanin'].default_value=melanin; hb_.inputs['Melanin Redness'].default_value=redness
    hb_.inputs['Roughness'].default_value=0.32; hb_.inputs['Radial Roughness'].default_value=0.5; hb_.inputs['Coat'].default_value=0.1
    info=nt.nodes.new('ShaderNodeHairInfo'); mr=nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value=-0.06; mr.inputs['To Max'].default_value=0.06
    nt.links.new(info.outputs['Random'],mr.inputs['Value']); nt.links.new(mr.outputs['Result'],hb_.inputs['Random Color'])
    nt.links.new(hb_.outputs[0],[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0].inputs['Surface'])
    cv.materials.append(m)
    # parent to head bone, keep world placement
    mw=ob.matrix_world.copy()
    ob.parent=arm; ob.parent_type='BONE'; ob.parent_bone=head_bone
    bpy.context.view_layer.update()
    ob.matrix_world=mw
    return ob

def grow_to_shell(body, arm, shellV, shellT, head_bone='mixamorig:Head', count=120000, short=50000, seed=11,
                  name='NewFool.hair', melanin=0.78, redness=0.32):
    """Hair that fills The Fool's hair shape exactly: each strand starts on the scalp, sweeps out and ends ON a point of
    the Fool's hair surface, arriving along the surface (up and back), then a short tail on the surface. Plus short
    hair on the rest of the scalp (nape/sides). Parented to the Head bone."""
    rnd=random.Random(seed)
    co=rest_coords(body); scalp=vgroup_weights(body,'scalp'); me=body.data
    hw=vgroup_weights(body,head_bone)+vgroup_weights(body,'mixamorig:Neck'); ears=vgroup_weights(body,'ears')
    hg={body.vertex_groups[g].index for g in ('HelperGeometry','JointCubes')}
    helper={v.index for v in me.vertices if any(g.group in hg and g.weight>0.5 for g in v.groups)}
    verts=[Vector(c) for c in co]
    me.calc_loop_triangles()
    full=BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in me.polygons if not any(i in helper for i in p.vertices)])
    stris=[t.vertices[:] for t in me.loop_triangles if all(scalp[i]>0.3 for i in t.vertices)]
    sbvh=BVHTree.FromPolygons(verts,stris)
    C=Vector(co[scalp>0.5].mean(0)); C.z-=0.04
    SV=[Vector(p) for p in shellV]; shb=BVHTree.FromPolygons(SV,[tuple(t) for t in shellT])
    # area-weighted samples on the shell
    A=[];tri=[]
    for t in shellT:
        a,b,c=SV[t[0]],SV[t[1]],SV[t[2]]; A.append(((b-a).cross(c-a)).length/2); tri.append((a,b,c))
    cum=np.cumsum(A); cum/=cum[-1]
    lines=[]
    for k in range(count):
        a,b,c=tri[int(np.searchsorted(cum,rnd.random()))]; r1,r2=rnd.random(),rnd.random()
        if r1+r2>1: r1,r2=1-r1,1-r2
        S=a+(b-a)*r1+(c-a)*r2
        ns=((b-a).cross(c-a)).normalized()
        if ns.dot(S-C)<0: ns=-ns
        P,nP,_,d=sbvh.find_nearest(S)
        if P is None or d>0.09: continue
        if nP.dot(P-C)<0: nP=-nP
        S=S-ns*0.0006
        flow=Vector((0,0.45,1.0)); flow+=Vector((0,0,0))
        t=(flow-ns*flow.dot(ns))
        if t.length<1e-4: t=Vector((0,1,0))
        t.normalize()
        nv=noise.noise_vector(S*40.0)*0.25; t=(t+nv-ns*nv.dot(ns)).normalized()
        dd=(S-P).length
        P0=P+nP*0.0012; P1=P0+nP*dd*0.55; P2=S-t*dd*0.45
        pts=[]
        for i in range(8):
            u=i/7.0
            q=(1-u)**3*P0+3*(1-u)**2*u*P1+3*(1-u)*u*u*P2+u**3*S
            pts.append(q)
        # tail along the surface
        q=S.copy()
        for i in range(3):
            q=q+t*0.006; loc,nn,_,_=shb.find_nearest(q)
            if loc is None: break
            nn=nn if nn.dot(loc-C)>0 else -nn
            q=loc-nn*0.0006; pts.append(q)
        while len(pts)<11: pts.append(pts[-1]+t*0.001)
        lines.append(pts[:11])
    # short hair on the whole scalp (sides/nape/under the shell) so no skin shows
    nfull=len(lines)
    roots=[];areas=[]
    for tv in stris:
        a,b,c=(verts[i] for i in tv); roots.append((a,b,c)); areas.append(((b-a).cross(c-a)).length/2)
    cr=np.cumsum(areas); cr/=cr[-1]
    for k in range(short):
        a,b,c=roots[int(np.searchsorted(cr,rnd.random()))]; r1,r2=rnd.random(),rnd.random()
        if r1+r2>1: r1,r2=1-r1,1-r2
        p=a+(b-a)*r1+(c-a)*r2; loc,n,_,_=full.find_nearest(p)
        if n.dot(p-C)<0: n=-n
        f=Vector((0,0.3,-1.0)); tt=(f-n*f.dot(n)).normalized()
        pts=[]; sp=loc.copy()
        for i in range(11):
            pts.append(sp+n*(0.0008+0.0035*i/10)); sp=sp+tt*0.0012
            h=full.find_nearest(sp); sp=h[0] if h[0] else sp; n=h[1] if h[1] and h[1].dot(sp-C)>0 else n
        lines.append(pts)
    # never inside the skin
    keep=[]
    for line in lines:
        ok=True
        for q in line:
            h=full.find_nearest(q)
            if h[0] is not None and h[3]<0.02 and (q-h[0]).dot(h[1] if h[1].dot(h[0]-C)>0 else -h[1])<0.0004: ok=False; break
        if ok: keep.append(line)
    print('fool hair strands',nfull,'short',len(lines)-nfull,'kept',len(keep))
    cv=bpy.data.hair_curves.new(name); cv.add_curves([11]*len(keep))
    P=np.array([[tuple(q) for q in l] for l in keep],dtype=np.float32).reshape(-1,3)
    cv.attributes['position'].data.foreach_set('vector',P.ravel())
    if 'radius' not in cv.attributes: cv.attributes.new('radius','FLOAT','POINT')
    cv.attributes['radius'].data.foreach_set('value',np.tile(np.linspace(0.00017,0.00005,11),len(keep)).astype(np.float32))
    ob=bpy.data.objects.new(name,cv)
    for coll in body.users_collection: coll.objects.link(ob)
    m=bpy.data.materials.new(name+'.mat'); m.use_nodes=True; nt=m.node_tree
    for x in list(nt.nodes):
        if x.type!='OUTPUT_MATERIAL': nt.nodes.remove(x)
    hb_=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb_.parametrization='MELANIN'
    hb_.inputs['Melanin'].default_value=melanin; hb_.inputs['Melanin Redness'].default_value=redness
    hb_.inputs['Roughness'].default_value=0.32; hb_.inputs['Radial Roughness'].default_value=0.5; hb_.inputs['Coat'].default_value=0.1
    info=nt.nodes.new('ShaderNodeHairInfo'); mr=nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value=-0.06; mr.inputs['To Max'].default_value=0.06
    nt.links.new(info.outputs['Random'],mr.inputs['Value']); nt.links.new(mr.outputs['Result'],hb_.inputs['Random Color'])
    nt.links.new(hb_.outputs[0],[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0].inputs['Surface'])
    cv.materials.append(m)
    mw=ob.matrix_world.copy(); ob.parent=arm; ob.parent_type='BONE'; ob.parent_bone=head_bone
    bpy.context.view_layer.update(); ob.matrix_world=mw
    return ob

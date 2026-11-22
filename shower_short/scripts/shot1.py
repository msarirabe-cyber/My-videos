"""Shot 1 (A): Timothy locked in the bathroom on the phone; pull back through the wall to the homeowner + two dogs."""
import os, bpy, bmesh, sys, math, json, numpy as np
from mathutils import Vector, Matrix
S="/home/user/My-videos/shower_short/"
sys.path.insert(0,S+"scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import rutil, cast, mocap, dog, props, sets, acting
FPS=30
PRE=int(os.environ.get("PRE","30"))      # intro frames before the voice (0 = the original shot 1)
def cut_hole(root, box):
    """cut a rectangular opening (x0,x1,y0,y1,z0,z1 world) through every mesh of a set"""
    x0,x1,y0,y1,z0,z1=box
    for o in sets.meshes(root):
        mn,mx=sets.bounds([o])
        if mx[0]<x0 or mn[0]>x1 or mx[1]<y0 or mn[1]>y1 or mx[2]<z0 or mn[2]>z1: continue
        inv=o.matrix_world.inverted(); bm=bmesh.new(); bm.from_mesh(o.data)
        for co,no in (((0,y0,0),(0,1,0)),((0,y1,0),(0,1,0)),((0,0,z1),(0,0,1)),((x0,0,0),(1,0,0)),((x1,0,0),(1,0,0))):
            pc=inv@Vector(co); pn=(inv.to_3x3().inverted().transposed()@Vector(no)).normalized()
            bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=pc,plane_no=pn,dist=1e-6)
        mw=o.matrix_world; dead=[]
        for f in bm.faces:
            c=mw@f.calc_center_median()
            if x0<c.x<x1 and y0<c.y<y1 and z0<c.z<z1: dead.append(f)
        if dead: bmesh.ops.delete(bm,geom=dead,context='FACES')
        bm.to_mesh(o.data); bm.free()

def light(name,kind,loc,energy,color=(1,1,1),size=0.5,rot=None,spot=None):
    d=bpy.data.lights.new(name,kind); d.energy=energy; d.color=color
    if kind=='AREA': d.size=size
    if kind in('POINT','SPOT'): d.shadow_soft_size=size
    if spot: d.spot_size=math.radians(spot); d.spot_blend=0.5
    o=bpy.data.objects.new(name,d); bpy.context.scene.collection.objects.link(o); o.location=loc
    if rot: o.rotation_euler=[math.radians(a) for a in rot]
    return o

def build(n_frames=150, res=(340,604), samples=14):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=rutil.setup(res,samples); s.frame_start=1; s.frame_end=n_frames
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(0.012,0.014,0.02,1); s.world.node_tree.nodes['Background'].inputs[1].default_value=0.3
    s.cycles.max_bounces=3; s.cycles.transparent_max_bounces=5; s.cycles.glossy_bounces=2; s.cycles.transmission_bounces=2; s.cycles.diffuse_bounces=2
    s.cycles.use_fast_gi=True; s.cycles.fast_gi_method='REPLACE'; s.cycles.ao_bounces_render=2; s.cycles.caustics_reflective=False; s.cycles.caustics_refractive=False
    s.render.use_persistent_data=True
    s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=0.08
    try: s.cycles.denoiser='OPENIMAGEDENOISE'
    except Exception: pass
    bath=sets.load_bathroom(); apt=sets.load_apartment(); apt.location=(1.30,-3.73,0)
    bpy.context.view_layer.update()
    cut_hole(apt,(1.0,1.5,-0.56,0.30,0.03,2.12))
    # ---------------- lights: steamy bathroom light, warm hallway lamp, rims
    light("bath_key",'AREA',(0.0,-0.2,2.45),32,(1.0,0.96,0.90),1.2)
    light("bath_fill",'POINT',(-0.5,-0.9,1.7),5,(0.95,0.97,1.0),0.3)
    light("tim_rim",'SPOT',(0.2,1.2,2.2),60,(0.8,0.9,1.0),0.15,rot=(62,0,160),spot=70)
    light("hall_key",'AREA',(2.1,-0.2,2.3),40,(1.0,0.78,0.52),0.9)
    light("hall_rim",'SPOT',(2.2,1.2,2.2),70,(1.0,0.85,0.65),0.15,rot=(65,0,-170),spot=75)
    light("hall_front",'POINT',(1.9,-1.6,1.6),8,(1.0,0.85,0.7),0.4)
    # ---------------- Timothy: towel, wet, phone at the right ear, scared, by the locked door
    tim,tparts=cast.load_timothy('towel','Timothy')
    seq=mocap.Sequence(fps=FPS); seq.add('argue',start=0.2,end=0.2+n_frames/FPS+0.2)
    r_t=acting.apply_at(tim,seq,(0.60,-0.14),-55)
    ph_t=props.phone("PhoneTim",screen='call')
    F=len(r_t.M); w=np.ones(F)
    acting.phone_to_ear(tim,r_t,'Right',w,phone=ph_t)
    acting.head_turn(tim,r_t,-28*acting.weight_curve(F,60+PRE,78+PRE,100+PRE,118+PRE),4*acting.weight_curve(F,60+PRE,78+PRE,100+PRE,118+PRE))   # looks into the lens, then a nervous glance back at the door   # nervous glance back at the door
    # ---------------- homeowner: other side of the door, phone at the left ear, arguing gesture; work bag on shoulder dropped by his feet
    root,home,hm,by=cast.load_mrman('homeowner')
    seq=mocap.Sequence(fps=FPS); seq.add('argue',start=3.4,end=3.4+n_frames/FPS+0.2)
    r_h=acting.apply_at(home,seq,(1.98,0.05),-90)
    ph_h=props.phone("PhoneHome",(0.6,0.6,0.63),screen='call')
    acting.phone_to_ear(home,r_h,'Left',np.ones(len(r_h.M)),phone=ph_h)
    print('KNEEFIX',acting.fix_knees(tim,r_t),acting.fix_knees(home,r_h))
    bag=props.messenger_bag(); bag.location=(2.72,0.75,0.29); bag.rotation_euler=(0,0,math.radians(100))
    # ---------------- two German shepherds at the door
    dogs=[]
    for i,(v,cx,cy,y0) in enumerate((('a',1.62,-0.62,-80),('b',1.58,0.62,-100))):
        darm,dm,ex=cast.load_dog(v); tr=dog.Track(n_frames+2,FPS); tr.yaw0=math.radians(y0)
        tr.xy[:]=(cx,cy)
        if i==0:
            tr.key('sniff',[(0,0.9),(55+PRE,0.9),(75+PRE,0.0)]); tr.key('pant',[(70+PRE,0),(90+PRE,0.9)]); tr.key('wag',[(0,0.5),(n_frames,0.5)])
        else:
            tr.key('pant',[(0,1.0),(n_frames,1.0)]); tr.key('wag',[(0,0.2),(n_frames,0.2)]); tr.key('head_pitch',[(0,-0.12),(n_frames,-0.12)])
        d=dog.Dog(darm,seed=i+3); d.animate(tr,1); dogs.append((darm,dm,d))
    # ---------------- steam drifting out of the shower
    st,stm=props.steam("Steam",n=7,size=(1.7,0.8,1.6),seed=2,density=0.32); st.location=(0.0,0.95,0.7)
    mp=stm.node_tree.nodes['flow']
    mp.inputs['Location'].default_value=(0,0,0); mp.inputs['Location'].keyframe_insert('default_value',frame=1)
    mp.inputs['Location'].default_value=(0.1,0,-0.9); mp.inputs['Location'].keyframe_insert('default_value',frame=n_frames)
    for fc in stm.node_tree.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation='LINEAR'
    return dict(scene=s,bath=bath,apt=apt,tim=tim,r_t=r_t,home=home,r_h=r_h,dogs=dogs,tparts=tparts,hm=hm)

def head_pos(arm,name):
    return arm.matrix_world@arm.pose.bones[name].head

def camera(ctx, n_frames):
    """A1 arc on the face (moving at frame 1) -> A2 push round to the phone -> A3 fast pull-back through the wall (cutaway) to the homeowner + dogs"""
    s=ctx['scene']; cam=rutil.cam((0,-1,1.6),(0.5,0,1.6),35); cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36; cam.data.clip_start=0.05
    def sm(u): u=min(max(u,0),1); return 1-(1-u)**3          # fast start, soft landing
    hb=[b.name for b in ctx['tim'].data.bones if b.name.endswith('Head')][0]
    keys={}
    # where his face actually points (head bone, smoothed): the intro + framing 1 stay in front of his face
    import numpy as np
    tim=ctx['tim']; R0=tim.data.bones[hb].matrix_local.to_3x3(); lf=R0.inverted()@Vector((0,-1,0))
    fd=[]
    for f in range(1,n_frames+1):
        s.frame_set(f); d=tim.matrix_world.to_3x3()@tim.pose.bones[hb].matrix.to_3x3()@lf; fd.append(math.atan2(d.y,d.x))
    fd=np.unwrap(np.array(fd)); k=np.exp(-0.5*(np.arange(-12,13)/5.0)**2); k/=k.sum(); fd=np.convolve(np.pad(fd,12,mode='edge'),k,'valid')
    def onface(f,th_deg,d,dz=0.0):
        s.frame_set(f); hh=head_pos(tim,hb)+Vector((0,0,0.10)); a_=fd[f-1]+math.radians(th_deg)
        return hh+Vector((d*math.cos(a_),d*math.sin(a_),dz)), hh
    p1_end,_=onface(PRE+int(1.45*FPS)+1,-8,0.78,0.03)
    for f in range(1,n_frames+1):
        s.frame_set(f); t=(f-1-PRE)/FPS
        h=head_pos(ctx['tim'],hb)+Vector((0,0,0.10))
        fa=math.radians(-55); base=math.atan2(-math.cos(fa),math.sin(fa))      # direction he faces (angle in the XY plane)
        def onarc(th_deg,d,dz=0.0):
            a_=base+math.radians(th_deg); return h+Vector((d*math.cos(a_),d*math.sin(a_),dz))
        # framing 1 (0-1.45 s): tight on his face (he looks into the lens), small arc
        p1,_=onface(f,-8*sm(t/1.45) if t>0 else 0,0.80-0.02*sm(t/1.45),0.03); l1=h; f1=50
        # framing 2 (1.45-3.2): swing round to the phone side (his right ear), slow creep in
        u=sm((t-1.45)/0.55); cr=0.06*min(max((t-2.0)/1.2,0),1)
        p2=p1_end.lerp(onarc(-42,0.74-cr,-0.05),u); l2=h+Vector((0,0,-0.06*u)); f2=50
        # framing 3 (3.2-end): pull back through the bathroom wall, slide right to reveal the homeowner and dogs
        u3=sm((t-3.2)/0.75); cr3=min(max((t-3.95)/1.0,0),1.5)
        p3=Vector((1.22+0.05*cr3,-2.45-0.16*cr3,2.30+0.05*cr3)); l3=Vector((1.22,0.15,0.98)); f3=24
        if t<0:                                   # intro: slow creep round his face while he looks into the lens
            v=1-(-t)**1.4; p,l,fl=onface(f,12-12*v,0.98-0.18*v,0.03)[0],h,50
        elif t<1.45: p,l,fl=p1,l1,f1
        elif t<3.2: p,l,fl=p2,l2,f2
        else:
            p=p2.lerp(p3,u3); l=l2.lerp(l3,u3); fl=f2+(f3-f2)*u3
        rutil.look(cam,p,l); cam.data.lens=fl
        # cutaway: clip everything in front of the section plane y=-1.36 once the camera is behind it
        cam.data.clip_start=max(0.05,(-0.82-p.y)*0.985) if p.y<-0.86 else 0.05
        cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
        cam.data.keyframe_insert('lens',frame=f); cam.data.keyframe_insert('clip_start',frame=f)
    return cam

if __name__=="__main__":
    mode=sys.argv[1]; n=150+PRE
    ctx=build(n); cam=camera(ctx,n); s=ctx['scene']
    if mode=='check':
        for nm,arm,r,obs in (('tim',ctx['tim'],ctx['r_t'],[]),('home',ctx['home'],ctx['r_h'],[])):
            rep=mocap.check(arm,r,obstacles=obs,every=3,verbose=False); print("CHECK",nm,{k:(v[0],round(v[1],1),len(v[2])) for k,v in rep['self'].items()},'floor',len(rep['floor']),'joints',{k:len(v) for k,v in rep['joints'].items()},rep['slide_cm'])
            hp=r.hips; print("  hips x",hp[:,0].min().round(2),hp[:,0].max().round(2),"y",hp[:,1].min().round(2),hp[:,1].max().round(2))
        for darm,dm,d in ctx['dogs']: print("DOG",dog.check(darm,dm,1,n,contact=d.contact))
    elif mode=='stills':
        s.render.resolution_percentage=67
        for f in [int(x) for x in sys.argv[2].split(',')]:
            rutil.render(f"/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/s1_{f:03d}.png",f)
    elif mode=='render':
        a,b=int(sys.argv[2]),int(sys.argv[3]); s.frame_start=a; s.frame_end=b
        s.render.filepath=S+os.environ.get("S1OUT","render/preview/")+"s1_"; s.render.image_settings.file_format='PNG'
        # head position on screen for the IDIOT arrow
        from bpy_extras.object_utils import world_to_camera_view
        hb=[b_.name for b_ in ctx['tim'].data.bones if b_.name.endswith('Head')][0]; pts={}
        for f in range(a,b+1):
            s.frame_set(f); v=world_to_camera_view(s,cam,head_pos(ctx['tim'],hb)+Vector((0,0,0.12))); pts[f]=(v.x,v.y)
        json.dump(pts,open(S+os.environ.get("S1OUT","render/preview/")+"head_s1.json","w"))
        bpy.ops.render.render(animation=True)

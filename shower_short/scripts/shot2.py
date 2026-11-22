"""Shot 2 (B): dusk, the camera glides down over the trees of the neighbourhood to the house."""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector, Matrix
S="/home/user/My-videos/shower_short/"
sys.path.insert(0,S+"scripts")
import rutil, sets
FPS=30; F0=145
HOUSE_SINK=1.0     # the house sits 1 m lower: ground floor 0.37 m above the lawn, window sills 0.9 m      # global frame where this shot's move starts
PH=S+"tex/polyhaven/"
def tex_mat(name,base,scale):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,scale)
    nt.links.new(tc.outputs['Object'],mp.inputs[0])
    def img(suffix,cs):
        n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(PH+base+"_"+suffix+".jpg"); n.image.colorspace_settings.name=cs
        nt.links.new(mp.outputs[0],n.inputs[0]); return n
    nt.links.new(img('Diffuse','sRGB').outputs[0],b.inputs['Base Color']); nt.links.new(img('Rough','Non-Color').outputs[0],b.inputs['Roughness'])
    nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(img('nor_gl','Non-Color').outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
    return m
def plane(name,x0,x1,y0,y1,z,mat):
    bm=bmesh.new(); vs=[bm.verts.new(p) for p in ((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z))]; bm.faces.new(vs)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); return o
def warm_windows(root,strength=4.0,color=(1.0,0.72,0.38)):
    for o in sets.meshes(root):
        for i,m in enumerate(o.data.materials):
            if m and ('glass' in m.name.lower() or 'window' in m.name.lower()):
                e=bpy.data.materials.get('warm_window')
                if not e:
                    e=bpy.data.materials.new('warm_window'); e.use_nodes=True; b=e.node_tree.nodes['Principled BSDF']
                    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Emission Color'].default_value=(*color,1); b.inputs['Emission Strength'].default_value=strength
                o.data.materials[i]=e
def build(res=(340,604),samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=rutil.setup(res,samples); s.cycles.max_bounces=3; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=0.05
    # dusk sky (Poly Haven CC0)
    w=s.world.node_tree; bg=w.nodes['Background']; env=w.nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(PH+"kloppenheim_02_puresky.hdr")
    mix=w.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1; mix.inputs[2].default_value=(0.45,0.60,1.0,1)
    w.links.new(env.outputs[0],mix.inputs[1]); w.links.new(mix.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.7
    grass=tex_mat("grass","leafy_grass",0.5); asphalt=tex_mat("asphalt","aerial_asphalt_01",0.12)
    conc=bpy.data.materials.new("sidewalk"); conc.use_nodes=True; conc.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.42,0.42,0.40,1); conc.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.9
    plane("lawn",-120,120,-120,120,0,grass); plane("street",13.5,21.0,-120,120,0.008,asphalt)
    plane("walk",11.2,13.0,-120,120,0.004,conc); plane("path",6.9,11.2,-0.5,0.9,0.003,conc)
    house=sets.load_house(); warm_windows(house); house.location.z=-HOUSE_SINK
    hs=[house]
    for i,(y,tint) in enumerate(((-17.5,(0.9,0.75,0.6)),(18.0,(0.65,0.8,0.7)),(36.5,(0.9,0.85,0.8)),(-35.5,(0.7,0.7,0.9)))):
        h=sets.load_house(); h.location=(0.5*((i%2)*2-1),y,-HOUSE_SINK); warm_windows(h); hs.append(h)
        for o in sets.meshes(h):
            for k,m in enumerate(o.data.materials):
                if m and m.name!='warm_window' and 'siding' in o.name.lower():
                    c=m.copy(); b=c.node_tree.nodes.get('Principled BSDF')
                    if b and b.inputs['Base Color'].links:
                        src=b.inputs['Base Color'].links[0].from_socket; mx=c.node_tree.nodes.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1
                        c.node_tree.links.new(src,mx.inputs[1]); mx.inputs[2].default_value=(*[t*1.5 for t in tint],1); c.node_tree.links.new(mx.outputs[0],b.inputs['Base Color'])
                    o.data.materials[k]=c
    # porch light + glow from inside
    def pl(name,loc,e,col,size=0.1):
        d=bpy.data.lights.new(name,'POINT'); d.energy=e; d.color=col; d.shadow_soft_size=size; o=bpy.data.objects.new(name,d); s.collection.objects.link(o); o.location=loc; return o
    pl("porch",(5.2,1.8,3.75-HOUSE_SINK),160,(1.0,0.72,0.42)); pl("porch2",(5.2,-0.2,3.75-HOUSE_SINK),60,(1.0,0.72,0.42))
    for h in hs[1:]: pl("porch_n",(h.location.x+5.2,h.location.y+1.8,3.75-HOUSE_SINK),110,(1.0,0.75,0.5))
    # trees: pine patches (assets/nature/pine_forest) behind the houses and across the street
    bpy.ops.import_scene.gltf(filepath="/home/user/My-videos/assets/nature/pine_forest/source/pine.glb")
    pine=bpy.data.objects['pine1']
    for n in ('obj1','obj2'):
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
    mw=pine.matrix_world.copy(); pine.parent=None; pine.matrix_world=mw
    rng=np.random.RandomState(4); spots=[(-38,-30),(-38,22),(-40,70),(-38,-78),(50,-40),(50,12),(52,62),(50,-90),(-85,0),(95,10)]
    for i,(x,y) in enumerate(spots):
        o=pine if i==0 else pine.copy()
        if i: s.collection.objects.link(o)
        sc=rng.uniform(1.1,1.5); o.matrix_world=Matrix.Translation((x,y,0))@Matrix.Rotation(rng.rand()*6.28,4,'Z')@Matrix.Scale(sc,4)@Matrix.Translation(-mw.translation)@mw
    return dict(scene=s,house=house)
def camera(ctx,f_a,f_b):
    """glide down over the tree tops toward the lit house (crane-down, eased; keeps creeping in)"""
    s=ctx['scene']; cam=rutil.cam((60,-20,30),(4,0,3),30); cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36; cam.data.clip_end=2000
    T=2.5*FPS
    for f in range(f_a,f_b+1):
        u=min(max((f-F0)/T,-0.2),1.3); e=1-(1-min(max(u,0),1))**2.2 + 0.08*(u-min(max(u,0),1))
        p=Vector((62,-26,34)).lerp(Vector((24,-7.5,6.5)),e); l=Vector((8,-4,6)).lerp(Vector((4.5,0.6,3.2)),e)
        rutil.look(cam,p,l); cam.data.lens=24+8*e
        cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f); cam.data.keyframe_insert('lens',frame=f)
    return cam
if __name__=="__main__":
    mode=sys.argv[1]; ctx=build(); s=ctx['scene']; a,b=int(sys.argv[2]),int(sys.argv[3]); cam=camera(ctx,a,b)
    if mode=='stills':
        s.render.resolution_percentage=67
        for f in (a,(a+b)//2,b): rutil.render(f"/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/s2_{f:03d}.png",f)
    else:
        s.frame_start=a; s.frame_end=b; s.render.filepath=S+"render/preview/s2_"; s.render.image_settings.file_format='PNG'; bpy.ops.render.render(animation=True)

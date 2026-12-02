import math
import sys; sys.path.insert(0,'/tmp/claude-0/x/s'); sys.path.insert(0,'/home/user/My-videos/assets/characters/psx')
from common import *
import faces
k,char=sys.argv[sys.argv.index('--')+1:][:2]; views=sys.argv[sys.argv.index('--')+3:]
ms=load(k); sc=bpy.context.scene; flat(sc)
sc.display.shading.light='STUDIO'
faces.setup(ms,char)
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE': n.interpolation='Closest'
            if n.type=='BSDF_PRINCIPLED':
                n.inputs['Specular IOR Level'].default_value=0.0; n.inputs['Roughness'].default_value=1.0
c,h=head_center(ms)
od=f'/tmp/claude-0/x/sheet/{k}'; os.makedirs(od,exist_ok=True)
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.use_denoising=True; sc.cycles.use_denoising=False; sc.render.film_transparent=False
W=sc.world; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(0.18,0.19,0.21,1); W.node_tree.nodes['Background'].inputs[1].default_value=1.0
L=bpy.data.objects.new('L',bpy.data.lights.new('L','SUN')); sc.collection.objects.link(L); L.data.energy=2.5
L.rotation_euler=(math.radians(60),0,math.radians(-30)) if False else (1.0,0,-0.5)
sc.view_settings.view_transform='Standard'
for v in views:
    yw,pt,s=map(float,v.split(','))
    cam_at(c,h,yw,pt,360,s)
    for i,n in enumerate(faces.FACES):
        for o in ms: o['face']=i
        sc.render.filepath=f'{od}/{v}_{i}.png'; bpy.ops.render.render(write_still=True)

import bpy, sys, json, math
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); import rutil, sets
S="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rutil.setup((480,640),16); rutil.sun((50,0,30),3)
def light(loc, w=300):
    d=bpy.data.lights.new("pl",'POINT'); d.energy=w; d.shadow_soft_size=0.2
    o=bpy.data.objects.new("pl",d); bpy.context.scene.collection.objects.link(o); o.location=loc; return o
def shot(name, loc, tgt, lens=24, res=None, ortho=None):
    c=bpy.context.scene.camera
    if c is None: c=rutil.cam(loc,tgt,lens)
    c.data.lens=lens; c.data.clip_start=0.05; c.data.clip_end=500
    if ortho: c.data.type='ORTHO'; c.data.ortho_scale=ortho
    else: c.data.type='PERSP'
    rutil.look(c,loc,tgt)
    if res: bpy.context.scene.render.resolution_x,bpy.context.scene.render.resolution_y=res
    rutil.render(S+name+".png")

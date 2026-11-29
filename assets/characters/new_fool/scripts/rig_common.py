import bpy, math, mathutils
def setup_render(res=(720,1280), samples=48):
    sc=bpy.context.scene
    sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=True
    sc.cycles.device='CPU'
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage=100
    sc.render.use_motion_blur=False
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='None'
    w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.55,0.6,0.68,1); bg.inputs[1].default_value=0.6
    def light(name,loc,energy,size,color=(1,1,1)):
        l=bpy.data.lights.new(name,'AREA'); l.energy=energy; l.size=size; l.color=color
        o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=loc
        d=mathutils.Vector((0,0,1.4))-o.location; o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    light('key',(1.8,-2.6,2.6),330,2.5,(1,0.96,0.9))
    light('fill',(-2.4,-2.0,1.6),160,3.0,(0.9,0.95,1))
    light('rim',(0.4,2.8,2.4),400,1.5)
    light('rim2',(-1.5,2.4,1.5),200,1.5)
    # floor
    bpy.ops.mesh.primitive_plane_add(size=20); f=bpy.context.object; f.name='Floor'
    m=bpy.data.materials.new('floor'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.35,0.35,0.37,1)
    f.data.materials.append(m)
def camera(target, dist, yaw_deg, height, lens=50, name='Cam'):
    sc=bpy.context.scene
    c=bpy.data.cameras.new(name); c.lens=lens
    o=bpy.data.objects.new(name,c); sc.collection.objects.link(o)
    t=mathutils.Vector(target); a=math.radians(yaw_deg)
    o.location=t+mathutils.Vector((math.sin(a)*dist,-math.cos(a)*dist,height-t.z))
    o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler()
    sc.camera=o; return o

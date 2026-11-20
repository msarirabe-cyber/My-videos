"""1980s sci-fi show for the couple's TV: a model spaceship gliding past a planet over a starfield"""
import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from hj import *
cam=new_scene(res=(480,360),samples=10)
w=bpy.context.scene.world; nt=w.node_tree; bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord'); vo=nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=180
nt.links.new(tc.outputs['Generated'],vo.inputs['Vector'])
cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=0.0; cr.color_ramp.elements[0].color=(1,1,1,1)
cr.color_ramp.elements[1].position=0.04; cr.color_ramp.elements[1].color=(0,0,0.004,1)
nt.links.new(vo.outputs['Distance'],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=2
# planet
pm=bpy.data.materials.new('planet'); pm.use_nodes=True; n2=pm.node_tree; b=n2.nodes['Principled BSDF']
ns=n2.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=3; ns.inputs['Detail'].default_value=8
c2=n2.nodes.new('ShaderNodeValToRGB'); c2.color_ramp.elements[0].color=(0.6,0.25,0.1,1); c2.color_ramp.elements[1].color=(0.95,0.75,0.45,1)
n2.links.new(ns.outputs['Fac'],c2.inputs[0]); n2.links.new(c2.outputs[0],b.inputs['Base Color'])
bpy.ops.mesh.primitive_uv_sphere_add(radius=40,location=(30,120,-25),segments=64,ring_count=32); p=bpy.context.object; p.data.materials.append(pm); bpy.ops.object.shade_smooth()
light('SUN',(0,0,0),5,(1,0.95,0.85),rot=(math.radians(60),0,math.radians(-50)))
# spaceship (simple model)
hull=mat('hull',(0.7,0.72,0.75),0.35,0.8); dark=mat('hulld',(0.15,0.15,0.17),0.5,0.5)
eng=emit_mat('engine',(0.4,0.7,1.0),40)
ship=bpy.data.objects.new('ship',None); bpy.context.scene.collection.objects.link(ship)
parts=[cyl('body',(0,0,0),0.5,4,hull,rot=(0,math.pi/2,0),verts=16)]
bpy.ops.mesh.primitive_cone_add(radius1=0.5,depth=1.4,location=(2.7,0,0),rotation=(0,math.pi/2,0),vertices=16); c=bpy.context.object; c.data.materials.append(hull); parts.append(c)
for s in (-1,1):
    w_=box('wing',(-0.6,s*1.3,0),(1.8,2.0,0.08),dark); w_.rotation_euler.z=s*0.3; parts.append(w_)
    parts.append(cyl('pod',(-0.9,s*2.2,0),0.22,1.6,hull,rot=(0,math.pi/2,0),verts=12))
    parts.append(cyl('glow',(-1.72,s*2.2,0),0.16,0.05,eng,rot=(0,math.pi/2,0),verts=12))
parts.append(cyl('main_glow',(-2.02,0,0),0.4,0.05,eng,rot=(0,math.pi/2,0),verts=16))
for o in parts: o.parent=ship
for f in range(400,560):
    t=(f-400)/30
    ship.location=(-14+3.2*t,18-1.2*t,1.0+0.3*math.sin(t)); ship.rotation_euler=(0.25+0.05*math.sin(t*0.7),0.05,0.18)
    ship.keyframe_insert('location',frame=f); ship.keyframe_insert('rotation_euler',frame=f)
    cam.location=(0,-6,2); aim_at(cam,(ship.location.x*0.6,ship.location.y*0.6,0.5)); cam.data.lens=35
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
sc=bpy.context.scene; sc.frame_start=440; sc.frame_end=545
sc.render.filepath=ROOT+'/work/feeds/scifi/'
bpy.ops.render.render(animation=True)

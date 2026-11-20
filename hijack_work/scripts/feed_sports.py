"""1987 sports broadcast for the dad's TV: players running on a field (Mr Man copies, mocap run)"""
import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from hj import *
cam=new_scene(res=(480,360),samples=10)
w=bpy.context.scene.world.node_tree.nodes['Background']; w.inputs[0].default_value=(0.05,0.07,0.12,1)
# field with mowing stripes + white lines
m=bpy.data.materials.new('field'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
tc=nt.nodes.new('ShaderNodeTexCoord'); wv=nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=0.04
wv.wave_profile='SAW'; nt.links.new(tc.outputs['Object'],wv.inputs['Vector'])
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(0.06,0.25,0.05,1); mx.inputs[7].default_value=(0.09,0.33,0.07,1)
gt=nt.nodes.new('ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value=0.5
nt.links.new(wv.outputs['Fac'],gt.inputs[0]); nt.links.new(gt.outputs[0],mx.inputs[0]); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
box('field',(0,0,-0.05),(120,70,0.1),m)
line=mat('line',(0.9,0.9,0.9),0.6)
for x in range(-50,51,10): box('yard',(x,0,0.002),(0.15,60,0.004),line)
box('side1',(0,30,0.002),(100,0.15,0.004),line); box('side2',(0,-30,0.002),(100,0.15,0.004),line)
# stands: dark sloped block with a noisy "crowd" texture (no people modelled)
cm=bpy.data.materials.new('crowd'); cm.use_nodes=True; n2=cm.node_tree; b2=n2.nodes['Principled BSDF']
ns=n2.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=60
cr=n2.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(0.05,0.05,0.08,1); cr.color_ramp.elements[1].color=(0.6,0.5,0.4,1)
n2.links.new(ns.outputs['Fac'],cr.inputs[0]); n2.links.new(cr.outputs[0],b2.inputs['Base Color'])
st=box('stands',(0,42,6),(140,14,14),cm); st.rotation_euler.x=math.radians(-35)
light('SUN',(0,0,10),4,(1,0.97,0.9),rot=(math.radians(40),0,math.radians(20)))
for i,(v,x,y,h) in enumerate((('son',-4,2,0),('dad',-1,-3,10),('young',2,4,-8),('fbi1',-7,-1,5),('gov',5,0,-3))):
    seq=mocap.Sequence(); seq.add('run',start=0.2*i,end=4.4)
    r,a,ms,res,_=actor(v,(x,y),90+h,seq)
bpy.context.view_layer.update()
# broadcast camera: high side angle, panning with the play
for f in range(1,121):
    t=(f-1)/30
    cam.location=(-10+t*3.2,-26,9); aim_at(cam,(-2+t*3.4,1,0.8)); cam.data.lens=50
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
bpy.context.scene.frame_start=1; bpy.context.scene.frame_end=120
bpy.context.scene.render.filepath=ROOT+'/work/feeds/sports/'
bpy.ops.render.render(animation=True)

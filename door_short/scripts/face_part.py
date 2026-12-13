# ---------------- face (ARKit blendshapes)
faces=[o for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys]
REACT=HIT+5
def setk(name,f,v):
    for o in faces:
        kb=o.data.shape_keys.key_blocks.get(name)
        if kb: kb.value=v; kb.keyframe_insert('value',frame=f)
shock={'browInnerUp':0.65,'browOuterUpLeft':0.55,'browOuterUpRight':0.55,'eyeWideLeft':0.45,'eyeWideRight':0.45,'jawOpen':0.3,'mouthFunnel':0.15,'mouthStretchLeft':0.15,'mouthStretchRight':0.15}
for n,v in shock.items():
    setk(n,1,0); setk(n,REACT,0); setk(n,REACT+6,v); setk(n,REACT+30,v*0.9); setk(n,F1,v*0.75)
for n in ('eyeBlinkLeft','eyeBlinkRight'):
    setk(n,1,0)
    for bf in (18,HIT-2):
        setk(n,bf,0); setk(n,bf+2,1); setk(n,bf+4,0)
    setk(n,REACT,0)
# look-at: eyes toward hand/door handled by head mocap; fine
for o in faces:
    if o.data.shape_keys.animation_data:
        for fc in o.data.shape_keys.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation='BEZIER'
# ---------------- light/world
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; sky=w.node_tree.nodes.new('ShaderNodeTexSky'); sky.sky_type='NISHITA'; sky.sun_elevation=math.radians(40); sky.sun_rotation=math.radians(200)
w.node_tree.links.new(sky.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=0.12
sun=bpy.data.lights.new('sun','SUN'); sun.energy=2.2; sun.angle=math.radians(2); so=bpy.data.objects.new('sun',sun); sc.collection.objects.link(so)
so.rotation_euler=(math.radians(50),0,math.radians(-140))
rim=bpy.data.lights.new('rim','AREA'); rim.energy=250; rim.size=2; ro=bpy.data.objects.new('rim',rim); sc.collection.objects.link(ro)
ro.location=(1.5,1.8,2.6); ro.rotation_euler=Euler((math.radians(-55),0,math.radians(145)))

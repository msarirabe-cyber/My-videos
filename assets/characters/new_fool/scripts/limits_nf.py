"""Limit Rotation constraints (CLAUDE.md 10.2) for the MPFB 'mixamo' rig of the New Fool.
Axes measured from CMU walk/idle on this rig: knees and elbows bend about local -X.
Rest pose: knees 6 deg bent, elbows 46 deg bent (MakeHuman A-pose), so 'straight' is at +6 / +46 deg X."""
import bpy, math
R=math.radians
LIMITS={
 # bone: (xmin,xmax, ymin,ymax, zmin,zmax) in degrees, local space, relative to rest
 'LeftLeg':(-134,10,-15,15,-15,15),'RightLeg':(-134,10,-15,15,-15,15),         # knee: 0-140 flex, max 5 past straight
 'LeftForeArm':(-99,50,-85,85,-20,20),'RightForeArm':(-99,50,-85,85,-20,20),  # elbow: 0-145 flex, max 5 past straight, twist 85
 'LeftHand':(-80,70,-60,60,-30,30),'RightHand':(-80,70,-60,60,-30,30),
 'Neck':(-45,45,-80,80,-45,45),'Head':(-45,45,-80,80,-45,45),
 'Spine':(-40,25,-40,40,-30,30),'Spine1':(-40,25,-40,40,-30,30),'Spine2':(-40,25,-40,40,-30,30),
}
def add(arm, prefix='mixamorig:'):
    for b,(x0,x1,y0,y1,z0,z1) in LIMITS.items():
        pb=arm.pose.bones.get(prefix+b)
        if not pb: continue
        for c in [c for c in pb.constraints if c.type=='LIMIT_ROTATION']: pb.constraints.remove(c)
        c=pb.constraints.new('LIMIT_ROTATION'); c.name='human_limits'; c.owner_space='LOCAL'
        c.use_limit_x=c.use_limit_y=c.use_limit_z=True
        c.min_x,c.max_x,c.min_y,c.max_y,c.min_z,c.max_z=map(R,(x0,x1,y0,y1,z0,z1))
        c.euler_order='XYZ'

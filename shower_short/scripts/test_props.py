import bpy, sys, math
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import rutil, cast, props
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
bpy.ops.wm.read_factory_settings(use_empty=True)
rutil.setup((960,640),32); rutil.sun((55,0,25),3); g=rutil.ground(10,(0.45,0.36,0.28))
p1=props.phone("PhoneFeed",screen='feed'); p1.location=(-0.42,0,0.06); p1.rotation_euler=(math.radians(-25),0,0.15)
p2=props.phone("PhoneDial",screen='dial'); p2.location=(-0.33,0,0.06); p2.rotation_euler=(math.radians(-25),0,-0.1)
p3=props.phone("PhoneCall",(0.75,0.75,0.78),screen='call'); p3.location=(-0.24,0.0,0.06); p3.rotation_euler=(math.radians(-25),0,-0.2)
bag=props.messenger_bag(); bag.location=(0.32,0.25,0.29); bag.rotation_euler=(0,0,-0.3)
hc=props.handcuffs(); hc.location=(-0.3,-0.2,0.012); hc.rotation_euler=(math.pi/2,0,0.3)
lp=props.laptop(); lp.location=(-0.02,0.12,0); lp.rotation_euler=(0,0,0.25)
jb=props.jewelry_box(); jb.location=(0.02,-0.2,0); jb.rotation_euler=(0,0,-0.2)
tb=props.thought_bubble(radius=0.14); tb.location=(-0.35,0.35,0.42)
gun=props.pistol(); gun.location=(-0.35,0.31,0.42); gun.rotation_euler=(0,0,math.pi/2)
rutil.cam((0.0,-1.15,0.62),(0,0.03,0.14),38); rutil.render("/home/user/My-videos/shower_short/stills/props.png")

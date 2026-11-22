import sys; sys.argv=['film.py','T2','none']
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import film, bpy, rutil
ctx=film.take_T2(*film.TAKES['T2']); s=ctx['scene']; tim=ctx['chars'][0][1]
for f in (210,232,250,262,300,315,330,345):
    s.frame_set(f); print("TIM",f,[round(x,2) for x in film.bone_world(tim,'Hips')],[round(x,2) for x in film.bone_world(tim,'LeftFoot')],[round(x,2) for x in film.bone_world(tim,'RightHand')])
# side view helper camera to see the action
c=rutil.cam((3.5,-8.5,1.4),(-0.2,-5.0,1.0),28,"dbg"); s.camera=c; s.render.resolution_x=340; s.render.resolution_y=604
s.camera=ctx["cam"]
for f in (200,225,240,255,275,300,320,340): rutil.render(film.SCR+f"dbgT2_{f}.png",f)

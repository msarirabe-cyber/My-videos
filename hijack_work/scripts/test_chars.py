import bpy,sys,time
sys.path.insert(0,'/home/user/My-videos/mocap'); sys.path.insert(0,'/home/user/My-videos/mocap/examples')
import scene_utils as su
su.clear()
cam=su.stage(res=(720,640),samples=16)
r1,a1,m1=su.import_character('hijack_short/cool_man/scene.gltf',1.8,at=(-0.6,0,0))
r2,a2,m2=su.import_character('hijack_short/mr_man_walking/scene.gltf',1.8,at=(0.6,0,0))
su.aim(cam,(0,0,1.0),5.5,0,5,40)
eng=sys.argv[-1]
bpy.context.scene.render.engine=eng
t=time.time()
bpy.context.scene.render.filepath=f'/tmp/claude-0/-home-user-My-videos/717fa1f8-9a83-51f2-adb9-788ae5b3ed10/scratchpad/chars_{eng}.png'
bpy.ops.render.render(write_still=True)
print('TIME',eng,time.time()-t)
su.aim(cam,(-0.6,0,1.65),0.9,0,0,50)
bpy.context.scene.render.filepath=f'/tmp/claude-0/-home-user-My-videos/717fa1f8-9a83-51f2-adb9-788ae5b3ed10/scratchpad/coolhead.png'
bpy.ops.render.render(write_still=True)

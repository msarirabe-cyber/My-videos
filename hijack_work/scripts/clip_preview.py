import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from hj import *
OUT='/tmp/claude-0/-home-user-My-videos/717fa1f8-9a83-51f2-adb9-788ae5b3ed10/scratchpad/clips'
clips=[c.split(':') for c in sys.argv[sys.argv.index('--')+1:]]
cam=new_scene(res=(200,300),samples=6)
bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value=(0.5,0.5,0.55,1)
light('SUN',(0,0,5),3,rot=(0.7,0.2,0.4))
box('fl',(0,0,-0.05),(20,20,0.1),mat('fl',(0.3,0.3,0.3)))
r,a,ms=import_mrman('dad')
for cc in clips:
    c=cc[0]; s0=float(cc[1]) if len(cc)>1 else 0; s1=float(cc[2]) if len(cc)>2 else None
    seq=mocap.Sequence(); seq.add(c,start=s0,end=s1)
    res=mocap.apply(a,seq,start_frame=1,at=(0,0),heading=0)
    n=res.frames[1]
    for k in range(8):
        f=1+int(k*(n-1)/7)
        bpy.context.scene.frame_set(f)
        hp=a.matrix_world@a.pose.bones[[b.name for b in a.pose.bones if 'Hips' in b.name][0]].head
        cam.location=(hp.x+2.2,hp.y-3.2,1.3); cam.data.lens=35; aim_at(cam,(hp.x,hp.y,0.9))
        bpy.context.scene.render.filepath=f'{OUT}/{c}_{k}.png'
        bpy.ops.render.render(write_still=True)
    print('CLIP',c,n/30)

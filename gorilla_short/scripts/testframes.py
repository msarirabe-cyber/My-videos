"""quick look renders (low samples) of given frames from fixed angles around each character.  python testframes.py -- OUT f1,f2,...  [who=jake|gorilla|both]"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g_scene as GS, sg_set as SG
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; FR = [int(x) for x in a[1].split(',')]; WHO = a[2] if len(a) > 2 else 'both'
os.makedirs(OUT, exist_ok=True)
S = GS.build(360, 640, int(os.environ.get('SAMP', 8)), light=os.environ.get('LIGHT', '1') == '1')
sc, cam = S['sc'], S['cam']
for f in FR:
    sc.frame_set(f)
    for who, arm, hb, side in (('jake', S['arm'], 'CC_Base_Hip', Vector((2.6, -2.6, 0.5))), ('gorilla', S['gorilla'], 'mixamorig:Hips', Vector((2.8, 2.8, 0.5)))):
        if WHO not in ('both', who): continue
        h = arm.matrix_world @ arm.pose.bones[hb].head
        for tag, off in (('a', side), ('b', Vector((-side.x, side.y, side.z)))):
            SG.aim(cam, h + off, h + Vector((0, 0, -0.15)), 30); sc.render.filepath = f'{OUT}/{who}_f{f:03d}_{tag}.png'
            bpy.ops.render.render(write_still=True)
sys.stdout.flush(); os._exit(0)

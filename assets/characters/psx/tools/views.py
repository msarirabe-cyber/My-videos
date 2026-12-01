# usage: views.py -- char outdir size yaw,pitch,scale [...]
import sys; sys.path.insert(0,'/tmp/claude-0/x/s')
from common import *
a=sys.argv[sys.argv.index('--')+1:]; k,od,size=a[0],a[1],int(a[2]); os.makedirs(od,exist_ok=True)
views=[tuple(map(float,v.split(","))) for v in a[3:] if not v.startswith("--")]
ms=load(k); sc=bpy.context.scene
for o in sc.objects:
    if o.type=='ARMATURE': pass
c,h=head_center(ms); flat(sc)
for yw,pt,s in views:
    cam_at(c,h,yw,pt,size,s); sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_depth='8'; sc.render.image_settings.color_mode='RGB'; sc.render.film_transparent=False
    sc.render.filepath=f'{od}/col_{yw:g}_{pt:g}_{s:g}.png'; bpy.ops.render.render(write_still=True)
if "--nouv" not in sys.argv:
    uv_mats(ms)
    for yw,pt,s in views:
        cam_at(c,h,yw,pt,size,s); render_uv(f'{od}/uv_{yw:g}_{pt:g}_{s:g}.png')

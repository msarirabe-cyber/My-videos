"""visual frame-by-frame check: every frame of a scene, workbench, camera following him (2 angles alternating sheets)
usage: python render_check.py <scene> <first> <last> <outdir> [angle]"""
import bpy, sys, os, math, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import motion
name, a, b, OUT = sys.argv[-5], int(sys.argv[-4]), int(sys.argv[-3]), sys.argv[-2]
angle = float(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
S = motion.SCENES[name](samples=1, res=(240, 426))
scn = bpy.context.scene
b = min(b, S['frames'][1])
for o in bpy.data.objects:   # rain / light beams hide what we are checking
    if o.name.startswith(('Rain', 'LampBeam', 'Laser')): o.hide_render = True
scn.render.engine = 'BLENDER_WORKBENCH'; scn.render.resolution_x, scn.render.resolution_y = 240, 426
scn.display.shading.light = 'STUDIO'; scn.display.shading.color_type = 'MATERIAL'
scn.display.shading.show_shadows = False
scn.render.use_stamp = True; scn.render.use_stamp_frame = True; scn.render.stamp_font_size = 14
for k in ('date', 'time', 'render_time', 'filename', 'camera', 'lens', 'scene', 'memory', 'hostname', 'marker', 'frame_range', 'sequencer_strip', 'note'):
    if hasattr(scn.render, 'use_stamp_' + k): setattr(scn.render, 'use_stamp_' + k, False)
scn.view_settings.view_transform = 'Standard'
arm = S['chars'][0][1]
cam = S['d']['cam']; cam.data.lens = 20
for f in range(1, b + 1):
    scn.frame_set(f)
    if f < a: continue
    h = hips_pos(arm); y = math.radians(angle + (180 if (f // 15) % 2 else 0))
    hb = [x for x in arm.pose.bones if re.fullmatch(r'(mixamorig:)?Head(_\d+)?', x.name)][0]
    hd = arm.matrix_world @ hb.head
    bed = name.startswith(('bed', 'wake', 'alarm'))
    tgt = (h * 0.4 + hd * 0.6) if bed else h + Vector((0, 0, 0.1))
    dist = 1.5 if bed else 1.9
    pos = (tgt.x + dist * math.sin(y), tgt.y - dist * math.cos(y), tgt.z + (0.9 if bed else 0.45))
    for o in bpy.data.objects:
        if name.startswith('mirror') and o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith(('Mirror', 'Glass')):
            o.hide_render = True
    if name.startswith('mirror'):    # small room: camera inside, mirror side / door side alternating
        pos = (h.x - 0.25, 2.3, 1.55) if (f // 15) % 2 == 0 else (h.x + 0.55, 4.7, 1.75)
        tgt = h + Vector((0, 0, 0.35))
    look(cam, pos, tgt)
    render_still(f'{OUT}/{name}_{f:04d}.png')

import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath='/mnt/project-files/gorilla_burp_short/build/final_scene.blend')
sc = bpy.context.scene; cam = sc.camera; tgt = bpy.data.objects['CamTarget']
J = [o for o in bpy.data.objects if o.type == 'ARMATURE' and 'CC_Base_Head' in o.pose.bones][0]
ph = [o for o in bpy.data.objects if o.constraints and any(c.type == 'CHILD_OF' for c in o.constraints)][0]
scr = [o for o in bpy.data.objects if o.parent == ph and o.type == 'MESH'] 
fr = lambda t: round(t * 24) + 1
def hd(f): sc.frame_set(f); return J.matrix_world @ J.pose.bones['CC_Base_Head'].head
def stats(f0, f1):
    prev = None; out = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); m = cam.matrix_world.to_3x3(); fw = -(m.col[2]).normalized(); up = m.col[1].normalized()
        if prev: out.append((f, round(math.degrees(fw.angle(prev[0])), 1), round(math.degrees(up.angle(prev[1])), 1)))
        prev = (fw, up)
    return out
print('BEFORE', [s for s in stats(70, 130) if s[1] > 6 or s[2] > 8])
def setkey(ob, f, val):
    fcs = [fc for fc in ob.animation_data.action.fcurves if fc.data_path == 'location']
    saved = {}
    for fc in fcs:
        for kp in fc.keyframe_points:
            if abs(kp.co.x - f) > 0.01: saved[(fc.array_index, kp.co.x)] = (kp.handle_left.copy(), kp.handle_right.copy(), kp.handle_left_type, kp.handle_right_type)
    for i, fc in enumerate(fcs):
        fc.keyframe_points.insert(f, val[fc.array_index], options={'NEEDED'} - {'NEEDED'})
    for fc in fcs:
        for kp in fc.keyframe_points:
            k = (fc.array_index, kp.co.x)
            if k in saved:
                kp.handle_left_type = kp.handle_right_type = 'FREE'
                kp.handle_left, kp.handle_right = saved[k][0], saved[k][1]
        fc.update()
sc.frame_set(fr(4.45)); p7 = ph.matrix_world.translation.copy(); hh = hd(fr(4.45))
bk = hh - p7; bk.z = 0; bk.normalize(); rt = Vector((bk.y, -bk.x, 0))
f = fr(3.85); h = hd(f)
cp = h - bk * 0.15 - rt * 1.25 + Vector((0, 0, 0.05)); cp.x = min(cp.x, 0.72)
tp = h + Vector((0, 0, -0.35)) - bk * 0.15
setkey(cam, f, cp); setkey(tgt, f, tp)
print('KEY', f, tuple(round(v, 2) for v in cp))
# screen approach: come in higher over the top edge, clear of his hand
f = fr(5.1); sc.frame_set(f)
s = [o for o in bpy.data.objects if o.name.lower().startswith('phonescreen') or o.name.lower().startswith('screen')]
print('SCREENOBJ', [o.name for o in s][:3])
if s and False:
    so = s[0]; sc.frame_set(f); c0 = so.matrix_world.translation.copy()
    n = (ph.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(); u = (ph.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    setkey(cam, f, c0 + n * 0.45 + u * 0.24); setkey(tgt, f, c0)
print('AFTER', [s for s in stats(70, 130) if s[1] > 6 or s[2] > 8])
bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/final_scene_fix2.blend')

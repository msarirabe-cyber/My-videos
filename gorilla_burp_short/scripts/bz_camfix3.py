"""Camera off the phone screen (6.8-7.7 s): leaves sideways past his left cheek, then round in front of him as he
crouches with the phone to the ground. Keeps every other key's handles as they were."""
import bpy, sys, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/mnt/project-files/gorilla_burp_short/build/final_scene.blend')
sc = bpy.context.scene; cam = sc.camera; tgt = bpy.data.objects['CamTarget']
J = [o for o in bpy.data.objects if o.type == 'ARMATURE' and 'CC_Base_Head' in o.pose.bones][0]
anc = bpy.data.objects['ScreenCamAnchor']; scr = bpy.data.objects['PhoneScreen']
def bone(f, b): sc.frame_set(f); return J.matrix_world @ J.pose.bones[b].head
def stats(f0, f1):
    prev = None; out = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); m = cam.matrix_world.to_3x3(); fw = -(m.col[2]).normalized(); up = m.col[1].normalized()
        if prev: out.append((f, round(math.degrees(fw.angle(prev[0])), 1), round(math.degrees(up.angle(prev[1])), 1)))
        prev = (fw, up)
    return out
fcs = lambda ob: [fc for fc in ob.animation_data.action.fcurves if fc.data_path == 'location']
saved = {(id(fc), kp.co.x): (kp.handle_left.copy(), kp.handle_right.copy()) for ob in (cam, tgt) for fc in fcs(ob) for kp in fc.keyframe_points}
for ob in (cam, tgt):
    for fc in fcs(ob):
        while any(abs(kp.co.x - 174) < 0.01 for kp in fc.keyframe_points):
            fc.keyframe_points.remove([kp for kp in fc.keyframe_points if abs(kp.co.x - 174) < 0.01][0])
def ins(ob, f, v):
    for fc in fcs(ob): fc.keyframe_points.insert(f, v[fc.array_index])
def apos(f):
    sc.frame_set(f); return anc.matrix_world.translation.copy(), scr.matrix_world.translation.copy()
for f in (164, 168, 170):
    a, s_ = apos(f); ins(cam, f, a); ins(tgt, f, a + (s_ - a).normalized() * 1.0)
ins(cam, 172, Vector((-1.55, 5.0, 1.55))); c172 = Vector((-1.55, 5.0, 1.55)); p172 = apos(172)[1]; ins(tgt, 172, p172 + (p172 - c172).normalized() * 0.4)
ins(cam, 178, Vector((-1.75, 5.7, 1.2))); ins(tgt, 178, bone(178, 'CC_Base_Head'))
ins(cam, 186, Vector((-1.45, 6.0, 0.9))); ins(tgt, 186, bone(186, 'CC_Base_Head') + Vector((0, 0, -0.1)))
for ob in (cam, tgt):
    for fc in fcs(ob):
        for kp in fc.keyframe_points:
            k = (id(fc), kp.co.x)
            if k in saved and not (150 < kp.co.x < 240): kp.handle_left_type = kp.handle_right_type = 'FREE'; kp.handle_left, kp.handle_right = saved[k]
        fc.update()
fc = [fc for fc in cam.animation_data.action.fcurves if 'influence' in fc.data_path][0]
while any(kp.co.x > 160 for kp in fc.keyframe_points):
    fc.keyframe_points.remove([kp for kp in fc.keyframe_points if kp.co.x > 160][0])
fc.keyframe_points.insert(158, 1.0); fc.keyframe_points.insert(170, 0.0); fc.update()
print('STATS', [s for s in stats(160, 200) if s[1] > 6 or s[2] > 6])
bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/final_scene_fix3.blend')

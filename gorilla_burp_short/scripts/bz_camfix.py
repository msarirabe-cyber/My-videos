import bpy, sys, math
from mathutils import Vector
MODE = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath='/mnt/project-files/gorilla_burp_short/build/final_scene.blend')
sc = bpy.context.scene; cam = bpy.data.objects['Camera'] if 'Camera' in bpy.data.objects else sc.camera
tgt = bpy.data.objects['CamTarget']
def stats(a, b):
    prev = None; out = []
    for f in range(a, b + 1):
        sc.frame_set(f); m = cam.matrix_world.to_3x3()
        fw = -(m.col[2]).normalized(); up = m.col[1].normalized()
        if prev:
            out.append((f, round(math.degrees(fw.angle(prev[0])), 1), round(math.degrees(up.angle(prev[1])), 1), round(math.degrees(math.asin(max(-1,min(1,-fw.z)))), 0)))
        prev = (fw, up)
    return out
if MODE in ('check', 'fix'):
    for r in stats(1, 40): print(r)
if MODE == 'fix':
    J = [o for o in bpy.data.objects if o.type == 'ARMATURE' and 'CC_Base_Head' in o.pose.bones][0]
    sc.frame_set(18); h2 = J.matrix_world @ J.pose.bones['CC_Base_Head'].head
    newp = {'cam': h2 + Vector((-1.15, -0.55, 1.65)), 'tgt': h2 + Vector((0.15, -0.45, 0.0))}
    for ob, key in ((cam, 'cam'), (tgt, 'tgt')):
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path != 'location': continue
            for kp in fc.keyframe_points:
                if abs(kp.co.x - 18) < 0.01:
                    d = newp[key][fc.array_index] - kp.co.y
                    kp.co.y += d; kp.handle_left.y += d; kp.handle_right.y += d
            fc.update()
    G = Vector((-0.9, -8.0, 0.7))
    def hd(f):
        sc.frame_set(f); return J.matrix_world @ J.pose.bones['CC_Base_Head'].head
    for ob in (cam, tgt):
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path == 'location':
                for kp in list(fc.keyframe_points):
                    if abs(kp.co.x - 28) < 0.01: fc.keyframe_points.remove(kp)
    h = hd(23); P = {23: (h + Vector((-1.0, 0.35, 1.3)), h + Vector((0.0, -0.2, 0.0)))}
    h = hd(33); P[33] = (h + Vector((-0.25, 1.35, 0.85)), h.lerp(G, 0.12))
    for f, (cp, tp) in P.items():
        cam.location = cp; cam.keyframe_insert('location', frame=f)
        tgt.location = tp; tgt.keyframe_insert('location', frame=f)
    print('AFTER')
    for r in stats(1, 40): print(r)
    bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/final_scene_fix.blend')

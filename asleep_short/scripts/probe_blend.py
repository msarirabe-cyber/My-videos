import bpy, sys
blend = sys.argv[-2]; q = sys.argv[-1]      # q: "actorprefix:bone:t;..."
bpy.ops.wm.open_mainfile(filepath=blend)
scn = bpy.context.scene
arms = {o.name: o for o in bpy.data.objects if o.type == 'ARMATURE'}
for item in q.split(';'):
    who, bone, t = item.split(':')
    f = int(round(float(t) * 30)) + 1; scn.frame_set(f)
    for an, a in arms.items():
        top = a
        while top.parent: top = top.parent
        if not top.name.startswith(who): continue
        for b in a.pose.bones:
            if b.name.split(':')[-1].rsplit('_', 1)[0] == bone or b.name.split(':')[-1] == bone:
                p = a.matrix_world @ b.head
                print('POS', who, an, bone, t, tuple(round(v, 2) for v in p))

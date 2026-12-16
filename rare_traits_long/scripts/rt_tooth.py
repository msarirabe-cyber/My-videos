"""rare_traits_long - "born without a wisdom tooth": Jake's rearmost lower molar on his left side is taken out of the
teeth mesh (the 32 teeth are separate islands in CC_Base_Teeth), and his jaw opens wide for the close-up."""
import bpy, bmesh, math
from mathutils import Vector
B = 'CC_Base_'


def _islands(bm):
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            a = st.pop(); comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        out.append(comp)
    return out


def pull_molar(ms, side=1, rank=1):
    """remove a lower tooth on one side (+1 = his left, +x): rank 0 is the rearmost, rank 1 the one in front of it, which
    leaves a clear gap with a tooth on each side. Lower teeth are the ones weighted to the lower-teeth bone
    (CC_Base_Teeth02, which rides on the jaw)."""
    t = next(o for o in ms if o.name.startswith(B + 'Teeth'))
    gi = t.vertex_groups[B + 'Teeth02'].index
    bm = bmesh.new(); bm.from_mesh(t.data); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.active
    cand = []
    for comp in _islands(bm):
        if len(comp) > 300: continue                          # the two gums
        low = sum(v[dl].get(gi, 0.0) for v in comp) / len(comp) > 0.5
        c = sum((v.co for v in comp), Vector()) / len(comp)
        cw = t.matrix_world @ c
        if not low or cw.x * side <= 0: continue
        cand.append((cw.y, comp, cw))
    cand.sort(key=lambda c: -c[0]); best = cand[min(rank, len(cand) - 1)]
    print('TEETH on side', [tuple(round(x, 3) for x in c[2]) for c in cand], flush=True)
    t['gap_rest'] = list(sum((v.co for v in best[1]), Vector()) / len(best[1]))
    bmesh.ops.delete(bm, geom=best[1], context='VERTS')
    bm.to_mesh(t.data); bm.free(); t.data.update()
    print('TOOTH removed at', tuple(round(x, 3) for x in best[2]), flush=True)
    return best[2]


def open_wide(ms, frame, jaw_deg=None, arm=None, amount=0.55):
    import om_tongue
    jaw_deg = om_tongue.JAW_DEG if jaw_deg is None else jaw_deg
    body = next(o for o in ms if o.name.startswith(B + 'Body'))
    arm = arm or body.find_armature()
    jb = arm.pose.bones[B + 'JawRoot']; jb.rotation_mode = 'XYZ'
    jb.rotation_euler = (0, 0, math.radians(jaw_deg)); jb.keyframe_insert('rotation_euler', frame=frame)
    kb = body.data.shape_keys.key_blocks
    kb['Mouth_Open'].value = amount; kb['Mouth_Open'].keyframe_insert('value', frame=frame)


def posed(arm, bone, rest_world):
    """where a rest-pose world point rides to with a bone's current pose"""
    pb = arm.pose.bones[bone]; A = arm.matrix_world
    return A @ (pb.matrix @ pb.bone.matrix_local.inverted()) @ (A.inverted() @ rest_world)


def mouth_point(ms):
    """the middle of the open mouth (between the posed upper and lower front teeth), world space"""
    t = next(o for o in ms if o.name.startswith(B + 'Teeth'))
    dg = bpy.context.evaluated_depsgraph_get(); e = t.evaluated_get(dg); me = e.to_mesh()
    P = [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
    yf = min(p.y for p in P)
    front = [p for p in P if p.y < yf + 0.03]
    return sum(front, Vector()) / len(front)


def gap_view(ms):
    """posed points for framing the gap: (gap, front of the lower arch, upper front teeth), from the evaluated teeth mesh.
    The gap is the middle of the two lower teeth that stood either side of the one pull_molar took out."""
    t = next(o for o in ms if o.name.startswith(B + 'Teeth'))
    gi = t.vertex_groups[B + 'Teeth02'].index
    removed = t['gap_rest']
    me0 = t.data
    bm = bmesh.new(); bm.from_mesh(me0); bm.verts.ensure_lookup_table(); dl = bm.verts.layers.deform.active
    isl = []
    for comp in _islands(bm):
        if len(comp) > 300: continue
        low = sum(v[dl].get(gi, 0.0) for v in comp) / len(comp) > 0.5
        c = sum((v.co for v in comp), Vector()) / len(comp)
        isl.append((low, c, [v.index for v in comp]))
    bm.free()
    sc = bpy.context.scene; sc.frame_set(sc.frame_current); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = t.evaluated_get(dg); me = e.to_mesh()
    P = [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
    R = Vector(removed)
    lows = [i for i in isl if i[0]]
    near = sorted(lows, key=lambda i: (i[1] - R).length)[:2]
    cen = lambda idx: sum((P[k] for k in idx), Vector()) / len(idx)
    gap = (cen(near[0][2]) + cen(near[1][2])) / 2
    front_low = cen([k for i in sorted(lows, key=lambda i: i[1].y)[:4] for k in i[2]])   # the 4 lowest-y = front teeth
    ups = [i for i in isl if not i[0]]
    front_up = cen([k for i in sorted(ups, key=lambda i: i[1].y)[:4] for k in i[2]])
    return gap, front_low, front_up

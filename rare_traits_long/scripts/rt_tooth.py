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


def pull_molar(ms, side=1):
    """remove the rearmost lower tooth on one side (+1 = his left, +x). Lower teeth are the ones weighted to the
    lower-teeth bone (CC_Base_Teeth02, which rides on the jaw)."""
    t = next(o for o in ms if o.name.startswith(B + 'Teeth'))
    gi = t.vertex_groups[B + 'Teeth02'].index
    bm = bmesh.new(); bm.from_mesh(t.data); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.active
    best = None
    for comp in _islands(bm):
        if len(comp) > 300: continue                          # the two gums
        low = sum(v[dl].get(gi, 0.0) for v in comp) / len(comp) > 0.5
        c = sum((v.co for v in comp), Vector()) / len(comp)
        cw = t.matrix_world @ c
        if not low or cw.x * side <= 0: continue
        if best is None or cw.y > best[0]: best = (cw.y, comp, cw)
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

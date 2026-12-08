"""crush_short - shared scene code (Blender 4.2 bpy).  Bar booth, bearded man (psx_walk_cycle_man, mocap, approved faces),
plus-size PSX woman (hand-posed seated, owner's expression sheet).  Reuses snakebite_short/scripts (sb, ps1, iq30_build)."""
import sys, os
CS_DIR = os.path.dirname(os.path.abspath(__file__)); HERE = CS_DIR; VID0 = os.path.abspath(os.path.join(CS_DIR, '..')); REPO = os.path.abspath(os.path.join(VID0, '..'))
sys.path.insert(0, os.path.join(REPO, 'snakebite_short', 'scripts')); sys.path.insert(0, CS_DIR)
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import sb
from sb import *
VID = VID0
import iq30_build as B
import ps1, faces, mocap

TABLE_SHIFT = 0.14
TABLE_OBJS = []
BAR_S = 0.83                       # bar units -> metres (table top 0.9 -> 0.75 m, bench seat 0.56 -> 0.465 m)
SEAT_Z = 0.56 * BAR_S              # bench seat top
SEAT_Y = (21.65 + 22.2) / 2 * BAR_S   # centre of the seat depth (they face +Y, the table)
MAN_X, WOM_X = -5.45, -6.12        # centre of each person on the bench (bench x -6.47 .. -5.15)
W_NAMES = ['flirty', 'side_glance', 'blush', 'happy', 'surprised', 'disgust', 'love', 'wink', 'neutral']

def load_bar(hide_booth_other_side=False):
    objs = B._new_objs(lambda: bpy.ops.import_scene.fbx(filepath=f'{REPO}/assets/buildings/barranco_bar/source/bar_end.fbx'))
    root = bpy.data.objects.new('BAR', None); bpy.context.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent = root
    root.scale = (BAR_S,) * 3; bpy.context.view_layer.update()
    meshes = [o for o in objs if o.type == 'MESH']
    for o in meshes:
        v = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(p.z for p in v) > 3.3 * BAR_S and (max(p.x for p in v) - min(p.x for p in v)) * (max(p.y for p in v) - min(p.y for p in v)) > 15 * BAR_S ** 2: o.hide_render = True; o.hide_viewport = True   # ceiling
    for n in ('Cube.023', 'Cube.035', 'Cube.054'):      # opposite bench + back-to-back neighbour bench: the camera works from across the table
        bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_viewport = True
    # push the table (and everything standing on it) 14 cm away from the booth so wrists/feet clear it
    tb = bpy.data.objects['Cube.018']; tv = [tb.matrix_world @ Vector(cc) for cc in tb.bound_box]; tx0, tx1 = min(p.x for p in tv), max(p.x for p in tv); ty0, ty1 = min(p.y for p in tv), max(p.y for p in tv)
    for o in meshes:
        v = [o.matrix_world @ Vector(cc) for cc in o.bound_box]; cxy = (sum(p.x for p in v) / 8, sum(p.y for p in v) / 8)
        if o is tb or (min(p.z for p in v) > 0.7 and tx0 - 0.05 < cxy[0] < tx1 + 0.05 and ty0 - 0.05 < cxy[1] < ty1 + 0.05): (o.location.__setitem__(1, o.location.y + (TABLE_SHIFT / BAR_S if o.parent else TABLE_SHIFT)), TABLE_OBJS.append(o))
    bpy.context.view_layer.update()
    return root, [o for o in meshes if not o.hide_render]

def table_push(f0, f1, extra=0.06):
    """extra table push (hands shake forward in shots 2-4); keyed constant so it only changes on hard cuts"""
    for o in TABLE_OBJS:
        k = extra / BAR_S if o.parent else extra; y0 = o.location.y
        for f, y in ((1, y0), (f0, y0 + k), (f1 + 1, y0)):
            o.location.y = y; o.keyframe_insert('location', index=1, frame=f)
        o.location.y = y0
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def bar_lights():
    world((0.55, 0.47, 0.42), 0.55)
    area((-5.3, 18.5, 2.6), (0, 0, 0), 2.4, 150, (1.0, 0.8, 0.55))          # warm pendant light over the booth
    area((-5.8, 22.5, 1.9), (-90, 0, 0), 3.0, 120, (1.0, 0.92, 0.8))        # soft front fill from across the table (faces)
    area((-3.0, 18.2, 1.7), (0, 90, 0), 2.0, 70, (1.0, 0.9, 0.75))         # fill from the aisle
    area((-7.0, 17.0, 1.9), (0, -90, 0), 1.6, 80, (0.75, 0.85, 1.0))        # cool rim from the wall side

# ------------------------------------------------------------------ man
def load_man_seated(frames=480):
    arm, meshes, objs = B.load_char('you')
    sb._rest(arm)
    def seq():
        q = mocap.Sequence(fps=FPS); q.add('get_up_from_chair', start=0.3, end=2.3, hold=frames / FPS); return q
    at = Vector((MAN_X, SEAT_Y - 0.16)); fz = 0.0
    for _ in range(3):
        B.apply_facing(arm, seq, 1, (at.x, at.y), (0, 1, 0), fz)
        bpy.context.scene.frame_set(2); p = wpos(arm, 'Hips')
        d = Vector((MAN_X - p.x, SEAT_Y - 0.12 - p.y))
        if d.length < 0.005: break
        at += d
    return arm, meshes, objs

# ------------------------------------------------------------------ woman
W_SCALE = 0.41
def aim(arm, pb, d):
    """rotate pose bone pb about its head so it points along world direction d"""
    W = arm.matrix_world; h = W @ pb.head; cur = (W @ pb.tail - h).normalized(); R = cur.rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()
    pb.matrix = W.inverted() @ (Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ (W @ pb.matrix)); bpy.context.view_layer.update()

def load_woman(fat=0.0):
    path = f'{REPO}/assets/characters/psx_low_poly_woman/source/WOMAN 128 FINAL.blend'
    with bpy.data.libraries.load(path) as (src, dst): dst.objects = ['Armature', 'Cylinder']
    arm, me_o = dst.objects; bpy.context.collection.objects.link(arm); bpy.context.collection.objects.link(me_o)
    arm.name = 'WOMAN_ARM'; me_o.name = 'WOMAN'
    root = bpy.data.objects.new('WROOT', None); bpy.context.collection.objects.link(root); root.scale = (W_SCALE,) * 3
    arm.parent = root; bpy.context.view_layer.update()
    arm.animation_data_clear(); arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    # widen (plus-size): radial scaling around each bone segment, weighted by the vertex groups
    Wm = arm.matrix_world; seg = {b.name: (Wm @ b.head_local, Wm @ b.tail_local) for b in arm.data.bones}
    KF = {'spine.001': 0.9, 'spine.002': 1.0, 'spine.003': 0.55, 'thighs.L': 0.85, 'thighs.R': 0.85, 'leg.L': 0.45, 'leg.R': 0.45,
          'arm.L': 0.8, 'arm.R': 0.8, 'forearm.L': 0.5, 'forearm.R': 0.5, 'neck': 0.3}
    gn = {g.index: g.name for g in me_o.vertex_groups}; me = me_o.data; M = me_o.matrix_world
    for v in me.vertices:
        ws = {gn[g.group]: g.weight for g in v.groups if g.group in gn}
        if not ws: continue
        tot = sum(ws.values()); f = 1 + fat * sum(ws.get(k, 0) * k_ for k, k_ in KF.items()) / tot
        cand = [k for k in ws if k in KF]
        if not cand: continue
        dom = max(cand, key=lambda k: ws[k]); a, b = seg[dom]; p = M @ v.co; ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared))); c = a + ab * t; d = p - c
        arm_ = dom.startswith(('arm', 'forearm'))
        if arm_: d.x = 0
        else: d.z = 0
        q = c + Vector((d.x * (1 if arm_ else f), d.y * f, d.z * (f if arm_ else 1))) + Vector((0, 0, (p - c).z - d.z)) if not arm_ else c + Vector((0, d.y * f, d.z * f)) + Vector(((p - c).x, 0, 0))
        if arm_ or dom.startswith('arm') or ws.get('shoulder.L', 0) > 0.5 or ws.get('shoulder.R', 0) > 0.5 or ws.get('hand.L', 0) > 0.5 or ws.get('hand.R', 0) > 0.5:
            q = q + Vector((math.copysign(0.16 * fat, p.x), 0, 0))
        v.co = M.inverted() @ q
    me.update()
    from woman_fix import fix_normals; fix_normals(me_o, arm)
    # texture: owner's expression atlases (256 px, nearest), switched by the object property 'face'
    mat = bpy.data.materials.new('WOMAN'); mat.use_nodes = True; nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    outn = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], outn.inputs[0])
    bs.inputs['Roughness'].default_value = 1.0; bs.inputs['Specular IOR Level'].default_value = 0.0
    att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_type = 'OBJECT'; att.attribute_name = 'face'
    cur = None
    for i, nm in enumerate(W_NAMES):
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(f'{VID}/faces/woman_atlas_{nm}.png', check_existing=True); ti.interpolation = 'Closest'
        if cur is None: cur = ti.outputs['Color']; continue
        cmp = nt.nodes.new('ShaderNodeMath'); cmp.operation = 'COMPARE'; nt.links.new(att.outputs['Fac'], cmp.inputs[0]); cmp.inputs[1].default_value = i; cmp.inputs[2].default_value = 0.1
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(cmp.outputs[0], mx.inputs[0]); nt.links.new(cur, mx.inputs[6]); nt.links.new(ti.outputs['Color'], mx.inputs[7]); cur = mx.outputs[2]
    nt.links.new(cur, bs.inputs['Base Color'])
    me.materials.clear(); me.materials.append(mat); me_o['face'] = W_NAMES.index('neutral')
    for p in me.polygons: p.use_smooth = False
    return root, arm, me_o

def face_key(o, frame, name):
    o['face'] = W_NAMES.index(name); o.keyframe_insert('["face"]', frame=frame)
    for fc in o.animation_data.action.fcurves:
        if fc.data_path == '["face"]':
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def seat_woman(root, arm, me_o, face_to=(0, 1, 0)):
    """front = -Y in rest.  sit on the bench: thighs forward, shins down, hands on the lap"""
    arm.data.pose_position = 'POSE'; root.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    P = arm.pose.bones; F = Vector((0, -1, 0))
    for s, sg in (('L', 1), ('R', -1)):
        aim(arm, P['thighs.' + s], Vector((0.10 * sg, -1.0, -0.03))); aim(arm, P['leg.' + s], Vector((0.02 * sg, 0.1, -1.0))); aim(arm, P['foot.' + s], Vector((0.05 * sg, -1.0, -0.12)))
        aim(arm, P['arm.' + s], Vector((0.16 * sg, -0.10, -1.0))); aim(arm, P['forearm.' + s], Vector((0.0 * sg, -0.9, -0.40))); aim(arm, P['hand.' + s], Vector((0.05 * sg, -1.0, -0.3)))
    root.rotation_euler = (0, 0, math.atan2(-face_to[0], -face_to[1]) * -1 if False else math.pi)      # faces +Y
    bpy.context.view_layer.update()

def lowest_over_seat(me_o, seat_obj_names=None):
    dg = bpy.context.evaluated_depsgraph_get(); e = me_o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
    z = min((M @ v.co).z for v in me.vertices if (M @ v.co).y > SEAT_Y - 0.3 and (M @ v.co).z > SEAT_Z - 0.08); e.to_mesh_clear(); return z

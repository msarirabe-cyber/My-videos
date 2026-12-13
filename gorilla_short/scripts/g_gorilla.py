"""Gorilla for gorilla_short: "Gorilla" by Player 1 The SFM Animator (CC BY 4.0), assets/characters/gorilla/.
The model ships with a 25-bone Mixamo body rig, one idle loop, no jaw, no mouth inside, no fingers.
What this file adds (modifications, credited in CREDITS.md):
  - a Jaw bone (child of Spine2, which carries the whole head on this model) and the muzzle below the lip line weighted to it; the lip line is split so the
    mouth actually opens, with a dark mouth inside and simple white teeth (upper on the Head, lower on the Jaw)
  - body motion: CMU motion capture retargeted onto its Mixamo bones (owner allowed mocap packs / phone mocap;
    CMU has human 'monkey' pantomime takes that fit an ape: 55_26 arms-up display, 55_08 hunched ape stance,
    55_24 low squat) + run / stop / wave clips
  - jaw (roar, burp) and small head tilts keyed by hand (face/head, allowed)
usage: import g_gorilla; G = g_gorilla.build(out)   (out = g_scene dict; adds the gorilla to the scene)"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix, Euler
sys.path[:0] = ['/home/user/My-videos/mocap']
import mocap

FBX = '/home/user/My-videos/assets/characters/gorilla/source/gorilla_with_rig.fbx'
MONK = '/home/user/My-videos/mocap/clips'
FPS = 24
HEIGHT = 1.85            # standing (hunched) height; Jake is 1.74 m, a silverback upright is ~1.7-1.8 m and much wider
def fr(t): return int(round(t * FPS)) + 1

# model rest-pose numbers, measured at import scale (2.587 m tall, facing -Y): see the inspection notes in ACTIONS.md
LIP_Z = 2.358            # between the lower-lip row (z~2.347) and the upper-lip row (z~2.372)
HINGE = (-0.017, -0.24, 2.375)
# the model's whole head is skinned to the upper chest bone (Spine2), not to Head: its skeleton's head sits behind
# the face. So the jaw hangs off Spine2 and the mouth parts follow Spine2, exactly like the face around them.
FACE_BONE = 'mixamorig:Spine2'


def _link(o):
    bpy.context.scene.collection.objects.link(o); return o


def load():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=FBX)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]; me = [o for o in new if o.type == 'MESH'][0]
    arm.name = 'Gorilla'; me.name = 'Gorilla_body'
    if arm.animation_data: arm.animation_data.action = None
    for o in new:
        if o.type == 'EMPTY' and o.parent is None and arm.parent is o: pass
    bpy.context.view_layer.update()
    return arm, me


def build_mouth(arm, me):
    """Jaw bone + split lip line + mouth inside + teeth. Runs at import scale, in rest pose."""
    W = me.matrix_world; Wi = W.inverted()
    cx = HINGE[0]
    # 1) faces of the lower muzzle (below the lip line, in front of the cheeks)
    bm = bmesh.new(); bm.from_mesh(me.data); bm.faces.ensure_lookup_table()
    def inbox(p): return abs(p.x - cx) < 0.115 and p.y < -0.30 and 2.20 < p.z < 2.42
    jawf = set()
    for f in bm.faces:
        c = W @ f.calc_center_median()
        if inbox(c) and c.z < LIP_Z: jawf.add(f.index)
    # 2) split the edges between jaw faces and the upper lip, only in the front (the lip line) so the mouth opens
    cut = []
    for e in bm.edges:
        fs = [f.index in jawf for f in e.link_faces]
        if len(fs) == 2 and fs[0] != fs[1]:
            m = W @ ((e.verts[0].co + e.verts[1].co) / 2)
            if m.y < -0.355 and abs(m.z - LIP_Z) < 0.03: cut.append(e)
    bmesh.ops.split_edges(bm, edges=cut)
    bm.faces.ensure_lookup_table()
    jv = {}
    for f in bm.faces:
        if f.index in jawf:
            for v in f.verts:
                p = W @ v.co
                # full weight at the chin, easing to 0 toward the hinge so the cheeks stretch smoothly
                w = min(1.0, max(0.0, (HINGE[1] - p.y) / 0.12))
                jv[v.index] = max(jv.get(v.index, 0.0), w)
    bm.to_mesh(me.data); bm.free(); me.data.update()
    print('GORILLA mouth: jaw faces', len(jawf), 'lip edges split', len(cut))
    # 3) Jaw bone
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects: o.select_set(o is arm)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones; head = eb[FACE_BONE]
    Ai = arm.matrix_world.inverted()
    j = eb.new('Jaw'); j.head = Ai @ Vector(HINGE); j.tail = Ai @ Vector((cx, -0.46, 2.32)); j.parent = head
    j.roll = 0.0; j.use_deform = True
    bpy.ops.object.mode_set(mode='OBJECT')
    # 4) weights: move the jaw share off the head/neck groups
    vg = me.vertex_groups.get('Jaw') or me.vertex_groups.new(name='Jaw')
    others = [g for g in me.vertex_groups if g.name != 'Jaw']
    for i, w in jv.items():
        if w <= 0: continue
        v = me.data.vertices[i]
        for g in v.groups:
            if g.group != vg.index: me.vertex_groups[g.group].add([i], g.weight * (1 - w), 'REPLACE')
        vg.add([i], w, 'REPLACE')
    # 4b) the shoulder bones also pull the top of the head on this model (a flap shows when the arms go up):
    #     hand those head-top weights to the face bone so the skull stays solid
    sh = [me.vertex_groups.get('mixamorig:' + n) for n in ('LeftShoulder', 'RightShoulder')]
    fb = me.vertex_groups.get(FACE_BONE); moved = 0
    for v in me.data.vertices:
        p = W @ v.co
        if abs(p.x - cx) < 0.16 and p.z > 2.28 and p.y < 0.2:
            for g in v.groups:
                if any(x and g.group == x.index for x in sh) and g.weight > 0:
                    fb.add([v.index], g.weight, 'ADD'); me.vertex_groups[g.group].add([v.index], 0.0, 'REPLACE'); moved += 1
    print('GORILLA head-top shoulder weights moved', moved)
    # 5) mouth inside (dark) and teeth, parented to bones so they follow
    def mat(name, col, rough=0.6, emit=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
        return m
    dark = mat('g_mouth_inside', (0.035, 0.008, 0.01), 0.7)
    tooth = mat('g_teeth', (0.82, 0.78, 0.66), 0.35)
    def bake_into_body(o, groups):
        """join a small part into the body mesh, skinned 100% to one bone, so the armature carries it exactly"""
        bpy.context.view_layer.update()
        bpy.context.view_layer.objects.active = o
        for x in bpy.context.view_layer.objects: x.select_set(x is o)
        for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
        g = o.vertex_groups.new(name=groups); g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
        for x in bpy.context.view_layer.objects: x.select_set(x is o or x is me)
        bpy.context.view_layer.objects.active = me
        bpy.ops.object.join()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=(cx, -0.375, LIP_Z - 0.008))
    inside = bpy.context.active_object; inside.name = 'Gorilla_mouth_inside'; inside.scale = (0.088, 0.062, 0.048)
    inside.data.materials.append(dark); bake_into_body(inside, FACE_BONE)
    for nm, z, bone, sgn in (('upper', LIP_Z + 0.004, FACE_BONE, -1), ('lower', LIP_Z - 0.004, 'Jaw', 1)):
        for k in range(-3, 4):
            a = math.radians(k * 16); r = 0.062
            x = cx + r * math.sin(a); y = -0.395 - r * math.cos(a) + 0.045   # tucked behind the lips so a closed mouth hides them
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + sgn * 0.006))
            t = bpy.context.active_object; t.name = f'Gorilla_tooth_{nm}_{k}'
            big = 1.6 if abs(k) == 2 else 1.0     # canines
            t.scale = (0.011, 0.007, 0.012 * big); t.rotation_euler = (0, 0, -a)
            bev = t.modifiers.new('b', 'BEVEL'); bev.width = 0.003; bev.segments = 2
            t.data.materials.append(tooth); bake_into_body(t, bone)
    inside, teeth = None, []
    return inside, teeth


WV0 = float(os.environ.get('G_WV0', 0.3)); WV1 = float(os.environ.get('G_WV1', 3.9))
TSTOP = float(os.environ.get('G_TSTOP', -19))
def animate(arm, start=(float(os.environ.get('G_X0', 0.45)), float(os.environ.get('G_Y0', -10.0)))):
    """Body: CMU mocap (Mixamo bones). Times are seconds of the video."""
    s = mocap.Sequence(fps=FPS)
    s.add('run', start=1.05, end=2.35, blend=0.3, speed=1.0)            # 0.0-1.3   already at full charge at frame 0
    s.add('run_to_stop', start=0.0, end=1.73, blend=0.3, speed=0.8, turn=TSTOP)   # 1.0-3.2 keeps coming, slows, skids to a stop
    s.add('ape_hunch', start=0.3, end=2.5, blend=0.35)               # 2.8-5.0   hunched, huffing
    s.add('ape_display', start=3.3, end=5.4, blend=0.35)             # 4.7-6.8   rears up, arms up, fists (bluff display)
    s.add('ape_hunch', start=2.4, end=4.8, blend=0.4)                # 6.4-8.8   drops back down, curious
    s.add('ape_squat', start=0.5, end=4.6, blend=0.5)                # 8.3-12.4  sits back on its haunches, calm; burps here
    s.add('wave', start=WV0, end=WV1, blend=0.7)                     # 11.7-     stands up slowly and waves back (long CMU wave)
    s.add('ape_hunch', start=0.3, end=1.8, blend=0.45)               # 13.6-     relaxed
    res = mocap.apply(arm, s, start_frame=1, at=start, heading=180.0)          # faces +Y, toward Jake
    mocap.fix_floor(arm, res, tol=0.008)
    return res


def key_jaw(arm, keys):
    pb = arm.pose.bones['Jaw']; pb.rotation_mode = 'XYZ'
    for t, deg in keys:
        pb.rotation_euler = (math.radians(deg), 0, 0); pb.keyframe_insert('rotation_euler', frame=fr(t))


def build(out):
    arm, me = load()
    inside, teeth = build_mouth(arm, me)
    s = HEIGHT / 2.587
    arm.scale = arm.scale * s; bpy.context.view_layer.update()
    res = animate(arm)
    # roar on the charge (wide open, white teeth), close on the stop, roar on the display, burp back (open)
    key_jaw(arm, ((0, 26), (0.5, 30), (1.0, 24), (1.5, 30), (2.2, 22), (2.7, 0), (3.6, 0), (5.2, 1), (5.6, 30), (6.6, 28),
                  (7.0, 0), (11.3, 0), (11.5, 22), (12.2, 24), (12.45, 0), (15.5, 0)))
    out.update(gorilla_arm=arm, gorilla_mesh=me, gorilla_res=res, gorilla_parts=[me])
    return arm

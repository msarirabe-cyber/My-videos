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
    # 2b) owner: the top of the mouth showed jagged grey flaps (upper-lip faces hanging below the lip line).
    #     Pull the upper-lip edge up onto a smooth line and tuck it in; push the lower-lip edge down a touch.
    bm.verts.ensure_lookup_table(); lifted = 0
    for v in bm.verts:
        if not v.is_boundary: continue
        p = W @ v.co
        if not (abs(p.x - cx) < 0.12 and p.y < -0.33 and abs(p.z - LIP_Z) < 0.045): continue
        side = {f.index in jawf for f in v.link_faces}
        if side == {False}:
            q = p.copy(); q.z = max(p.z, LIP_Z + 0.005); q.y = p.y + 0.004
            v.co = Wi @ q; lifted += 1
        elif side == {True}:
            q = p.copy(); q.z = min(p.z, LIP_Z - 0.004); v.co = Wi @ q
    bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v.is_boundary and abs((W @ v.co).x - cx) < 0.12 and (W @ v.co).y < -0.33 and abs((W @ v.co).z - LIP_Z) < 0.05],
                          factor=0.5, use_axis_x=False, use_axis_y=True, use_axis_z=True)
    print('GORILLA upper lip edge verts lifted', lifted)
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
    dark = mat('g_mouth_inside', (0.006, 0.0015, 0.002), 1.0)
    dark.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.05
    gum = mat('g_gums', (0.16, 0.035, 0.045), 0.45)
    tongue = mat('g_tongue', (0.13, 0.03, 0.035), 0.5)
    tooth = mat('g_teeth', (0.92, 0.91, 0.88), 0.3)    # owner rule: teeth always white
    def bake_into_body(o, groups):
        """join a small part into the body mesh, skinned 100% to one bone, so the armature carries it exactly"""
        bpy.context.view_layer.update()
        bpy.context.view_layer.objects.active = o
        for x in bpy.context.view_layer.objects: x.select_set(x is o)
        for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
        for pl in o.data.polygons: pl.use_smooth = True     # owner: no blocky mouth (smooth, not faceted)
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
        g = o.vertex_groups.new(name=groups); g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
        for x in bpy.context.view_layer.objects: x.select_set(x is o or x is me)
        bpy.context.view_layer.objects.active = me
        bpy.ops.object.join()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1, location=(cx, -0.352, LIP_Z - 0.006))
    inside = bpy.context.active_object; inside.name = 'Gorilla_mouth_inside'; inside.scale = (0.088, 0.054, 0.05)
    inside.data.materials.append(dark); bake_into_body(inside, FACE_BONE)
    # tongue on the jaw: covers the grey jaw floor seen between the tooth rows
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(cx, -0.355, LIP_Z - 0.013))
    tg = bpy.context.active_object; tg.name = 'Gorilla_tongue'; tg.scale = (0.062, 0.046, 0.013)
    tg.data.materials.append(tongue); bake_into_body(tg, 'Jaw')
    # gums: a band of overlapping rounded pieces along each tooth row, so the teeth grow out of something (owner: top of the mouth)
    for nm, z, bone in (('upper', LIP_Z + 0.017, FACE_BONE), ('lower', LIP_Z - 0.017, 'Jaw')):
        for k in range(-8, 9):
            a = math.radians(k * 6.5); r = 0.062
            x = cx + r * math.sin(a); y = -0.395 - r * math.cos(a) + 0.048
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.5, location=(x, y, z))
            gp = bpy.context.active_object; gp.name = f'Gorilla_gum_{nm}_{k}'
            gp.scale = (0.022, 0.016, 0.016); gp.rotation_euler = (0, 0, -a)
            gp.data.materials.append(gum); bake_into_body(gp, bone)
    for nm, z, bone, sgn in (('upper', LIP_Z + 0.004, FACE_BONE, -1), ('lower', LIP_Z - 0.004, 'Jaw', 1)):
        for k in range(-3, 4):
            a = math.radians(k * 14); r = 0.062
            x = cx + r * math.sin(a); y = -0.395 - r * math.cos(a) + 0.045   # tucked behind the lips so a closed mouth hides them
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.5, location=(x, y, z + sgn * 0.006))   # rounded, not boxes
            t = bpy.context.active_object; t.name = f'Gorilla_tooth_{nm}_{k}'
            big = 1.6 if abs(k) == 2 else 1.0     # canines
            t.scale = (0.016, 0.009, (0.019 if nm == 'upper' else 0.015) * big)   # fuller teeth so the top row reads; t.rotation_euler = (0, 0, -a)
            t.data.materials.append(tooth); bake_into_body(t, bone)
    inside, teeth = None, []
    return inside, teeth


WV0 = float(os.environ.get('G_WV0', 0.3)); WV1 = float(os.environ.get('G_WV1', 3.6))
TSTOP = float(os.environ.get('G_TSTOP', -6))
DISP0 = float(os.environ.get('G_DISP0', 5.2))
RUN1 = float(os.environ.get('G_RUN1', 2.35)); RTS0 = float(os.environ.get('G_RTS0', 0.15))
RBLEND = float(os.environ.get('G_RBLEND', 0.45)); ARMS_SKID = float(os.environ.get('G_ASKID', 0.8))
ARMS_UP = os.environ.get('G_ARMSUP', '1') == '1'
def animate(arm, start=(float(os.environ.get('G_X0', 0.18)), float(os.environ.get('G_Y0', -8.51)))):
    """Body: CMU mocap (Mixamo bones). Times are seconds of the video."""
    import mixseq
    A = mocap.Sequence(fps=FPS); B = mocap.Sequence(fps=FPS)
    def both(*a, **k): A.add(*a, **k); B.add(*a, **k)
    # owner: it looked like it stopped mid-run (the run-to-stop was slowed to 0.8 and the blend dipped),
    # and wanted its arms up while it charges like in the display later. Legs (A) run and skid at full speed;
    # arms (B) hold the arms-up display until the skid, then come down. Same lengths in A and B so they stay in step.
    rs0 = RTS0; rsm = rs0 + ARMS_SKID                                # clip time where the arms come down
    D1 = RUN1 - 1.05; BL2 = 0.35                                    # a continued clip starts BL2 early so the crossfade is with itself
    A.add('run', start=1.05, end=RUN1, blend=0.3, speed=1.0)
    A.add('run_to_stop', start=rs0, end=rsm, blend=RBLEND, speed=1.0, turn=TSTOP)
    if ARMS_UP:
        k = 1.3 / (D1 + ARMS_SKID - RBLEND); c1 = DISP0 + 0.8 + D1 * k
        B.add('ape_display', start=DISP0 + 0.8, end=c1, blend=0.3, speed=k)
        B.add('ape_display', start=c1 - RBLEND * k, end=DISP0 + 2.1, blend=RBLEND, speed=k)
    else:
        B.add('run', start=1.05, end=RUN1, blend=0.3, speed=1.0)
        B.add('run_to_stop', start=rs0, end=rsm, blend=RBLEND, speed=1.0, turn=TSTOP)
    both('run_to_stop', start=rsm - BL2, end=1.73, blend=BL2, speed=1.0, turn=TSTOP)
    # hunch is longer by the time saved, so everything later stays on the voice (old: run 1.3, rts 1.73 at 0.8, hunch 2.2)
    hun = (1.3 + 1.73 / 0.8 + 2.2 - 0.3 - 0.35) - (D1 + ARMS_SKID + (1.73 - rsm + BL2) - RBLEND - BL2 - 0.35)
    both('ape_hunch', start=0.3, end=0.3 + hun, blend=0.35)          # hunched, huffing
    both('ape_display', start=DISP0, end=DISP0 + 2.1, blend=0.35)             # 4.7-6.8   rears up, arms up, fists (bluff display)
    both('ape_hunch', start=2.4, end=4.8, blend=0.4)                # 6.4-8.8   drops back down, curious
    both('ape_squat', start=0.5, end=4.6, blend=0.5)                # 8.3-12.4  sits back on its haunches, calm; burps here
    # wave: legs and body from a planted standing idle (owner: the first wave stood off balance), arms from the CMU wave
    A.add('idle_still', start=1.0, end=1.0 + (WV1 - WV0), blend=0.7)
    B.add('wave', start=WV0, end=WV1, blend=0.7)                     # 11.7-     stands up slowly and waves back (long CMU wave)
    both('ape_hunch', start=0.3, end=1.8, blend=0.45)               # 13.6-     relaxed
    s = mixseq.MixSeq(A, B, mixseq.ARMS)
    res = mocap.apply(arm, s, start_frame=1, at=start, heading=180.0)          # faces +Y, toward Jake
    mocap.fix_floor(arm, res, tol=0.008)
    settle(arm, res, fr(1.9), res.frames[1])   # after the run: never crouched or standing in mid-air (owner, Dec 13)
    mixseq.foot_down(arm, res, fr(1.9), res.frames[1], FPS)   # and no single foot left hovering in the squat
    settle(arm, res, fr(1.9), res.frames[1])   # tidy up: the leg IK can push a heel a little under the floor
    # the skull is skinned to Spine2 with only a back patch on Neck/Head: turning those bones tears a flap off the
    # back of the head (seen in the side and back stills), so the head stays locked to the chest
    act = arm.animation_data.action; res.action = act; held = 0
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith('pose.bones["mixamorig:%s"]' % n) for n in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc); held += 1
    for n in ('Neck', 'Head'):
        pb = arm.pose.bones.get('mixamorig:' + n)
        if pb: pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    print('GORILLA neck/head rotation curves held at rest', held)
    return res


def settle(arm, res, f0, f1, tol=0.006):
    """lower the hips on frames f0..f1 where the whole gorilla floats above the floor (and lift it where it sinks below).
    The run before f0 keeps its real flight phase."""
    import numpy as np
    scn = bpy.context.scene; meshes = mocap.body_meshes(arm); a0, a1 = res.frames
    drop = np.zeros(a1 - a0 + 1)
    for f in range(max(f0, a0), min(f1, a1) + 1):
        scn.frame_set(f); pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        gap = pts[:, 2].min() - res.floor_z
        drop[f - a0] = gap - tol if gap > tol else (gap if gap < -0.008 else 0.0)   # float comes down, sink comes up
    if not np.any(drop): return 0.0
    res.hips = res.hips - np.stack([0 * drop, 0 * drop, drop], 1)
    mocap.write_action(res.T, res.M, res.hips, a0, res.action.name)
    print('SETTLE gorilla max drop', round(float(drop.max()), 3), 'max lift', round(float(-drop.min()), 3)); return float(drop.max())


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
                  (7.0, 0), (11.65, 0), (11.85, 24), (12.45, 26), (12.7, 0), (15.5, 0)))
    out.update(gorilla_arm=arm, gorilla_mesh=me, gorilla_res=res, gorilla_parts=[me])
    return arm

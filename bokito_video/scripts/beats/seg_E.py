"""Segment E (84.4-105.5 s, Zack D takes E1-E9 in TAKES.md): bandages, X-ray of her arm, the hospital room, the
memory bubble, the push into the photo that becomes Bokito behind his glass.
usage:  python seg_E.py -- stills [RES=960x540] | frames f0 f1 outdir | scan"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
R = '/home/user/My-videos/'
sys.path[:0] = [R + 'bokito_video/scripts', R + 'bokito_video/scripts/sets', R + 'bokito_video/facecap', R + 'mocap']
import bk_cast as C, bk_cam, bk_poses, mocap, apply_face as AF
FPS = 30
def fr(t): return 1 + int(round(t * FPS))
T0, T1 = 84.4, 105.5
X0, X1 = 86.3, 89.9          # E2: the X-ray of her arm (own scene)
CUT = 1.0 / 30               # a take ends one frame before the next starts
FC = '/mnt/project-files/bokito_video/facecap_json/20261220_%s.json'
OUT = '/mnt/project-files/bokito_video/'


def tint_patient_top(c, col=(0.55, 0.68, 0.80)):
    """her brown leather jacket becomes a pale hospital-blue top: brown, dark texels of the BODY texture are recoloured
    (keeping their light/dark so folds stay); skin, hair, jeans untouched"""
    for o in c['ms']:
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes or 'body' not in m.name.lower(): continue
            nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not bs or not bs.inputs['Base Color'].links: continue
            src = bs.inputs['Base Color'].links[0].from_socket
            hsv = nt.nodes.new('ShaderNodeSeparateColor'); hsv.mode = 'HSV'; nt.links.new(src, hsv.inputs[0])
            def mth(op, a, b=None, clamp=True):
                n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
                for k, v in enumerate((a, b)):
                    if v is None: continue
                    if isinstance(v, (int, float)): n.inputs[k].default_value = v
                    else: nt.links.new(v, n.inputs[k])
                return n.outputs[0]
            hue_ok = mth('MULTIPLY', mth('GREATER_THAN', hsv.outputs[0], 0.015), mth('LESS_THAN', hsv.outputs[0], 0.12))
            sat_ok = mth('GREATER_THAN', hsv.outputs[1], 0.22)
            val_ok = mth('LESS_THAN', hsv.outputs[2], 0.42)
            mask = mth('MULTIPLY', mth('MULTIPLY', hue_ok, sat_ok), val_ok)
            mask = mth('MAXIMUM', mask, mth('LESS_THAN', hsv.outputs[2], 0.13))     # the near-black crease texels too (read as dirt)
            shade = mth('MULTIPLY', mth('POWER', hsv.outputs[2], 0.6, False), 2.2)
            tintc = nt.nodes.new('ShaderNodeMix'); tintc.data_type = 'RGBA'; tintc.blend_type = 'MULTIPLY'
            tintc.inputs[0].default_value = 1.0; tintc.inputs[6].default_value = (*col, 1)
            nt.links.new(shade, tintc.inputs[7])
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
            nt.links.new(mask, mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(tintc.outputs[2], mx.inputs[7])
            nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
            if bs.inputs.get('Roughness') and not bs.inputs['Roughness'].links: bs.inputs['Roughness'].default_value = 0.8


def arm_cast(c, side='Right'):
    """white plaster cast on her forearm (wrist to just below the elbow), parented to the forearm bone"""
    import bmesh
    arm = c['arm']; pb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == side + 'ForeArm')
    L = pb.bone.length * 0.78
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.042, radius2=0.034, depth=L)
    me = bpy.data.meshes.new('arm_cast'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('arm_cast', me); bpy.context.scene.collection.objects.link(o)
    # cone is along Z centred; bone's Y axis runs head->tail: rotate Z->Y and move to the middle of the forearm
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = pb.name
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Translation((0, -pb.bone.length + 0.12 * pb.bone.length + L / 2, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'X')
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 1
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('plaster_cast'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.86, 0.86, 0.84, 1); bs.inputs['Roughness'].default_value = 0.9
    me.materials.append(m)
    return o


def keep_on_bone(o, arm, pb):
    """parent o to a pose bone and keep where it is now (bone parenting hangs on the bone's TAIL in its current pose)"""
    bpy.context.view_layer.update(); want = o.matrix_world.copy()
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = pb.name; o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = (arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))).inverted() @ want


def bandage(c, bone, u0=0.15, u1=0.85, pad=0.006, name=None, pct=90, rmax=0.06, mat='gauze', thick=0.003):
    """white gauze wrapped round a limb between u0..u1 of the bone's length, fitted to the skin there (90th percentile
    of the skin's distance from the bone axis + pad), parented to the bone (non-graphic: shows "bite wounds")"""
    import bmesh, numpy as np
    arm = c['arm']; pb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == bone)
    body = c['ms'][0]; dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); mm = oe.to_mesh()
    # Rocketbox bone tails don't sit on the next joint: the limb runs from this bone's head to its child's head
    nxt = {'LeftArm': 'LeftForeArm', 'RightArm': 'RightForeArm', 'LeftForeArm': 'LeftHand', 'RightForeArm': 'RightHand',
           'LeftHand': 'LeftHandMiddle1', 'RightHand': 'RightHandMiddle1'}.get(bone)
    cb = next((b for b in arm.pose.bones if b.name.split(':')[-1] == nxt), None)
    h = arm.matrix_world @ pb.head; t = arm.matrix_world @ (cb.head if cb else pb.tail); ax = (t - h); L = ax.length; ax.normalize()
    # the gauze is a shell over the skin/sleeve of that stretch of limb (her own surface pushed out a few mm), so it
    # follows every bump and nothing pokes through; built in a frame whose Z runs along the limb (wraps go round it)
    frame = (Matrix.Translation(h) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()); finv = frame.inverted()
    keep = {}
    # which vertices belong to this limb: the skin weights of that bone (sleeve included), within u0..u1 of its length
    gi = body.vertex_groups.get(pb.name) or body.vertex_groups.get(bone)
    # a vertex is on this arm when its strongest skin weight is an arm/twist/hand bone of that side (not torso, not fingers)
    sd = 'Left' if bone.startswith('Left') else 'Right'
    gname = {g.index: g.name.split(':')[-1] for g in body.vertex_groups}
    def on_arm(n): return n.startswith(sd) and ('Arm' in n or n == sd + 'Hand')
    wmap = {}
    if len(body.data.vertices) == len(mm.vertices):
        for v in body.data.vertices:
            if v.groups:
                g = max(v.groups, key=lambda g: g.weight); wmap[v.index] = 1.0 if on_arm(gname.get(g.group, '')) else 0.0
    W = [body.matrix_world @ v.co for v in mm.vertices]
    vin = [wmap.get(i, 0.0) > 0.5 if wmap else ((W[i] - h) - ax * (W[i] - h).dot(ax)).length < rmax * 1.6 for i in range(len(W))]
    bm = bmesh.new(); vmap = {}
    for poly in mm.polygons:
        cen = sum((W[i] for i in poly.vertices), Vector()) / len(poly.vertices); u = (cen - h).dot(ax) / L
        dd = ((cen - h) - ax * (cen - h).dot(ax)).length
        if not (u0 <= u <= u1 and dd < 0.11 and sum(vin[i] for i in poly.vertices) * 2 > len(poly.vertices)): continue
        vs = []
        for i in poly.vertices:
            if i not in vmap:
                p = body.matrix_world @ mm.vertices[i].co; n = (body.matrix_world.to_3x3() @ mm.vertices[i].normal).normalized()
                vmap[i] = bm.verts.new(finv @ (p + n * (pad + 0.002)))
            vs.append(vmap[i])
        try: bm.faces.new(vs)
        except ValueError: pass
    oe.to_mesh_clear()
    print('BANDAGE', bone, 'group', gi.name if gi else None, 'weights', len(wmap), 'faces', len(bm.faces), flush=True)
    nm = name or 'bandage_' + bone
    me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o)
    # her arms rest still on the lap for all of E (bed_recline holds one pose), so the gauze stays where it was fitted
    o.matrix_world = frame
    so = o.modifiers.new('t', 'SOLIDIFY'); so.thickness = thick; so.offset = 1.0
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 1
    for q in me.polygons: q.use_smooth = True
    if mat == 'plaster':
        m = bpy.data.materials.get('plaster_full')
        if not m:
            m = bpy.data.materials.new('plaster_full'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
            bs.inputs['Base Color'].default_value = (0.90, 0.90, 0.88, 1); bs.inputs['Roughness'].default_value = 0.88
            nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 120; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12
            nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
        me.materials.append(m); o.modifiers['s'].levels = 2
        return o
    m = bpy.data.materials.get('gauze')
    if not m:
        m = bpy.data.materials.new('gauze'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (0.88, 0.88, 0.86, 1); bs.inputs['Roughness'].default_value = 0.95
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 30; wv.inputs['Distortion'].default_value = 5.0
        tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
        cr = nt.nodes.new('ShaderNodeMapRange'); cr.inputs['To Min'].default_value = 0.80; cr.inputs['To Max'].default_value = 0.90
        nt.links.new(wv.outputs['Fac'], cr.inputs['Value']); nt.links.new(cr.outputs[0], bs.inputs['Base Color'])
        nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    me.materials.append(m)
    return o


def bed_arm_and_talk(c, res, Mt, f0, talk=(93.6, 100.2), look_pt=None):
    """1) her right arm (in the cast) rests across her belly ON TOP of the blanket (not buried in it);
    2) talking: per-bone motion of the Talking clip around its own average, added to the bed pose for the head, neck,
    chest and left arm while she talks (weight eases in/out), so she moves like she is speaking, not standing"""
    import numpy as np
    T, M, hips = res.T, res.M.copy(), res.hips; n = len(M); P = mocap.target_fk(T, M, hips)
    hp = P[0, T.map['Hips']]; sp = P[0, T.map['Spine1']] if T.j('Spine1') is not None else P[0, T.map['Spine']]
    fw = np.array(res.fwd) if hasattr(res, 'fwd') else np.array([0, -1, 0.0])
    # Solo: the cast must never touch her body: the cast arm rests out beside her on the bed (elbow away from her side),
    # hand on top of the blanket next to her hip, not across her belly
    rs = P[0, T.map['RightArm']] - P[0, T.map['LeftArm']]; rs[2] = 0; rs /= np.linalg.norm(rs)
    # nearly straight arm angled out and forward from the shoulder, so the elbow can't fold in against her side
    shp = P[0, T.map['RightArm']]; alen = np.linalg.norm(P[0, T.map['RightForeArm']] - shp) + np.linalg.norm(P[0, T.map['RightHand']] - P[0, T.map['RightForeArm']])
    dv_ = rs * float(os.environ.get('CAST_OUT', 0.70)) + fw * 0.45 + np.array([0, 0, -0.55]); dv_ /= np.linalg.norm(dv_)
    rest_pt = shp + dv_ * alen * 0.93
    print('CAST ARM rest point', np.round(rest_pt, 2), 'hips', np.round(hp, 2), 'shoulder', np.round(P[0, T.map['RightArm']], 2), flush=True)
    M = mocap.arm_ik(T, M, hips, 'Right', np.repeat(rest_pt[None], n, 0))
    # talking: local rotation of each bone relative to its parent, in the clip and on the bed pose
    nt = min(n, len(Mt)); par = T.parent
    def local(MM, i): p = par[i]; return MM[:, i] if p < 0 else np.einsum('fji,fjk->fik', MM[:, p], MM[:, i])
    tt = np.arange(n) / FPS + (f0 - 1) / FPS
    w = np.clip(np.minimum((tt - talk[0]) / 0.6, (talk[1] - tt) / 0.4), 0, 1); w = w * w * (3 - 2 * w)
    gain = {'Neck': 0.8, 'Head': 0.8,   # (no chest: the cast is fitted to a still right arm)
             'LeftShoulder': 0.6, 'LeftArm': 0.55, 'LeftForeArm': 0.6, 'LeftHand': 0.7}
    names = {i: T.bnames[i].split(':')[-1] for i in range(len(T.bnames))}
    L = {i: local(M, i) for i in T.order}
    for i in T.order:
        g = gain.get(names[i])
        if g is None: continue
        Lt = local(Mt[:nt], i); R0 = Lt[0]
        D = np.einsum('ji,fjk->fik', R0, Lt)                          # motion relative to the clip's first frame
        D = np.concatenate([D, np.repeat(D[-1:], n - nt, 0)]) if nt < n else D[:n]
        # scale the rotation by g * w (axis-angle)
        for f in range(n):
            a = g * w[f]
            if a <= 0: continue
            Rm = D[f]; ang = math.acos(max(-1.0, min(1.0, (np.trace(Rm) - 1) / 2)))
            if ang < 1e-5: continue
            ax = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0], Rm[1, 0] - Rm[0, 1]]) / (2 * math.sin(ang))
            L[i][f] = L[i][f] @ mocap.rot_axis(ax, ang * a)
    for i in T.order:                                                 # rebuild world rotations top-down
        p = par[i]
        if p >= 0: M[:, i] = np.einsum('fij,fjk->fik', M[:, p], L[i])
    mocap.write_action(T, M, hips, f0, 'bed_recline')
    res.M = M; res.action = c['arm'].animation_data.action
    if look_pt is not None: look_fix(c, res, f0, look_pt)


def look_fix(c, res, f0, look_pt, max_deg=70.0):
    """turn her neck (45%) and head (55%) on every frame so her FACE (nose direction, read from the mesh) points at
    look_pt: she looks at the reporter she answers, whatever the talking clip does"""
    import numpy as np
    T, M, hips = res.T, res.M.copy(), res.hips; arm = c['arm']; body = c['ms'][0]
    ih = T.map['Head']; inn = T.j('Neck') if T.j('Neck') is not None else ih
    sc = bpy.context.scene; sc.frame_set(f0); bpy.context.view_layer.update()
    gi = body.vertex_groups['Bip01 MNose']; nix = [v.index for v in body.data.vertices if any(g.group == gi.index and g.weight > 0.5 for g in v.groups)][:40]
    dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); mm = oe.to_mesh()
    nose = sum((body.matrix_world @ mm.vertices[i].co for i in nix), Vector()) / len(nix); oe.to_mesh_clear()
    P = mocap.target_fk(T, M, hips)
    # gaze = from eye height (9 cm up the head bone from its base) to the nose tip, so the face isn't aimed low
    Hw = M[0, ih] @ T.R[ih]; eye0 = P[0, ih] + Hw[:, 1] * 0.09
    fd = np.array(tuple(nose)) - eye0; fd /= np.linalg.norm(fd)
    loc_f = Hw.T @ fd
    kids = {i: [] for i in range(len(T.parent))}
    for i, p in enumerate(T.parent):
        if p >= 0: kids[p].append(i)
    def sub(r):
        out, st = [], [r]
        while st: q = st.pop(); out.append(q); st += kids[q]
        return out
    sn, sh_ = sub(inn), sub(ih); L = np.array(look_pt, float)
    for f in range(len(M)):
        Pf = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
        Hf = M[f, ih] @ T.R[ih]; cur = Hf @ loc_f; want = L - (Pf[ih] + Hf[:, 1] * 0.09); want /= np.linalg.norm(want)
        ax = np.cross(cur, want); sn_ = np.linalg.norm(ax)
        if sn_ < 1e-6: continue
        ang = min(math.atan2(sn_, cur @ want), math.radians(max_deg)); ax /= sn_
        Rn = mocap.rot_axis(ax, ang * 0.45); M[f, sn] = np.einsum('ij,bjk->bik', Rn, M[f, sn])
        Rh = mocap.rot_axis(ax, ang * 0.55); M[f, sh_] = np.einsum('ij,bjk->bik', Rh, M[f, sh_])
    mocap.write_action(T, M, hips, f0, 'bed_recline'); res.M = M; res.action = arm.animation_data.action
    print('LOOK_FIX done', flush=True)


def cast_tube(c, side='Right'):
    """a normal, full plaster arm cast: one smooth tube from the upper arm over the elbow, forearm and wrist to the
    knuckles, round ends, wide enough everywhere that no part of her arm/sleeve pokes through (measured per section)"""
    import numpy as np
    arm = c['arm']; body = c['ms'][0]
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()     # built on the rest arm, then skinned to its bones
    def bp(n): b = next(b for b in arm.pose.bones if b.name.split(':')[-1] == side + n); return arm.matrix_world @ b.head
    sh, el, wr, kn = bp('Arm'), bp('ForeArm'), bp('Hand'), bp('HandMiddle1')
    ctrl = [sh + (el - sh) * 0.64, sh + (el - sh) * 0.84, el, el + (wr - el) * 0.5, wr, wr + (kn - wr) * 0.45, wr + (kn - wr) * 0.82]   # fingers stay out
    dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); mm = oe.to_mesh()
    gname = {g.index: g.name.split(':')[-1] for g in body.vertex_groups}
    def on(n): return n.startswith(side) and ('Arm' in n or n == side + 'Hand')
    vs = [body.matrix_world @ mm.vertices[v.index].co for v in body.data.vertices if v.groups and on(gname.get(max(v.groups, key=lambda g: g.weight).group, ''))]
    oe.to_mesh_clear()
    V = np.array([tuple(v) for v in vs]); C_ = np.array([tuple(p) for p in ctrl])
    def seg_d(P_, a, b):
        ab = b - a; t = np.clip(((P_ - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P_ - (a + t[:, None] * ab), axis=1), t
    rad = []
    for k in range(len(C_)):
        a = C_[max(0, k - 1)]; b = C_[min(len(C_) - 1, k + 1)]
        d, t = seg_d(V, a, b); near = np.linalg.norm(V - C_[k], axis=1) < max(0.05, np.linalg.norm(b - a) * 0.6)
        r = np.percentile(d[near & (d < 0.09)], 95) if np.any(near & (d < 0.09)) else 0.035
        rad.append(float(r) + 0.005)          # Solo: thinner
    rad[-1] = max(rad[-1], 0.028); rad[0] = max(rad[0], rad[1])
    cu = bpy.data.curves.new('arm_cast', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 6
    cu.use_fill_caps = True; cu.resolution_u = 10
    sp = cu.splines.new('NURBS'); sp.points.add(len(ctrl) - 1); sp.use_endpoint_u = True; sp.order_u = 3
    for pt, q, r in zip(sp.points, ctrl, rad): pt.co = (q.x, q.y, q.z, 1); pt.radius = r
    oc = bpy.data.objects.new('arm_cast_curve', cu); bpy.context.scene.collection.objects.link(oc)
    m = bpy.data.materials.new('plaster_cast_full'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.90, 0.90, 0.88, 1); bs.inputs['Roughness'].default_value = 0.88
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; bpn = nt.nodes.new('ShaderNodeBump'); bpn.inputs['Strength'].default_value = 0.10
    nt.links.new(nz.outputs['Fac'], bpn.inputs['Height']); nt.links.new(bpn.outputs['Normal'], bs.inputs['Normal'])
    cu.materials.append(m)
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(oc.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(oc); o = bpy.data.objects.new('arm_cast', me); bpy.context.scene.collection.objects.link(o)
    # weights: upper arm part -> Arm bone, forearm -> ForeArm, over the hand -> Hand (blended 3 cm round elbow and wrist)
    names = {k: next(b.name for b in arm.pose.bones if b.name.split(':')[-1] == side + k) for k in ('Arm', 'ForeArm', 'Hand')}
    vg = {k: o.vertex_groups.new(name=n) for k, n in names.items()}
    e_, w_ = np.array(tuple(el)), np.array(tuple(wr)); s_ = np.array(tuple(sh)); ax1 = (e_ - s_) / np.linalg.norm(e_ - s_); ax2 = (w_ - e_) / np.linalg.norm(w_ - e_)
    for v in me.vertices:
        q = np.array(tuple(v.co)); d_el = (q - e_) @ ((ax1 + ax2) / 2); d_wr = (q - w_) @ ax2
        a = float(np.clip(0.5 + d_el / 0.06, 0, 1)); b_ = float(np.clip(0.5 + d_wr / 0.06, 0, 1))
        wu, wf, wh = 1 - a, a * (1 - b_), a * b_
        for k, wv in (('Arm', wu), ('ForeArm', wf), ('Hand', wh)):
            if wv > 1e-3: vg[k].add([v.index], wv, 'REPLACE')
    o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = arm
    arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()
    print('CAST radii', [round(r, 3) for r in rad], flush=True)
    return o


def cast_check(c, f0, f1, step=1):
    """frame by frame: does the cast touch or pass into her body (everything but the cast arm itself)? prints the
    frames where the cast mesh and the body mesh overlap, and the closest gap"""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    body = c['ms'][0]; cast = bpy.data.objects.get('arm_cast'); sc = bpy.context.scene
    gname = {g.index: g.name.split(':')[-1] for g in body.vertex_groups}
    def own(n): return n.startswith('Right') and ('Arm' in n or 'Hand' in n)
    skip = {v.index for v in body.data.vertices if v.groups and own(gname.get(max(v.groups, key=lambda g: g.weight).group, ''))}
    bad = []; gap = 9.0
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        ob = body.evaluated_get(dg); mb = ob.to_mesh(); W = [body.matrix_world @ v.co for v in mb.vertices]
        polys = [list(p.vertices) for p in mb.polygons if not any(i in skip for i in p.vertices)]
        tb = BVHTree.FromPolygons(W, polys); ob.to_mesh_clear()
        oc = cast.evaluated_get(dg); mc = oc.to_mesh(); Wc = [cast.matrix_world @ v.co for v in mc.vertices]
        tc = BVHTree.FromPolygons(Wc, [list(p.vertices) for p in mc.polygons])
        for q in Wc[::4]:
            hit = tb.find_nearest(q)
            if hit[0] is not None: gap = min(gap, hit[3])
        ov = tc.overlap(tb)
        if ov:
            bad.append(f)
            if len(bad) <= 3:
                mcp = [list(p.vertices) for p in mc.polygons]; pb_ = polys
                cen = [sum((Wc[i] for i in mcp[a]), Vector()) / len(mcp[a]) for a, b in ov[:400]]
                cz = sum(cen, Vector()) / len(cen)
                bn = {}
                for a, b in ov[:400]:
                    for i in pb_[b]:
                        vv = body.data.vertices[i]
                        if vv.groups: n_ = gname.get(max(vv.groups, key=lambda g: g.weight).group, ''); bn[n_] = bn.get(n_, 0) + 1
                print('  overlap f%d: %d pairs, around %s, body parts %s' % (f, len(ov), tuple(round(v, 2) for v in cz), sorted(bn.items(), key=lambda x: -x[1])[:5]), flush=True)
        oc.to_mesh_clear()
    print('CAST_CHECK frames %d-%d: %d frames touch her body %s; closest gap %.1f mm' % (f0, f1, len(bad), bad[:20], gap * 1000), flush=True)
    return bad


def face_wounds(c, seed=7):
    """bite wounds on her face, non-graphic: a few thin scratches with a little dried blood on the cheeks, forehead and
    chin, painted into the head texture in UV space where those face points are (posed at the current frame)"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    body = c['ms'][0]; bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); mm = oe.to_mesh()
    W_ = [body.matrix_world @ v.co for v in mm.vertices]
    hm = next(i for i, s_ in enumerate(body.material_slots) if s_.material and 'head' in s_.material.name.lower())
    gi = body.vertex_groups['Bip01 MNose']
    nose = [v.index for v in body.data.vertices if any(g.group == gi.index and g.weight > 0.5 for g in v.groups)]
    npt = sum((W_[i] for i in nose), Vector()) / len(nose)
    hv = sorted({i for p in mm.polygons if p.material_index == hm for i in p.vertices})
    cen = sum((W_[i] for i in hv), Vector()) / len(hv)
    front = npt - cen; front.z = 0; front.normalize(); up = Vector((0, 0, 1)); side = up.cross(front).normalized()
    uvl = mm.uv_layers.active.data
    v2uv = {}
    for p in mm.polygons:
        if p.material_index != hm: continue
        for li, vi in zip(p.loop_indices, p.vertices): v2uv.setdefault(vi, tuple(uvl[li].uv))
    oe.to_mesh_clear()
    pts = np.array([tuple(W_[i]) for i in hv]); uvs = np.array([v2uv[i] for i in hv])
    def uv_at(q):
        d = np.linalg.norm(pts - np.array(tuple(q)), axis=1); k = np.argsort(d)[:6]; w = 1 / (d[k] + 1e-4)
        return (uvs[k] * w[:, None]).sum(0) / w.sum(), d[k[0]]
    # uv units per metre near the cheek (for sizes)
    u0_, _ = uv_at(npt + side * 0.04); u1_, _ = uv_at(npt + side * 0.04 + up * 0.02); scale = np.linalg.norm(u1_ - u0_) / 0.02
    spots = [(side * 0.048 - front * 0.020 - up * 0.012, 0.030, 3), (-side * 0.052 - front * 0.025 - up * 0.020, 0.026, 2),
             (up * 0.060 - front * 0.015 + side * 0.022, 0.024, 2), (-up * 0.062 - front * 0.010 - side * 0.012, 0.016, 1)]
    S_ = 2048; ov = Image.new('RGBA', (S_, S_), (0, 0, 0, 0)); dr = ImageDraw.Draw(ov); rng = np.random.default_rng(seed)
    for off, length, n in spots:
        uv, dist = uv_at(npt + off)
        if dist > 0.03: continue
        cx, cy = uv[0] * S_, (1 - uv[1]) * S_; L = length * scale * S_
        ang = rng.uniform(-0.9, -0.4)
        for k in range(n):
            ox, oy = (k - (n - 1) / 2) * L * 0.18 * np.array([-np.sin(ang), np.cos(ang)])
            pts_ = [(cx + ox + t * L * np.cos(ang) + rng.normal(0, L * 0.02), cy + oy + t * L * np.sin(ang) + rng.normal(0, L * 0.02)) for t in np.linspace(-0.5, 0.5, 8)]
            dr.line(pts_, fill=(115, 6, 6, 245), width=max(3, int(L * 0.065)))
            if k == 0 and n >= 2:   # a short line of dried blood running down from the scratch
                x0, y0 = pts_[3]; dr.line([(x0, y0), (x0 + L * 0.03, y0 + L * 0.22), (x0 + L * 0.01, y0 + L * 0.38)], fill=(95, 4, 4, 220), width=max(2, int(L * 0.05)))
        dr.ellipse((cx - L * 0.38, cy - L * 0.2, cx + L * 0.38, cy + L * 0.2), fill=(150, 30, 25, 95))     # sore skin round them
    ov = ov.filter(ImageFilter.GaussianBlur(1.2))
    img = bpy.data.images.new('yv_face_wounds', S_, S_, alpha=True)
    img.pixels[:] = (np.asarray(ov.transpose(Image.FLIP_TOP_BOTTOM), np.float32) / 255.0).ravel()
    m = body.material_slots[hm].material; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    src = bs.inputs['Base Color'].links[0].from_socket
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(tx.outputs['Alpha'], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(tx.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
    print('FACE_WOUNDS uv scale %.2f' % scale, flush=True)


def build_xray():
    """E2 (86.3-89.9): X-ray cutaway of her left arm on black. Skin = faint blue see-through glow; bones = white glow
    (humerus, radius + ulna, metacarpals, finger bones, made from her own rig's bones); a crack appears in the wrist
    (86.5, "broken wrist"), the forearm (87.5, "broken arm") and three hand bones (88.5, "crushed hand")."""
    import numpy as np, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    y = C.yvonne(); sc.render.fps = FPS
    seq = mocap.Sequence(); seq.add('mx_idle', start=2.0, end=2.0 + (X1 - X0) + 1.0)
    mocap.apply(y['arm'], seq, fr(X0), at=(0, 0), heading=0)
    w = bpy.data.worlds.new('xray'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1); sc.world = w
    # skin: fresnel glow, see-through
    sk = bpy.data.materials.new('xray_skin'); sk.use_nodes = True; nt = sk.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.15
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.25, 0.55, 1.0, 1); em.inputs['Strength'].default_value = 0.6
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    for o in y['ms']:
        o.data.materials.clear(); o.data.materials.append(sk)
        if o != y['ms'][0]: o.hide_render = True                 # hair, eyes, teeth: not in the X-ray
    # only the left arm and hand are in the X-ray (not her hip and side): mask everything else away
    body = y['ms'][0]; gname = {g.index: g.name.split(':')[-1] for g in body.vertex_groups}
    vg = body.vertex_groups.new(name='xray_arm')
    ids = [v.index for v in body.data.vertices if v.groups and gname.get(max(v.groups, key=lambda g: g.weight).group, '').startswith('Left')
           and any(k in gname.get(max(v.groups, key=lambda g: g.weight).group, '') for k in ('Arm', 'Hand'))]
    vg.add(ids, 1.0, 'REPLACE')
    mk = body.modifiers.new('xray_mask', 'MASK'); mk.vertex_group = 'xray_arm'
    print('XRAY arm verts', len(ids), flush=True)
    bone_m = bpy.data.materials.new('xray_bone'); bone_m.use_nodes = True; nt = bone_m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.85, 0.93, 1.0, 1)
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = 1.5; mp.inputs['To Max'].default_value = 0.35
    nt.links.new(lw.outputs['Facing'], mp.inputs['Value']); nt.links.new(mp.outputs[0], em.inputs['Strength']); nt.links.new(em.outputs[0], out.inputs[0])
    crack_m = bpy.data.materials.new('xray_crack'); crack_m.use_nodes = True; nt = crack_m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.08, 0.03, 1)
    em.inputs['Strength'].default_value = 14.0; nt.links.new(em.outputs[0], out.inputs[0])
    arm = y['arm']; P = {b.name.split(':')[-1]: b for b in arm.pose.bones}
    sc.frame_set(fr(X0)); bpy.context.view_layer.update()
    def wpt(bn, tail=False): b = P[bn]; return arm.matrix_world @ (b.tail if tail else b.head)
    def bone_mesh(name, a, b, r, parent):
        """a long bone: thin shaft, knobby ends (lathe), parented to the rig bone"""
        prof = []
        for i in range(17):
            u = i / 16.0; k = 1 + 0.65 * math.exp(-(u / 0.09) ** 2) + 0.65 * math.exp(-((1 - u) / 0.09) ** 2)
            prof.append((u, r * k))
        bm = bmesh.new(); rings = []
        ax = (b - a); L = ax.length; q = ax.normalized().to_track_quat('Z', 'Y')
        for u, rr in prof:
            ring = [bm.verts.new(a + q @ Vector((rr * math.cos(t), rr * math.sin(t), u * L))) for t in [2 * math.pi * j / 14 for j in range(14)]]
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(14): bm.faces.new((r0[j], r0[(j + 1) % 14], r1[(j + 1) % 14], r1[j]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(bone_m)
        for f in me.polygons: f.use_smooth = True
        o.modifiers.new('s', 'SUBSURF').levels = 1
        keep_on_bone(o, arm, P[parent])
        return o
    side = 'Left'
    sh, el, wr = wpt(side + 'Arm'), wpt(side + 'ForeArm'), wpt(side + 'Hand')
    bone_mesh('x_humerus', sh, el, 0.011, side + 'Arm')
    fa = (wr - el); perp = fa.cross(Vector((0, 0, 1))).normalized() * 0.011
    bone_mesh('x_radius', el + perp, wr + perp * 1.3, 0.0058, side + 'ForeArm')
    bone_mesh('x_ulna', el - perp, wr - perp * 0.8, 0.0052, side + 'ForeArm')
    meta = {}
    for fg in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
        n1, n2, n3 = side + 'Hand' + fg + '1', side + 'Hand' + fg + '2', side + 'Hand' + fg + '3'
        if n1 not in P: continue
        if fg != 'Thumb': meta[fg] = bone_mesh('x_meta_' + fg, wr + (wpt(n1) - wr) * 0.12, wpt(n1), 0.0030, side + 'Hand')
        for a_, b_, pn in ((n1, n2, n1), (n2, n3, n2), (n3, None, n3)):
            bb = wpt(b_) if b_ else wpt(a_, tail=True)
            bone_mesh('x_ph_' + a_, wpt(a_), bb, 0.0024, pn)
    def crack(name, at, along, size, parent, t_on):
        """a short zigzag crack across the bone, red glow, grows in over 3 frames"""
        across = along.cross(Vector((0, 0, 1))).normalized()
        if across.length < 0.5: across = along.cross(Vector((1, 0, 0))).normalized()
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0016
        sp = cu.splines.new('POLY'); pts = []
        for i in range(7):
            u = i / 6.0 - 0.5; pts.append(at + across * u * size * 2 + along.normalized() * size * 0.35 * (1 if i % 2 else -1))
        sp.points.add(len(pts) - 1)
        for pnt, v in zip(sp.points, pts): pnt.co = (v.x, v.y, v.z, 1)
        o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(crack_m)
        keep_on_bone(o, arm, P[parent])
        o.hide_render = True; o.keyframe_insert('hide_render', frame=fr(t_on) - 1)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=fr(t_on))
        return o
    crack('x_crack_wrist', wr + (el - wr) * 0.06 + perp * 1.2, fa, 0.016, side + 'ForeArm', 86.5)
    crack('x_crack_arm', el + fa * 0.5 + perp, fa, 0.016, side + 'ForeArm', 87.5)
    for k, fg in enumerate(('Index', 'Middle', 'Ring')):
        if fg in meta:
            a_ = wr + (wpt(side + 'Hand' + fg + '1') - wr) * 0.55
            crack('x_crack_hand%d' % k, a_, wpt(side + 'Hand' + fg + '1') - wr, 0.008, side + 'Hand', 88.5 + 0.12 * k)
    # camera glides wrist -> forearm -> hand, from the outer side of the arm; each key aimed at where the arm is then
    def at(t):
        sc.frame_set(fr(t)); bpy.context.view_layer.update()
        e, w_ = wpt(side + 'ForeArm'), wpt(side + 'Hand')
        m1 = wpt(side + 'HandMiddle1') if side + 'HandMiddle1' in P else w_
        ch = wpt('Spine2') if 'Spine2' in P else wpt('Spine')
        ov = (e - ch); ov.z = 0; ov.normalize(); o2 = (ov * 0.6 + Vector((0, -1, 0))).normalized()
        return e, w_, m1 + (m1 - w_) * 0.05, o2
    keys = []
    for t, what, dist, ease in ((X0, 'wrist', 0.42, None), (87.0, 'wrist_fore', 0.46, 'eio'), (87.7, 'fore', 0.50, 'eio'),
                                (88.5, 'hand', 0.40, 'eio'), (X1, 'hand', 0.34, 'lin')):
        e, w_, hc, o2 = at(t)
        tg = {'wrist': w_, 'wrist_fore': w_ + (e - w_) * 0.35, 'fore': (e + w_) / 2, 'hand': hc}[what]
        k = (t, tuple(tg + o2 * dist + Vector((0, 0, 0.02))), tg, 40)
        keys.append(k + ((ease,) if ease else ()))
    cam = bk_cam.build(keys, FPS, fr(X0), fr(X1)); sc.camera = cam
    return dict(y=y, cam=cam)


def microphone(name):
    """a handheld news microphone: black handle, dark mesh grille ball, coloured cube flag (no text)"""
    import bmesh
    parts = []
    def add(bmfun, mat, nm):
        bm = bmesh.new(); bmfun(bm); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        parts.append(o); return o
    def mt(nm, col, rough, metal=0.0):
        m = bpy.data.materials.new(nm); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
        return m
    handle = add(lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.016, radius2=0.021, depth=0.19), mt(name + '_h', (0.02, 0.02, 0.02), 0.45), name + '_handle')
    ball = add(lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.03), mt(name + '_g', (0.12, 0.12, 0.13), 0.35, 0.9), name + '_grille')
    ball.location = (0, 0, 0.095 + 0.024); ball.parent = handle
    flag = add(lambda bm: bmesh.ops.create_cube(bm, size=0.05), mt(name + '_f', (0.75, 0.10, 0.08), 0.5), name + '_flag')
    flag.location = (0, 0, 0.05); flag.parent = handle
    return handle


def hold_mic(c, mic, frame, side='Right', r_h=0.019):
    """mic in the fist (one_in_a_million grip method): the handle lies across the palm (pinky -> index, the head out on
    the index side), each finger joint curls until it touches the handle, a Child Of constraint keeps it in the hand"""
    sys.path.insert(0, R + 'one_in_a_million_short/scripts')
    import om_phone as OP
    arm = c['arm']; sc = bpy.context.scene; W = arm.matrix_world
    OP.straighten(arm, side)
    sc.frame_set(frame); bpy.context.view_layer.update()
    h, fwd, across, nrm = OP._hand_frame(arm, side)
    palm_sign = OP.PALM_SIGN * (1 if side == 'Left' else -1) * (-1 if os.environ.get('PALM_FLIP') else 1)
    curl_sign = OP.CURL_SIGN * (1 if side == 'Left' else -1) * (-1 if os.environ.get('CURL_FLIP') else 1)
    nrm = nrm * palm_sign
    ctr = h + fwd * 0.062 + nrm * (r_h + 0.012)
    zax = across.normalized(); xax = nrm.cross(zax).normalized(); yax = zax.cross(xax)
    M = Matrix((xax, yax, zax)).transposed().to_4x4(); M.translation = ctr - zax * 0.035
    mic.matrix_world = M
    def touch(p):
        q = mic.matrix_world.inverted() @ p
        return (q.x * q.x + q.y * q.y) ** 0.5 < r_h + 0.010 and -0.11 < q.z < 0.11
    pb = arm.pose.bones
    for f in ('Index', 'Middle', 'Ring', 'Pinky'):
        for j in (1, 2, 3):
            b = pb[f'{side}Hand{f}{j}']; b.rotation_mode = 'QUATERNION'; ang = 0
            while ang < 95:
                bm = W @ b.matrix; hw = bm.translation; Rr = Matrix.Rotation(math.radians(3), 4, across * curl_sign)
                b.matrix = W.inverted() @ (Matrix.Translation(hw) @ Rr @ Matrix.Translation(-hw) @ bm); bpy.context.view_layer.update()
                chain = [pb[f'{side}Hand{f}{k}'] for k in range(j, 4)]
                if any(touch(W @ x.tail) for x in chain) or any(touch(W @ x.head) for x in chain[1:]):
                    bm = W @ b.matrix; hw = bm.translation; Rr = Matrix.Rotation(math.radians(-3), 4, across * curl_sign)
                    b.matrix = W.inverted() @ (Matrix.Translation(hw) @ Rr @ Matrix.Translation(-hw) @ bm); bpy.context.view_layer.update(); break
                ang += 3
    OP.curl(arm, side, 'Thumb', (15, 30, 25), curl_sign)
    OP.key_fingers(arm, (fr(T0), fr(T1)), side)
    con = mic.constraints.new('CHILD_OF'); con.target = arm; con.subtarget = f'{side}Hand'
    bpy.context.view_layer.update()
    con.inverse_matrix = (W @ pb[f'{side}Hand'].matrix).inverted(); mic.matrix_world = M


def blur_text(mat_names=('material_23', 'material_24', 'material_25', 'material_26', 'material_28', 'material_29'), radius=7):
    """the headwall's gas/electric panels carry printed labels ('AMMETER'...): no readable text on screen, so their
    colour textures are blurred in memory (shapes and colours stay)"""
    import numpy as np
    from PIL import Image, ImageFilter
    done = set()
    for mn in mat_names:
        m = bpy.data.materials.get(mn)
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            im = getattr(n, 'image', None)
            if n.type != 'TEX_IMAGE' or not im or im.name in done or 'normal' in im.name.lower(): continue
            w, h = im.size
            if w * h == 0: continue
            a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
            pi = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(radius * w / 1024))
            im.pixels[:] = (np.asarray(pi, np.float32) / 255.0).ravel(); im.update(); done.add(im.name)
    print('BLUR_TEXT', sorted(done), flush=True)


def clear_window_path(H, radius=1.7):
    """E3 flies straight through one window pane: take out the pine branches that hung in front of the lens on the
    way (only the parts of the forest mesh within `radius` of the camera's path outside the window)"""
    import bmesh
    wc = H['window_center']; Pw = Vector((wc.x, wc.y + 0.42, wc.z)); Tw = Vector((-1.45, 1.1, 1.0)); dw = Pw - Tw
    a, b = Pw + dw * 1.6, Pw + dw * 0.02
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('pine')]:
        bm = bmesh.new(); bm.from_mesh(o.data); M_ = o.matrix_world; ab = b - a; L2 = ab.dot(ab); kill = []
        for v in bm.verts:
            q = M_ @ v.co; t = max(0.0, min(1.0, (q - a).dot(ab) / L2))
            if (q - (a + ab * t)).length < radius: kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
        print('WINDOW PATH cleared', o.name, len(kill), 'verts', flush=True)


def build():
    import hospital
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    H = hospital.build((0, 0, 0)); hospital.look(sc); blur_text(); clear_window_path(H)
    f0, f1 = fr(T0), fr(T1)
    # --- Yvonne in bed
    y = C.yvonne(); sc.render.fps = FPS
    look_spot = H['reporter_spots'][0]          # she looks at the reporter who asks (Reporter0)
    # Solo round 6: she talks to the reporters from the bed: the upper body of Solo's Mixamo Talking clip on her bed
    # pose (head, neck, chest, left arm; the right arm is in the cast and stays still), with face capture on top
    tseq = mocap.Sequence(); tseq.add('mx_talking', start=0.0, end=5.9); tseq.add('mx_talking_2', start=0.0, end=3.7, blend=0.5)
    tseq.add('mx_talking', start=0.5, end=5.9, blend=0.5)
    rt = mocap.apply(y['arm'], tseq, f0, at=(0, 0), heading=0); Mt = rt.M.copy()
    res = bk_poses.bed_recline(y, H, frames=(f0, f1), look_at=(look_spot.x, look_spot.y, 1.5))
    bed_arm_and_talk(y, res, Mt, f0)
    bk_poses.bed_pillows(H, res); bk_poses.bed_blanket(H, res, y['ms'][0])
    tint_patient_top(y)
    # E1 "over a hundred bite wounds": gauze on both arms and the left hand (non-graphic), on from the first frame
    sc.frame_set(fr(85.0)); bpy.context.view_layer.update()
    # Solo round 6: a normal, FULL plaster cast on her right arm (knuckles to above the elbow), fitted to the arm's own
    # surface so nothing pokes through; and the bite wounds shown on her face (scratches, a little blood)
    cast_tube(y, 'Right')
    face_wounds(y)
    # face: calm (blinks) -> answering (talking) -> the smile on "smiled" 97.1 -> held soft smile
    AF.apply(y, FC % '163040', f0, 0.5, 4.0, neutral=(0.0, 0.4))
    AF.apply(y, FC % '163200', fr(94.4), 0.5, 2.6, neutral=(0.0, 0.4))
    AF.apply(y, FC % '163339', fr(96.9), 1.1, 4.2, neutral=(0.0, 0.4))
    AF.apply(y, FC % '163339', fr(100.3), 2.5, 7.0, neutral=(0.0, 0.4))
    # --- reporters at the foot / side of the bed, facing her, mics out
    import be_cast
    face_pt = Vector((-1.45, 1.35, 1.2))
    reps = []
    for k, (spot, who) in enumerate(zip(H['reporter_spots'], ('11', '03', '12'))):
        if who == '11': c = C.reporter('Reporter0')
        else:
            rig, ms = be_cast.load_rb(C.RB + 'female_adult_%s/source/Female_Adult_%s_facial.fbx' % (who, who), C.RB + 'female_adult_%s/source/textures/' % who, height=1.64 + 0.03 * k, name='Reporter%d' % k)
            c = dict(arm=rig, ms=ms, face=C.ak_face, kind='rb')
        sc.render.fps = FPS
        d = face_pt - spot; hd = math.degrees(math.atan2(d.x, -d.y))
        seq = mocap.Sequence()        # Solo: the Mixamo idle for standing; the first reporter asks her question (Mixamo talking)
        if k == 0: seq.add('mx_idle', start=1.0, end=1.0 + (93.6 - T0)); seq.add('mx_talking', start=0.0, end=5.9, blend=0.5); seq.add('mx_idle', start=6.0, end=6.0 + (T1 - T0), blend=0.5)
        else: seq.add('mx_idle', start=1.5 + 3.0 * k, end=1.5 + 3.0 * k + (T1 - T0) + 1.0)
        rr = mocap.apply(c['arm'], seq, f0, at=(spot.x, spot.y), heading=hd)
        # the mic arm reaches toward her face (held from just before "reporters")
        T_, M_ = rr.T, rr.M.copy(); P = mocap.target_fk(T_, M_, rr.hips); n = len(M_)
        import numpy as np
        sh = P[:, T_.map['RightArm']]; tgt = sh + (np.array(face_pt) - sh) * 0.0
        dirv = np.array(face_pt) - sh; dirv /= np.linalg.norm(dirv, axis=1, keepdims=True)
        reach = sh + dirv * 0.44; reach[:, 2] -= 0.12
        tt = (np.arange(n) / FPS + T0)
        w = np.clip((tt - 93.5) / 1.0, 0, 1); w = w * w * (3 - 2 * w)
        cur = P[:, T_.map['RightHand']]; goal = cur * (1 - w[:, None]) + reach * w[:, None]
        M_ = mocap.arm_ik(T_, M_, rr.hips, 'Right', goal)
        # turn the hand about its own length so the thumb side (where the mic head comes out of the fist) points at her
        P = mocap.target_fk(T_, M_, rr.hips)
        ih = T_.map['RightHand']; it = T_.map.get('RightHandIndex1'); ip_ = T_.map.get('RightHandPinky1'); im = T_.map.get('RightHandMiddle1')
        if it is not None and im is not None and ip_ is not None:
            sub = [i for i in T_.order if i == ih or ih in bk_poses._anc(T_, i)]
            for f in range(n):
                if w[f] <= 0: continue
                fd = P[f, im] - P[f, ih]; fd /= np.linalg.norm(fd)
                td = P[f, it] - P[f, ip_]; td -= fd * (td @ fd); td /= np.linalg.norm(td)
                gd = np.array(face_pt) - P[f, ih]; gd -= fd * (gd @ fd); gd /= np.linalg.norm(gd)
                ang = math.atan2(np.cross(td, gd) @ fd, td @ gd) * w[f]
                Rr = mocap.rot_axis(fd, ang); M_[f, sub] = np.einsum('ij,bjk->bik', Rr, M_[f, sub])
        mocap.write_action(T_, M_, rr.hips, f0, rr.action.name)
        import bk_motion_scan   # Solo Dec 21 scan: the reach and the idle/talking joins popped the arms
        bk_motion_scan.smooth_bones(c['arm'], ('Shoulder', 'Arm', 'Hand', 'Spine', 'Neck', 'Head'), f0, f1, 2.5)
        mic = microphone('mic%d' % k); hold_mic(c, mic, fr(95.0))
        AF.apply(c, FC % ('163901' if k == 0 else '163040'), f0, 0.3 + k, 8.0 + k, neutral=(0.0, 0.4))
        for o in set([c['arm']] + c['ms'] + [mic] + list(mic.children_recursive) + list(c['arm'].children_recursive)):   # mic parts too (they showed on the floor)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=fr(T0))
            o.hide_render = False; o.keyframe_insert('hide_render', frame=fr(92.0))
        reps.append(c)
    # she looks at the reporter who asks: Reporter0's real head (mid-question), not just her floor spot
    sc.frame_set(fr(95.0)); bpy.context.view_layer.update()
    rh_ = next(b for b in reps[0]['arm'].pose.bones if b.name.split(':')[-1] == 'Head'); look_pt = reps[0]['arm'].matrix_world @ rh_.head
    look_fix(y, res, f0, tuple(look_pt)); print('LOOK at reporter head', tuple(round(v, 2) for v in look_pt), flush=True)
    # --- the photo of Bokito on the bedside table
    img = OUT + 'stills/segE_photo_bokito_glass.png'
    if os.path.exists(img):
        nt = H['photo_plane'].active_material.node_tree; tex = nt.nodes.get('photo')
        if tex:
            tex.image = bpy.data.images.load(img, check_existing=True)
            bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            # the print shows the shot it turns into: lit by the room it went dark or milky depending on where the
            # camera was, so it carries its own light (emission = the picture), base colour a little of it for shading
            nt.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
            nt.links.new(tex.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = float(os.environ.get('PHOTO_EMIT', 0.55))
            # a matte photo print: no milky sheen from the room lights when the camera is right on it
            bs.inputs['Roughness'].default_value = 0.65
            if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.08
            if 'Coat Weight' in bs.inputs: bs.inputs['Coat Weight'].default_value = 0.0
    # --- camera (one continuous move; dissolve in from seg D's high wide view)
    sc.frame_set(fr(97.2)); bpy.context.view_layer.update()
    hb = next(b for b in y['arm'].pose.bones if b.name.split(':')[-1] == 'Head')
    yf = y['arm'].matrix_world @ hb.head + Vector((0, 0, 0.07))
    body = y['ms'][0]; gi = body.vertex_groups['Bip01 MNose']
    nix = [v.index for v in body.data.vertices if any(g.group == gi.index and g.weight > 0.5 for g in v.groups)][:40]
    dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); mm = oe.to_mesh()
    nose = sum((body.matrix_world @ mm.vertices[i].co for i in nix), Vector()) / len(nix); oe.to_mesh_clear()
    fdir = nose - (y['arm'].matrix_world @ hb.head); fdir.z = 0; fdir.normalize()
    side = Vector((-fdir.y, fdir.x, 0))
    sm0 = yf + fdir * 1.15 + side * 0.35 + Vector((0, 0, 0.12)); sm1 = yf + fdir * 1.0 + side * 0.30 + Vector((0, 0, 0.10))
    print('SEG_E face', tuple(round(v, 2) for v in yf), flush=True)
    ph = H['bedside_table_top'] + Vector((0, 0, 0.11))
    pp = H['photo_plane']; bpy.context.view_layer.update()
    pc = sum((pp.matrix_world @ v.co for v in pp.data.vertices), Vector()) / len(pp.data.vertices)
    pn = (pp.matrix_world.to_3x3() @ pp.data.polygons[0].normal).normalized()
    to_bed = (yf - pc); to_bed.z = 0
    if pn.dot(to_bed) < 0: pn = -pn                                  # the picture's front faces the room
    print('SEG_E photo', tuple(round(v, 2) for v in pc), tuple(round(v, 2) for v in pn), flush=True)
    # Zack D takes (TAKES.md): E1 bandages | (E2 X-ray: own scene) | E3 window | E4 bed arc | E5 reporters |
    # E6 memory bubble | E7 photo push. Each take: a key at its start and one frame before the next take ('cut' jumps).
    sc.frame_set(fr(85.3)); bpy.context.view_layer.update()
    def bp(n, tail=False):
        b = next(b for b in y['arm'].pose.bones if b.name.split(':')[-1] == n); return y['arm'].matrix_world @ (b.tail if tail else b.head)
    rw, rel, rsh = bp('RightHand'), bp('RightForeArm'), bp('RightArm')
    rhm = bp('RightHandMiddle1'); rfa = (rw + rel) / 2
    up_ = Vector((0, 0, 1)); fr_ = fdir - side * 0.15; fr_.normalize()           # front-right of her (her right arm side)
    def def_arc(ang, dist=1.55, up=0.32):
        d = Matrix.Rotation(math.radians(ang), 3, 'Z') @ fdir; return tuple(yf + d * dist + Vector((0, 0, up)))
    arc = def_arc
    lp_ = Vector(look_pt); dv = (lp_ - yf); dv.z = 0; dv.normalize(); sd_ = Vector((-dv.y, dv.x, 0))
    e4a = lp_ + dv * 0.45 + sd_ * 0.30 + Vector((0, 0, 0.12)); e4b = lp_ + dv * 0.15 + sd_ * 0.26 + Vector((0, 0, 0.08))
    bub_c = yf + side * 0.30 + Vector((0, 0, 0.42)) + fdir * 0.05
    # E3: straight through the middle of the window pane at y=+0.42 (the poles are at y = -0.85, 0, +0.85), aimed at the bed
    wc = H['window_center']; Pw = Vector((wc.x, wc.y + 0.42, wc.z)); Tw = Vector((-1.45, 1.1, 1.0)); dw = Pw - Tw
    keys = [
        (84.4, tuple(yf + fdir * 0.78 - side * 0.12 + up_ * 0.04), yf, 40),          # E1 her face: scratches, blood
        (85.6, tuple(yf + fdir * 0.64 - side * 0.10 + up_ * 0.03), yf, 40, 'lin'),
        (86.3 - CUT, tuple(rfa + fr_ * 0.60 + up_ * 0.32), rfa, 36, 'eio'),          # ...then down to her cast
        (86.3, tuple(rw + fr_ * 0.80 + up_ * 0.42), rw, 35, 'lin'),                    # E2 along the cast: wrist
        (87.5, tuple(rel + fr_ * 0.86 + up_ * 0.40), (rel + rw) / 2, 35, 'eio'),        # arm
        (88.5, tuple(rhm + fr_ * 0.72 + up_ * 0.42), (rhm + rw) / 2, 35, 'eio'),        # hand
        (89.9 - CUT, tuple(rhm + fr_ * 0.64 + up_ * 0.38), (rhm + rw) / 2, 35, 'lin'),
        (89.9, tuple(Pw + dw * 1.4), Tw, 26, 'cut'),                                   # E3 straight push through the pane
        (91.2, tuple(Pw + dw * 0.55), Tw, 28, 'eio'),                                 # slow approach...
        (92.0 - CUT, tuple(Pw - dw * 0.38), Tw, 28, 'lin'),                            # ...quick pass through the pane
        (92.0, tuple(e4a), yf, 40, 'cut'),                                # E4 over the asking reporter's shoulder: she looks at her
        (94.6 - CUT, tuple(e4b), yf, 42, 'eio'),
        (94.6, (-2.95, -2.05, 1.72), (-0.95, 0.25, 1.15), 24, 'cut'),      # E5 slide past the reporters
        (96.0 - CUT, (-2.75, -1.75, 1.66), (-1.15, 0.55, 1.15), 25, 'lin'),
        (96.0, tuple(yf + fdir * 1.75 + side * 0.25 + Vector((0, 0, 0.30))), yf + Vector((0, 0, 0.22)) + side * 0.12, 30, 'cut'),  # E6 memory bubble
        (98.4 - CUT, tuple(yf + fdir * 1.50 + side * 0.22 + Vector((0, 0, 0.28))), yf + Vector((0, 0, 0.22)) + side * 0.12, 30, 'lin'),
        (98.4, (-1.75, 0.95, 0.98), ph, 40, 'cut'),                       # E7 push to the photo ("darling" 99.4)
        (99.6, tuple(pc + pn * 0.45 + Vector((0, 0, 0.04))), pc, 50, 'eio'),
        (T_END, tuple(pc + pn * 0.165), pc, 50, 'eio'),                  # the photo fills the frame
    ]
    # E6: memory bubble from her head: she smiles at him through the glass, he bares his teeth back (C renders it)
    import effects
    mem = OUT + 'dream/memory_smile_back.png'
    if not os.path.exists(mem): mem = OUT + 'dream/dream_staring.png'; print('E6 MEMORY PICTURE MISSING: placeholder', flush=True)
    sc.frame_set(fr(96.0))
    cam = bk_cam.build(keys, FPS, f0, fr(T_END))
    sc.camera = cam
    effects.dream_bubble(mem, bub_c, 0.30, fr(96.0), fr(98.4) - 5, cam, tail_to=yf + side * 0.10 + Vector((0, 0, 0.14)))
    return dict(H=H, y=y, res=res, reps=reps, cam=cam, keys=keys)


T_END = 100.2     # E7 ends with the photo filling the frame; E8 starts on the same picture, now the real Bokito


def build_end():
    """beat 13: Bokito sits behind the Rotterdam glass, staring out; the camera keeps creeping in (to the last frame)"""
    import zoo_rotterdam, bk_gorilla
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    Z = zoo_rotterdam.build((0, 0, 0)); zoo_rotterdam.look(sc)
    g = C.gorilla(1.0); sc.render.fps = FPS
    gs = Z['gorilla_spot']
    # the window mirrored the path's brick wall as a hard band across him: soften the reflection (it stays glass)
    for sl in Z['glass'].material_slots:
        m = sl.material
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            # the hand-print/smudge layer covers the lower part with a visible edge across his body: off for this
            # close shot (the glass itself stays)
            if n.type == 'MIX_SHADER' and n.inputs[2].links and n.inputs[2].links[0].from_node.type == 'BSDF_PRINCIPLED' \
                    and abs(n.inputs[2].links[0].from_node.inputs['Transmission Weight'].default_value - 0.85) < 1e-3:
                for l in list(n.inputs[0].links): m.node_tree.links.remove(l)
                n.inputs[0].default_value = 0.0
            if n.type == 'BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value > 0.5:
                n.inputs['IOR'].default_value = float(os.environ.get('GLASS_IOR', 1.12))   # flat 5 cm pane: no visible refraction change
    seq = mocap.Sequence(); seq.add('ape_crouch', start=1.0, end=1.0 + (T1 - T_END) + 0.6)
    bk_gorilla.animate(g, seq, at=(gs.x, gs.y), heading=0.0, fps=FPS, down=0.35, reach=0.5, floor=gs.z)
    # the action starts at frame 1: shift it to the segment's frames
    act = g['arm'].animation_data.action; off = fr(T_END) - 1
    for fc in act.fcurves:
        for kp in fc.keyframe_points: kp.co.x += off; kp.handle_left.x += off; kp.handle_right.x += off
    import bk_motion_scan   # Solo Dec 21 scan: the fist re-plants popped his arms
    bk_motion_scan.smooth_bones(g['arm'], ('Shoulder', 'Arm', 'Hand'), fr(T_END), fr(T1), 2.5)
    sc.frame_set(fr(T_END)); dg = bpy.context.evaluated_depsgraph_get()
    me = g['ms'][0]; oe = me.evaluated_get(dg); mm = oe.to_mesh()
    pts = [me.matrix_world @ v.co for v in mm.vertices]; oe.to_mesh_clear()
    top = max(p.z for p in pts); fy = min(p.y for p in pts if p.z > top - 0.45)
    face = Vector((gs.x, fy + 0.10, top - 0.28))
    keys = [(T_END, (face.x - 0.45, -12.55, face.z - 0.55), face + Vector((0, 0, 0.05)), 34),     # E8 low, rising
            (102.3 - CUT, (face.x - 0.35, -12.4, face.z - 0.18), face, 36, 'eio'),
            (102.3, (face.x + 0.35, -12.35, face.z + 0.05), face, 40, 'cut'),                    # E9 slow push to the end
            (T1, (face.x + 0.12, -11.15, face.z + 0.02), face, 40, 'lin')]
    cam = bk_cam.build(keys, FPS, fr(T_END), fr(T1)); sc.camera = cam
    # the sun comes from behind the island: a big soft fill from the visitors' side so his face reads (as daylight
    # bouncing off the pale path would)
    L = bpy.data.lights.new('end_fill', 'AREA'); L.energy = float(os.environ.get('END_FILL', 260)); L.size = 3.0; L.color = (1.0, 0.97, 0.92)
    lo = bpy.data.objects.new('end_fill', L); sc.collection.objects.link(lo)
    lo.visible_glossy = False; lo.visible_camera = False; lo.visible_transmission = False
    import g_gorilla; g_gorilla.key_jaw(g['arm'], [(0, float(os.environ.get('END_JAW', -4))), (30, float(os.environ.get('END_JAW', -4)))])
    lo.location = face + Vector((0.8, -3.6, 1.4)); lo.rotation_euler = (face - lo.location).to_track_quat('-Z', 'Y').to_euler()
    if os.environ.get('GLIGHT', '1') == '1': bk_gorilla.light_rig(g, cam, 'segE2_bokito')   # Solo Dec 21: he must read as a gorilla
    print('END face', tuple(round(x, 2) for x in face), flush=True)
    return dict(Z=Z, g=g, cam=cam, keys=keys, face=face)


def render_setup(res_xy=(1920, 1080), samples=64):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res_xy; sc.render.fps = FPS
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False
    # speed without visible loss: adaptive sampling, sane bounce limits, keep the scene between frames
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(os.environ.get('NOISE', 0.02))
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 8; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.render.use_persistent_data = True


def face_fill(cam):
    """soft fill near the camera so faces and open mouths aren't dark in close-ups"""
    L = bpy.data.lights.new('cam_fill', 'AREA'); L.energy = 18; L.size = 0.6; L.color = (1.0, 0.97, 0.93)
    o = bpy.data.objects.new('cam_fill', L); bpy.context.scene.collection.objects.link(o)
    o.parent = cam; o.location = (0.25, 0.15, 0.0)
    o.visible_glossy = False


def parts():
    """(first frame, last frame, builder) of each scene in E, in video order (round 6: the cast, not the X-ray)"""
    return [(fr(T0), fr(T_END) - 1, 'hospital'), (fr(T_END), fr(T1), 'end')]


def make(kind, rx, ry, samples):
    S = build() if kind == 'hospital' else build_xray() if kind == 'xray' else build_end()
    render_setup((rx, ry), samples)
    if kind == 'hospital': face_fill(S['cam'])
    if kind == 'xray': bpy.context.scene.cycles.transparent_max_bounces = 64
    return S


# one still per take, mid-take (Zack D takes, TAKES.md)
STILL_TAKES = (('E1', 85.0, 'hospital', 'face_wounds'), ('E2', 88.0, 'hospital', 'full_cast'), ('E3', 91.2, 'hospital', 'window'),
               ('E4', 93.3, 'hospital', 'bed'), ('E5', 95.3, 'hospital', 'reporters'), ('E6', 97.2, 'hospital', 'memory_bubble'),
               ('E7', 99.6, 'hospital', 'photo'), ('E8', 101.2, 'end', 'bokito_low'), ('E9', 104.0, 'end', 'bokito_end'))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['stills']
    mode = a[0]
    rx, ry = (int(v) for v in os.environ.get('RES', '1920x1080').split('x'))
    spp = int(os.environ.get('SAMPLES', 64))
    if mode == 'photo':
        # the framed photo = the first frame of E8 (portrait crop): the push-in lands on it and E8 starts on the same picture
        build_end(); sc = bpy.context.scene; render_setup((1080, 1350), int(os.environ.get('SAMPLES', 64)))
        sc.frame_set(fr(T_END)); sc.render.filepath = OUT + 'stills/segE_photo_bokito_glass.png'; bpy.ops.render.render(write_still=True)
    elif mode == 'frames':
        # frames f0 f1 outdir: renders the part of [f0, f1] in each scene (skips existing files)
        f0, f1, od = int(a[1]), int(a[2]), a[3]; os.makedirs(od, exist_ok=True)
        for p0, p1, kind in parts():
            todo = [f for f in range(max(f0, p0), min(f1, p1) + 1) if not os.path.exists(os.path.join(od, '%05d.png' % f))]
            if not todo: continue
            make(kind, rx, ry, spp); sc = bpy.context.scene
            for f in todo:
                sc.frame_set(f); sc.render.filepath = os.path.join(od, '%05d.png' % f); bpy.ops.render.render(write_still=True)
    elif mode == 'stills':
        from PIL import Image
        os.makedirs(OUT + 'stills', exist_ok=True)
        only = os.environ.get('STILLS', '').split(',') if os.environ.get('STILLS') else None
        built = None
        for tk, t, kind, what in STILL_TAKES:
            if only and tk not in only: continue
            if built != kind: make(kind, rx, ry, spp); built = kind
            sc = bpy.context.scene; sc.frame_set(fr(t)); p = OUT + 'stills/segE_%s_%05.1fs_%s.png' % (tk, t, what)
            sc.render.filepath = p; bpy.ops.render.render(write_still=True)
            Image.open(p).convert('RGB').save(OUT + 'wip/segE_%s_%05.1fs_%s.jpg' % (tk, t, what), quality=88)
            print('STILL', p, flush=True)
    elif mode == 'scan':
        # Solo Dec 21: every frame, every character: smooth clip joins, no shaking, no snapping out of a hold
        import bk_motion_scan
        bad = 0
        for p0, p1, kind in parts():
            S = build() if kind == 'hospital' else build_xray() if kind == 'xray' else build_end()
            bad += len(bk_motion_scan.scan(p0, p1))
        print('SCAN TOTAL', bad, flush=True)
    elif mode == 'castcheck':
        S = build(); cast_check(S['y'], fr(T0), fr(T_END) - 1, int(os.environ.get('STEP', 1)))
    sys.stdout.flush(); os._exit(0)

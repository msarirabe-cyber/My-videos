"""crush_short - whole 19.9 s as one scene, hard-cut cameras.   usage: shots_c.py -- MODE OUT F0 F1
MODE = ps1 (frames 270x480 -> 540x960 PS1 pass) | check (a few frames, raw) | blend (save .blend)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cs import *
import shots as SH
from mathutils import Euler
from PIL import Image

END = fr(19.9)
S = {1: (fr(0.0), fr(1.54) - 1), 2: (fr(1.54), fr(3.70) - 1), 3: (fr(3.70), fr(5.30) - 1), 4: (fr(5.30), fr(7.60) - 1), 5: (fr(7.60), fr(10.0) - 1),
     6: (fr(10.0), fr(11.3) - 1), 7: (fr(11.3), fr(13.0) - 1), 8: (fr(13.0), fr(15.2) - 1), 9: (fr(15.2), fr(17.5) - 1), 10: (fr(17.5), END)}
XF = (fr(6.56), fr(6.56) + 12)        # red X on "regular way"
FART = fr(5.75); FART_END = fr(7.4)
SPARK = fr(16.56); HEARTS = fr(18.5); LOGO0 = S[3][0]
def noise(f, seed, a=1.0):
    r = np.random.default_rng(seed).uniform(0, 6.28, 4); return a * (0.55 * math.sin(2 * math.pi * f / 4.7 + r[0]) + 0.3 * math.sin(2 * math.pi * f / 2.9 + r[1]) + 0.15 * math.sin(2 * math.pi * f / 7.3 + r[2]))
def lerp(a, b, u): return a + (b - a) * u
def put(cam, f, loc, look, lens):
    cam.location = loc; q = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y'); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q; cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)

def make_puff(name, color, n=7, size=0.07):
    """cartoon puff: a clump of faceted flat spheres, flat emissive colour (PS1)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = 1.2
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], o_.inputs[0])
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root); rnd = np.random.default_rng(len(name))
    for i in range(n):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size * rnd.uniform(0.7, 1.15))
        o = obj_from_bm(bm, f'{name}_{i}', m)
        for p in o.data.polygons: p.use_smooth = False
        o.parent = root; o.location = Vector(rnd.normal(0, size * 0.55, 3)) * Vector((1, 1, 0.7))
    return root, em

def make_heart(name='HEART'):
    pat = ['.XX.XX.', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..', '...X...']
    m = bpy.data.materials.get('heartmat') or bpy.data.materials.new('heartmat'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.95, 0.07, 0.15, 1); em.inputs['Strength'].default_value = 1.0
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], o_.inputs[0])
    bm = bmesh.new(); px = 0.012
    for r, row in enumerate(pat):
        for c, ch in enumerate(row):
            if ch == 'X':
                x0, z0 = (c - 3.5) * px, (len(pat) - r) * px
                vs = [bm.verts.new((x0 + dx, 0, z0 + dz)) for dx, dz in ((0, 0), (px, 0), (px, px), (0, px))]; bm.faces.new(vs)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.008)
    return obj_from_bm(bm, name, m)

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, END
    root, bar = load_bar(); bar_lights(); table_push(S[2][0], S[4][1])
    arm, mmeshes, mobjs = load_man_seated(END + 40)
    wroot, warm, wme = load_woman(); seat_woman(wroot, warm, wme)
    wroot.location = Vector((WOM_X, SEAT_Y - 0.14, 0.9)); bpy.context.view_layer.update()
    for _ in range(6):
        z = lowest_over_seat(wme); wroot.location.z -= (z - SEAT_Z - 0.003); bpy.context.view_layer.update()
    allf = list(range(1, END + 1))
    sc.frame_set(2)
    HM = wpos(arm, 'Head') + Vector((0, 0.04, 0.10)); Wm = warm.matrix_world; dg = bpy.context.evaluated_depsgraph_get(); ee = wme.evaluated_get(dg); mm = ee.to_mesh(); hgi = {g.index for g in wme.vertex_groups if g.name == 'head'}
    hp = [ee.matrix_world @ mm.vertices[v.index].co for v in wme.data.vertices if v.groups and max(v.groups, key=lambda g: g.weight).group in hgi]; ee.to_mesh_clear()
    HW = sum(hp, Vector()) / len(hp)
    print('HEADS', HM, HW)
    # ---- man: keep eyes on her at first, then forward
    B.upright(arm, allf)
    # ---- the man's need-to-fart tremble (smoothed, intentional): ramps up in shot 2, peaks at the fart, then he clenches (smaller, tight)
    def amp(f):
        if f < S[2][0]: return 0.25 * ss((f - 14) / 20.0)
        if f < FART: return 1.0 + 1.5 * ss((f - S[2][0]) / 40.0)
        if f < S[5][0]: return 1.2 * (1 - ss((f - FART) / 8.0)) + 0.35
        return 0.25 * (1 - ss((f - S[6][0]) / 20.0))
    sh_bones = [(bone(arm, 'Spine1'), 4.0, 11), (bone(arm, 'Head'), 3.4, 13), (bone(arm, 'Neck'), 2.0, 14)]
    for f in allf:
        a_ = amp(f)
        if a_ < 0.01: continue
        sc.frame_set(f)
        for n_, deg, sd in sh_bones:
            pb = arm.pose.bones[n_]; pb.rotation_mode = 'QUATERNION'; q0 = pb.rotation_quaternion.copy()
            e = Euler((math.radians(deg * noise(f, sd, a_)), math.radians(deg * 0.5 * noise(f, sd + 50, a_)), math.radians(deg * 0.8 * noise(f, sd + 90, a_))))
            pb.rotation_quaternion = q0 @ e.to_quaternion(); pb.keyframe_insert('rotation_quaternion', frame=f)
    # whole-body jitter (tiny, on the armature object): the bench shakes him
    z0 = arm.location.z; x0 = arm.location.x
    for f in allf:
        a_ = amp(f)
        if a_ < 0.01: continue
        arm.location.x = x0 + 0.007 * noise(f, 21, a_); arm.location.z = z0 + 0.0 * a_; arm.keyframe_insert('location', index=0, frame=f); arm.keyframe_insert('location', index=2, frame=f)
    # ---- man faces
    for f, nm in ((1, 'neutral'), (S[1][0] + 18, 'smile'), (S[2][0], 'scared'), (S[2][0] + 20, 'angry'), (FART - 8, 'scream'), (FART + 6, 'shocked'), (S[4][0] + 30, 'neutral'),
                  (S[5][0], 'angry'), (S[6][0] + 8, 'eyes closed'), (fr(12.02), 'scream'), (fr(12.9), 'neutral'), (S[8][0] + 10, 'shocked'), (S[9][0] + 6, 'smile'), (S[10][0], 'big grin')):
        faces.key(mmeshes, f, nm)
    # ---- red face (flush) + ghost body, via object properties read in the material
    def key_prop(o, prop, pts):
        for f, v in pts: o[prop] = v; o.keyframe_insert(f'["{prop}"]', frame=f)
    gn = {g.name: g.index for o in mmeshes for g in o.vertex_groups}
    for o in mmeshes:
        for s_ in o.material_slots:
            m = s_.material; nt = m.node_tree
            bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
            if not bs: continue
            bs = bs[0]; lk = bs.inputs['Base Color'].links
            if not lk: continue
            src = lk[0].from_socket
            att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_type = 'OBJECT'; att.attribute_name = 'flush'
            geo = nt.nodes.new('ShaderNodeNewGeometry'); sz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sz.inputs[0])
            rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs[1].default_value = 1.23; rp.inputs[2].default_value = 1.29; nt.links.new(sz.outputs['Z'], rp.inputs[0]); rp.clamp = True
            mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(att.outputs['Fac'], mul.inputs[0]); nt.links.new(rp.outputs[0], mul.inputs[1])
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[7].default_value = (1.0, 0.32, 0.28, 1)
            nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
            # ghost: transparent mix
            outn = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]; sock = outn.inputs['Surface'].links[0].from_socket
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gm = nt.nodes.new('ShaderNodeMix'); gm.data_type = 'FLOAT'
            ga = nt.nodes.new('ShaderNodeAttribute'); ga.attribute_type = 'OBJECT'; ga.attribute_name = 'ghost'
            mxs = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(ga.outputs['Fac'], mxs.inputs[0]); nt.links.new(tr.outputs[0], mxs.inputs[1]); nt.links.new(sock, mxs.inputs[2]); nt.links.new(mxs.outputs[0], outn.inputs['Surface'])
    for o_m in mmeshes: key_prop(o_m, 'flush', [(1, 0.0), (S[2][0], 0.0), (S[2][0] + 30, 0.7), (FART, 1.0), (FART + 25, 0.4), (S[7][0], 0.3), (S[9][0], 0.0)])
    for o_m in mmeshes: key_prop(o_m, 'ghost', [(1, 1.0), (S[5][0] - 1, 1.0), (S[5][0] + 8, 0.28), (S[6][0] + 14, 0.28), (S[6][0] + 22, 1.0)])
    # ---- woman: expressions, head turns, thumbs-up
    wme['face'] = 8
    for f, nm in ((1, 'neutral'), (fr(0.9), 'flirty'), (S[2][0] + 14, 'neutral'), (S[4][0], 'side_glance'), (S[5][0], 'neutral'), (S[8][0] + 20, 'surprised'), (S[8][0] + 40, 'disgust'),
                  (S[9][0] + 4, 'surprised'), (SPARK + 4, 'happy'), (SPARK + 30, 'love'), (S[10][0], 'happy'), (HEARTS, 'love'), (fr(19.2), 'wink')):
        face_key(wme, f, nm)
    P = warm.pose.bones; base_head = P['head'].matrix.copy(); base_neck = P['neck'].matrix.copy()
    def spin(pb, base, ang, axis='Z'):
        W = warm.matrix_world; h = W @ pb.head; R = Matrix.Rotation(math.radians(ang), 4, axis)
        pb.matrix = W.inverted() @ (Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ (W @ base)); bpy.context.view_layer.update()
    # her head: toward him early (towards -X = her right turn..), toward the puff on "stinking", nods on "freshener"
    def yaw(f):
        a = 0.0
        a += 22 * ss((f - fr(0.3)) / 10.0) * (1 - ss((f - fr(1.3)) / 8.0))                      # glances at him on "crush"
        a += -34 * ss((f - (S[8][0] + 12)) / 8.0) * (1 - ss((f - (S[9][0] + 30)) / 14.0))         # turns toward the puff
        a += 0 * f
        return a
    def nod(f): return 7 * math.sin(max(0, f - SPARK) * 0.35) * ss((f - SPARK) / 4.0) * (1 - ss((f - SPARK - 26) / 6.0))
    for f in allf:
        sc.frame_set(f)
        for pb, base in ((P['neck'], base_neck), (P['head'], base_head)):
            pb.matrix = base; bpy.context.view_layer.update()
        spin(P['head'], base_head, yaw(f)); 
        if abs(nod(f)) > 0.01: spin(P['head'], P['head'].matrix.copy(), nod(f), 'X')
        P['head'].keyframe_insert('rotation_quaternion', frame=f)
    P2 = warm.pose.bones; names = ('arm.R', 'forearm.R', 'hand.R'); bases = {n: P2[n].matrix.copy() for n in names}
    def wd(v): return Vector((-v[0], -v[1], v[2]))                 # rest-frame direction -> world (she is turned 180 degrees)
    seat = {'arm.R': (-0.16, -0.10, -1.0), 'forearm.R': (0.0, -0.9, -0.40), 'hand.R': (0.0, -0.9, -0.3)}
    up = {'arm.R': (-0.25, -0.55, -0.8), 'forearm.R': (-0.05, -0.10, 1.0), 'hand.R': (-0.05, -0.10, 1.0)}
    TU = fr(17.7)
    for f in [x for x in allf if x >= TU - 1]:
        sc.frame_set(f); u = ss((f - TU) / 8.0)
        for n in names: P2[n].matrix = bases[n]; bpy.context.view_layer.update()
        for n in names:
            d = (Vector(seat[n]).lerp(Vector(up[n]), u)).normalized(); aim(warm, P2[n], wd(d)); P2[n].keyframe_insert('rotation_quaternion', frame=f)
    return dict(sc=sc, arm=arm, mmeshes=mmeshes, warm=warm, wme=wme, wroot=wroot, HM=HM, HW=HW, bar=bar, mobjs=mobjs)

def effects(ctx):
    sc = ctx['sc']; arm = ctx['arm']; HM = ctx['HM']; HW = ctx['HW']; out = {'props': []}
    # butt-side fart puff (shot 4)
    sc.frame_set(2); hips = wpos(arm, 'Hips')
    seat_pt = Vector((hips.x + 0.07, SEAT_Y - 0.22, SEAT_Z + 0.05))
    pf, em = make_puff('FART', (0.42, 0.78, 0.12), 8, 0.075)
    for f in range(FART - 1, FART_END + 1):
        u = (f - FART) / (FART_END - FART)
        if f < FART: pf.scale = (1e-4,) * 3
        else: pf.scale = (0.3 + 0.9 * ease_out(min(1, u * 1.5)),) * 3
        pf.location = seat_pt + Vector((0.8 * ease_out(u), 0.5 * ease_out(u), 0.3 * ease_out(u)))
        pf.keyframe_insert('location', frame=f); pf.keyframe_insert('scale', frame=f)
        pf.rotation_euler = (0, 0, u * 2.2); pf.keyframe_insert('rotation_euler', frame=f)
    pf.scale = (1e-4,) * 3; pf.keyframe_insert('scale', frame=FART_END + 1); pf.keyframe_insert('scale', frame=1)
    pf.location = seat_pt; pf.keyframe_insert('location', frame=1)
    # climbing puff: belly -> chest -> throat -> mouth -> out into the air between them -> mint
    sc.frame_set(S[5][0]); head = wpos(arm, 'Head'); belly = wpos(arm, 'Hips', tail=True) + Vector((0, 0.07, -0.02)); chest = wpos(arm, 'Spine1', tail=True) + Vector((0, 0.06, -0.05))
    mouth = HM + Vector((0, 0.07, -0.045)); neck_p = wpos(arm, 'Neck') + Vector((0, 0.04, 0.02)); air = Vector((-5.62, 19.02, 1.34))
    cp, cem = make_puff('CLIMB', (0.42, 0.78, 0.12), 7, 0.05)
    keys = [(S[5][0] - 3, belly, 0.0), (S[5][0] + 4, belly, 1.0), (fr(9.0), chest, 1.0), (S[6][0], neck_p, 0.9), (fr(10.8), mouth, 0.8), (fr(12.02), mouth, 0.7), (fr(12.2), mouth + (air - mouth) * 1.0 + Vector((0, 0.1, -0.12)), 0.75), (fr(12.9), mouth + (air - mouth) * 1.0 + Vector((0, 0.1, -0.12)), 0.75),
            (S[8][0] + 8, air, 1.4), (S[9][0], air, 1.4), (SPARK - 1, air, 1.4), (SPARK, air, 0.01)]
    for (f0, p0, s0), (f1, p1, s1) in zip(keys[:-1], keys[1:]):
        for f in range(f0, f1 + 1):
            u = ss((f - f0) / max(1, f1 - f0)); cp.location = p0.lerp(p1, u) + (Vector((0.012 * math.sin(f * 0.6), 0, 0.012 * math.cos(f * 0.5))) if f > S[5][0] else Vector())
            sz = lerp(s0, s1, u); cp.scale = (max(1e-4, sz),) * 3; cp.rotation_euler = (0, 0, f * 0.1)
            for dp in ('location', 'scale', 'rotation_euler'): cp.keyframe_insert(dp, frame=f)
    cp.scale = (1e-4,) * 3; cp.keyframe_insert('scale', frame=1); cp.keyframe_insert('scale', frame=END)
    # the climbing puff turns to mint after the sparkles: colour keyed
    col = cem.inputs['Color']
    for f, c in ((1, (0.42, 0.78, 0.12)), (S[8][0] + 30, (0.42, 0.78, 0.12)), (S[9][0] + 2, (0.45, 0.95, 0.62))): col.default_value = (*c, 1); col.keyframe_insert('default_value', frame=f)
    # mint sparkles at "mouth freshener": reuse the snake video's cartoon pop, mint-tinted
    sp = SH.make_sparkle(air, SPARK, 14)
    for o in sp:
        for m_ in o.data.materials:
            if m_ and m_.use_nodes:
                b = m_.node_tree.nodes.get('Principled BSDF')
                if b: b.inputs['Base Color'].default_value = (0.55, 1.0, 0.8, 1); b.inputs['Emission Color'].default_value = (0.55, 1.0, 0.85, 1)
    # hearts out of her
    hs = []
    rnd = np.random.default_rng(4)
    for i in range(12):
        h = make_heart(f'HEART{i}'); st = HEARTS + int(i * 1.6); p0 = HW + Vector((rnd.uniform(-0.18, 0.18), -0.12, -0.25 + rnd.uniform(-0.05, 0.1)))
        for f in range(st - 1, END + 1):
            u = max(0.0, (f - st) / 30.0)
            h.location = p0 + Vector((0.12 * math.sin(u * 5 + i) + 0.04 * i - 0.2, -0.1 * u, 0.9 * u)); s_ = 0.0001 if f < st else min(1.0, (f - st) / 4.0) * 2.2
            h.scale = (max(1e-4, s_),) * 3; h.rotation_euler = (0, 0, math.radians(8) * math.sin(u * 6 + i))
            for dp in ('location', 'scale', 'rotation_euler'): h.keyframe_insert(dp, frame=f)
        hs.append(h)
    sp2 = SH.make_sparkle(HM + Vector((0, 0.09, -0.05)), fr(17.8), 8) + SH.make_sparkle(HM + Vector((0.03, 0.09, -0.05)), fr(18.5), 8)
    for o in sp2:
        for m_ in o.data.materials:
            b = m_.node_tree.nodes.get('Principled BSDF') if m_ and m_.use_nodes else None
            if b: b.inputs['Base Color'].default_value = (0.7, 1.0, 0.9, 1)
    return dict(props=[pf, cp] + sp + sp2 + hs)

def cameras(ctx):
    sc = ctx['sc']; cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.03
    HM = ctx['HM']; HW = ctx['HW']; mid = Vector(((MAN_X + WOM_X) / 2, SEAT_Y, 1.12))
    air = Vector((-5.78, 18.78, 1.42))
    arm_ = ctx['arm']; need = [f for sh in (2, 3, 6, 7) for f in range(S[sh][0], S[sh][1] + 1)]; raw = {}
    for f in need: sc.frame_set(f); raw[f] = wpos(arm_, 'Head') + Vector((0, 0.04, 0.07))
    sm = SH.smooth_vecs([raw[f] for f in need], 5.0); Hf = dict(zip(need, sm))
    def tgt(t_, f):
        return Hf[f] + Vector(t_[1]) if isinstance(t_, tuple) and t_[0] == 'H' else Vector(t_)
    def move(shot, a, b, ease=True):
        f0, f1 = S[shot]
        for f in range(f0, f1 + 1):
            u = (f - f0) / max(1, f1 - f0); u = ss(u) * 0.35 + u * 0.65 if ease else u
            put(cam, f, Vector(a[0]).lerp(Vector(b[0]), u), tgt(a[1], f).lerp(tgt(b[1], f), u), lerp(a[2], b[2], u))
    move(1, ((-5.0, 21.0, 1.5), mid, 26), ((-5.9, 19.7, 1.32), HW, 34))                         # push-in; she is big on "crush"
    H0 = ('H', (0, 0, 0)); move(2, ((-5.1, 19.6, 1.36), H0, 60), ((-5.38, 19.1, 1.30), H0, 80))                       # slow push-in to his shaking face
    move(3, ((-5.38, 19.1, 1.30), H0, 80), ((-5.32, 19.0, 1.29), ('H', (0.02, 0, 0)), 84))   # same framing, gentle creep (logo pops in)
    b = Vector((-5.45, 17.98, 0.52))
    move(4, ((-3.9, 19.5, 1.5), Vector((-5.2, 18.1, 0.5)), 32), ((-4.2, 19.7, 1.45), Vector((-5.0, 18.3, 0.6)), 34))                          # low slide to his rear on the bench
    move(5, ((-5.45, 20.2, 0.95), Vector((-5.45, 18.1, 0.95)), 34), ((-5.45, 19.7, 1.3), Vector((-5.45, 18.1, 1.1)), 36))    # rising crane, see-through
    move(6, ((-5.45, 19.45, 1.28), ('H', (0, 0, -0.10)), 52), ((-5.45, 19.1, 1.27), ('H', (0, 0, -0.08)), 58))     # throat/chin push-in
    move(7, ((-5.45, 18.95, 1.24), ('H', (0, 0.03, -0.095)), 52), ((-5.45, 18.82, 1.23), ('H', (0, 0.03, -0.095)), 56))                    # macro creep
    move(8, ((-4.6, 20.0, 1.42), Vector((-5.85, 18.6, 1.42)), 34), ((-4.9, 19.7, 1.42), Vector((-5.9, 18.5, 1.42)), 36))                        # slide toward the puff / her
    def orbit(a0, a1, f0, f1, r=1.15, c=Vector((-6.05, 18.4, 1.38)), lens=38):
        for f in range(f0, f1 + 1):
            u = ss((f - f0) / max(1, f1 - f0)); a = math.radians(lerp(a0, a1, u)); put(cam, f, c + Vector((r * math.sin(a), r * math.cos(a), 0.1)), c, lens)
    orbit(-6, 26, *S[9])                                                                       # slow orbit around her and the puff
    f0, f1 = S[10]
    for f in range(f0, f1 + 1):                                                                # pull-back: his sparkly smile + her thumbs-up + hearts
        u = (f - f0) / (f1 - f0); put(cam, f, Vector((-5.8, 19.3, 1.28)).lerp(Vector((-5.8, 20.7, 1.36)), u), mid.lerp(Vector((mid.x, mid.y, 1.2)), u), lerp(34, 26, u))
    return cam

def red_x(img, f):
    from PIL import ImageDraw
    if not (XF[0] <= f <= XF[1]): return img
    k = f - XF[0]; s = [1.7, 1.25, 1.0][k] if k < 3 else 1.0
    W, H = img.size; cx, cy = W / 2, H * 0.40; r = W * 0.16 * s; w = max(3, int(W * 0.045 * s)); d = ImageDraw.Draw(img)
    for a, b in (((cx - r, cy - r), (cx + r, cy + r)), ((cx - r, cy + r), (cx + r, cy - r))): d.line([a, b], fill=(200, 16, 16), width=w)
    return img

def logo(img, f):
    if not (S[3][0] <= f < S[3][0] + 38): return img
    lg = Image.open(f'{VID}/graphics/logo/logo_{f - S[3][0] + 1:04d}.png').convert('RGBA').resize(img.size, Image.NEAREST)
    return Image.alpha_composite(img.convert('RGBA'), lg).convert('RGB')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTD = a[0], a[1]; F0, F1 = int(a[2]), int(a[3]); LIST = [int(x) for x in a[4:]]
    os.makedirs(OUTD, exist_ok=True)
    ctx = build(); fx = effects(ctx); cam = cameras(ctx); sc = ctx['sc']
    B.ps1_apply(ctx['bar'], 128, 0.5)
    import time
    if os.environ.get('FAST'):
        for L in bpy.data.lights:
            if L.type == 'AREA': L.use_shadow = (L.energy > 180)
        sc.eevee.use_gtao = False
    ps1.textures([o for o in fx['props'] if o.type == 'MESH'], 32)
    if MODE == 'blend': bpy.ops.wm.save_as_mainfile(filepath=f'{OUTD}/crush.blend'); os._exit(0)
    for f in (LIST or range(F0, F1 + 1)):
        if os.path.exists(f'{OUTD}/f_{f:04d}.png'): continue
        t0_ = time.time(); sc.frame_set(f); B.render(f'{OUTD}/lo_{f:04d}.png', 270, 480, int(os.environ.get('SPL', 8)) * (3 if S[5][0] <= f < S[7][0] - 40 else 1)); print('FRAMETIME', f, round(time.time() - t0_, 1), flush=True)
        im = Image.open(f'{OUTD}/lo_{f:04d}.png').convert('RGB'); im = red_x(im, f)
        arr = ps1.post_array(np.array(im), (540, 960)); im = logo(Image.fromarray(arr), f); im.save(f'{OUTD}/f_{f:04d}.png')
    os._exit(0)

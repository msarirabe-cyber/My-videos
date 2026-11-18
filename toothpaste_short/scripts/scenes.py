"""Scenes C-M: characters, props and cameras.  Called from build.py after scenes A/B."""
import bpy, math, random
from mathutils import Vector, Matrix, Quaternion, Euler
import sets, anim, common, rig
from anim import Track, Shot, idle, walk, Path, FPS, ease
from prep import mat


def F(t):
    return int(round(t * FPS))


O = sets.OFFICE
FANP = Vector((sets.FAN_X, 0.62, 0))
PARK = Vector((0, 60, -30))
EMPTIES = (25, 30, 50)        # boxes the robots "miss"


def box_x(i, t):
    return sets.BOX_X0[i] + sets.BELT_V * t


# ======================================================================= helpers
class Actor:
    """Per-frame segments: fn(t, f) -> (pose, loc, yaw).  Root keys are CONSTANT (teleports allowed)."""
    def __init__(self, c):
        self.c = c
        self.segs = []

    def seg(self, f0, f1, fn):
        self.segs.append((f0, f1, fn))

    def bake(self, last):
        c = self.c
        for f in range(0, last + 1):
            s = next((x for x in self.segs if x[0] <= f <= x[1]), None)
            if s is None:
                anim.key_root_raw(c, f, PARK, 0.0)
                continue
            P, loc, yaw = s[2](f / FPS, f)
            anim.key_root_raw(c, f, loc, yaw)
            c.apply(P, frame_no=f)
        for fc in sets.fcurves(c.root.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'


def merge(base, over):
    out = dict(base); out.update(over)
    return out


def addv(a, b):
    return tuple(x + y for x, y in zip(a, b))


def key_vis(objs, ranges):
    anim.key_visible(objs, ranges, 0)


def tree(o):
    return [o] + list(o.children_recursive)


def to_char(c_loc, yaw, w):
    return Quaternion((0, 0, 1), -yaw) @ (Vector(w) - Vector(c_loc))


# ======================================================================= main
def build(S, F_, OFF, BATH, LET, worker, ceo, engs, customer, bear, cam, LAST, shots, whips, worker_segs=()):
    rnd = random.Random(9)
    NF = 1455
    # ------------------------------------------------ visibility of the scale / fan / pile across time
    scale = F_['scale']; fan = F_['fan']; pile = F_['pile']
    key_vis(tree(scale['root']), [(0, 126), (556, NF)])
    fan_objs = tree(fan['root'])
    key_vis(fan_objs, [(0, 126), (986, 1140), (1223, NF)])
    key_vis(pile['objs'] + [bpy.data.objects['pile_floor']], [(0, 126), (986, 1140), (1223, NF)])
    # fan rotor speed profile (rev/s): spinning, then off before it's plugged in (L), then on
    rot = fan['rotor']
    if rot.animation_data:
        rot.animation_data_clear()
    ang = 0.0
    for f in range(0, NF + 1):
        if f < 1250 and f >= 1223:
            sp = 0.0
        elif 1250 <= f < 1270:
            sp = 14.0 * (f - 1250) / 20
        else:
            sp = 14.0
        ang += 2 * math.pi * sp / FPS
        rot.rotation_euler = (0, ang, 0)
        rot.keyframe_insert('rotation_euler', index=1, frame=f)
    sets.lin(rot)
    # move the power strip onto the belt frame (worker plugs the fan in at hip height)
    strip = bpy.data.objects['power_strip']; plug = bpy.data.objects['fan_plug']
    strip.parent = None; plug.parent = None
    strip.location = (sets.FAN_X + 0.16, 0.62, 0.865); strip.rotation_euler = (0, 0, math.pi / 2)
    strip.scale = (1, 1, 1)
    cord = bpy.data.objects['fan_cord']
    cd = cord.data
    cd.splines.clear()
    sp = cd.splines.new('POLY')
    pts = [(0.08, 0.10, 0.86), (0.12, 0.11, 0.90), (0.15, 0.08, 0.96), (0.16, 0.05, 0.95), (0.16, 0.04, 0.935)]
    sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1)
    hk = cord.modifiers.new('hook', 'HOOK'); hk.object = plug
    hk.vertex_indices_set([len(pts) - 1])
    hk.center = Vector(pts[-1])
    plug_home = Vector((sets.FAN_X + 0.16, 0.66, 0.91))
    plug.location = plug_home; plug.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    hk.matrix_inverse = plug.matrix_world.inverted() @ cord.matrix_world

    # ------------------------------------------------ alarm flashing (F3 and the K flashback)
    siren = bpy.data.materials['siren_red']; sb = siren.node_tree.nodes['Principled BSDF']
    green = bpy.data.materials['green_led']; gb = green.node_tree.nodes['Principled BSDF']
    light = scale['light'].data
    sb.inputs['Emission Strength'].default_value = 0.5
    sb.inputs['Emission Strength'].keyframe_insert('default_value', frame=0)
    gb.inputs['Emission Color'].keyframe_insert('default_value', frame=0)
    light.energy = 0; light.keyframe_insert('energy', frame=0)
    lasers = scale['lasers']
    for a, b in ((F(21.3), F(23.0)), (F(38.0), F(40.75))):
        for f in range(a, b + 1, 4):
            on = ((f - a) // 4) % 2 == 0
            sb.inputs['Emission Strength'].default_value = 25 if on else 2
            sb.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
            gb.inputs['Emission Color'].default_value = (1, 0.03, 0.02, 1) if on else (0.25, 0.0, 0.0, 1)
            gb.inputs['Emission Color'].keyframe_insert('default_value', frame=f)
            light.energy = 900 if on else 80
            light.keyframe_insert('energy', frame=f)
        sb.inputs['Emission Strength'].default_value = 0.5
        sb.inputs['Emission Strength'].keyframe_insert('default_value', frame=b + 1)
        gb.inputs['Emission Color'].default_value = (0.1, 1, 0.3, 1)
        gb.inputs['Emission Color'].keyframe_insert('default_value', frame=b + 1)
        light.energy = 0; light.keyframe_insert('energy', frame=b + 1)
    for act in (siren.node_tree.animation_data.action, green.node_tree.animation_data.action, light.animation_data.action):
        for fc in sets.fcurves(act):
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'
    siren_obj = scale['siren']; siren_obj.rotation_mode = 'XYZ'
    key_vis(lasers, [(0, 126), (F(19.6), F(23.0)), (F(38.0), F(40.75)), (F(43.7), NF)])

    # ------------------------------------------------ X-ray material for the empty box in C
    xr = bpy.data.materials.new('xray'); xr.use_nodes = True; nt = xr.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    orig = nt.nodes.new('ShaderNodeBsdfPrincipled')
    img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(sets.os.path.join(sets.TEX, 'box_side.png'), check_existing=True)
    nt.links.new(img.outputs[0], orig.inputs['Base Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.2, 0.9, 1.0, 1); em.inputs[1].default_value = 3.0
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    mx2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], mx2.inputs[0]); nt.links.new(tr.outputs[0], mx2.inputs[1]); nt.links.new(em.outputs[0], mx2.inputs[2])
    val = nt.nodes.new('ShaderNodeValue'); val.name = 'xray_amt'; val.outputs[0].default_value = 0.0
    nt.links.new(val.outputs[0], mix.inputs[0]); nt.links.new(orig.outputs[0], mix.inputs[1]); nt.links.new(mx2.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    xr.surface_render_method = 'BLENDED'
    for f, v in ((0, 0.0), (F(10.30), 0.0), (F(10.55), 1.0), (F(11.4), 1.0), (F(11.42), 0.0)):
        val.outputs[0].default_value = v; val.outputs[0].keyframe_insert('default_value', frame=f)
    eb = sets.BOXES[25]
    for o in [eb['obj']] + eb['flaps']:
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = xr

    # ======================================================================= C  7.30-11.40
    shots.append(Shot(220, 293, [(0.0, (-10.2, -2.5, 1.75), (-7.6, 0.2, 1.1), 24),
                                 (0.5, (-8.0, -2.45, 1.65), (-5.9, 0.0, 1.05), 24),
                                 (1.0, (-5.4, -2.4, 1.55), (-3.0, 0.0, 1.0), 24)], 'linear'))
    whips.append((289, 293, -50, 0))
    t_a, t_b = 9.8, 11.4
    xa, xb = box_x(25, t_a), box_x(25, t_b)
    shots.append(Shot(294, 342, [(0.0, (xa - 1.6, -1.4, 1.65), (xa + 0.4, 0, 0.95), 26),
                                 (0.45, (box_x(25, 10.5) - 0.7, -0.8, 1.45), (box_x(25, 10.5), 0, 0.92), 28),
                                 (1.0, (xb - 0.02, -0.02, 1.07), (xb + 0.02, 0.0, 0.85), 30)], 'in'))
    whips.append((338, 342, 0, -60))

    # ======================================================================= D  11.40-13.50  customer + letters
    cu = Actor(customer)
    B = sets.BATH
    croot = B + Vector((0.0, 0.08, 0)); cyaw = math.pi
    cbox = bpy.data.objects.new('cust_box', bpy.data.meshes['box_mesh']); S.collection.objects.link(cbox)
    cbox.scale = (0.6, 0.6, 0.6)
    cfl = []
    for sgn in (-1, 1):
        fl = bpy.data.objects.new(f'cust_flap{sgn}', bpy.data.meshes['flap_mesh']); S.collection.objects.link(fl)
        fl.parent = cbox; fl.location = (0, sgn * sets.BOX[1] / 2, sets.BOX[2]); fl.rotation_euler = (0, 0, 0 if sgn > 0 else math.pi)
        fl.rotation_mode = 'XYZ'
        fl.rotation_euler[0] = 0.0; fl.keyframe_insert('rotation_euler', index=0, frame=345)
        fl.rotation_euler[0] = math.radians(-120); fl.keyframe_insert('rotation_euler', index=0, frame=356)
        cfl.append(fl)
    ctr = Track()
    ctr.key(0.0, hand_L=(0.13, -0.30, 1.13), hand_R=(-0.13, -0.30, 1.13), head=(0.25, 0, 0), torso=(0.05, 0, 0),
            palm_L=(-1, 0, 0.2), palm_R=(1, 0, 0.2), hdir_L=(0, -1, 0.1), hdir_R=(0, -1, 0.1))
    ctr.key(0.45, head=(0.45, 0, 0), torso=(0.12, 0, 0))                      # peeks in: nothing!
    ctr.key(0.80, head=(0.5, 0.0, 0.0), hand_L=(0.13, -0.31, 1.14), hand_R=(-0.13, -0.31, 1.14))
    ctr.key(0.86, 'smooth', hand_L=(0.42, -0.22, 1.18), hand_R=(-0.42, -0.22, 1.18), palm_L=(-0.3, -1, 0), palm_R=(0.3, -1, 0),
            hdir_L=(0.6, -0.3, 0.6), hdir_R=(-0.6, -0.3, 0.6))
    ctr.key(0.97, 'out', hand_L=(0.36, -0.10, 1.70), hand_R=(-0.36, -0.10, 1.70), head=(-0.25, 0, 0), torso=(-0.12, 0, 0),
            palm_L=(0, -1, 0.3), palm_R=(0, -1, 0.3), hdir_L=(0.3, -0.1, 1), hdir_R=(-0.3, -0.1, 1))
    ctr.key(1.4, hand_L=(0.40, -0.12, 1.74), hand_R=(-0.40, -0.12, 1.74), head=(-0.3, 0.12, 0.0))

    def cust_fn(t, f):
        tt = t - 11.4
        P = idle(customer, t, seed=0.7, amount=0.6)
        o = ctr.at(tt)
        for k, v in o.items():
            P[k] = Vector(v) if k.startswith(('hand_', 'palm_', 'hdir_')) else v
        P['curl_L'] = P['curl_R'] = (0.45, 0.55, 0.6, 0.6, 0.6) if tt < 0.9 else (0.05, 0.05, 0.05, 0.05, 0.05)
        P['pole_L'] = (0.6, 0.3, -0.6); P['pole_R'] = (-0.6, 0.3, -0.6)
        if tt > 0.9:
            P['head'] = addv(P['head'], (0, 0, 0.12 * math.sin(tt * 18)))   # angry head shake
        return P, croot, cyaw
    cu.seg(F(11.4), F(13.5), cust_fn)
    cu.bake(LAST)
    customer.cu = cu
    # box held between her hands until 12.3 s, then dropped onto the counter
    S.frame_set(F(11.4)); bpy.context.view_layer.update()
    hl = anim.bone_world(customer, 'LeftHand').translation; hr = anim.bone_world(customer, 'RightHand').translation
    cbox.location = (hl + hr) / 2 + Vector((0, 0.0, -0.07)); cbox.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    off = anim.hold(cbox, customer, 'LeftHand', F(11.4), F(12.3))
    S.frame_set(F(12.3))
    p0 = cbox.location.copy(); q0 = cbox.rotation_quaternion.copy()
    land = croot + Vector((0.42, -0.05, 0.0))
    for f in range(F(12.3) + 1, F(12.62) + 1):
        u = (f - F(12.3)) / (F(12.62) - F(12.3))
        p = p0.lerp(land, u); p.z = p0.z + (land.z - p0.z) * u * u + 0.05 * math.sin(math.pi * u)
        cbox.location = p
        cbox.rotation_quaternion = q0.slerp(Euler((0, 0, 0.4)).to_quaternion(), min(1, u * 1.2))
        cbox.keyframe_insert('location', frame=f); cbox.keyframe_insert('rotation_quaternion', frame=f)
    key_vis([cbox] + cfl, [(F(11.4), F(13.5))])
    face = croot + Vector((0, 0, 1.45))
    shots.append(Shot(343, 384, [(0.0, (B.x + 0.62, 0.86, 1.62), face + Vector((0, 0, -0.30)), 20),
                                 (0.6, (B.x + 0.42, 0.84, 1.58), face + Vector((0, 0, -0.12)), 22),
                                 (1.0, (B.x + 0.22, 0.80, 1.52), face, 26)], 'out'))
    whips.append((380, 384, 55, 0))
    # letters raining onto the pile + ringing phone
    L = sets.LETTERS
    lm = bpy.data.materials['letter']
    for k in range(14):
        p = sets.plane(f'rain_letter{k}', 0.21, 0.28, (0, 0, 0), lm, sets.col('letters'))
        st = 385 + k
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.25, 0.3)
        for f, z, r in ((0, 3.0, 0.0), (st, 2.3, 0.0), (st + 8, 0.80 + 0.2 + k * 0.004, rnd.uniform(-1, 1))):
            p.location = L + Vector((x, y, z)); p.rotation_euler = (rnd.uniform(-0.3, 0.3) * (f < st + 8), 0, r)
            p.keyframe_insert('location', frame=f); p.keyframe_insert('rotation_euler', frame=f)
    hs = LET['handset']
    for f in range(385, 406):
        hs.location = (0, 0, 0.11 + (0.03 if (f // 2) % 2 else 0.0)); hs.rotation_euler = (0, 0, 0.15 * math.sin(f * 2.1))
        hs.keyframe_insert('location', frame=f); hs.keyframe_insert('rotation_euler', frame=f)
    ph = LET['phone']
    shots.append(Shot(385, 405, [(0.0, (L.x - 0.2, -1.5, 1.7), (L.x + 0.3, 0.1, 0.85), 24),
                                 (1.0, (L.x + 0.35, -0.55, 1.15), (L.x + 0.62, 0.2, 0.88), 30)], 'out'))
    whips.append((401, 405, -60, 0))

    # ======================================================================= E  13.50-16.15  snap + strut
    ce = Actor(ceo)
    E_pos = Vector((8.6, -4.6, 0)); E_yaw = math.radians(15)
    etr = Track()
    etr.key(0.0, hand_R=(-0.30, -0.12, 1.22), curl_R=(0.4, 0.3, 0.5, 0.8, 0.8))
    etr.key(0.25, 'out', hand_R=(-0.36, -0.20, 1.42), curl_R=(0.55, 0.15, 0.55, 0.9, 0.9))
    etr.key(0.38, curl_R=(0.55, 0.15, 0.6, 0.9, 0.9))
    etr.key(0.42, 'linear', curl_R=(0.15, 0.2, 1.0, 0.95, 0.95), hand_R=(-0.35, -0.22, 1.40))  # SNAP
    etr.key(0.7, hand_R=(-0.36, -0.22, 1.37))

    def ceo_E(t, f):
        tt = t - 13.5
        P = idle(ceo, t, seed=0.2)
        o = etr.at(tt)
        P['hand_R'] = Vector(o['hand_R']); P['curl_R'] = o['curl_R']
        P['palm_R'] = Vector((0.3, -0.9, 0.2)); P['hdir_R'] = Vector((-0.2, -0.2, 1))
        P['pole_R'] = (-1.0, 0.3, -0.5)
        P['head'] = addv(P['head'], (-0.06, 0, 0.0))
        return P, E_pos, E_yaw
    ce.seg(F(13.5), F(14.25), ceo_E)
    shots.append(Shot(406, 424, [(0.0, (E_pos.x - 0.25, E_pos.y - 1.25, 1.55), E_pos + Vector((-0.12, 0, 1.45)), 30),
                                 (1.0, (E_pos.x - 0.35, E_pos.y - 0.95, 1.58), E_pos + Vector((-0.15, 0, 1.48)), 36)], 'out'))
    whips.append((420, 424, 60, 0))
    # engineers strut toward the camera (slow motion)
    starts = [Vector((14.5, -3.0, 0)), Vector((14.0, -4.0, 0)), Vector((14.8, -5.0, 0))]
    for i, e in enumerate(engs):
        a = Actor(e); e.actor = a
        pth = Path([starts[i], starts[i] + Vector((-3.6, 0, 0))])

        def eng_E(t, f, pth=pth, e=e, i=i):
            P, loc, yaw = walk(e, pth, t, 14.15 + 0.05 * i, 16.15, step=0.40, lift=0.07, arm_swing=0.20, ease_kind='linear', strut=1.0)
            P['head'] = addv(P['head'], (-0.10, 0, 0))
            return P, loc, yaw
        a.seg(F(14.1), F(16.15), eng_E)
    mid = Vector((12.4, -4.0, 1.2))
    shots.append(Shot(425, 485, [(0.0, (8.6, -3.4, 0.55), mid + Vector((0, 0, 0.3)), 22),
                                 (0.55, (9.0, -5.6, 1.6), mid, 22),
                                 (1.0, (9.8, -7.0, 2.8), mid, 24)], 'smooth'))
    whips.append((481, 485, -55, 10))

    # ======================================================================= F  16.15-23.00
    stacks = OFF['stacks']
    ct = O + Vector((-3.6, -1.5, 0.80))
    for i, st in enumerate(stacks):
        lay = i // 6; k = i % 6
        tgt = ct + Vector(((k % 3 - 1) * 0.2, (k // 3 - 0.5) * 0.1, 0.03 + lay * 0.062))
        f0 = 488 + i * 5; f1 = f0 + 9
        src = tgt + Vector((rnd.uniform(-1.5, 1.5), -2.5, 1.6))
        st.rotation_mode = 'XYZ'
        for f, p, r in ((0, src, (2, 1, 3)), (f0, src, (2.5, 1.2, 3)), (f1, tgt, (0, 0, rnd.uniform(-0.15, 0.15)))):
            st.location = p; st.rotation_euler = r
            st.keyframe_insert('location', frame=f); st.keyframe_insert('rotation_euler', frame=f)
        key_vis(tree(st), [(f0, NF)])
    shots.append(Shot(486, 555, [(0.0, (O.x - 3.0, -2.75, 1.45), ct + Vector((0, 0, 0.05)), 30),
                                 (1.0, (O.x - 3.35, -2.3, 1.2), ct + Vector((0, 0, 0.08)), 34)], 'smooth'))
    whips.append((551, 555, 50, 0))
    # building the scale: parts grow / drop into place with sparks
    sroot = scale['root']
    for o in scale['parts']:
        base_loc = o.location.copy(); base_sc = o.scale.copy()
        nm = o.name
        if nm.startswith('sc_pillar') or nm.startswith('sc_pglow') or nm.startswith('sc_pole') or nm.startswith('sc_kiosk'):
            f0, f1 = 556, 576
            o.scale = (base_sc.x, base_sc.y, 0.01); o.location = (base_loc.x, base_loc.y, 0.0)
        elif nm.startswith(('sc_beam', 'sc_scr', 'sc_screen', 'sc_light', 'sc_siren', 'sc_alarm', 'sc_sensor', 'sc_label', 'sc_laser_emit')):
            f0, f1 = 572, 594
            o.scale = base_sc; o.location = base_loc + Vector((0, 0, 3.0))
        else:
            f0, f1 = 556, 566
            o.scale = base_sc * 0.01; o.location = base_loc
        o.keyframe_insert('location', frame=f0); o.keyframe_insert('scale', frame=f0)
        o.location = base_loc; o.scale = base_sc
        o.keyframe_insert('location', frame=f1); o.keyframe_insert('scale', frame=f1)
    spm = mat('spark', (1, 0.7, 0.2), 0.3, emit=(1, 0.6, 0.15), emit_str=40)
    for k in range(70):
        sp_ = sets.cube(f'spark{k}', (0.012, 0.012, 0.05), (0, 0, 0), spm, sets.col('factory'))
        st = rnd.randint(560, 620); life = rnd.randint(6, 11)
        org = Vector((sets.SCALE_X + rnd.choice((-0.1, 0.1)), rnd.choice((-1.05, 1.05)), rnd.uniform(1.6, 2.7)))
        vel = Vector((rnd.uniform(-1.5, 1.5), rnd.uniform(-1.8, 1.8), rnd.uniform(0.5, 2.5)))
        for j in range(life + 1):
            tt = j / FPS
            sp_.location = org + vel * tt + Vector((0, 0, -4.9 * tt * tt))
            sp_.rotation_euler = (vel.y, vel.x, 0)
            sp_.keyframe_insert('location', frame=st + j); sp_.keyframe_insert('rotation_euler', frame=st + j)
        key_vis([sp_], [(st, st + life)])
    eng_build = [(Vector((4.9, -1.35, 0)), math.radians(-60)), (Vector((7.7, -1.45, 0)), math.radians(60)), (Vector((6.3, -2.1, 0)), 0.0)]
    torch = sets.cyl('torch', 0.02, 0.22, (0, 0, 0), bpy.data.materials['darkmetal'], sets.col('factory'))
    bp = sets.plane('blueprint_sheet', 0.6, 0.45, (0, 0, 0), sets.tex_mat('blueprint', 'blueprint', 0.6), sets.col('factory'))
    for i, e in enumerate(engs):
        pos, yaw = eng_build[i]

        def eng_F(t, f, e=e, i=i, pos=pos, yaw=yaw):
            P = idle(e, t, seed=i * 0.37)
            if f <= 630:     # working
                if i == 0:      # welding: torch in both hands toward the pillar
                    P.update({'hand_R': Vector((-0.10, -0.42, 1.25 + 0.02 * math.sin(t * 9))), 'hand_L': Vector((0.08, -0.36, 1.18)),
                              'palm_R': Vector((1, 0, 0)), 'palm_L': Vector((-1, 0, 0)), 'curl_R': (0.6, 0.75, 0.8, 0.85, 0.85),
                              'curl_L': (0.4, 0.5, 0.6, 0.6, 0.6), 'torso': (0.12, 0, 0), 'head': (0.15, 0, 0)})
                elif i == 1:    # holding the blueprint open
                    P.update({'hand_L': Vector((0.27, -0.40, 1.15)), 'hand_R': Vector((-0.27, -0.40, 1.15)),
                              'palm_L': Vector((-0.4, 0, 1)), 'palm_R': Vector((0.4, 0, 1)), 'hdir_L': Vector((0.3, -1, 0)), 'hdir_R': Vector((-0.3, -1, 0)),
                              'curl_L': (0.5, 0.6, 0.6, 0.6, 0.6), 'curl_R': (0.5, 0.6, 0.6, 0.6, 0.6), 'head': (0.35, 0, 0)})
                else:           # pointing up at the screens
                    P.update({'hand_R': Vector((-0.20, -0.30, 1.85)), 'curl_R': (0.6, 0.0, 0.9, 0.9, 0.9), 'head': (-0.35, 0, 0),
                              'palm_R': Vector((0.5, 0, 0)), 'hdir_R': Vector((0, -0.3, 1))})
            else:            # cheering: arms up, little jumps
                ph = (t - 21.35) * 2 * math.pi * 2.2
                up = max(0.0, math.sin(ph))
                P.update({'hand_L': Vector((0.28, -0.12, 1.95 + 0.04 * math.sin(ph))), 'hand_R': Vector((-0.28, -0.12, 1.95 + 0.04 * math.cos(ph))),
                          'palm_L': Vector((0, -1, 0)), 'palm_R': Vector((0, -1, 0)), 'curl_L': (0.7, 0.9, 0.9, 0.9, 0.9), 'curl_R': (0.7, 0.9, 0.9, 0.9, 0.9),
                          'hdir_L': Vector((0, 0, 1)), 'hdir_R': Vector((0, 0, 1)), 'head': (-0.2, 0, 0),
                          'pole_L': (0.8, 0.3, 0.2), 'pole_R': (-0.8, 0.3, 0.2)})
                if t > 21.35:
                    hop = 0.06 * up
                    P['hips'] = Vector((0, 0, hop - 0.02))
                    for l in 'LR':
                        fp = P['foot_' + l]; P['foot_' + l] = Vector((fp.x, fp.y, fp.z + hop))
            if f <= 630:
                return P, pos, yaw
            cheer = [Vector((4.7, -1.7, 0)), Vector((7.9, -1.7, 0)), Vector((8.9, -0.9, 0))][i]
            return P, cheer, [math.radians(-20), math.radians(15), math.radians(30)][i]
        e.actor.seg(556, 690, eng_F)
    shots.append(Shot(556, 630, [(0.0, (3.2, -5.4, 4.4), Vector((sets.SCALE_X, 0, 1.6)), 22),
                                 (0.6, (4.4, -4.2, 2.3), Vector((sets.SCALE_X, 0, 1.7)), 22),
                                 (1.0, (5.2, -3.7, 1.6), Vector((sets.SCALE_X, 0, 1.6)), 24)], 'smooth'))
    whips.append((626, 630, -45, 0))
    shots.append(Shot(631, 690, [(0.0, (3.2, -4.6, 2.1), Vector((sets.SCALE_X, 0, 1.3)), 22),
                                 (0.5, (6.3, -5.4, 2.6), Vector((sets.SCALE_X, 0, 1.4)), 22),
                                 (1.0, (9.6, -4.3, 2.5), Vector((sets.SCALE_X, 0, 1.4)), 22)], 'smooth'))
    whips.append((686, 690, 0, 55))

    # ======================================================================= G  23.00-25.60 office thumbs-up
    G_pos = O + Vector((0.9, 0.25, 0)); G_yaw = math.radians(18)

    def ceo_G(t, f):
        P = idle(ceo, t, seed=0.5)
        u = ease((t - 23.0) / 0.35, 'out')
        sh = ceo.head['RightArm']
        P['hand_R'] = P['hand_R'].lerp(sh + Vector((-0.12, -0.36, -0.06)), u)
        P['palm_R'] = Vector((1, 0, 0)); P['hdir_R'] = Vector((0, -1, 0.15)); P['pole_R'] = (-0.5, 0.4, -0.6)
        P['curl_R'] = tuple(a + (b - a) * u for a, b in zip((0.3, 0.3, 0.3, 0.3, 0.3), (0.0, 1.0, 1.0, 1.0, 1.0)))
        P['tspread_R'] = 0.9 * u
        P['head'] = addv(P['head'], (-0.04, 0.05, 0.0))
        return P, G_pos, G_yaw
    ce.seg(690, 768, ceo_G)
    gface = G_pos + Vector((0, 0, 1.62))
    shots.append(Shot(691, 768, [(0.0, (G_pos.x - 0.4, G_pos.y - 2.8, 1.5), gface + Vector((0, 0, -0.25)), 24),
                                 (1.0, (G_pos.x - 0.1, G_pos.y - 1.05, 1.62), gface, 32)], 'out'))
    whips.append((764, 768, -50, 0))
    # bear mascot dances behind him (G)
    bear.root.location = O + Vector((2.7, 3.3, 0)) + bear.offset; bear.root.rotation_euler = (0, 0, math.radians(-20))
    for f in range(0, LAST + 1, 2):
        t = f / FPS
        ph = t * 2 * math.pi * 1.9
        bear.pose(armL=-0.6 + 0.7 * math.sin(ph), armR=-0.6 + 0.7 * math.sin(ph + math.pi), elbowL=0.4, elbowR=0.4,
                  head=(0, 0.15 * math.sin(ph), 0), spine=(0, 0.08 * math.sin(ph), 0), frame=f)

    # ======================================================================= H/I  25.60-30.90 laptop + coffee + spit
    lid = OFF['lid']; lap = OFF['laptop']
    for f, a in ((0, math.radians(90)), (F(26.5), math.radians(90)), (F(27.4), math.radians(-12))):
        lid.rotation_euler = (a, 0, 0); lid.keyframe_insert('rotation_euler', frame=f)
    key_vis([OFF['screen0']], [(F(30.0), NF)])
    H_pos = O + Vector((0, 0.86, 0)); H_yaw = math.pi
    mug = OFF['mug']
    seat_hips = Vector((0, 0.10, -0.245))

    def lid_edge(f):
        S.frame_set(f)
        bpy.context.view_layer.update()
        return lid.matrix_world @ Vector((0, 0, 0.26))

    edges = {}
    for f in range(F(26.3), F(27.5) + 1):
        edges[f] = lid_edge(f)

    def ceo_H(t, f):
        P = idle(ceo, t, seed=0.9, amount=0.5)
        P['hips'] = seat_hips + Vector((0, 0, 0.004 * math.sin(t * 1.7)))
        P['torso'] = (0.15, 0, 0)
        P['foot_L'] = Vector((0.14, -0.33, ceo.ankle_h)); P['foot_R'] = Vector((-0.14, -0.33, ceo.ankle_h))
        P['fyaw_L'] = P['fyaw_R'] = 0.0
        # right hand: holds the mug - sip at 25.8-26.4, rest, sip again at 30.2 (then spit)
        mouth = Vector((-0.05, -0.17, 1.26))
        rest = Vector((-0.20, -0.33, 0.84))
        if t < 25.75:
            u = 0
        elif t < 26.0:
            u = ease((t - 25.75) / 0.25)
        elif t < 26.4:
            u = 1
        elif t < 26.7:
            u = 1 - ease((t - 26.4) / 0.3)
        elif t < 30.05:
            u = 0
        elif t < 30.25:
            u = ease((t - 30.05) / 0.2)
        else:
            u = 1 - ease((t - 30.33) / 0.15) if t > 30.33 else 1
        P['hand_R'] = rest.lerp(mouth + Vector((-0.04, -0.04, -0.06)), u)
        P['palm_R'] = Vector((1, 0, 0)); P['hdir_R'] = Vector((0.1, -1, 0.1)).lerp(Vector((0.6, -0.4, 0.5)), u)
        P['curl_R'] = (0.5, 0.65, 0.7, 0.72, 0.75)
        P['head'] = addv(P['head'], (0.12 - 0.25 * u, 0, 0))
        # left hand: opens the laptop lid
        if F(26.3) <= f <= F(27.5):
            ew = edges[f]
            P['hand_L'] = to_char(H_pos, H_yaw, ew + Vector((0, 0, 0.0)))
            P['palm_L'] = Vector((0, 1, -0.6)); P['hdir_L'] = Vector((0, -1, 0.3))
            P['curl_L'] = (0.3, 0.55, 0.55, 0.55, 0.55)
        else:
            P['hand_L'] = Vector((0.20, -0.38, 0.815)); P['palm_L'] = Vector((0, 0, -1)); P['hdir_L'] = Vector((-0.2, -1, 0))
            P['curl_L'] = (0.2, 0.25, 0.3, 0.3, 0.3)
        if t >= 30.4:      # spit: jaw drops
            P['jaw'] = 0.32 * ease((t - 30.4) / 0.06)
            P['head'] = addv(P['head'], (-0.15, 0, 0))
        return P, H_pos, H_yaw
    ce.seg(768, 927, ceo_H)
    # ------------------------------------------------ J  30.90-35.95  marching down the stairs, stops at the fan
    def ground(x, y):
        return sets.stair_height(x) if 5.25 < y < 6.75 else 0.0

    def rground(x, y):
        if not (5.0 < y < 7.0):
            return 0.0
        return max(0.0, min(3.2, 3.2 * (-11.2 - x) / 4.8 + 0.0)) if x > -16 else 3.2
    jp = Path([Vector((-13.385, 6.0, 0)), Vector((-10.385, 6.0, 0))], ground)

    def ceo_J(t, f):
        P, loc, yaw = walk(ceo, jp, t, 30.9, 32.8, step=0.3, lift=0.07, arm_swing=0.24, ease_kind='linear', root_ground=rground)
        P['torso'] = addv(P['torso'], (0.10, 0, 0))
        if -16.2 < loc.x < -11.0:      # on the stairs: sink the hips so the lower foot reaches its step
            P['hips'] = P['hips'] + Vector((0, 0, -0.06))
        return P, loc, yaw
    ce.seg(927, 992, ceo_J)
    jp2 = Path([Vector((sets.FAN_X - 3.4, 2.6, 0)), Vector((sets.FAN_X - 1.55, 1.75, 0))])

    def ceo_J2(t, f):
        P, loc, yaw = walk(ceo, jp2, t, 33.0, 33.75, step=0.42, ease_kind='out')
        if t > 33.75:      # stops dead, stares at the fan
            P2 = idle(ceo, t, seed=0.1, amount=0.3)
            P2['head'] = (0.15, 0.0, 0.25)
            P2['torso'] = (-0.06, 0, 0.1)
            P2['hand_L'] = ceo.rest_hand('L', 0.97) + Vector((0.05, -0.02, 0)); P2['hand_R'] = ceo.rest_hand('R', 0.97) + Vector((-0.05, -0.02, 0))
            return P2, loc, yaw
        return P, loc, yaw
    ce.seg(993, 1078, ceo_J2)
    # ------------------------------------------------ M  CEO stares, jaw dropped, next to the machine
    M_pos = Vector((sets.SCALE_X - 1.35, 1.75, 0)); M_yaw = math.radians(-75)

    def ceo_M(t, f):
        P = idle(ceo, t, seed=0.4, amount=0.4)
        u = ease((t - 44.0) / 0.4)
        P['jaw'] = 0.30 * u
        P['head'] = addv(P['head'], (-0.08 * u, 0, 0))
        P['torso'] = (-0.08 * u, 0, 0)
        P['hand_L'] = ceo.rest_hand('L', 0.95) + Vector((0.08, -0.06, 0.05)); P['hand_R'] = ceo.rest_hand('R', 0.95) + Vector((-0.08, -0.06, 0.05))
        P['curl_L'] = P['curl_R'] = (0.05, 0.05, 0.05, 0.05, 0.05)
        return P, M_pos, M_yaw
    ce.seg(1311, LAST, ceo_M)
    ce.bake(LAST)
    for e in engs:
        e.actor.bake(LAST)
    # mug: on the desk, picked into his hand for H/I
    mug_desk = mug.location.copy()
    S.frame_set(768); bpy.context.view_layer.update()
    hw_ = anim.bone_world(ceo, 'RightHand')
    palm = hw_ @ Vector((0, 0.085, 0))
    pdir = (hw_.to_3x3() @ Vector((0, 0, 1))).normalized()
    mug.location = palm + Vector((0, 0, -0.04)); mug.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    anim.hold(mug, ceo, 'RightHand', 768, 927)
    for f in (0, 767):
        mug.location = mug_desk; mug.rotation_quaternion = (1, 0, 0, 0)
        mug.keyframe_insert('location', frame=f); mug.keyframe_insert('rotation_quaternion', frame=f)
    for fc in sets.fcurves(mug.animation_data.action):
        for k in fc.keyframe_points:
            if int(k.co[0]) in (767, 927):
                k.interpolation = 'CONSTANT'
    # coffee spray
    cm = bpy.data.materials['coffee']
    S.frame_set(F(30.42)); bpy.context.view_layer.update()
    mouth_w = anim.bone_world(ceo, 'Head') @ Vector((0, 0.06, 0.11))
    fwd = Vector((0, 1, 0.15))
    for k in range(28):
        d = sets.sphere(f'drop{k}', rnd.uniform(0.006, 0.014), (0, 0, 0), cm, sets.col('office'), seg=8)
        st = F(30.42) + rnd.randint(0, 3)
        v = (fwd + Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.15, 0.3)))) * rnd.uniform(1.8, 3.2)
        for j in range(0, 14):
            tt = j / FPS
            d.location = mouth_w + v * tt + Vector((0, 0, -4.9 * tt * tt))
            d.keyframe_insert('location', frame=st + j)
        key_vis([d], [(st, st + 13)])
    # cameras H / I
    shots.append(Shot(769, 828, [(0.0, (O.x + 1.3, 0.35, 1.35), H_pos + Vector((0, 0.15, 1.15)), 26),
                                 (1.0, (O.x + 0.95, 0.75, 1.3), H_pos + Vector((0, 0.25, 1.1)), 32)], 'smooth'))
    scr_c = O + Vector((0, 1.71, 0.93))
    shots.append(Shot(829, 899, [(0.0, (O.x + 0.55, 0.15, 1.62), scr_c, 30),
                                 (0.5, (O.x + 0.36, 0.78, 1.46), scr_c, 30),
                                 (1.0, (O.x + 0.10, 1.32, 1.04), scr_c, 30)], 'smooth'))
    shots.append(Shot(900, 912, [(0.0, (O.x + 0.0, 1.38, 0.97), scr_c, 30),
                                 (1.0, (O.x + 0.0, 1.52, 0.94), scr_c, 30)], 'expo_out'))
    hface = H_pos + Vector((0, 0.05, 1.22))
    shots.append(Shot(913, 927, [(0.0, (O.x + 0.18, 1.30, 1.33), hface, 30),
                                 (1.0, (O.x + 0.12, 1.18, 1.31), hface, 32)], 'out'))
    whips.append((923, 927, 0, -50))
    # cameras J
    def jcam(f):
        S.frame_set(f)
        return ceo.root.location.copy()
    shots.append(Shot(928, 992, [(0.0, (-13.0, 4.1, 3.6), Vector((-13.3, 6.0, 2.9)), 22),
                                 (0.5, (-11.7, 4.0, 2.7), Vector((-11.9, 6.0, 2.0)), 22),
                                 (1.0, (-10.1, 4.0, 1.75), Vector((-10.4, 6.0, 1.2)), 22)], 'linear'))
    whips.append((988, 992, -55, 0))
    fh = FANP + Vector((0, 0, 1.12))
    cface = Vector((sets.FAN_X - 1.55, 1.75, 1.62))
    shots.append(Shot(993, 1077, [(0.0, (sets.FAN_X - 0.55, 2.75, 1.7), cface, 26),
                                  (0.35, (sets.FAN_X + 0.2, 2.15, 1.6), (cface + fh) / 2, 26),
                                  (0.7, (sets.FAN_X + 1.0, 1.0, 1.45), fh, 30),
                                  (1.0, (sets.FAN_X + 0.75, -0.30, 1.30), fh, 34)], 'smooth'))
    whips.append((1073, 1077, 50, 0))

    # ======================================================================= K / L / M  worker
    wk = Actor(worker)
    for sg_ in worker_segs:
        wk.seg(*sg_)
    K_pos = Vector((sets.FAN_X - 1.3, 0.86, 0))

    def worker_K(t, f):
        P = idle(worker, t, seed=0.6, amount=0.6)
        P.update({'hand_L': Vector((0.24, -0.47, 0.915)), 'hand_R': Vector((-0.24, -0.47, 0.915)),
                  'palm_L': Vector((0, 0, -1)), 'palm_R': Vector((0, 0, -1)), 'hdir_L': Vector((0.1, -1, 0)), 'hdir_R': Vector((-0.1, -1, 0)),
                  'curl_L': (0.2, 0.25, 0.3, 0.3, 0.3), 'curl_R': (0.2, 0.25, 0.3, 0.3, 0.3),
                  'torso': (0.45 + 0.01 * math.sin(t), 0, 0.05), 'hips': Vector((0, 0.09, -0.03)), 'head': (-0.2, 0.05, 0.15),
                  'pole_L': (0.6, 0.5, -0.4), 'pole_R': (-0.6, 0.5, -0.4),
                  'foot_R': Vector((-0.02, 0.0, worker.ankle_h)), 'fyaw_R': -0.3})
        return P, K_pos, 0.0
    wk.seg(1078, 1140, worker_K)
    K2_pos = Vector((sets.SCALE_X - 1.6, 1.0, 0))

    def worker_K2(t, f):
        P = idle(worker, t, seed=0.2, amount=0.5)
        u = ease((t - 38.0) / 0.3)
        for l, sg in (('L', 1), ('R', -1)):
            ear = Vector((sg * 0.165, -0.10, 1.50))
            way = Vector((sg * 0.30, -0.22, 1.30))
            h0 = P['hand_' + l]
            P['hand_' + l] = h0.lerp(way, min(1, u * 2)) if u < 0.5 else way.lerp(ear, (u - 0.5) * 2)
            P['palm_' + l] = Vector((-sg, 0, 0)); P['hdir_' + l] = Vector((-sg * 0.25, 0.45, 1))
            P['pole_' + l] = (sg * 1.0, 0.0, -0.4)
            P['curl_' + l] = (0.1, 0.15, 0.15, 0.15, 0.15)
        P['head'] = (0.12, 0.0, 0.18 * math.sin(t * 9) * u)
        P['torso'] = (0.12 * u, 0, 0)
        if getattr(worker, 'wink', None) is not None:
            pass
        return P, K2_pos, math.radians(10)
    wk.seg(1141, 1222, worker_K2)
    L_pos = Vector((sets.FAN_X + 0.45, 1.02, 0))
    strip_w = plug_home.copy()
    L_yaw = math.atan2(strip_w.x - L_pos.x, -(strip_w.y - L_pos.y))

    def worker_L(t, f):
        P = idle(worker, t, seed=0.8, amount=0.4)
        u = ease((t - 40.8) / 0.6)
        P['hips'] = Vector((0, 0.06 * u, -0.08 * u))
        P['torso'] = (0.42 * u, 0, 0)
        P['head'] = (0.30 * u, 0, 0)
        tgt = to_char(L_pos, L_yaw, strip_w + Vector((0, 0, 0.10)))
        push = 0.05 * (1 - ease((t - 41.3) / 0.15)) if t > 41.3 else 0.05
        hand = Vector((-0.15, -0.30, 1.0)).lerp(tgt + Vector((0, 0, push)), u)
        P['hand_R'] = hand; P['palm_R'] = Vector((1, 0, 0)); P['hdir_R'] = Vector((0, -0.2, -1))
        P['curl_R'] = (0.45, 0.6, 0.65, 0.7, 0.7)
        P['hand_L'] = Vector((0.20, -0.25, 0.72 - 0.05 * u)); P['palm_L'] = Vector((0, 0.3, -1))
        P['foot_L'] = Vector((0.13, 0.04, worker.ankle_h)); P['foot_R'] = Vector((-0.12, -0.10, worker.ankle_h))
        P['knee_L'] = (0.08, -1, 0); P['knee_R'] = (-0.08, -1, 0)
        if t > 41.9:   # straightens up and watches
            v = ease((t - 41.9) / 0.5)
            P['hips'] = P['hips'].lerp(Vector((0, 0, -0.01)), v); P['torso'] = (0.55 * (1 - v), 0, 0)
            P['head'] = (0.1, 0, 0.6 * v)
            P['hand_R'] = P['hand_R'].lerp(worker.rest_hand('R', 0.96), v)
        return P, L_pos, L_yaw
    wk.seg(1223, 1262, worker_L)

    def worker_L2(t, f):
        P = idle(worker, t, seed=0.8, amount=0.4)
        P['head'] = (0.15, 0, 0.3)
        return P, L_pos, L_yaw
    wk.seg(1263, 1310, worker_L2)
    M_w = Vector((sets.FAN_X - 0.75, 1.05, 0))

    def worker_M(t, f):
        P = idle(worker, t, seed=0.15)
        u = ease((t - 43.75) / 0.3)
        tap = 0.018 * max(0.0, math.sin((t - 44.1) * 2 * math.pi * 3.0)) if 44.1 < t < 45.2 else 0.0
        temple = Vector((-0.115, -0.07, 1.585 + tap))
        way = Vector((-0.30, -0.28, 1.35))
        h0 = P['hand_R']
        P['hand_R'] = h0.lerp(way, min(1, u * 2)) if u < 0.5 else way.lerp(temple, (u - 0.5) * 2)
        P['palm_R'] = P['palm_R'].lerp(Vector((0.6, 0.3, 0)), u)
        P['hdir_R'] = Vector((0.3, 0.1, 1)); P['pole_R'] = (-0.9, 0.0, -0.3)
        P['curl_R'] = (0.7, 0.0, 0.95, 0.95, 0.95)
        P['head'] = addv(P['head'], (0.0, -0.12 * u, 0.12 * u))
        return P, M_w, math.radians(-10)
    wk.seg(1311, LAST, worker_M)
    wk.bake(LAST)
    if getattr(worker, 'wink', None) is not None:
        for f, v in ((F(44.6), 0), (F(44.7), 1), (F(45.0), 1), (F(45.12), 0)):
            if f <= LAST:
                anim.key_shape(worker.wink, f, v)
    # SUBSCRIBER #1 badge on his chest (K)
    badge = sets.cyl('sub_badge', 0.045, 0.01, (0, 0, 0), mat('badge_red', (0.85, 0.05, 0.05), 0.3), sets.col('factory'),
                     rot=(math.pi / 2, 0, 0))
    badge_txt = sets.plane('sub_badge_txt', 0.08, 0.08, (0, 0, 0), sets.tex_mat('badge_tex', 'badge', 0.4, emit=0.4), sets.col('factory'))
    S.frame_set(1085); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    def bh(sem):
        pb = worker.arm.pose.bones[worker.map[sem]]
        return worker.arm.matrix_world @ pb.head
    left = (bh('LeftArm') - bh('RightArm')).normalized()
    up = (bh('Neck') - bh('Spine1')).normalized()
    fwd = left.cross(up).normalized()
    org = bh('Spine2') + up * 0.06 + left * 0.075 + fwd * 0.6
    hit, loc, nrm, idx, ob, mx = S.ray_cast(dg, org, -fwd)
    if not hit:
        loc, nrm = bh('Spine2') + fwd * 0.12, fwd
    rotq = Vector((0, 0, 1)).rotation_difference(nrm)
    badge.rotation_mode = badge_txt.rotation_mode = 'QUATERNION'
    badge.location = loc + nrm * 0.008; badge.rotation_quaternion = rotq @ Quaternion((1, 0, 0), 0)
    badge_txt.location = loc + nrm * 0.0145; badge_txt.rotation_quaternion = rotq
    bpy.context.view_layer.update()
    for o in (badge, badge_txt):
        anim.hold(o, worker, 'Spine2', 1085, 1140)
        o.scale = (0.01, 0.01, 0.01); o.keyframe_insert('scale', frame=1082)
        o.scale = (1.3, 1.3, 1.3); o.keyframe_insert('scale', frame=1087)
        o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=1090)
    key_vis([badge, badge_txt], [(1082, 1140)])
    # plug in his hand until it's pushed into the strip
    S.frame_set(1223); bpy.context.view_layer.update()
    hw2 = anim.bone_world(worker, 'RightHand')
    plug.location = hw2 @ Vector((0, 0.08, 0.03))
    bpy.context.view_layer.update()
    plug.rotation_mode = 'QUATERNION'
    plug.rotation_quaternion = (1, 0, 0, 0)
    plug.keyframe_insert('location', frame=0); plug.keyframe_insert('rotation_quaternion', frame=0)
    anim.hold(plug, worker, 'RightHand', 1223, F(41.45))
    plug.location = plug_home; plug.rotation_quaternion = (1, 0, 0, 0)
    plug.keyframe_insert('location', frame=F(41.5)); plug.keyframe_insert('rotation_quaternion', frame=F(41.5))
    # the empty box gets blown off the belt onto the pile (slow motion in the middle)
    b50 = sets.BOXES[50]['obj']
    b50.animation_data_clear()
    tb = 42.27
    fb = F(tb)
    x0 = sets.BOX_X0[50]
    b50.location = (x0, 0, sets.BELT_Z); b50.keyframe_insert('location', frame=0)
    b50.location = (box_x(50, tb), 0, sets.BELT_Z); b50.keyframe_insert('location', frame=fb)
    sets.lin(b50)
    p0 = Vector((box_x(50, tb), 0, sets.BELT_Z))
    p1 = pile['base'] + Vector((0.0, 0.05, pile['top_z']))
    b50.rotation_mode = 'XYZ'
    b50.rotation_euler = (0, 0, 0); b50.keyframe_insert('rotation_euler', frame=fb)
    f_slow0, f_slow1, f_end = fb, fb + 30, fb + 38
    for f in range(fb, f_end + 1):
        if f <= f_slow1:
            w = 0.55 * (f - f_slow0) / (f_slow1 - f_slow0)
        else:
            w = 0.55 + 0.45 * ease((f - f_slow1) / (f_end - f_slow1), 'in')
        p = p0.lerp(p1, w)
        p.x += 0.35 * w * (1 - w) * 4 * 0.3
        p.z = p0.z + (p1.z - p0.z) * w + 0.55 * 4 * w * (1 - w)
        b50.location = p
        b50.rotation_euler = (-math.pi * ease(w, 'linear'), 0.25 * math.sin(math.pi * w), 0.5 * w)
        b50.keyframe_insert('location', frame=f); b50.keyframe_insert('rotation_euler', frame=f)
    for fc in sets.fcurves(b50.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    key_vis([b50] + sets.BOXES[50]['flaps'], [(0, NF)])
    # ---------------- cameras K / L / M
    wface = K_pos + Vector((0, -0.25, 1.45))
    shots.append(Shot(1078, 1140, [(0.0, (K_pos.x - 1.6, -0.75, 1.55), wface, 24),
                                   (1.0, (K_pos.x + 0.55, -0.85, 1.5), wface, 28)], 'smooth'))
    whips.append((1136, 1140, 50, 0))
    k2f = K2_pos + Vector((0, 0, 1.6))
    shots.append(Shot(1141, 1222, [(0.0, (K2_pos.x - 1.4, -0.6, 1.75), k2f, 26),
                                   (0.5, (K2_pos.x + 0.2, -1.0, 1.6), k2f, 28),
                                   (1.0, (K2_pos.x + 1.3, -0.4, 1.7), k2f, 30)], 'smooth'))
    whips.append((1218, 1222, -50, 0))
    shots.append(Shot(1223, 1262, [(0.0, (sets.FAN_X + 1.35, 0.0, 1.55), strip_w + Vector((0.1, 0.15, 0.25)), 26),
                                   (1.0, (sets.FAN_X + 0.95, 0.15, 1.25), strip_w + Vector((0, 0.05, 0.06)), 32)], 'out'))
    whips.append((1258, 1262, 40, 0))
    # tracking the tumbling box: per-frame target on the box
    pts = []
    for f in (1263, fb, fb + 15, f_slow1, f_end, 1310):
        S.frame_set(f); bx = b50.matrix_world.translation.copy()
        pts.append(bx)
    shots.append(Shot(1263, 1310, [(0.0, (pts[0].x + 2.6, -1.6, 1.6), pts[0] + Vector((0, 0, 0.05)), 30),
                                   (0.35, (pts[1].x + 2.6, -1.9, 1.6), pts[1], 30),
                                   (0.6, (pts[2].x + 2.6, -2.3, 1.5), pts[2], 30),
                                   (0.85, (pts[4].x + 2.5, -2.8, 1.3), pts[4], 30),
                                   (1.0, (pts[5].x + 2.4, -3.0, 1.25), pts[5], 30)], 'linear'))
    whips.append((1306, 1310, 0, 45))
    wh = M_w + Vector((0, 0, 1.62))
    shots.append(Shot(1311, 1370, [(0.0, (M_w.x + 0.2, -0.55, 1.7), wh, 30),
                                   (1.0, (M_w.x - 0.05, 0.10, 1.68), wh, 36)], 'out'))
    whips.append((1366, 1370, 45, 0))
    midM = Vector((sets.FAN_X + 0.9, 1.1, 1.3))
    shots.append(Shot(1371, 1455, [(0.0, (sets.FAN_X + 0.4, -0.4, 1.55), midM, 24),
                                   (0.5, (sets.FAN_X + 0.9, -3.4, 2.5), midM, 22),
                                   (1.0, (sets.FAN_X + 1.3, -6.4, 3.9), midM + Vector((0, 0, 0.2)), 22)], 'out'))

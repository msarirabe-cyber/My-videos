"""Characters of the Jerome Short.
Jerome: "IWI Male Character 04" auto-rigged onto a Wolf3D armature. Pale, dark messy hair, torn white shirt
under a dark coat, dark trousers. His legs end just above the knees (the mesh below is masked off) in clean white
bandages with a few neat stitches; a grey wool blanket is draped over his lap (built against the seated pose).
The boy: the young boy model scaled to an 8-year-old, cap, suspenders, knee breeches with dark socks, holding a stick.
Villagers / visitors / official: reused 1860s people from the Norton short (dressed men, Dave in a suit, women
in long skirts)."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common')); sys.path.insert(0, os.path.join(REPO, 'bullet_short'))
sys.path.insert(0, os.path.join(REPO, 'norton_short'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import kit, lib
from lib import mat, cyl, box, sphere
import bullet_chars as bchars
import norton_chars as nchars
from kit import fwd, left

V = Vector

def tint(m, col, add=None):
    nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    if src is not None: nt.links.new(src, mx.inputs[6])
    else: mx.inputs[6].default_value = b.inputs['Base Color'].default_value
    mx.inputs[7].default_value = (*col, 1); out = mx.outputs[2]
    if add:
        m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs[0].default_value = add[1]
        nt.links.new(out, m2.inputs[6]); m2.inputs[7].default_value = (*add[0], 1); out = m2.outputs[2]
    nt.links.new(out, b.inputs['Base Color'])

def gauze(name):
    """Clean white bandage cloth: off-white with faint wrap bands and weave."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 1.5
    wv.bands_direction = 'Z'
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.78; mr.inputs['To Max'].default_value = 0.97
    nt.links.new(wv.outputs['Fac'], mr.inputs[0])
    cc = nt.nodes.new('ShaderNodeCombineColor')
    for i, k in enumerate((0.86, 0.84, 0.79)):
        ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = k
        nt.links.new(mr.outputs[0], ml.inputs[0]); nt.links.new(ml.outputs[0], cc.inputs[i])
    nt.links.new(cc.outputs[0], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    try: b.inputs['Sheen Weight'].default_value = 0.2
    except Exception: pass
    return m

def wool(name, col=(0.2, 0.2, 0.19)):
    return kit.fabric(name, col, rough=0.95, sheen=0.4, noise=0.18, scale=90)

# ------------------------------------------------------------------ Jerome
def make_jerome(name='jerome'):
    body, arm = kit.rig_tpose_obj(name, kit.IWI, 1.78, flip=False)
    a = kit.RiggedActor(name, body, arm)
    a.sole = 0.006
    mats = [m.name if m else '' for m in body.data.materials]
    shirt = kit.fabric(name + '_shirt', (0.62, 0.6, 0.55), rough=0.92, noise=0.22, scale=60)      # worn, dirty off-white shirt
    coat = kit.fabric(name + '_coat', (0.03, 0.027, 0.025), rough=0.85, noise=0.12, scale=160)    # dark wool coat
    for i, m in enumerate(body.data.materials):
        if m is None: continue
        mc = m.copy(); body.data.materials[i] = mc
        if 'Bottom' in m.name: lib.recolor_flat(mc, (0.07, 0.065, 0.06), 0.5, rough=0.9)
        elif 'Shoes' in m.name: lib.recolor_flat(mc, (0.05, 0.035, 0.025), 0.4, rough=0.6)
        elif 'Hair' in m.name: lib.recolor_flat(mc, (0.03, 0.022, 0.018), 0.6, rough=0.65)
        elif 'Body' in m.name: tint(mc, (0.93, 0.9, 0.9), ((0.85, 0.82, 0.8), 0.18))               # pale
    top_i = [i for i, n in enumerate(mats) if 'Top' in n][0]
    skin_i = [i for i, n in enumerate(mats) if 'Body' in n][0]
    hand_f, sleeve_f = bchars.arm_classifier(a)
    body.data.materials.append(shirt); body.data.materials.append(coat)
    si, ci = len(body.data.materials) - 2, len(body.data.materials) - 1
    Ri = a.root.matrix_world.inverted()
    hips = a.P('hips'); neck = a.P('neck')
    for p, f in zip(body.data.polygons, kit.eval_faces(body)):
        if p.material_index == skin_i and sleeve_f(f): p.material_index = si; continue     # long shirt sleeves
        if p.material_index == top_i: p.material_index = si                                # one plain worn shirt (review)
        continue
        c = Ri @ f.center
        # open coat: the shirt shows down the front centre (and a torn flap), the rest is the coat
        front = c.y < hips.y - 0.02 and abs(c.x - hips.x) < 0.075 + 0.03 * max(0.0, (c.z - hips.z) / 0.5) and c.z < neck.z + 0.02
        p.material_index = si if front else ci
    # --- review: no legs at all. Everything below the crotch is masked off and the open waist is closed by a
    # rounded seat of trouser cloth, so he sits on the base of his torso.
    thigh = {s: a.P(s + 'thigh') for s in 'LR'}
    cutz = min(thigh['L'].z, thigh['R'].z) - 0.045
    me = body.data; M = Ri @ body.matrix_world
    keep, sec = [], []
    for v in me.vertices:
        p = M @ v.co
        if p.z > cutz: keep.append(v.index)
        if cutz < p.z < cutz + 0.04 and abs(p.x - hips.x) < 0.3: sec.append(p)
    vg = body.vertex_groups.new(name='kept'); vg.add(keep, 1.0, 'REPLACE')
    mk = body.modifiers.new('mask', 'MASK'); mk.vertex_group = 'kept'
    with bpy.context.temp_override(object=body):
        while body.modifiers[0].name != 'mask':
            bpy.ops.object.modifier_move_up(modifier='mask')
    x0 = min(q.x for q in sec); x1 = max(q.x for q in sec); y0 = min(q.y for q in sec); y1 = max(q.y for q in sec)
    trou = [m for m in body.data.materials if m and 'Bottom' in m.name][0]
    rz = 0.055
    cap = sphere(name + '_seat', 1.0, V(((x0 + x1) / 2, (y0 + y1) / 2, cutz + 0.012)), trou, seg=32,
                 scale=((x1 - x0) / 2 + 0.008, (y1 - y0) / 2 + 0.008, rz))
    cap.matrix_world = a.root.matrix_world @ Matrix.LocRotScale(cap.location.copy(), None, cap.scale.copy())
    kit.attach(a, cap, 'hips')
    if hasattr(a, 'meshes') and cap not in a.meshes: a.meshes.append(cap)
    a.cap_drop = hips.z - (cutz + 0.012 - rz)              # hips bone height above the bottom of the seat (rest pose)
    a.bandages = []
    add_mouth_keys(a, body)
    return a

def add_mouth_keys(a, body, jaw_deg=9.0, half_w=0.021):
    """The IWI model has no face shapes and its lips are only painted on: build shape keys so Jerome can speak.
    jawOpen: chin, lower lip and lower teeth swing down about a hinge in front of the ears, and a dark mouth
    opening (a thin lens that sits on the face along the lip line) opens between the lips.
    mouthPucker: the lips round and push forward (for J / R / O). Built in character (root) space."""
    hinge = V((0.0, 0.005, 1.61))
    def slit_z(x): return 1.5868 + 0.003 * min(1.0, abs(x) / 0.024) ** 2
    M = a.root.matrix_world.inverted() @ body.matrix_world; Mi = M.inverted()
    me = body.data
    P = [M @ v.co for v in me.vertices]
    bvh = BVHTree.FromPolygons(P, [list(pp.vertices) for pp in me.polygons])
    if not me.shape_keys: body.shape_key_add(name='Basis')
    kj = body.shape_key_add(name='jawOpen', from_mix=False); kp = body.shape_key_add(name='mouthPucker', from_mix=False)
    rot = Matrix.Rotation(math.radians(jaw_deg), 3, 'X')          # front is -y: the chin swings down
    def ramp(x, a0, a1): return max(0.0, min(1.0, (x - a0) / (a1 - a0)))
    def jaw_w(p): return ramp(slit_z(p.x) - p.z, 0.0, 0.0006) * ramp(p.z, 1.49, 1.535) * ramp(-p.y, -0.03, 0.02) * (1 - ramp(abs(p.x), 0.06, 0.085))
    def jawed(p, w): return p.lerp(hinge + rot @ (p - hinge), w)
    mouth = V((0.0, -0.108, slit_z(0)))
    def pucker(p, w=1.0):
        d = V(((p.x - mouth.x) / 0.032, (p.y - mouth.y) / 0.03, (p.z - mouth.z) / 0.018)).length
        if d >= 1.0 or p.y > -0.06: return p
        wp = (1 - d) ** 1.5 * w
        return V((p.x * (1 - 0.22 * wp), p.y - 0.006 * wp, p.z))
    for i, p in enumerate(P):
        if abs(p.x) > 0.085 or p.y > 0.03 or p.z < 1.47 or p.z > 1.6: continue
        w = jaw_w(p)
        if w > 0: kj.data[i].co = Mi @ jawed(p, w)
        q = pucker(p)
        if q is not p: kp.data[i].co = Mi @ q
    # the dark mouth opening: a lens between the upper lip (fixed) and the lower lip (moves with the jaw)
    nx, ny = 21, 5
    top = []
    for k in range(nx):
        x = -half_w + 2 * half_w * k / (nx - 1)
        hit = bvh.ray_cast(V((x, -0.25, slit_z(x))), V((0, 1, 0)), 0.5)
        top.append(hit[0] + V((0, -0.0012, 0)) if hit[0] is not None else V((x, -0.105, slit_z(x))))
    bm = bmesh.new(); rows = []
    for r in range(ny):
        rows.append([bm.verts.new(top[k]) for k in range(nx)])
    for r in range(ny - 1):
        for k in range(nx - 1):
            bm.faces.new((rows[r][k], rows[r][k + 1], rows[r + 1][k + 1], rows[r + 1][k]))
    me2 = bpy.data.meshes.new(a.name + '_mouth'); bm.to_mesh(me2); bm.free()
    o = bpy.data.objects.new(a.name + '_mouth', me2); lib.link(o)
    o.data.materials.append(mat(a.name + '_mouth_m', (0.035, 0.012, 0.012), 0.7))
    o.shape_key_add(name='Basis'); oj = o.shape_key_add(name='jawOpen', from_mix=False); op = o.shape_key_add(name='mouthPucker', from_mix=False)
    for r in range(ny):
        t = r / (ny - 1)
        for k in range(nx):
            x = -half_w + 2 * half_w * k / (nx - 1)
            prof = max(0.0, 1 - (x / half_w) ** 2) ** 0.5
            p0 = top[k]; low = jawed(p0, 1.0)
            idx = r * nx + k
            oj.data[idx].co = p0.lerp(low, t * prof) + V((0, -0.0006 * t * prof, 0))
            op.data[idx].co = pucker(p0)
    o.matrix_world = a.root.matrix_world.copy()
    kit.attach(a, o, 'head')
    a.meshes.append(o)
    for kb in (kj, kp, oj, op): kb.value = 0.0                     # new keys start fully on in this Blender: rest closed

def sit_pose(a, seat, yaw, look=None, hands=None, lean=0.0, thigh_drop=0.12, spread=0.06):
    """Jerome (no legs) sitting upright on the base of his torso at seat (world point, z = surface height),
    hands flat on the surface either side of his hips. Call seat_offset() afterwards to settle him exactly."""
    F, L = fwd(yaw), left(yaw)
    a.reset()
    a.place(seat + V((0, 0, a.cap_drop + 0.004)), yaw, -0.03 + lean)
    if hands: hands(a)
    else:
        hp = a.P('hips')
        for s, sg in (('L', 1), ('R', -1)):
            w = hp + L * sg * 0.25 + F * 0.07; w.z = seat.z + 0.05
            a.arm_ik(s, w, L * sg * 0.7 - F * 0.5 + V((0, 0, 0.1)))
            a.hand(s, (F * 0.85 + L * sg * 0.35).normalized(), V((0, 0, -1)))
            a.curl(s, 0.08, thumb=0.1)
    a.look(look if look is not None else F + V((0, 0, -0.15)))

def seat_offset(a, surfaces_bvh, frame):
    """How far the seated body has to move down (negative: up) so its lowest part rests on the surface."""
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in a.meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        pts += [o.matrix_world @ v.co for v in me.vertices]
        oe.to_mesh_clear()
    best = None
    lowz = min(p.z for p in pts)
    for p in pts:
        if p.z > lowz + 0.25: continue
        hit = surfaces_bvh.ray_cast(p + V((0, 0, 0.5)), V((0, 0, -1)), 3.0)
        if hit[0] is None: continue
        g = p.z - hit[0].z
        if best is None or g < best: best = g
    return best

def drape_blanket(a, name, c, yaw, x0, x1, y0, y1, surf_objs, frame, exclude_hands=True, res=0.014, col=(0.2, 0.2, 0.19), gap=0.022):
    """Grey wool blanket draped over the seated lap: a grid over the rectangle [x0,x1]x[y0,y1] (in the given
    world-aligned frame: x across, y forward), lowered from above onto Jerome's thighs/bandages and the seat,
    smoothed, never below the surfaces (1.4 cm clear)."""
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    Vv, P = [], []
    hand_c = []
    if exclude_hands:
        a.sync(frame)
        hand_c = [a.root.matrix_world @ a.P(s + 'hand') for s in 'LR']
    a.sync(frame); waist = (a.root.matrix_world @ a.P('hips')).z + 0.1
    for o in a.meshes + list(surf_objs):
        oe = o.evaluated_get(dg); me = oe.to_mesh(); base = len(Vv)
        vs = [o.matrix_world @ v.co for v in me.vertices]
        Vv += vs
        handv = set()
        if exclude_hands and o in a.meshes and o.vertex_groups:
            gi = {g.index: g.name for g in o.vertex_groups}
            for v in o.data.vertices:
                ws = [(g.weight, gi.get(g.group, '')) for g in v.groups]
                if ws and 'Hand' in max(ws)[1]: handv.add(v.index)
        for p in me.polygons:
            if o in a.meshes:
                fc = sum((vs[i] for i in p.vertices), V()) / len(p.vertices)
                if fc.z > waist: continue                                 # only the lap, never the torso / arms
                if handv and len(me.vertices) == len(o.data.vertices) and any(i in handv for i in p.vertices): continue
            P.append([base + i for i in p.vertices])
        oe.to_mesh_clear()
    bvh = BVHTree.FromPolygons(Vv, P)
    nx = max(2, int((x1 - x0) / res)); ny = max(2, int((y1 - y0) / res))
    grid = []
    floor = []
    for j in range(ny + 1):
        row = []; frow = []
        for i in range(nx + 1):
            u = x0 + (x1 - x0) * i / nx; v = y0 + (y1 - y0) * j / ny
            q = c + left(yaw) * u + fwd(yaw) * v
            hit = bvh.ray_cast(V((q.x, q.y, 50.0)), V((0, 0, -1)), 100.0)
            zf = hit[0].z if hit[0] is not None else 0.0
            row.append(V((q.x, q.y, zf + gap))); frow.append(zf + gap)
        grid.append(row); floor.append(frow)
    for _ in range(45):                              # cloth stiffness: smooth heights, never below the surfaces
        new = [[p.copy() for p in r] for r in grid]
        for j in range(ny + 1):
            for i in range(nx + 1):
                nb = [grid[jj][ii].z for jj, ii in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1)) if 0 <= jj <= ny and 0 <= ii <= nx]
                z = grid[j][i].z * 0.5 + sum(nb) / len(nb) * 0.5
                new[j][i].z = max(z, floor[j][i])
        grid = new
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in r] for r in grid]
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vr[j][i], vr[j][i + 1], vr[j + 1][i + 1], vr[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.link(o)
    for p in me.polygons: p.use_smooth = True
    o.data.materials.append(wool(name + '_m', col))
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.008; sol.offset = 1.0
    return o

# ------------------------------------------------------------------ the boy
def make_kid(name='kid'):
    """8-year-old village boy, 1860s: cream shirt, brown suspenders, grey knee breeches, dark socks, flat cap."""
    a = lib.Actor(name, lib.BOY, 'w3d', 1.27, drop=('Icosphere', 'Glasses'))
    Ri = a.root.matrix_world.inverted()
    knee_z = (a.P('Lshin').z + a.P('Rshin').z) / 2
    socks = kit.fabric(name + '_socks', (0.05, 0.05, 0.055), rough=0.9, noise=0.1, scale=200)
    for o in a.meshes:
        for i, m in enumerate(o.data.materials):
            if m is None: continue
            mc = m.copy(); o.data.materials[i] = mc
            if 'Outfit_Top' in m.name: lib.recolor_flat(mc, (0.78, 0.74, 0.62), 0.5, rough=0.85)
            elif 'Outfit_Bottom' in m.name: lib.recolor_flat(mc, (0.22, 0.21, 0.2), 0.45, rough=0.85)
            elif 'Footwear' in m.name: lib.recolor_flat(mc, (0.06, 0.04, 0.03), 0.4, rough=0.6)
            elif 'Hair' in m.name: lib.recolor_flat(mc, (0.2, 0.12, 0.06), 0.6, rough=0.6)
        if any('Outfit_Bottom' in (m.name if m else '') for m in o.data.materials):
            o.data.materials.append(socks); si = len(o.data.materials) - 1
            M = Ri @ o.matrix_world
            for p in o.data.polygons:
                if (M @ p.center).z < knee_z - 0.03: p.material_index = si          # knee breeches: socks below
    # suspenders: two brown straps over the shoulders (thin boxes conformed to the chest/back via nearest surface)
    a.straps = suspenders(a, name + '_susp')
    a.hat = None                                     # no hat (review: too big)
    return a

def suspenders(a, name):
    pts_obj = [o for o in a.meshes if any('Outfit_Top' in (m.name if m else '') for m in o.data.materials)]
    if not pts_obj: return []
    o = pts_obj[0]
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    Vv = [o.matrix_world @ v.co for v in me.vertices]; P = [list(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    bvh = BVHTree.FromPolygons(Vv, P)
    W = a.root.matrix_world
    hips = W @ a.P('hips'); neck = W @ a.P('neck')
    m = kit.fabric(name + '_m', (0.24, 0.13, 0.06), rough=0.7, noise=0.1, scale=200)
    out = []
    for sg in (1, -1):
        path = []
        n = 24
        for k in range(n + 1):
            t = k / n
            # front: from the waist up to over the shoulder, then down the back
            if t < 0.5:
                u = t / 0.5; z = hips.z + 0.08 + (neck.z - 0.02 - hips.z - 0.08) * u; x = sg * (0.065 + 0.02 * u); y_dir = -1
            else:
                u = (t - 0.5) / 0.5; z = neck.z - 0.02 - (neck.z - 0.02 - hips.z - 0.08) * u; x = sg * (0.085 - 0.03 * u); y_dir = 1
            c = V((hips.x + x, hips.y, z))
            hit = bvh.ray_cast(c + V((0, y_dir * 0.5, 0.0)), V((0, -y_dir, 0)), 1.0)
            if t > 0.42 and t < 0.58:
                hit = bvh.ray_cast(V((hips.x + x, hips.y + 0.03 * (t - 0.5) / 0.08, neck.z + 0.3)), V((0, 0, -1)), 1.0)
            if hit[0] is not None: path.append((hit[0] + hit[1] * 0.004, hit[1]))
        bm = bmesh.new(); rows = []
        for i, (p, nrm) in enumerate(path):
            a_ = path[max(0, i - 1)][0]; b_ = path[min(len(path) - 1, i + 1)][0]
            tg = (b_ - a_).normalized(); wd = tg.cross(nrm).normalized() * 0.012
            rows.append((bm.verts.new(p - wd), bm.verts.new(p + wd)))
        for i in range(len(rows) - 1):
            bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
        me2 = bpy.data.meshes.new(f'{name}{sg}'); bm.to_mesh(me2); bm.free()
        ob = bpy.data.objects.new(f'{name}{sg}', me2); lib.link(ob); ob.data.materials.append(m)
        ob.modifiers.new('sol', 'SOLIDIFY').thickness = 0.002
        kit.attach(a, ob, 'chest'); out.append(ob)
    return out

def stick(name, length=0.85):
    m = lib.wood_mat(name + '_m', (0.35, 0.24, 0.13), scale=20, rough=0.7)
    o = cyl(name, 0.012, length, (0, 0, -length * 0.3), m, seg=10, r2=0.008)
    root = lib.empty(name + '_ROOT'); o.parent = root
    return root

# ------------------------------------------------------------------ villagers / visitors / official
def villager(name, kind, role='crowd_brown'):
    if kind == 'woman':
        return bchars.make_girl(name, hem_z=0.06)
    if kind == 'official':
        a = lib.make_dave(name, 'black' if False else 'shul', 1.8)
        m = a.meshes[0].data.materials[0].copy(); a.meshes[0].data.materials[0] = m
        lib.set_base_image(m, nchars.dave_role_texture('business'))
        a.hat = None                                 # no hat (review)
        return a
    return nchars.make_townsman(name, kind=kind, role=role)

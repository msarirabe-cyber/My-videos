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
    shirt = kit.fabric(name + '_shirt', (0.78, 0.76, 0.7), rough=0.9, noise=0.16, scale=120)      # dirty white shirt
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
        if p.material_index == skin_i and sleeve_f(f): p.material_index = ci; continue     # long coat sleeves
        if p.material_index != top_i: continue
        c = Ri @ f.center
        # open coat: the shirt shows down the front centre (and a torn flap), the rest is the coat
        front = c.y < hips.y - 0.02 and abs(c.x - hips.x) < 0.075 + 0.03 * max(0.0, (c.z - hips.z) / 0.5) and c.z < neck.z + 0.02
        p.material_index = si if front else ci
    # --- legs end just above the knees: mask everything below the cut (rest pose, T-pose)
    knee = {s: a.P(s + 'shin') for s in 'LR'}; thigh = {s: a.P(s + 'thigh') for s in 'LR'}
    cut = {s: knee[s] + (thigh[s] - knee[s]).normalized() * 0.07 for s in 'LR'}
    a.cut = cut
    me = body.data; M = Ri @ body.matrix_world
    keep, ring = [], {'L': [], 'R': []}
    for v in me.vertices:
        p = M @ v.co
        s = 'L' if p.x > hips.x else 'R'
        ax = (thigh[s] - knee[s]).normalized()
        h = (p - cut[s]).dot(ax)
        if p.z > knee[s].z + 0.25 or h > 0: keep.append(v.index)
        if -0.015 < h < 0.03 and p.z < hips.z: ring[s].append(p)
    vg = body.vertex_groups.new(name='kept'); vg.add(keep, 1.0, 'REPLACE')
    mk = body.modifiers.new('mask', 'MASK'); mk.vertex_group = 'kept'
    with bpy.context.temp_override(object=body):
        while body.modifiers[0].name != 'mask':
            bpy.ops.object.modifier_move_up(modifier='mask')
    # --- bandaged stumps: a rounded wrap closing each cut, built in the rest pose and attached to the thigh
    gz = gauze(name + '_gauze'); a.bandages = []
    stitch_m = mat(name + '_stitch', (0.12, 0.1, 0.09), 0.6)
    for s in 'LR':
        ax = (thigh[s] - knee[s]).normalized()          # up the thigh
        pts = ring[s]
        r = max(((p - cut[s]) - ax * (p - cut[s]).dot(ax)).length for p in pts) + 0.003 if pts else 0.065
        bm = bmesh.new()
        nseg, nlen = 28, 7
        u = ax.orthogonal().normalized(); w = ax.cross(u).normalized()
        rings = []
        L0 = 0.07                                        # the wrap starts this far up the thigh
        for j in range(nlen + 5):
            if j <= nlen:
                h = L0 - (L0 + 0.0) * j / nlen; rr = r * (1.0 + 0.04 * math.sin(j * 1.7))
            else:
                k = (j - nlen) / 5.0; h = -r * 0.45 * math.sin(k * math.pi / 2); rr = r * math.cos(k * math.pi / 2) * 1.0 + 0.004
            c = cut[s] + ax * h
            rings.append([bm.verts.new(c + (u * math.cos(2 * math.pi * i / nseg) + w * math.sin(2 * math.pi * i / nseg)) * rr) for i in range(nseg)])
        for j in range(len(rings) - 1):
            for i in range(nseg):
                i2 = (i + 1) % nseg
                bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
        tip = bm.verts.new(cut[s] - ax * (r * 0.45 + 0.004))
        for i in range(nseg): bm.faces.new((rings[-1][i], rings[-1][(i + 1) % nseg], tip))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me2 = bpy.data.meshes.new(f'{name}_bandage_{s}'); bm.to_mesh(me2); bm.free()
        o = bpy.data.objects.new(f'{name}_bandage_{s}', me2); lib.link(o); o.data.materials.append(gz)
        for pp in me2.polygons: pp.use_smooth = True
        o.matrix_world = a.root.matrix_world.copy()
        o.modifiers.new('sub', 'SUBSURF').levels = 1
        kit.attach(a, o, s + 'thigh'); a.bandages.append(o)
        # a few neat stitches across the edge where two wraps of cloth meet
        for k in range(5):
            ang = 2 * math.pi * (0.55 + 0.07 * k) * (1 if s == 'L' else -1)
            dirn = u * math.cos(ang) + w * math.sin(ang)
            base = cut[s] + ax * (L0 * 0.45) + dirn * (r * 1.02 + 0.002)
            st = cyl(f'{name}_stitch_{s}{k}', 0.0012, 0.022, base - ax * 0.011, stitch_m, seg=6)
            st.rotation_euler = ax.to_track_quat('Z', 'Y').to_euler()
            st.location = a.root.matrix_world @ (base - ax * 0.011)
            kit.attach(a, st, s + 'thigh'); a.bandages.append(st)
    a.meshes += [o for o in a.bandages if o.type == 'MESH' and 'bandage' in o.name]
    return a

def sit_pose(a, seat, yaw, look=None, hands=None, lean=0.0, thigh_drop=0.12, spread=0.06):
    """Jerome seated on a flat surface at seat (world point under the hips, z = surface height): thighs forward,
    stumps ending past the edge or on the surface. Call fit_seat() afterwards to drop him onto the surface."""
    F, L = fwd(yaw), left(yaw)
    a.reset()
    a.place(seat + V((0, 0, 0.12)), yaw, -0.05 + lean)
    for s, sg in (('L', 1), ('R', -1)):
        d = (F + L * sg * spread + V((0, 0, -thigh_drop))).normalized()
        a.aim(s + 'thigh', s + 'shin', d)
        a.aim(s + 'shin', s + 'foot', (F * 0.3 + V((0, 0, -1))).normalized())
    if hands: hands(a)
    else:
        for s, sg in (('L', 1), ('R', -1)):
            w = a.P(s + 'thigh').lerp(a.P(s + 'shin'), 0.45) + V((0, 0, 0.11)) + L * sg * 0.02
            a.arm_ik(s, w, L * sg * 0.8 - F * 0.3 + V((0, 0, -0.3)))
            a.hand(s, (F + V((0, 0, -0.4))).normalized(), V((0, 0, -1)))
            a.curl(s, 0.35, thumb=0.25)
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
    sys.path.insert(0, os.path.join(REPO, 'adar_short')); import adar_chars
    adar_chars.flatten_hair(a, k=0.4, side_part=False)
    a.hat = kit.fitted_hat(a, name + '_cap', 'pilot', col=(0.07, 0.065, 0.06), band_col=(0.05, 0.045, 0.04))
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
        a.hat = kit.fitted_hat(a, name + '_hat', 'tophat', col=(0.02, 0.02, 0.022), band_col=(0.05, 0.05, 0.05), parts=('Avatar',))
        return a
    return nchars.make_townsman(name, kind=kind, role=role)

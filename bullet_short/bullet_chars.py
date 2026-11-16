"""Characters of the bullet Short: Henry (young / old), the girlfriend, her brother, and the props they hold."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from kit import *          # noqa
import kit, lib

def _hand_bones(a):
    return {a.map[k] for k in a.map if a.map[k] and (k[1:].startswith(('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')))}

def _dominant(w):
    return max(w, key=w.get) if w else None

# ---------------------------------------------------------------- Henry
def make_henry(name='henry', old=False):
    a = Actor(name, kit.MAN_B, 'man', 1.79)
    shirt = kit.fabric('henry_shirt', (0.86, 0.84, 0.78), rough=0.8, noise=0.06, scale=160)
    vest = kit.fabric('henry_vest', (0.075, 0.05, 0.035) if not old else (0.09, 0.085, 0.08), rough=0.75, sheen=0.5, noise=0.18, scale=220)
    trousers = kit.fabric('henry_trousers', (0.09, 0.08, 0.075) if not old else (0.1, 0.095, 0.09), rough=0.85, noise=0.12, scale=160)
    chest = a.P('chest'); hips = a.P('hips'); neck = a.P('neck')
    zv = neck.z - 0.21                               # bottom of the vest's V opening
    Ri = a.root.matrix_world.inverted()
    def ctr(o, f): return Ri @ f.center
    def nrm(o, f): return (Ri.to_3x3() @ f.normal).normalized()
    def arm_proj(c):
        """(side, distance along the arm from the shoulder, arm length) for the nearer arm."""
        s = 'L' if c.x > 0 else 'R'
        S_, W_ = a.P(s + 'arm'), a.P(s + 'hand')
        d = (W_ - S_); L = d.length
        return s, (c - S_).dot(d / L), L
    def on_hand(o, p, w):
        s, pr, L = arm_proj(ctr(o, p)); return pr > L - 0.004
    def on_sleeve(o, p, w):
        c = ctr(o, p); s, pr, L = arm_proj(c)
        S_, W_ = a.P(s + 'arm'), a.P(s + 'hand'); d = (W_ - S_).normalized()
        radial = ((c - S_) - d * (c - S_).dot(d)).length
        return pr > 0.015 and radial < 0.09 and pr <= L - 0.004
    for o in a.meshes:
        nm = o.data.materials[0].name if o.data.materials else ''
        if 'T_shirt' in nm:
            def is_vest(o, p, w):
                if on_sleeve(o, p, w): return False
                c = ctr(o, p); n = nrm(o, p)
                return True
            o.data.materials[0] = shirt
            kit.assign_faces(o, vest, is_vest)
        elif 'Skin_Arm' in nm:
            kit.assign_faces(o, shirt, lambda o, p, w: not on_hand(o, p, w))
        elif 'Classic_Shorts' in nm:
            o.data.materials[0] = trousers
        elif 'Skin_Leg' in nm:
            o.data.materials[0] = trousers
            inflate_legs(a, o)
        elif 'Boots' in nm:
            m = o.data.materials[0].copy(); lib.recolor_flat(m, (0.07, 0.045, 0.03), 0.5, rough=0.55); o.data.materials[0] = m
        elif 'hair' in nm.lower():
            m = o.data.materials[0].copy()
            lib.recolor_flat(m, (0.42, 0.4, 0.38) if old else (0.08, 0.05, 0.03), 0.6, rough=0.7)
            o.data.materials[0] = m
    kit.moustache(a, name + '_moustache', col=(0.5, 0.48, 0.45) if old else (0.07, 0.045, 0.03))
    hat = kit.fitted_hat(a, name + '_hat', 'cowboy', col=(0.2, 0.14, 0.09) if not old else (0.17, 0.14, 0.11), band_col=(0.05, 0.035, 0.025))
    if old:     # older Henry's fuller grey hair: sit the hat 3 mm higher (one hair strand touched it in shot I)
        bpy.context.view_layer.update(); hat.matrix_world = Matrix.Translation((0, 0, 0.003)) @ hat.matrix_world
    a.hat = hat
    return a

def inflate_legs(a, o, top=0.03, bottom=0.019):
    """Trouser legs: push the bare-leg skin out along its normals (before the armature deforms it) so it
    reads as loose cloth as wide as the shorts' hem, tapering toward the boots."""
    Ri = a.root.matrix_world.inverted()
    g = o.vertex_groups.new(name='inflate')
    knee = (a.P('Lshin').z + a.P('Rshin').z) / 2
    ev = kit.eval_verts(o)
    for v in o.data.vertices:
        z = (Ri @ ev[v.index]).z
        u = max(0.0, min(1.0, z / max(knee + 0.25, 1e-3)))
        g.add([v.index], (bottom + (top - bottom) * u) / top, 'REPLACE')
    md = o.modifiers.new('inflate', 'DISPLACE'); md.strength = top / o.matrix_world.to_scale().x; md.mid_level = 0.0; md.vertex_group = 'inflate'
    md.direction = 'NORMAL'
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_move_to_index(modifier='inflate', index=0)

# ---------------------------------------------------------------- girlfriend
def make_girl(name='girl', hem_z=0.05):
    a = Actor(name, kit.CATH, 'w3d', 1.66)
    body = a.meshes[0]
    hands = _hand_bones(a)
    import numpy as np
    from PIL import Image
    out = os.path.join(REPO, 'build', 'bullet', 'girl_tex.png')
    if not os.path.exists(out):
        src = np.asarray(Image.open(kit.CATH_TEX).convert('RGB')).astype(np.float32) / 255
        H, W = src.shape[:2]
        # outfit = everything below the neck that is not a hand (top, sleeves/arms, legs, shoes)
        def outfit(p):
            w = kit.bone_weights_of_face(body, p); d = _dominant(w)
            if d is None: return False
            return d not in hands and d not in ('Head', 'Neck', 'HeadTop_End', 'LeftEye', 'RightEye')
        msk = kit.uv_region_mask(body, outfit, (W, H))
        mx = src.max(2)
        shade = np.clip(mx / np.percentile(mx[msk], 75), 0.55, 1.12)[..., None]
        res = src.copy()
        dress = np.array([0.36, 0.17, 0.23])          # dusty plum 1880s dress (no print: almost flat colour)
        res[msk] = dress * (0.85 + 0.15 * shade[msk])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(out)
    m = body.data.materials[0].copy(); body.data.materials[0] = m
    lib.set_base_image(m, out)
    a.skirt = skirt(a, name + '_skirt', hem_z=hem_z)
    return a

def skirt(a, name, hem_r=0.34, hem_z=0.05, col=(0.19, 0.075, 0.105)):
    """Long bell skirt from the waist to just above the ankles, rigid on the hips bone."""
    pts = kit.actor_points(a, dense=0.006)
    hips = a.P('hips')
    zw = hips.z + 0.09                       # waist
    sec = [p for p in pts if abs(p.z - zw) < 0.01 and abs(p.x) < 0.25]
    cx = sum(p.x for p in sec) / len(sec); cy = sum(p.y for p in sec) / len(sec)
    rx = max(abs(p.x - cx) for p in sec) + 0.006; ry = max(abs(p.y - cy) for p in sec) + 0.006
    bm = bmesh.new(); seg = 64; rings = []
    nz = 30
    for k in range(nz + 1):
        u = k / nz
        z = zw + (hem_z - zw) * u
        # widen with a bell profile; must enclose the body section at every height
        sec = [p for p in pts if abs(p.z - z) < 0.012 and abs(p.x - cx) < 0.4 and abs(p.y - cy) < 0.4]
        need_x = max([abs(p.x - cx) for p in sec] or [0]) + 0.014
        need_y = max([abs(p.y - cy) for p in sec] or [0]) + 0.014
        bx = rx + (hem_r - rx) * (u ** 1.3); by = ry + (hem_r * 0.9 - ry) * (u ** 1.3)
        bx = max(bx, need_x if k else rx); by = max(by, need_y if k else ry)
        ring = []
        for i in range(seg):
            t = 2 * math.pi * i / seg
            fold = 1 + 0.035 * u * math.sin(9 * t + 0.6 * math.sin(3 * t))
            ring.append(bm.verts.new((cx + bx * fold * math.cos(t), cy + by * fold * math.sin(t), z)))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = kit.fabric(name + '_cloth', col, rough=0.8, sheen=0.05, noise=0.1, scale=120)
    o = mesh_obj(name, bm, m, smooth=True)
    sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.005; sol.offset = 1
    o.parent = a.root; bpy.context.view_layer.update()
    lib.bone_parent(o, a.arm, a.map['hips'])
    return o

# ---------------------------------------------------------------- brother
def arm_classifier(a):
    """Predicates on evaluated faces (world space, actor at the origin in its base pose):
    hand(f) = beyond the wrist; sleeve(f) = on the arm (past the shoulder joint) but not the hand."""
    Ri = a.root.matrix_world.inverted()
    def proj(c):
        s = 'L' if c.x > 0 else 'R'
        S_, W_ = a.P(s + 'arm'), a.P(s + 'hand'); d = W_ - S_; L = d.length; d = d / L
        pr = (c - S_).dot(d); radial = ((c - S_) - d * pr).length
        return pr, L, radial
    def hand(f):
        pr, L, r = proj(Ri @ f.center); return pr > L - 0.004
    def sleeve(f):
        pr, L, r = proj(Ri @ f.center); return 0.015 < pr <= L - 0.004 and r < 0.1
    return hand, sleeve

def make_brother(name='brother'):
    body, arm = kit.rig_tpose_obj(name, kit.IWI, 1.83, flip=False)
    a = kit.RiggedActor(name, body, arm)
    a.sole = 0.006          # boot soles sit 6 mm lower on this model (gait check showed 15 mm gaps)
    shirt = kit.fabric(name + '_shirt', (0.09, 0.12, 0.2), rough=0.85, noise=0.1, scale=150)       # faded blue work shirt (red read as bare skin in sunlight)
    vest = kit.fabric(name + '_vest', (0.025, 0.022, 0.02), rough=0.7, noise=0.15, scale=220)      # black vest
    hand, sleeve = arm_classifier(a)
    Ri = a.root.matrix_world.inverted()
    def shoulder_out(f):
        c = Ri @ f.center; s = 'L' if c.x > 0 else 'R'
        return abs(c.x) > abs(a.P(s + 'arm').x) + 0.05
    mats = [m.name if m else '' for m in body.data.materials]
    for i, m in enumerate(body.data.materials):
        if m is None: continue
        mc = m.copy(); body.data.materials[i] = mc
        if 'Bottom' in m.name: lib.recolor_flat(mc, (0.1, 0.085, 0.07), 0.5, rough=0.85)  # dark brown trousers
        elif 'Shoes' in m.name: lib.recolor_flat(mc, (0.05, 0.035, 0.025), 0.4, rough=0.6)
        elif 'Hair' in m.name: lib.recolor_flat(mc, (0.035, 0.025, 0.02), 0.6, rough=0.6)
    top_i = [i for i, n in enumerate(mats) if 'Top' in n][0]
    skin_i = [i for i, n in enumerate(mats) if 'Body' in n][0]
    body.data.materials.append(shirt); body.data.materials.append(vest)
    si, vi = len(body.data.materials) - 2, len(body.data.materials) - 1
    for p, f in zip(body.data.polygons, kit.eval_faces(body)):
        if p.material_index == top_i:
            p.material_index = si if (sleeve(f) and shoulder_out(f)) else vi
        elif p.material_index == skin_i and sleeve(f):
            p.material_index = si
    a.hat = kit.fitted_hat(a, name + '_hat', 'cowboy', col=(0.05, 0.045, 0.04), band_col=(0.02, 0.02, 0.02), parts=('body',))
    return a

# ---------------------------------------------------------------- props
def revolver(name, scale=1.0):
    """1880s single-action revolver. Local frame: grip centre at the origin, barrel along -Y (forward),
    up = +Z. Returns the root object (all parts parented)."""
    steel = mat('gun_steel', (0.05, 0.05, 0.055), 0.32, metal=0.95)
    wood = lib.wood_mat('gun_grip', (0.22, 0.1, 0.04), scale=30, rough=0.4)
    root = empty(name)
    parts = []
    # grip: tapered block angled back
    g = box(name + '_grip', (0.026, 0.034, 0.105), (0, 0.012, -0.012), wood, rot=(math.radians(-18), 0, 0), bevel=0.008)
    parts.append(g)
    fr = box(name + '_frame', (0.022, 0.08, 0.04), (0, -0.035, 0.055), steel, bevel=0.004); parts.append(fr)
    cy_ = cyl(name + '_cyl', 0.019, 0.042, (0, -0.02, 0.06), steel, seg=12, rot=(math.radians(90), 0, 0)); parts.append(cy_)
    bar = cyl(name + '_barrel', 0.0085, 0.14, (0, -0.064, 0.066), steel, seg=16, rot=(math.radians(90), 0, 0)); parts.append(bar)
    ej = cyl(name + '_ejector', 0.004, 0.11, (0.009, -0.07, 0.054), steel, seg=10, rot=(math.radians(90), 0, 0)); parts.append(ej)
    ham = box(name + '_hammer', (0.008, 0.02, 0.022), (0, 0.012, 0.082), steel, rot=(math.radians(25), 0, 0), bevel=0.002); parts.append(ham)
    sight = box(name + '_sight', (0.003, 0.006, 0.006), (0, -0.2, 0.077), steel); parts.append(sight)
    # trigger guard: torus segment
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, radius=0.016, segments=20)
    tg = mesh_obj(name + '_guard', bm, steel)
    tg.location = (0, -0.025, 0.026); tg.rotation_euler = (0, math.radians(90), 0)
    sk = tg.modifiers.new('sk', 'SKIN') if False else None
    sol = tg.modifiers.new('s', 'SCREW') if False else None
    w = tg.modifiers.new('w', 'WIREFRAME'); w.thickness = 0.004
    parts.append(tg)
    tr = box(name + '_trigger', (0.004, 0.006, 0.016), (0, -0.022, 0.03), steel, rot=(math.radians(15), 0, 0)); parts.append(tr)
    for p in parts: p.parent = root
    root.scale = (scale,) * 3
    root['muzzle'] = (0.0, -0.204, 0.066)
    return root

def dynamite(name):
    """Bundle of three red sticks tied with twine, with a fuse. Base at origin, sticks along +Z."""
    red = mat('dyn_red', (0.55, 0.05, 0.03), 0.6)
    twine = mat('twine', (0.45, 0.35, 0.22), 0.9)
    root = empty(name)
    for i, (x, y) in enumerate(((-0.017, 0.0), (0.017, 0.0), (0.0, 0.029))):
        s = cyl(f'{name}_stick{i}', 0.0165, 0.2, (x, y, 0.0), red, seg=18); s.parent = root
        for z in (0.05, 0.15):
            pass
    for z in (0.05, 0.15):
        t = cyl(f'{name}_tie{z}', 0.041, 0.012, (0.0, 0.0105, z), twine, seg=24); t.scale = (1, 0.92, 1); t.parent = root
    # fuse: curved tube from the middle stick top
    cu = bpy.data.curves.new(name + '_fuse', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0028
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    pts = [(0.0, 0.029, 0.2), (0.01, 0.04, 0.27), (0.04, 0.03, 0.31)]
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    f = bpy.data.objects.new(name + '_fuse', cu); lib.link(f); f.data.materials.append(mat('fuse', (0.12, 0.1, 0.08), 0.9)); f.parent = root
    root['fuse_tip'] = pts[-1]
    return root

def axe(name):
    """Felling axe: handle along +Z from the origin (bottom of the handle), head at the top, edge toward -Y."""
    wood = lib.wood_mat('axe_handle', (0.45, 0.3, 0.16), scale=20, rough=0.5)
    steel = mat('axe_steel', (0.32, 0.32, 0.34), 0.35, metal=0.9)
    root = empty(name)
    h = cyl(name + '_handle', 0.016, 0.82, (0, 0, 0), wood, seg=12, r2=0.014); h.scale = (1, 1.35, 1); h.parent = root
    hd = box(name + '_head', (0.03, 0.13, 0.07), (0, -0.035, 0.78), steel, bevel=0.005); hd.parent = root
    edge = box(name + '_edge', (0.012, 0.03, 0.1), (0, -0.105, 0.78), steel, bevel=0.003); edge.parent = root
    for ch in root.children: ch.location.z -= 0.45          # origin at the upper grip (0.45 m up the handle)
    root['head'] = (0.0, -0.12, 0.33)
    return root

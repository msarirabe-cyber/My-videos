"""the cast: every person is one of the 3 allowed models, re-clothed per role"""
import bpy, math
from mathutils import Vector
from common import mat
from chars import *
import props

H = 1.78


def _setup(kind, name, height, at):
    root, arm, meshes = import_char(kind, name, height, (0, 0, 0))
    fwd = facing(arm)
    return root, arm, meshes, fwd


def _place(root, at):
    root.location = root.location + Vector(at); bpy.context.view_layer.update()


def _hair_box(o):
    pts = rest_coords(o)
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def _on_head(prop, arm, hair, lift=0.0, drop=0.0):
    (x0, x1), (y0, y1), (z0, z1) = _hair_box(hair)
    prop.location = ((x0 + x1) / 2, (y0 + y1) / 2, z1 - (z1 - z0) * 0.55 - drop + lift)
    attach(prop, arm, bone(arm, 'Head').name)


def idiot(name='idiot', at=(0, 0, 0), dusty=False, pack=True):
    root, arm, M, fwd = _setup('mr_man', name, 1.76, at)
    top = meshes_by_mat(M, 'Topmat')[0]; bot = meshes_by_mat(M, 'Bottommat')[0]
    shoe = meshes_by_mat(M, 'Shoesmat')[0]; hair = meshes_by_mat(M, 'Hairmat')[0]
    for o in meshes_by_mat(M, 'Eyewear'): o.hide_render = True; o.hide_viewport = True
    cx = sum(p.x for p in rest_coords(top)) / len(top.data.vertices)
    cy = sum(p.y for p in rest_coords(top)) / len(top.data.vertices)
    # fuller belly + chest through the hoodie only (bones untouched)
    def belly(p, n):
        d = n.dot(fwd)
        hz = p.z / 1.76
        w = max(0.0, 1 - abs(hz - 0.6) / 0.14) if abs(p.x - cx) < 0.22 else 0.0
        return 0.012 + 0.05 * w * max(0.0, d) ** 1.5 + 0.015 * w
    inflate(top, belly)
    inflate(bot, lambda p, n: 0.006 + (0.012 if p.z > 0.85 else 0.0))
    hm = solid(top, (0.02, 0.02, 0.022), 1.0, name=name + '_hoodie', sheen=0.0)
    hb = [n for n in hm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; hb.inputs['Specular IOR Level'].default_value = 0.08
    solid(bot, (0.03, 0.04, 0.07), 0.8, name=name + '_jeans')
    solid(shoe, (0.05, 0.05, 0.055), 0.6, name=name + '_sneakers')
    # black knit beanie + the hoodie's hood bunched behind the neck
    (x0, x1), (y0, y1), (z0, z1) = _hair_box(hair)
    bea = props.beanie(name + '_beanie', (x1 - x0) / 2 + 0.012, (y1 - y0) / 2 + 0.012, (z1 - z0) * 0.6 + 0.03, knit_mat(name + '_knit', (0.012, 0.012, 0.014)))
    bea.rotation_euler.z = math.atan2(fwd.x, -fwd.y)
    _on_head(bea, arm, hair, lift=(z1 - z0) * 0.08)
    nk = bone(arm, 'Neck'); npos = arm.matrix_world @ nk.head
    back_n = max((p - Vector((cx, cy, p.z))).dot(-fwd) for p in rest_coords(top) if abs(p.z - npos.z) < 0.04 and abs(p.x - cx) < 0.06)
    hood = props.hood(name + '_hood', top.data.materials[0])
    hood.rotation_euler.z = math.atan2(fwd.x, -fwd.y)
    hood.location = Vector((cx, cy, npos.z - 0.03)) - fwd * (back_n + 0.01)
    attach(hood, arm, bone(arm, 'Spine2').name)
    # backpack on the upper back
    bp = props.backpack(name + '_pack')
    sp = bone(arm, 'Spine2'); back = arm.matrix_world @ sp.head
    back_y = max((p - Vector((cx, cy, p.z))).dot(-fwd) for p in rest_coords(top) if abs(p.z - back.z) < 0.08 and abs(p.x - cx) < 0.1)
    bp.location = Vector((cx, cy, back.z - 0.04)) - fwd * (back_y + 0.115)
    bp.rotation_euler.z = math.atan2(fwd.x, -fwd.y)
    attach(bp, arm, sp.name)
    # straps: bands of the hoodie surface over each shoulder
    strap_m = mat(name + '_strap', (0.03, 0.03, 0.035), 0.5)
    for side in (-1, 1):
        xs = cx + side * 0.085
        shell(top, f'{name}_strap{side}', lambda p, n, h, xs=xs: abs(p.x - xs) < 0.025 and 0.7 < h < 0.84 and n.dot(fwd) < -0.2,
              0.008, strap_m, 1.76)
    if dusty:
        for o in char_objs_(root):
            if o.type == 'MESH' and o.data.materials and o.data.materials[0] and any(k in o.data.materials[0].name for k in ('hoodie', 'jeans', 'knit', 'sneakers', '_hood')):
                add_dust(o.data.materials[0])
        for o in meshes_by_mat(M, 'Hairmat'): add_dust(o.data.materials[0], 0.4)
    if not pack:
        for o in char_objs_(root):
            if '_pack' in o.name or '_strap' in o.name: o.hide_render = True; o.hide_viewport = True
    _place(root, at)
    return root, arm, M


def char_objs_(root): return [root] + list(root.children_recursive)


def firefighter(name, variant=0, at=(0, 0, 0)):
    root, arm, M, fwd = _setup('mr_man', name, 1.80 if variant == 0 else 1.77, at)
    top = meshes_by_mat(M, 'Topmat')[0]; bot = meshes_by_mat(M, 'Bottommat')[0]
    shoe = meshes_by_mat(M, 'Shoesmat')[0]; hair = meshes_by_mat(M, 'Hairmat')[0]
    for o in meshes_by_mat(M, 'Eyewear'): o.hide_render = True; o.hide_viewport = True
    if variant == 1:
        for o in meshes_by_mat(M, 'Beard') + meshes_by_mat(M, 'Moustache'): o.hide_render = True; o.hide_viewport = True
    hh = root.dimensions.z
    inflate(top, lambda p, n: 0.022); inflate(bot, lambda p, n: 0.012)
    for o in (top, bot): store_rest_h(o, 1.8 if variant == 0 else 1.77)
    tan = (0.42, 0.33, 0.18) if variant == 0 else (0.05, 0.05, 0.05)
    refl = (0.85, 0.8, 0.25)
    top.data.materials.clear(); top.data.materials.append(stripe_mat(name + '_coat', tan, refl, [(0.62, 0.65), (0.73, 0.755)]))
    bot.data.materials.clear(); bot.data.materials.append(stripe_mat(name + '_pants', tan, refl, [(0.17, 0.2)]))
    solid(shoe, (0.02, 0.02, 0.02), 0.4, name=name + '_boots')
    (x0, x1), (y0, y1), (z0, z1) = _hair_box(hair)
    col = (0.02, 0.02, 0.02) if variant == 0 else (0.75, 0.55, 0.05)
    hel = props.fire_helmet(name + '_helmet', col, (x1 - x0) / 2 + 0.01, (y1 - y0) / 2 + 0.01, (z1 - z0) * 0.55 + 0.01)
    hel.rotation_euler.z = math.atan2(fwd.x, -fwd.y)
    _on_head(hel, arm, hair)
    _place(root, at)
    return root, arm, M


def police(name='officer', at=(0, 0, 0)):
    root, arm, M, fwd = _setup('mr_man', name, 1.79, at)
    top = meshes_by_mat(M, 'Topmat')[0]; bot = meshes_by_mat(M, 'Bottommat')[0]
    shoe = meshes_by_mat(M, 'Shoesmat')[0]; hair = meshes_by_mat(M, 'Hairmat')[0]
    for o in meshes_by_mat(M, 'Beard') + meshes_by_mat(M, 'Eyewear'): o.hide_render = True; o.hide_viewport = True
    navy = (0.025, 0.035, 0.09)
    solid(top, navy, 0.65, name=name + '_shirt'); solid(bot, (0.02, 0.025, 0.06), 0.7, name=name + '_trousers')
    solid(shoe, (0.01, 0.01, 0.01), 0.2, name=name + '_shoes')
    belt = shell(bot, name + '_belt', lambda p, n, h: 0.545 < h < 0.585, 0.012, mat(name + '_beltm', (0.01, 0.01, 0.01), 0.3), 1.79)
    (x0, x1), (y0, y1), (z0, z1) = _hair_box(hair)
    cap = props.police_cap(name + '_cap', (x1 - x0) / 2 + 0.005, (y1 - y0) / 2 + 0.005)
    cap.rotation_euler.z = math.atan2(fwd.x, -fwd.y)
    _on_head(cap, arm, hair, drop=0.0)
    # small blank silver badge on the chest
    sil = mat(name + '_silver', (0.8, 0.8, 0.78), 0.25, 1.0)
    shell(top, name + '_badge', lambda p, n, h: 0.7 < h < 0.735 and n.dot(fwd) > 0.7 and 0.06 < (p.x - sum(q.x for q in rest_coords(top)) / len(top.data.vertices)) < 0.11,
          0.01, sil, 1.79)
    _place(root, at)
    return root, arm, M


UNIFORM = (0.015, 0.07, 0.04)      # store polo: plain dark green, no logos
APRON = (0.14, 0.025, 0.02)       # plain maroon apron


def worker_m(name='worker_m', at=(0, 0, 0)):
    root, arm, M, fwd = _setup('cool_man', name, 1.80, at)
    top = meshes_by_mat(M, 'Outfit_Top')[0]; bot = meshes_by_mat(M, 'Outfit_Bottom')[0]
    for o in meshes_by_mat(M, 'Glasses'): o.hide_render = True; o.hide_viewport = True
    # cut the long coat off at the hips so it reads as a work shirt
    bm = bmesh.new(); bm.from_mesh(top.data); mw = top.matrix_world
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mw @ v.co).z < 0.98], context='VERTS'); bm.to_mesh(top.data); bm.free()
    solid(top, UNIFORM, 0.75, name=name + '_polo')
    solid(bot, (0.12, 0.1, 0.08), 0.8, name=name + '_slacks')
    am = mat(name + '_apron', APRON, 0.8)
    shell(top, name + '_apron_t', lambda p, n, h: n.dot(fwd) > 0.25 and 0.55 < h < 0.75 and abs(p.x) < 0.17, 0.018, am, 1.8)
    shell(bot, name + '_apron_b', lambda p, n, h: n.dot(fwd) > 0.25 and 0.47 < h < 0.56 and abs(p.x) < 0.17, 0.02, am, 1.8)
    _place(root, at)
    return root, arm, M


def worker_f(name='worker_f', at=(0, 0, 0)):
    root, arm, M, fwd = _setup('dancer', name, 1.66, at)
    body = M[0]
    cx = sum(p.x for p in rest_coords(body)) / len(body.data.vertices)
    polo = mat(name + '_polo', UNIFORM, 0.75)
    pants = mat(name + '_pants', (0.1, 0.09, 0.08), 0.8)
    # polo: torso + short sleeves (T-pose: arms are horizontal)
    shell(body, name + '_polo', lambda p, n, h: (0.55 < h < 0.82 and abs(p.x - cx) < 0.2) or (0.76 < h < 0.86 and 0.12 < abs(p.x - cx) < 0.36), 0.012, polo, 1.66)
    shell(body, name + '_pants', lambda p, n, h: 0.06 < h < 0.585 and abs(p.x - cx) < 0.3, 0.01, pants, 1.66)
    am = mat(name + '_apron', APRON, 0.8)
    shell(body, name + '_apron', lambda p, n, h: n.dot(fwd) > 0.25 and 0.47 < h < 0.74 and abs(p.x - cx) < 0.16, 0.026, am, 1.66)
    _place(root, at)
    return root, arm, M

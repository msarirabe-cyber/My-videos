"""The three characters: Cool Man (idiot), Dancer girl (cashier, uniform + cap), The Fool (judge, black robe, grey hair)."""
import bpy, bmesh, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

def dominant_bone(obj):
    names = {g.index: g.name for g in obj.vertex_groups}
    dom = []
    for v in obj.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda g: g.weight); dom.append(names[g.group])
        else:
            dom.append('')
    return dom

def raster_uv(img_arr, obj, face_color_fn):
    """recolour texture pixels covered by each face: face_color_fn(face_index, rgb_array)->rgb_array or None"""
    H, W = img_arr.shape[:2]
    uvl = obj.data.uv_layers.active.data
    from PIL import Image, ImageDraw
    groups = {}
    for p in obj.data.polygons:
        key = face_color_fn(p.index)
        if key is None: continue
        groups.setdefault(key, []).append([(uvl[li].uv.x * W, (1 - uvl[li].uv.y) * H) for li in p.loop_indices])
    masks = {}
    for key, polys in groups.items():
        m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
        for poly in polys:
            d.polygon(poly, fill=255, outline=255)
        masks[key] = np.asarray(m) > 0
    return masks

def cool_man():
    reset()
    objs = import_any(ASSETS + '/characters/cool_man/scene.gltf')
    for o in list(objs):
        if o.name == 'Icosphere':
            bpy.data.objects.remove(o); objs.remove(o)
    for o in objs:
        if o.type == 'MESH' and o.data.materials and 'Outfit_Top' in o.data.materials[0].name:
            m = o.data.materials[0]; nt = m.node_tree; b = nt.nodes['Principled BSDF']
            for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
            b.inputs['Base Color'].default_value = (0.03, 0.045, 0.075, 1)   # plain navy cotton top
            b.inputs['Roughness'].default_value = 0.85
            b.inputs['Sheen Weight'].default_value = 0.3
    top = [o for o in objs if o.parent is None]
    root = wrap(objs, 'IDIOT')
    save(BUILD + '/idiot.blend')

def girl():
    reset()
    objs = import_any(ASSETS + '/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx')
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    body = [o for o in objs if o.type == 'MESH'][0]
    if arm.animation_data: arm.animation_data.action = None
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    from PIL import Image
    src = np.asarray(Image.open(ASSETS + '/characters/dancer_girl/textures/Sasha3_Coat_BaseColor.tga.png').convert('RGB')).astype(float)
    dom = dominant_bone(body)
    zs = [(body.matrix_world @ v.co).z for v in body.data.vertices]
    H = max(zs)
    def kind(fi):
        p = body.data.polygons[fi]
        bones = [dom[v] for v in p.vertices]
        b = max(set(bones), key=bones.count).replace('mixamorig:', '')
        z = sum(zs[v] for v in p.vertices) / len(p.vertices) / H
        if b in ('Spine', 'Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm'):
            return 'shirt'
        if b == 'Hips':
            return 'shirt' if z > 0.57 else 'pants'
        if b in ('LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg'):
            return 'pants'
        if b in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase'):
            return 'shoe'
        if b in ('Head', 'Neck', 'HeadTop_End'):
            return 'head_top' if z > 0.94 else 'head'
        return None
    masks = raster_uv(src, body, kind)
    from scipy.ndimage import binary_dilation
    for k in ('shirt', 'pants'):
        if k in masks: masks[k] = binary_dilation(masks[k], iterations=4)
    if 'pants' in masks and 'shirt' in masks: masks['pants'] &= ~masks['shirt']
    out = src.copy()
    lum = (0.3 * src[..., 0] + 0.59 * src[..., 1] + 0.11 * src[..., 2])
    shade = (0.75 + 0.25 * lum / 200.0)[..., None]
    if 'shirt' in masks: out[masks['shirt']] = (np.array([150, 24, 22]) * shade)[masks['shirt']]       # red uniform shirt
    if 'pants' in masks: out[masks['pants']] = (np.array([34, 32, 36]) * shade)[masks['pants']]        # black work pants
    if 'shoe' in masks:
        sh = masks['shoe']; pink = (src[..., 0] - src[..., 1] > 40) & sh
        out[pink] = (np.array([40, 40, 44]) * shade)[pink]                                             # black shoe trim
    if 'head' in masks:
        hd = masks['head_top'] if 'head_top' in masks else np.zeros(src.shape[:2], bool); pink = (src[..., 0] - src[..., 1] > 70) & (src[..., 2] > 90) & hd
        out[pink] = (np.array([30, 28, 30]) * shade)[pink]                                             # hair ties dark
    os.makedirs(TEX + '/girl', exist_ok=True)
    Image.fromarray(out.clip(0, 255).astype('uint8')).save(TEX + '/girl/cashier_base.png')
    m = bpy.data.materials.new('cashier'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX + '/girl/cashier_base.png')
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(ASSETS + '/characters/dancer_girl/textures/Sasha3_Coat_Normal.tga.png')
    n.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.7
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.6
    b.inputs['Subsurface Weight'].default_value = 0.05
    body.data.materials.clear(); body.data.materials.append(m)
    # simple fast-food cap (no logo): crown + brim, parented to the head bone
    hb = arm.pose.bones['mixamorig:Head']
    head_top = arm.matrix_world @ arm.data.bones['mixamorig:HeadTop_End'].head_local
    head_base = arm.matrix_world @ arm.data.bones['mixamorig:Head'].head_local
    capm = mat_simple('cap_red', (0.33, 0.03, 0.03), 0.7)
    capm.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.4
    hv = [body.matrix_world @ v.co for v, d in zip(body.data.vertices, dom) if d in ('mixamorig:Head', 'mixamorig:HeadTop_End')]
    hv = np.array(hv)
    cx, cy = hv[:, 0].mean(), (hv[:, 1].min() + hv[:, 1].max()) / 2
    top = hv[:, 2].max()
    rx = (hv[:, 0].max() - hv[:, 0].min()) / 2; ry = (hv[:, 1].max() - hv[:, 1].min()) / 2
    print('HEAD', cx, cy, top, rx, ry)
    # remove the thin hair strand ('antenna') that sticks out of the cap: head verts above the cap rim
    # that lie well outside the cap shell
    import bmesh as _bm
    cz = top - 0.085
    bmh = _bm.new(); bmh.from_mesh(body.data); bmh.verts.ensure_lookup_table()
    gi = {g.index: g.name for g in body.vertex_groups}
    kill = []
    for v in bmh.verts:
        w = body.matrix_world @ v.co
        if dom[v.index] not in ('mixamorig:Head', 'mixamorig:HeadTop_End') or w.z < cz - 0.01: continue
        e = ((w.x - cx) / (rx * 1.02)) ** 2 + ((w.y - cy) / ry) ** 2 + ((w.z - cz) / 0.105) ** 2
        if e > 1.35: kill.append(v)
    print('hair strand verts removed', len(kill))
    _bm.ops.delete(bmh, geom=kill, context='VERTS'); bmh.to_mesh(body.data); bmh.free()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(cx, cy, top - 0.09))
    crown = bpy.context.object; crown.name = 'CAP_crown'
    bm = bmesh.new(); bm.from_mesh(crown.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.05], context='VERTS'); bm.to_mesh(crown.data); bm.free()
    crown.scale = (rx * 1.14, ry * 1.06, 0.125)
    md = crown.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.04
    bpy.ops.object.shade_smooth()
    crown.data.materials.append(capm)
    # brim: a solid visor in front of the forehead (-Y)
    yfront = hv[:, 1].min()
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1, fill_type='NGON', location=(0, 0, 0))
    brim = bpy.context.object; brim.name = 'CAP_brim'
    bm = bmesh.new(); bm.from_mesh(brim.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_outer=True)
    for v in bm.verts:
        v.co.x *= rx * 1.0; v.co.y *= 0.11
        v.co.z -= 0.03 * (v.co.x / (rx * 1.0)) ** 2        # gently curved down at the sides
    bm.to_mesh(brim.data); bm.free()
    brim.location = (cx, yfront + 0.045, crown.location.z - 0.005)
    brim.rotation_euler.x = math.radians(-10)
    md = brim.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.008
    md = brim.modifiers.new('bev', 'BEVEL'); md.width = 0.002
    brim.data.materials.append(capm)
    for c in (crown, brim):
        mw = c.matrix_world.copy()
        c.parent = arm; c.parent_type = 'BONE'; c.parent_bone = 'mixamorig:Head'
        bpy.context.view_layer.update()
        c.matrix_world = mw
    wrap([arm, body], 'CASHIER')
    save(BUILD + '/cashier.blend')

def judge():
    reset()
    objs = import_any(ASSETS + '/characters/the_fool/source/The Fool Character Model.fbx')
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    if arm.animation_data: arm.animation_data.action = None
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    ren = {'spine': 'Hips', 'spine.001': 'Spine', 'spine.002': 'Spine1', 'spine.003': 'Spine2', 'spine.004': 'Neck', 'spine.006': 'Head'}
    body = [o for o in objs if o.name == 'LP'][0]
    for old, new in ren.items():
        arm.data.bones[old].name = new
    dom = dominant_bone(body)
    robe = mat_simple('judge_robe', (0.012, 0.012, 0.014), 0.55)
    robe.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.15
    skin = mat_simple('judge_skin', (0.62, 0.42, 0.32), 0.55)
    skin.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.15
    hair = mat_simple('judge_hair', (0.42, 0.42, 0.42), 0.6)
    collar = mat_simple('judge_collar', (0.8, 0.8, 0.78), 0.6)
    body.data.materials.clear()
    for m in (robe, skin, hair, collar): body.data.materials.append(m)
    M = body.matrix_world
    co = [M @ v.co for v in body.data.vertices]
    headv = np.array([co[i] for i, d in enumerate(dom) if d in ('Head', 'Jaw', 'spine.005')])
    hz0, hz1 = headv[:, 2].min(), headv[:, 2].max()
    hy0, hy1 = headv[:, 1].min(), headv[:, 1].max()
    print('HEAD z', hz0, hz1, 'y', hy0, hy1)
    for p in body.data.polygons:
        bones = [dom[v] for v in p.vertices]; b = max(set(bones), key=bones.count)
        c = M @ p.center; n = (M.to_3x3() @ p.normal).normalized()
        if b in ('Head', 'Jaw', 'Eyeball.L', 'Eyeball.R', 'spine.005'):
            t = (c.z - hz0) / (hz1 - hz0)
            front = -n.y
            if t > 0.78 or (t > 0.45 and front < 0.15) or (c.y > (hy0 + hy1) / 2 + 0.02 and t > 0.3):
                p.material_index = 2
            else:
                p.material_index = 1
        elif b in ('Neck',):
            p.material_index = 1
        elif b.startswith('hand'):
            p.material_index = 1
        else:
            p.material_index = 0
    for p in body.data.polygons: p.use_smooth = True
    for o in objs:
        if o.type == 'MESH' and o.name.startswith('Sphere'):
            for p in o.data.polygons: p.use_smooth = True
            for i, m in enumerate(o.data.materials):
                nm = m.name if m else ''
                col = (0.9, 0.9, 0.88) if 'White' in nm or o.name == 'Sphere.002' else (0.25, 0.15, 0.08) if 'Iris' in nm else (0.01, 0.01, 0.01)
                o.data.materials[i] = mat_simple('eye_' + nm, col, 0.2)
    root = wrap(objs, 'JUDGE')
    bpy.context.view_layer.update()
    mn, mx = bounds([body])
    root.scale = [1.80 / (mx.z - mn.z)] * 3
    bpy.context.view_layer.update()
    mn, mx = bounds([body]); root.location.z -= mn.z
    save(BUILD + '/judge.blend')

if __name__ == '__main__':
    which = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['idiot', 'cashier', 'judge']
    for w in which:
        if w in ('idiot', 'cashier', 'judge'): {'idiot': cool_man, 'cashier': girl, 'judge': judge}[w]()

def judge2():
    """new judge: Mr Man Walking in a black robe, grey hair/beard"""
    reset()
    objs = import_any(ASSETS + '/characters/mr_man_walking/scene.gltf')
    for o in list(objs):
        if o.name == 'Icosphere':
            bpy.data.objects.remove(o); objs.remove(o)
    robe = mat_simple('judge2_robe', (0.01, 0.01, 0.012), 0.55)
    robe.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.2
    for o in objs:
        if o.type != 'MESH' or not o.data.materials: continue
        n = o.data.materials[0].name
        if n.startswith('Topmat') or n.startswith('Bottommat') or n.startswith('Shoesmat'):
            o.data.materials[0] = robe
        if n.startswith(('Hairmat', 'Beardmat', 'Moustachemat')):
            m = o.data.materials[0].copy(); o.data.materials[0] = m
            nt = m.node_tree; b = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'][0]
            src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
            hs = nt.nodes.new('ShaderNodeHueSaturation')
            hs.inputs['Saturation'].default_value = 0.0; hs.inputs['Value'].default_value = 2.6
            if src: nt.links.new(src, hs.inputs['Color'])
            nt.links.new(hs.outputs['Color'], b.inputs['Base Color'])
    root = wrap(objs, 'JUDGE')
    bpy.context.view_layer.update()
    body = [o for o in objs if o.type == 'MESH']
    mn, mx = bounds(body)
    root.scale = [1.78 / (mx.z - mn.z)] * 3
    bpy.context.view_layer.update()
    mn, mx = bounds(body); root.location.z -= mn.z
    save(BUILD + '/judge2.blend')

if __name__ == '__main__' and 'judge2' in sys.argv:
    judge2()

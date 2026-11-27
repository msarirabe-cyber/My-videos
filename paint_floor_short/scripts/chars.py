"""The Fool (assets/characters/the_fool, CC BY 4.0) for the paint short: same natural look as
tv_short (skin, brown hair, brown eyes), re-clothed per face in an old olive t-shirt (short
sleeves -> skin arms) and light-grey sweatpants; shoes kept. Finger bones added (fingers.py).
The sweatpants material carries a blue wet-paint patch on the seat (PATCH_R value, keyed)."""
import os, sys, bpy, bmesh, math, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fool, fingers

PAINT = (0.004, 0.10, 0.85)
SHIRT = (0.16, 0.17, 0.075)       # faded olive
PANTS = (0.30, 0.30, 0.295)       # light grey
SEAT_REST = None


def _plain_cloth(name, color, src, noise=0.2, rough=0.9):
    """fabric: flat colour x knit noise, atlas normal map kept"""
    m = src.copy(); m.name = name; nt = m.node_tree; N, L = nt.nodes, nt.links
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    for inp in ('Base Color', 'Metallic', 'Roughness'):
        for l in list(b.inputs[inp].links): L.remove(l)
    b.inputs['Metallic'].default_value = 0.0; b.inputs['Roughness'].default_value = rough
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 420; nz.inputs['Detail'].default_value = 6
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = noise
    mx.inputs[6].default_value = (*color, 1); L.new(nz.outputs['Color'], mx.inputs[7])
    nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 6
    mx2 = N.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'OVERLAY'; mx2.inputs[0].default_value = 0.18
    L.new(mx.outputs[2], mx2.inputs[6]); L.new(nz2.outputs['Color'], mx2.inputs[7])
    L.new(mx2.outputs[2], b.inputs['Base Color'])
    if 'Sheen Weight' in b.inputs:
        b.inputs['Sheen Weight'].default_value = 0.3
    return m, b, mx2.outputs[2]


def _no_metal(m):
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for l in list(b.inputs['Metallic'].links): m.node_tree.links.remove(l)
    b.inputs['Metallic'].default_value = 0.0


def reclothe(lp, arm):
    mats = lp.data.materials
    src = mats[0]
    shirt, _, _ = _plain_cloth('Fool_tshirt', SHIRT, src, noise=0.25, rough=0.92)
    pants, pb, pbase = _plain_cloth('Fool_sweatpants', PANTS, src, noise=0.3, rough=0.95)
    armskin, ab, _ = _plain_cloth('Fool_armskin', (0.62, 0.36, 0.24), src, noise=0.08, rough=0.5)
    ab.inputs['Sheen Weight'].default_value = 0.0
    ab.inputs['Subsurface Weight'].default_value = 0.12; ab.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
    mats.append(shirt); mats.append(pants); mats.append(armskin)
    i_shirt, i_pants, i_skin = len(mats) - 3, len(mats) - 2, len(mats) - 1
    for m in mats:
        if m.name in ('Fool_skin', 'Fool_hair'): _no_metal(m)
    names = [g.name for g in lp.vertex_groups]
    mw = lp.matrix_world
    B = lambda n: arm.matrix_world @ arm.data.bones[n].head_local
    hem_z = B('Hips').z + 0.075
    bm = bmesh.new(); bm.from_mesh(lp.data); dl = bm.verts.layers.deform.verify()
    for f in bm.faces:
        if f.material_index == 1:
            acc = {}
            for v in f.verts:
                for g, w in v[dl].items(): acc[names[g]] = acc.get(names[g], 0) + w
            if acc and max(acc, key=acc.get).startswith(('forearm', 'upper_arm')):
                f.material_index = 0          # humanize marked the sleeves as skin (texture is the jacket) - redo below
            else:
                continue
        if f.material_index != 0: continue
        acc = {}
        for v in f.verts:
            for g, w in v[dl].items(): acc[names[g]] = acc.get(names[g], 0) + w
        if not acc: continue
        dom = max(acc, key=acc.get)
        p = mw @ f.calc_center_median()
        if dom.startswith(('foot', 'toe', 'heel')):
            continue                                            # shoes keep their texture
        if dom.startswith('forearm'):
            f.material_index = i_shirt; continue          # sleeves = same colour as the shirt
        if dom.startswith('upper_arm'):
            s = dom[-1]
            a, e = B('upper_arm.' + s), B('forearm.' + s)
            t = (p - a).dot(e - a) / (e - a).length_squared
            f.material_index = i_shirt; continue
        if dom.startswith(('thigh', 'shin')):
            f.material_index = i_pants; continue
        f.material_index = i_shirt if p.z > hem_z else i_pants
    bm.to_mesh(lp.data); bm.free()
    return pants, pb, pbase


def paint_patch(mesh, arm, mt, b, base_out):
    """blue glossy patch on the seat of the sweatpants. Rest positions stored as attribute 'rest'
    (mesh space); patch = ellipse around the seat centre on the back side, radius = material
    value node PATCH_R (keyed per frame; 1.0 = full patch), ragged edge."""
    me = mesh.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    a = me.attributes.get('rest') or me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', co)
    inv = mesh.matrix_world.inverted()
    hips = arm.matrix_world @ arm.data.bones['Hips'].head_local
    up = Vector((0, 0, 1)); back = Vector((0, 1, 0))           # rest pose faces -Y
    # seat surface: the back-most sweatpants vertex near the seat centre line
    mw = mesh.matrix_world
    pts = np.array([tuple(mw @ v.co) for v in me.vertices])
    sz = hips.z - 0.08
    near = pts[(np.abs(pts[:, 2] - sz) < 0.04) & (np.abs(pts[:, 0] - hips.x) < 0.06)]
    surf_y = near[:, 1].max()
    c = inv @ Vector((hips.x, surf_y - 0.10, sz))
    global SEAT_REST
    SEAT_REST = np.array([hips.x, surf_y, sz])
    R3 = inv.to_3x3()
    ax_u = R3 @ Vector((1, 0, 0)); ax_v = R3 @ up; ax_d = R3 @ back
    sc = ax_u.length; ax_u.normalize(); ax_v.normalize(); ax_d.normalize()
    nt = mt.node_tree; N, L = nt.nodes, nt.links
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
    d = N.new('ShaderNodeVectorMath'); d.operation = 'SUBTRACT'; L.new(at.outputs['Vector'], d.inputs[0]); d.inputs[1].default_value = c
    comps = []
    for ax, s in ((ax_u, 0.17), (ax_v, 0.15), (ax_d, 1.0)):
        dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; L.new(d.outputs[0], dp.inputs[0]); dp.inputs[1].default_value = ax
        m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; L.new(dp.outputs['Value'], m.inputs[0]); m.inputs[1].default_value = 1.0 / (s * sc)
        comps.append(m.outputs[0])
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(comps[0], cmb.inputs[0]); L.new(comps[1], cmb.inputs[1])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(cmb.outputs[0], ln.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4.0 / sc; nz.inputs['Detail'].default_value = 3
    L.new(at.outputs['Vector'], nz.inputs['Vector'])
    wob = N.new('ShaderNodeMath'); wob.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], wob.inputs[0])
    wob.inputs[1].default_value = 0.35; wob.inputs[2].default_value = -0.17
    d2 = N.new('ShaderNodeMath'); d2.operation = 'ADD'; L.new(ln.outputs['Value'], d2.inputs[0]); L.new(wob.outputs[0], d2.inputs[1])
    rv = N.new('ShaderNodeValue'); rv.name = 'PATCH_R'; rv.label = 'PATCH_R'; rv.outputs[0].default_value = 0.0
    ed = N.new('ShaderNodeMath'); ed.operation = 'SUBTRACT'; L.new(rv.outputs[0], ed.inputs[0]); L.new(d2.outputs[0], ed.inputs[1])
    k = N.new('ShaderNodeMapRange'); L.new(ed.outputs[0], k.inputs[0]); k.inputs[1].default_value = 0.0; k.inputs[2].default_value = 0.05
    bk = N.new('ShaderNodeMapRange'); L.new(comps[2], bk.inputs[0]); bk.inputs[1].default_value = 0.02; bk.inputs[2].default_value = 0.06
    fac = N.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'; L.new(k.outputs[0], fac.inputs[0]); L.new(bk.outputs[0], fac.inputs[1])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(fac.outputs[0], mx.inputs[0]); L.new(base_out, mx.inputs[6]); mx.inputs[7].default_value = (*PAINT, 1)
    L.new(mx.outputs[2], b.inputs['Base Color'])
    r = N.new('ShaderNodeMix'); r.data_type = 'FLOAT'; L.new(fac.outputs[0], r.inputs[0]); r.inputs[2].default_value = 0.95; r.inputs[3].default_value = 0.08
    L.new(r.outputs[0], b.inputs['Roughness'])
    L.new(fac.outputs[0], b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = 0.03
    sh = N.new('ShaderNodeMath'); sh.operation = 'SUBTRACT'; sh.inputs[0].default_value = 0.3; L.new(fac.outputs[0], sh.inputs[1])
    mxs = N.new('ShaderNodeMath'); mxs.operation = 'MAXIMUM'; L.new(sh.outputs[0], mxs.inputs[0]); mxs.inputs[1].default_value = 0.0
    if 'Sheen Weight' in b.inputs: L.new(mxs.outputs[0], b.inputs['Sheen Weight'])
    return rv


def the_fool(at=(0, 0), height=1.78):
    arm, _, meshes = fool.load(height=height, at=(at[0], at[1], 0), name='Fool')
    meshes = [o for o in meshes if o.type == 'MESH']
    fool.humanize(meshes, arm)
    lp = [o for o in meshes if o.name.startswith('LP')][0]
    pants, pb, pbase = reclothe(lp, arm)
    rv = paint_patch(lp, arm, pants, pb, pbase)
    fingers.add(arm, lp)
    return dict(arm=arm, meshes=meshes, lp=lp, patch=rv, pants=pants, seat_rest=SEAT_REST.copy())

"""Jake's tongue reaching up to touch the tip of his nose (shot 3: "touch your nose with your tongue").
The CC tongue's own shape keys (Tongue_Out / up / curl) only move it a few mm inside the mouth, so two shape keys are built here
on CC_Base_Tongue (a face shape, allowed by hand):
  OM_Out    - tongue straight out past the lips (stage 1, so the tip never passes through the upper lip on the way)
  OM_ToNose - from there it curls up in front of the upper lip and the tip touches the underside of the nose tip
Each vertex keeps its place in the tongue's cross-section (width, thickness) and slides along a new centre line (the tongue is
stretched evenly along its length). Built for the jaw at JAW_DEG (mouth open about 1.5 cm, lips around the tongue).
usage: om_tongue.build(arm, meshes) -> dict(jaw=deg); then key 'OM_Out' 0->1, then 'OM_Out' 1->0 with 'OM_ToNose' 0->1."""
import bpy, math
from mathutils import Vector, Euler, Matrix

JAW_DEG = 11.0
# centre-line points (y, z) in the head's rest space (Jake at the origin facing -Y, scaled to 1.78 m); measured from the body
# profile: lip line z~1.548, upper lip front y~-0.045, philtrum y~-0.043 at z 1.576, nose tip y~-0.064 at z 1.584-1.592.
# owner (Dec 15): the tongue came out under the mouth -> it now leaves through the middle of the open mouth (between the lips)
# and bends up in front of the upper lip, never dipping below the lower lip
PATH_OUT = [(0.050, 1.555), (0.000, 1.5525), (-0.036, 1.5510), (-0.052, 1.5510), (-0.068, 1.5520), (-0.084, 1.5535)]
PATH_NOSE = [(0.050, 1.555), (0.000, 1.5525), (-0.036, 1.5510), (-0.0485, 1.5515), (-0.0555, 1.5540), (-0.0592, 1.5595),
             (-0.0596, 1.5665), (-0.0588, 1.5745), (-0.0598, 1.5840)]

def _poly(path):
    P = [Vector((0, y, z)) for y, z in path]; L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    return P, L

def _at(P, L, s):
    s = max(0.0, min(L[-1], s))
    for i in range(len(P) - 1):
        if s <= L[i + 1] or i == len(P) - 2:
            t = (s - L[i]) / max(1e-9, L[i + 1] - L[i]); a, b = P[i], P[i + 1]
            tan = (b - a).normalized()
            # smooth the tangent across the corner
            if i + 2 < len(P) and t > 0.5: tan = (tan * (1.5 - t) + (P[i + 2] - b).normalized() * (t - 0.5)).normalized()
            if i > 0 and t < 0.5: tan = (tan * (0.5 + t) + (a - P[i - 1]).normalized() * (0.5 - t)).normalized()
            return a.lerp(b, t), tan
    return P[-1], (P[-1] - P[-2]).normalized()

def build(arm, meshes, x0=None):
    tong = next(o for o in meshes if o.name.startswith('CC_Base_Tongue'))
    me = tong.data
    if not me.shape_keys: tong.shape_key_add(name='Basis')
    for n in ('OM_Out', 'OM_ToNose'):
        if n in me.shape_keys.key_blocks: tong.shape_key_remove(me.shape_keys.key_blocks[n])
    Wt = tong.matrix_world; Wti = Wt.inverted()
    # jaw deform at JAW_DEG (the tongue bones are children of the jaw, and are never posed)
    # the tongue verts are weighted only to Tongue01/02, which are rigid children of the jaw: so the whole tongue moves by one
    # rigid matrix when the jaw opens. Measure it with the jaw posed, then undo it on the key targets.
    Wa = arm.matrix_world; jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'XYZ'
    keep = tuple(jb.rotation_euler); jb.rotation_euler = (0, 0, math.radians(JAW_DEG)); bpy.context.view_layer.update()
    t1 = arm.pose.bones['CC_Base_Tongue01']
    D = Wa @ (t1.matrix @ t1.bone.matrix_local.inverted()) @ Wa.inverted(); Di = D.inverted()
    jb.rotation_euler = keep; bpy.context.view_layer.update()
    base = [Wt @ v.co for v in me.shape_keys.key_blocks['Basis'].data]
    ox = sum(p.x for p in base) / len(base) if x0 is None else x0
    oy = Vector((0, 0, 0))
    # the model is placed so its rest head is at x~0; express the path relative to the tongue's own x centre and the scene
    yb = max(p.y for p in base); yf = min(p.y for p in base); L0 = yb - yf
    # original centre line height per y bin (thickness middle)
    bins = {}
    for p in base: bins.setdefault(round(p.y / 0.004), []).append(p.z)
    zc = {k: (min(v) + max(v)) / 2 for k, v in bins.items()}
    hwb = {}
    for p in base: k = round(p.y / 0.004); hwb[k] = max(hwb.get(k, 0.0), abs(p.x - ox))
    def zmid(y):
        k = round(y / 0.004); ks = sorted(zc, key=lambda q: abs(q - k)); return zc[ks[0]]
    def hw(y):
        k = round(y / 0.004); ks = sorted(hwb, key=lambda q: abs(q - k)); return max(1e-4, hwb[ks[0]])
    for name, path in (('OM_Out', PATH_OUT), ('OM_ToNose', PATH_NOSE)):
        P, L = _poly(path); L1 = L[-1]
        kb = tong.shape_key_add(name=name, from_mix=False); kb.value = 0.0
        for i, p in enumerate(base):
            s = (yb - p.y) / L0 * L1
            c, t = _at(P, L, s)
            n = Vector((0, t.z, -t.y))          # cross-section 'up' (tongue top) turns with the centre line
            if n.z < 0 and t.y < 0: n = -n
            u = s / L1                              # 0 at the back, 1 at the tip: the stretched tongue gets narrower and thinner
            # a stretched tongue is narrower and thinner (owner: the old one read as a fat pink blob)
            sw = 1.0 - (0.46 if name == 'OM_ToNose' else 0.30) * u; st = 1.0 - 0.42 * u
            dz = p.z - zmid(p.y); xr = (p.x - ox) / hw(p.y)
            groove = 0.0011 * math.exp(-(xr / 0.28) ** 2) * u ** 0.5          # the middle line down the tongue
            dz = dz - math.copysign(groove, dz) if abs(dz) > groove else dz * 0.3
            w = c + n * (dz * st) + Vector(((p.x - ox) * sw + ox, 0, 0))
            w = Di @ w                              # undo the jaw so it lands right when the jaw is at JAW_DEG
            kb.data[i].co = Wti @ w
    tongue_material(tong)
    print('TONGUE keys built: length', round(L0, 4), '->', round(_poly(PATH_OUT)[1][-1], 4), '/', round(_poly(PATH_NOSE)[1][-1], 4))
    return dict(jaw=JAW_DEG, tongue=tong)


def tongue_material(tong):
    """wet, red-pink tongue (not the skin's pink): darker red underside, glossy, a little subsurface, fine bumps"""
    m = bpy.data.materials.new('om_tongue'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 2.0
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.50, 0.12, 0.14, 1); cr.color_ramp.elements[1].color = (0.70, 0.24, 0.25, 1)
    L.new(nz.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.28
    if 'Subsurface Weight' in b.inputs: b.inputs['Subsurface Weight'].default_value = 0.25
    if 'Subsurface Radius' in b.inputs: b.inputs['Subsurface Radius'].default_value = (0.9, 0.25, 0.2)
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.35; b.inputs['Coat Roughness'].default_value = 0.12
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.0005
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    for sl in tong.material_slots: sl.material = m
    if not any(md.type == 'SUBSURF' for md in tong.modifiers):
        sd = tong.modifiers.new('smooth', 'SUBSURF'); sd.levels = 1; sd.render_levels = 2
    for pg in tong.data.polygons: pg.use_smooth = True

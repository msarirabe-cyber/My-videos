"""FROST / ICE on the raw turkey (turkey_short beat 3, "frozen" 6.58 s).

apply_frost(turkey, amount=1.0)
    - swaps the turkey material for 'FrozenTurkey': raw skin under a white, rough,
      slightly translucent frost coat (subsurface + noise-driven roughness + bump +
      glinting crystal facets + tiny crystal displacement);
    - adds a Geometry-Nodes modifier 'FrostCrystals' that grows ~25k tiny hexagonal
      ice plates / needles on the skin (hoarfrost that sparkles);
    - puts small clear ice chunks in the cavity  ->  returns them;
    - adds the cold mist volume (cold_mist) -> a separate object parented to the bird.
cold_mist(turkey, strength=1.0)
    procedural volume (GN Volume Cube driven by distance to the bird + noise moving DOWN):
    a thin cold mist that clings to the skin and drifts down off it. No bake, follows the
    turkey wherever it is carried. Keep turkey scale 1.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Euler
import common as C
from gn import GN, add_modifier


# ------------------------------------------------------------------ material
def mat_frozen_turkey(amount=1.0):
    name = 'FrozenTurkey'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    import props as P
    skin_src = P.mat_raw_turkey()
    m = skin_src.copy(); m.name = name
    nt = m.node_tree; n = C.NT(nt)
    skin = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    tc = n.new('ShaderNodeTexCoord')
    geo = n.new('ShaderNodeNewGeometry')
    # coverage: frost nearly everywhere, thinner in creases, a few patches of skin show through
    patch = n.new('ShaderNodeTexNoise', inputs={'Scale': 14.0, 'Detail': 8.0, 'Roughness': 0.6})
    n.link(tc.outputs['Object'], patch.inputs['Vector'])
    up = n.new('ShaderNodeSeparateXYZ'); n.link(geo.outputs['Normal'], up.inputs[0])
    thickp = n.new('ShaderNodeMapRange', inputs={1: 0.47, 2: 0.66, 3: 0.0, 4: 1.0}, interpolation_type='SMOOTHSTEP')
    n.link(patch.outputs['Fac'], thickp.inputs[0])
    cov = n.math('MULTIPLY_ADD', thickp.outputs[0], 0.62, 0.4)
    cov = n.math('MULTIPLY_ADD', up.outputs['Z'], 0.12, cov)
    cov = n.math('MULTIPLY', cov, amount, clamp=True)
    # frost BSDF
    fr = n.new('ShaderNodeBsdfPrincipled')
    fr.inputs['Base Color'].default_value = (0.86, 0.9, 0.94, 1)
    fr.inputs['Subsurface Weight'].default_value = 0.35
    fr.inputs['Subsurface Radius'].default_value = (0.7, 0.85, 1.0)
    fr.inputs['Subsurface Scale'].default_value = 0.003
    fr.inputs['IOR'].default_value = 1.31
    fr.inputs['Specular IOR Level'].default_value = 0.6
    rn = n.new('ShaderNodeTexNoise', inputs={'Scale': 90.0, 'Detail': 4.0})
    n.link(tc.outputs['Object'], rn.inputs['Vector'])
    n.link(n.math('MULTIPLY_ADD', rn.outputs['Fac'], 0.55, 0.22), fr.inputs['Roughness'])
    # crystal relief: fine voronoi cells (ice grains) + noise
    vor = n.new('ShaderNodeTexVoronoi', inputs={'Scale': 700.0, 'Randomness': 1.0})
    n.link(tc.outputs['Object'], vor.inputs['Vector'])
    vor2 = n.new('ShaderNodeTexVoronoi', inputs={'Scale': 180.0}, feature='DISTANCE_TO_EDGE')
    n.link(tc.outputs['Object'], vor2.inputs['Vector'])
    h = n.math('MULTIPLY', vor.outputs['Distance'], 0.6)
    h = n.math('MULTIPLY_ADD', vor2.outputs['Distance'], 1.2, h)
    h = n.math('MULTIPLY_ADD', rn.outputs['Fac'], 0.8, h)
    # glinting facets: random per-cell normal tilt
    tilt = n.vmath('MULTIPLY_ADD', vor.outputs['Color'], (2, 2, 2), c=(-1, -1, -1))
    nrm = n.vmath('NORMALIZE', n.vmath('MULTIPLY_ADD', tilt, (0.45, 0.45, 0.45), c=geo.outputs['Normal']))
    bp = n.new('ShaderNodeBump', inputs={'Strength': 0.6, 'Distance': 0.0006})
    n.link(h, bp.inputs['Height']); n.link(nrm, bp.inputs['Normal'])
    n.link(bp.outputs['Normal'], fr.inputs['Normal'])
    mx = n.new('ShaderNodeMixShader')
    n.link(cov, mx.inputs[0]); n.link(skin.outputs[0], mx.inputs[1]); n.link(fr.outputs[0], mx.inputs[2])
    n.link(mx.outputs[0], out.inputs['Surface'])
    # tiny crystal displacement (real geometry, ~0.6 mm) where frost is thick
    dp = n.new('ShaderNodeDisplacement', inputs={'Scale': 0.0006, 'Midlevel': 0.3})
    n.link(n.math('MULTIPLY', h, cov), dp.inputs['Height'])
    n.link(dp.outputs[0], out.inputs['Displacement'])
    m.displacement_method = 'BOTH'
    m['frost_amount'] = amount
    return m


def mat_ice(name='ClearIce'):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, bs = C.new_mat(name)
    bs.inputs['Base Color'].default_value = (0.92, 0.96, 1.0, 1)
    bs.inputs['Transmission Weight'].default_value = 1.0
    bs.inputs['IOR'].default_value = 1.31
    tc = n.new('ShaderNodeTexCoord')
    no = n.new('ShaderNodeTexNoise', inputs={'Scale': 120.0, 'Detail': 6.0})
    n.link(tc.outputs['Object'], no.inputs['Vector'])
    n.link(n.math('MULTIPLY_ADD', no.outputs['Fac'], 0.25, -0.03, ), bs.inputs['Roughness'])
    bp = n.new('ShaderNodeBump', inputs={'Strength': 0.25, 'Distance': 0.0004})
    n.link(no.outputs['Fac'], bp.inputs['Height']); n.link(bp.outputs['Normal'], bs.inputs['Normal'])
    # cloudy trapped air inside the ice
    vol = n.new('ShaderNodeVolumeScatter', inputs={'Density': 25.0, 'Anisotropy': 0.3})
    vol.inputs['Color'].default_value = (0.95, 0.97, 1.0, 1)
    n.link(vol.outputs[0], m.node_tree.nodes['Material Output'].inputs['Volume'])
    C.shadow_pass(m)
    return m


def mat_crystal(name='FrostCrystal'):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, bs = C.new_mat(name)
    bs.inputs['Base Color'].default_value = (0.93, 0.96, 1.0, 1)
    bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['IOR'].default_value = 1.31
    bs.inputs['Specular IOR Level'].default_value = 0.8
    return m


# ------------------------------------------------------------------ crystals (GN)
def frost_crystals_tree(density=160000.0):
    g = GN('FrostCrystals')
    g.socket('Geometry', 'NodeSocketGeometry')
    g.socket('Density', 'NodeSocketFloat', default=density)
    g.socket('Size', 'NodeSocketFloat', default=1.0)
    g.socket('Geometry', 'NodeSocketGeometry', io='OUTPUT')
    geo = g.i('Geometry')
    dist = g.n('GeometryNodeDistributePointsOnFaces', distribute_method='RANDOM',
               inputs={'Mesh': geo, 'Density': g.i('Density'), 'Seed': 7})
    # crystal = flat hexagonal plate
    plate = g.n('GeometryNodeMeshCylinder', inputs={'Vertices': 6, 'Radius': 1.0, 'Depth': 0.12},
                fill_type='NGON')
    needle = g.n('GeometryNodeMeshCone', inputs={'Vertices': 5, 'Radius Top': 0.0, 'Radius Bottom': 0.18,
                                                 'Depth': 2.2}, fill_type='NGON')
    ng = g.n('GeometryNodeTransform', inputs={'Geometry': needle.outputs['Mesh'], 'Translation': (0, 0, 1.0)})
    inst_set = g.n('GeometryNodeGeometryToInstance')
    g.link(plate.outputs['Mesh'], inst_set.inputs[0]); g.link(ng.outputs[0], inst_set.inputs[0])
    # orientation: mostly along the surface normal, randomly tipped
    align = g.n('FunctionNodeAlignEulerToVector', axis='Z')
    nrm_tilt = g.vmath('ADD', dist.outputs['Normal'], g.rand((-0.9, -0.9, -0.9), (0.9, 0.9, 0.9), 3, 'FLOAT_VECTOR'))
    g.link(nrm_tilt, align.inputs['Vector'])
    rot = g.vmath('ADD', align.outputs[0], g.comb(0, 0, g.rand(0, 6.28, 5)))
    s = g.math('MULTIPLY', g.rand(0.0005, 0.0018, 11), g.i('Size'))
    s = g.math('MULTIPLY', s, g.math('POWER', g.rand(0.2, 1.0, 13), 2.0))
    inst = g.n('GeometryNodeInstanceOnPoints', inputs={'Points': dist.outputs['Points'],
                                                       'Instance': inst_set.outputs[0],
                                                       'Pick Instance': True,
                                                       'Instance Index': g.n('FunctionNodeRandomValue',
                                                                             data_type='INT',
                                                                             inputs={4: 0, 5: 1,
                                                                                     'Seed': 17}).outputs[2],
                                                       'Rotation': rot, 'Scale': s})
    mat = g.n('GeometryNodeSetMaterial', inputs={'Geometry': inst.outputs[0], 'Material': mat_crystal()})
    j = g.n('GeometryNodeJoinGeometry')
    g.link(geo, j.inputs[0]); g.link(mat.outputs[0], j.inputs[0])
    g.o('Geometry', j.outputs[0])
    return g.tree


# ------------------------------------------------------------------ ice chunks
def cavity_ice(turkey, count=7, seed=4):
    """Small clear ice chunks frozen in the cavity opening. Returns list of objects (parented)."""
    rnd = random.Random(seed)
    cav = Vector(turkey['cavity_local'])
    out = []
    ice = mat_ice()
    spots = [(0.028, 0.0, -0.022), (0.02, 0.018, -0.016), (0.02, -0.017, -0.017), (0.006, 0.006, -0.026),
             (0.035, -0.006, -0.012), (0.012, -0.02, -0.004), (0.012, 0.021, -0.006), (0.03, 0.012, 0.005)]
    for i in range(count):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:   # irregular broken-ice chunk
            v.co *= 1.0 + rnd.uniform(-0.22, 0.22)
        bmesh.ops.scale(bm, vec=(rnd.uniform(0.9, 1.4), rnd.uniform(0.8, 1.2), rnd.uniform(0.6, 0.9)), verts=bm.verts)
        me = bpy.data.meshes.new('IceChunk'); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f'IceChunk_{i}', me); bpy.context.scene.collection.objects.link(ob)
        r = rnd.uniform(0.008, 0.014)
        ob.scale = (r, r, r)
        ob.location = cav + Vector(spots[i % len(spots)]) - Vector((0, 0, 0)) + Vector((-0.004, 0, 0))
        ob.rotation_euler = Euler((rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6)))
        sub = ob.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
        C.bevel(ob, 0.08, 2, 20)
        C.smooth(ob, 30)
        ob.data.materials.append(ice)
        ob.parent = turkey
        out.append(ob)
    return out


# ------------------------------------------------------------------ cold mist (volume)
def mat_mist(strength=1.0):
    m = bpy.data.materials.new('ColdMist'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); n = C.NT(nt)
    attr = n.new('ShaderNodeAttribute', attribute_name='density')
    pv = n.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.9, 0.95, 1.0, 1)
    pv.inputs['Anisotropy'].default_value = 0.35
    n.link(n.math('MULTIPLY', attr.outputs['Fac'], 350.0 * strength), pv.inputs['Density'])
    out = n.new('ShaderNodeOutputMaterial')
    n.link(pv.outputs[0], out.inputs['Volume'])
    return m


def cold_mist_tree(res=0.003):
    g = GN('ColdMist')
    g.socket('Geometry', 'NodeSocketGeometry')
    g.socket('Turkey', 'NodeSocketObject')
    g.socket('Strength', 'NodeSocketFloat', default=1.0)
    g.socket('Geometry', 'NodeSocketGeometry', io='OUTPUT')
    info = g.n('GeometryNodeObjectInfo', transform_space='RELATIVE', inputs={'Object': g.i('Turkey')})
    bb = g.n('GeometryNodeBoundBox', inputs={'Geometry': info.outputs['Geometry']})
    lo = g.vmath('ADD', bb.outputs['Min'], (-0.05, -0.05, -0.13))
    hi = g.vmath('ADD', bb.outputs['Max'], (0.05, 0.05, 0.03))
    size = g.vmath('SUBTRACT', hi, lo)
    sx, sy, sz = g.sep(size)
    rx = g.n('FunctionNodeFloatToInt', inputs={0: g.math('DIVIDE', sx, res)}).outputs[0]
    ry = g.n('FunctionNodeFloatToInt', inputs={0: g.math('DIVIDE', sy, res)}).outputs[0]
    rz = g.n('FunctionNodeFloatToInt', inputs={0: g.math('DIVIDE', sz, res)}).outputs[0]
    t = g.time()
    p = g.pos()
    prox = g.n('GeometryNodeProximity', target_element='FACES',
               inputs={'Target': info.outputs['Geometry'], 'Source Position': p})
    d = prox.outputs['Distance']
    dv = g.vmath('SUBTRACT', p, prox.outputs['Position'])
    below = g.math('DIVIDE', g.math('MULTIPLY', g.sep(dv)[2], -1.0), g.math('ADD', d, 0.0005))
    below = g.math('MAXIMUM', below, 0.0)                      # 1 = straight under the skin
    reach = g.math('MULTIPLY_ADD', g.math('POWER', below, 1.5), 0.1, 0.012)
    fall = g.math('SUBTRACT', 1.0, g.math('DIVIDE', d, reach), clamp=True)
    fall = g.math('POWER', fall, 1.6)
    # wisps that travel DOWN: noise sampled at (p + (0,0,v*t)) with slow evolution
    drift = g.vmath('ADD', p, g.comb(0, 0, g.math('MULTIPLY', t, 0.045)))
    stretch = g.vmath('MULTIPLY', drift, (1.0, 1.0, 0.45))
    nz = g.noise(stretch, 16.0, w=g.math('MULTIPLY', t, 0.3), detail=5.0, rough=0.62)
    wisp = g.maprange(nz, 0.5, 0.72, 0.0, 1.0, interp='SMOOTHSTEP')
    dens = g.math('MULTIPLY', g.math('MULTIPLY', fall, wisp), g.i('Strength'))
    vc = g.n('GeometryNodeVolumeCube', inputs={'Density': dens, 'Background': 0.0, 'Min': lo, 'Max': hi,
                                               'Resolution X': rx, 'Resolution Y': ry, 'Resolution Z': rz})
    sm = g.n('GeometryNodeSetMaterial', inputs={'Geometry': vc.outputs[0], 'Material': mat_mist()})
    g.o('Geometry', sm.outputs[0])
    return g.tree


def cold_mist(turkey, strength=1.0, res=0.004):
    me = bpy.data.meshes.new('ColdMist')
    ob = bpy.data.objects.new('ColdMist', me); bpy.context.scene.collection.objects.link(ob)
    ob.parent = turkey
    add_modifier(ob, cold_mist_tree(res), Turkey=turkey, Strength=strength)
    ob.visible_shadow = False
    return ob


def apply_frost(turkey, amount=1.0, crystals=True, mist=True, ice=True):
    turkey.data.materials.clear()
    turkey.data.materials.append(mat_frozen_turkey(amount))
    out = {'turkey': turkey}
    if crystals:
        add_modifier(turkey, frost_crystals_tree())
    if ice:
        out['ice'] = cavity_ice(turkey)
    if mist:
        out['mist'] = cold_mist(turkey)
    turkey['frost'] = True
    return out

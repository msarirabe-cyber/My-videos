"""jump_short set builders. Two scenes:
 STREET - city street (assets/buildings/elbolillo_buildings + low_road, CC BY) in daylight, a crowd of Cool Man copies (CC BY)
          all doing the same CMU vertical-jump mocap
 SPACE  - Earth (built in code: procedural oceans/continents/clouds/atmosphere), a grid of glowing atoms (built in code),
          a giant seesaw (built in code) with a pile of tiny people on one end
Units: metres, Z up."""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.dirname(HERE); REPO = os.path.dirname(VID)
sys.path.insert(0, f'{REPO}/mocap'); sys.path.insert(0, f'{REPO}/mocap/examples')
import mocap, scene_utils as su
A = f'{REPO}/assets'
HERO = Vector((20.0, 6.0, 0.0))            # hero's feet; open street band y -4..16 runs along X
JUMP_SRC = 'jump_vertical'

def bbox(objs):
    ps = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])

def mat(name, col, rough=0.6, emit=0.0, ecol=None, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*(ecol or col), 1); b.inputs['Emission Strength'].default_value = emit
    return m

def link(o, sc): sc.collection.objects.link(o); return o

# ------------------------------------------------------------------ STREET
def street(sc):
    objs = []
    for p in (f'{A}/buildings/elbolillo_buildings/Buildings.usdz', f'{A}/buildings/low_road/Low_road.usdz'):
        before = set(bpy.data.objects); bpy.ops.wm.usd_import(filepath=p, scale=0.1)
        objs += [o for o in bpy.data.objects if o not in before]
    # shop signs carry real-looking words: no text on screen -> plain colour on any sign material
    # the shop textures carry painted sign words (FURNITURE, HAIR SALON, ...): no text on screen -> repaint the sign band
    # (lower ~48% of each shop texture) as plain colour panels, and blur the window part so poster text can't be read
    from PIL import Image as _I, ImageFilter as _F
    done = set()
    for o in objs:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.name.startswith('Shops') or not m.use_nodes: continue
            for tx in [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name not in done]:
                im = tx.image; done.add(im.name); w, h = im.size
                px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); a_ = px.reshape(h, w, 4)   # row 0 = bottom
                pil = _I.fromarray((np.clip(a_[::-1, :, :3], 0, 1) * 255).astype(np.uint8))                    # top-down
                top = pil.crop((0, 0, w, int(h * 0.52))).filter(_F.GaussianBlur(w / 64)); out = pil.copy(); out.paste(top, (0, 0))
                band = np.asarray(pil.crop((0, int(h * 0.52), w, h)), np.float32)
                for k in range(4):                    # four flat panels, each the band's own average colour there
                    x0, x1 = k * w // 4, (k + 1) * w // 4; col = band[:, x0:x1].reshape(-1, 3).mean(0)
                    band[:, x0:x1] = col * 0.85 + band[:, x0:x1].mean(axis=(0, 1)) * 0.15
                out.paste(_I.fromarray(band.astype(np.uint8)).filter(_F.GaussianBlur(w / 128)), (0, int(h * 0.52)))
                b_ = np.asarray(out, np.float32)[::-1] / 255; a_[:, :, :3] = b_; im.pixels.foreach_set(a_.ravel()); im.update()
    me = bpy.data.meshes.new('ground'); me.from_pydata([(-400, -400, -0.02), (400, -400, -0.02), (400, 400, -0.02), (-400, 400, -0.02)], [], [(0, 1, 2, 3)])
    g = link(bpy.data.objects.new('GROUND', me), sc); g.data.materials.append(mat('asphalt', (0.12, 0.12, 0.13), 0.9))
    w = bpy.data.worlds.new('DAY'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = 0.75; sky.sun_rotation = 2.3; sky.altitude = 50; sky.air_density = 1.0; sky.dust_density = 0.6
    nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.35
    sun = link(bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')), sc); sun.data.energy = 4.0; sun.rotation_euler = (0.75, 0.15, 2.3); sun.data.angle = 0.02
    rim = link(bpy.data.objects.new('RIM', bpy.data.lights.new('RIM', 'AREA')), sc); rim.data.energy = 900; rim.data.size = 4
    rim.location = HERO + Vector((-3, 6, 4)); rim.rotation_euler = (HERO + Vector((0, 0, 1.2)) - rim.location).to_track_quat('-Z', 'Y').to_euler()
    return objs

OUTFITS = [(0.10, 0.20, 0.55), (0.55, 0.12, 0.10), (0.18, 0.40, 0.20), (0.75, 0.62, 0.20), (0.35, 0.35, 0.38), (0.45, 0.25, 0.55), (0.85, 0.85, 0.85), (0.20, 0.55, 0.65)]
def man(sc, at, heading, outfit=None, name='MAN', start_frame=1, seq_fn=None):
    """Cool Man with the jump mocap applied (seq_fn builds the mocap.Sequence)."""
    root, arm, meshes = su.import_character(f'{A}/characters/cool_man/scene.gltf', 1.78, at=(at.x, at.y, 0))
    root.name = name
    seq = seq_fn() if seq_fn else default_seq()
    res = mocap.apply(arm, seq, start_frame=start_frame, at=(at.x, at.y), heading=heading)
    upright(arm)
    if outfit is not None:
        for o in meshes:
            for s in o.material_slots:
                m = s.material
                if m and 'Outfit_Top' in m.name:
                    m2 = m.copy(); s.link = 'OBJECT'; s.material = m2; tint(m2, outfit)
                if m and 'Outfit_Bottom' in m.name and outfit != OUTFITS[0]:
                    m2 = m.copy(); s.link = 'OBJECT'; s.material = m2; tint(m2, tuple(c * 0.5 for c in outfit[::-1]))
    return root, arm, meshes, res

def tint(m, col):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; inp = b.inputs['Base Color']
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    mix.inputs[7].default_value = (*[min(1, c * 2.2) for c in col], 1)
    if inp.links:
        src = inp.links[0].from_socket; nt.links.new(src, mix.inputs[6])
        gray = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, gray.inputs[0]); nt.links.new(gray.outputs[0], mix.inputs[6])
    else: mix.inputs[6].default_value = (0.8, 0.8, 0.8, 1)
    nt.links.new(mix.outputs[2], inp)

def default_seq():
    seq = mocap.Sequence(fps=30); seq.add(JUMP_SRC); return seq

# ------------------------------------------------------------------ SPACE
def space_world(sc):
    w = bpy.data.worlds.new('SPACE'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); vn = nt.nodes.new('ShaderNodeTexVoronoi'); vn.inputs['Scale'].default_value = 420
    vn.feature = 'F1'; ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.035; ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.004, 1)
    nt.links.new(tc.outputs['Generated'], vn.inputs['Vector']); nt.links.new(vn.outputs['Distance'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0

def earth(sc, R=6.0, loc=(0, 0, 0)):
    me = bpy.data.meshes.new('earth'); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=96, v_segments=48, radius=R); b.to_mesh(me); b.free()
    for p in me.polygons: p.use_smooth = True
    e = link(bpy.data.objects.new('EARTH', me), sc); e.location = loc
    m = bpy.data.materials.new('earth'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); nv = nt.nodes.new('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'; nt.links.new(tc.outputs['Object'], nv.inputs[0])
    land = nt.nodes.new('ShaderNodeTexNoise'); land.inputs['Scale'].default_value = 0.9; land.inputs['Detail'].default_value = 7; land.inputs['Roughness'].default_value = 0.55
    nt.links.new(nv.outputs[0], land.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); E = r.color_ramp.elements
    E[0].position = 0.50; E[0].color = (0.01, 0.05, 0.22, 1); E[1].position = 0.515; E[1].color = (0.13, 0.30, 0.08, 1)
    e2 = E.new(0.505); e2.color = (0.03, 0.18, 0.38, 1); e3 = E.new(0.60); e3.color = (0.42, 0.36, 0.20, 1); e4 = E.new(0.70); e4.color = (0.55, 0.50, 0.42, 1)
    nt.links.new(land.outputs['Fac'], r.inputs[0])
    sea = nt.nodes.new('ShaderNodeMath'); sea.operation = 'LESS_THAN'; sea.inputs[1].default_value = 0.505; nt.links.new(land.outputs['Fac'], sea.inputs[0])
    rough = nt.nodes.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = 0.85; rough.inputs['To Max'].default_value = 0.25
    nt.links.new(sea.outputs[0], rough.inputs['Value']); nt.links.new(rough.outputs[0], bs.inputs['Roughness'])
    cl = nt.nodes.new('ShaderNodeTexNoise'); cl.inputs['Scale'].default_value = 2.4; cl.inputs['Detail'].default_value = 6; cl.inputs['Distortion'].default_value = 0.8
    nt.links.new(nv.outputs[0], cl.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.56; cr.color_ramp.elements[0].color = (0, 0, 0, 1); cr.color_ramp.elements[1].position = 0.72
    nt.links.new(cl.outputs['Fac'], cr.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(cr.outputs[0], mix.inputs['Factor']); nt.links.new(r.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (0.95, 0.95, 0.97, 1); nt.links.new(mix.outputs[2], bs.inputs['Base Color'])
    e.data.materials.append(m)
    # atmosphere: slightly bigger shell, blue fresnel glow, transparent
    am = bpy.data.meshes.new('atmo'); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=96, v_segments=48, radius=R * 1.035); b.to_mesh(am); b.free()
    for p in am.polygons: p.use_smooth = True
    at = link(bpy.data.objects.new('ATMO', am), sc); at.parent = e
    ma = bpy.data.materials.new('atmo'); ma.use_nodes = True; nt = ma.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    out = nt.nodes['Material Output']; fr = nt.nodes.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = 0.35
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.25, 0.55, 1.0, 1); em.inputs['Strength'].default_value = 2.5
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.5; nt.links.new(fr.outputs['Facing'], pw.inputs[0])
    nt.links.new(pw.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    ma.surface_render_method = 'BLENDED'
    at.data.materials.append(ma)
    return e

def space_lights(sc):
    sun = link(bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')), sc); sun.data.energy = 4.5; sun.rotation_euler = (0.2, -1.1, 0.4)
    fill = link(bpy.data.objects.new('FILL', bpy.data.lights.new('FILL', 'SUN')), sc); fill.data.energy = 0.25; fill.data.color = (0.5, 0.6, 1.0); fill.rotation_euler = (0.3, 1.2, -2.5)
    return sun

ATOM_C = Vector((0, 0, -200))      # the atom grid lives "inside" the Earth's surface, far below everything else in SPACE
def _sphere(bm, c, r, seg=12):
    g = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bmesh.ops.translate(bm, verts=g['verts'], vec=Vector(c)); return g['verts']
def _torus(R, r, n=64, m=8):
    vs, fs = [], []
    for a in range(n):
        ca, sa = math.cos(2 * math.pi * a / n), math.sin(2 * math.pi * a / n)
        for b in range(m):
            cb, sb = math.cos(2 * math.pi * b / m), math.sin(2 * math.pi * b / m)
            vs.append(((R + r * cb) * ca, (R + r * cb) * sa, r * sb))
    for a in range(n):
        for b in range(m):
            fs.append((a * m + b, ((a + 1) % n) * m + b, ((a + 1) % n) * m + (b + 1) % m, a * m + (b + 1) % m))
    return vs, fs

def _atom_model(sc):
    """the owner's atom model (assets/props/atom, "atom" by rosaliarenda, CC BY 4.0): nucleus sphere, 3 orbit rings, electron
    sphere -> three meshes (modifiers + transforms applied), ring planes and radii for the electron orbits"""
    with bpy.data.libraries.load(f'{A}/props/atom/atom.blend') as (src, dst): dst.objects = [n for n in src.objects if n.startswith(('Sphere', 'BezierCircle'))]
    tmp = [o for o in dst.objects]
    for o in tmp: sc.collection.objects.link(o)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    def baked(names):
        bm = bmesh.new()
        for o in tmp:
            if o.name.split('.')[0] + ('.' + o.name.split('.')[1] if '.' in o.name else '') in names or o.name in names:
                me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(o.matrix_world); bm.from_mesh(me); bpy.data.meshes.remove(me)
        me = bpy.data.meshes.new('atom_' + names[0]); bm.to_mesh(me); bm.free()
        for p_ in me.polygons: p_.use_smooth = True
        return me
    nuc = baked(['Sphere']); rings = baked(['BezierCircle.001', 'BezierCircle.002', 'BezierCircle.003'])
    el = baked(['Sphere.002']); el.transform(Matrix.Translation(-tmp[[o.name for o in tmp].index('Sphere.002')].location))
    orbits = []
    for o in tmp:
        if o.name.startswith('BezierCircle'):
            orbits.append((o.matrix_world.to_3x3().normalized(), max(o.dimensions.x, o.dimensions.y) / 2))
    for o in tmp: bpy.data.objects.remove(o)
    return nuc, rings, el, orbits

def atoms(sc, n=5, step=1.35, f0=100, f1=172, fps=24):
    """owner: "make atom look more like atoms" -> their atom model (nucleus, three orbit rings, electrons racing round
    each ring), a thinned grid (5x5, two layers). Modified: scaled down, glowing materials for space, electrons animated."""
    import random as _r
    rng = _r.Random(11)
    nm, rm, em, orbits = _atom_model(sc)
    S = 0.34 / max(r for _, r in orbits)                 # ring radius 0.34 m in the grid
    for me in (nm, rm, em): me.transform(Matrix.Scale(S, 4))
    nm.materials.append(mat('atom_nucleus', (0.0, 0.246, 0.8), 0.35, emit=0.5, ecol=(0.0, 0.25, 1.0)))
    rm.materials.append(mat('atom_orbit', (0.8, 0.8, 0.8), 0.3, emit=2.2, ecol=(0.75, 0.88, 1.0)))
    em.materials.append(mat('atom_electron', (0.0, 0.3, 0.9), 0.2, emit=4.0, ecol=(0.3, 0.6, 1.0)))
    grid = bpy.data.objects.new('ATOMS', None); link(grid, sc); grid.location = ATOM_C
    for i in range(-n // 2 + 1, n // 2 + 1):
        for j in range(-n // 2 + 1, n // 2 + 1):
            for k in range(0, 2):
                at = bpy.data.objects.new(f'atom_{i}_{j}_{k}', None); link(at, sc); at.parent = grid
                at.location = (i * step, j * step, -k * step)
                at.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
                nu = link(bpy.data.objects.new(f'nuc_{i}_{j}_{k}', nm), sc); nu.parent = at
                orb = link(bpy.data.objects.new(f'orb_{i}_{j}_{k}', rm), sc); orb.parent = at
                for t, (T, r) in enumerate(orbits):
                    piv = bpy.data.objects.new(f'ep_{i}_{j}_{k}_{t}', None); link(piv, sc); piv.parent = at
                    piv.rotation_mode = 'QUATERNION'
                    e = link(bpy.data.objects.new(f'el_{i}_{j}_{k}_{t}', em), sc); e.parent = piv; e.location = (r * S, 0, 0)
                    # electron angle round its ring (ring plane = the model ring's local XY): one turn per ~1.1 s, random start
                    ph = rng.uniform(0, 6.28); spd = 2 * math.pi / (1.1 * fps) * rng.uniform(0.85, 1.15)
                    for fk in range(f0, f1 + 1):
                        piv.rotation_quaternion = (T.to_quaternion() @ Quaternion((0, 0, 1), ph + spd * (fk - f0)))
                        piv.keyframe_insert('rotation_quaternion', frame=fk)
    return grid

SEESAW_C = Vector((0, 60, 0))      # the seesaw floats in space, away from the Earth
def seesaw(sc, L=30.0):
    root = bpy.data.objects.new('SEESAW', None); link(root, sc); root.location = SEESAW_C
    piv = bpy.data.objects.new('PIVOT', None); link(piv, sc); piv.parent = root; piv.location = (0, 0, 3.0)
    wood = mat('plank', (0.45, 0.28, 0.14), 0.55); steel = mat('steel', (0.55, 0.57, 0.6), 0.35, metal=0.9)
    pm = bpy.data.meshes.new('plank'); b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0); b.to_mesh(pm); b.free()
    plank = link(bpy.data.objects.new('PLANK', pm), sc); plank.parent = piv; plank.scale = (L, 2.6, 0.5); plank.data.materials.append(wood)
    bv = plank.modifiers.new('bv', 'BEVEL'); bv.width = 0.08; bv.segments = 3
    tm = bpy.data.meshes.new('fulcrum'); tm.from_pydata([(-1.6, -1.0, 0), (1.6, -1.0, 0), (0, -1.0, 2.82), (-1.6, 1.0, 0), (1.6, 1.0, 0), (0, 1.0, 2.82)], [],
                                                       [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    fu = link(bpy.data.objects.new('FULCRUM', tm), sc); fu.parent = root; fu.data.materials.append(steel)
    bv = fu.modifiers.new('bv', 'BEVEL'); bv.width = 0.06; bv.segments = 2
    return root, piv, plank

def people_pile(sc, src_meshes, arm, plank, frame, n=240, end=-1, scale=0.5, seed=3):
    """a heap of tiny people on one end of the plank: static copies of one posed man (shared mesh data)"""
    bpy.context.scene.frame_set(frame); dg = bpy.context.evaluated_depsgraph_get()
    parts = []
    for o in src_meshes:
        oe = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(oe, depsgraph=dg)
        me.transform(o.matrix_world); parts.append(me)
    bm = bmesh.new()
    for me in parts: bm.from_mesh(me)
    one = bpy.data.meshes.new('tinyman'); bm.to_mesh(one); bm.free()
    for me in parts: one.materials.append(me.materials[0] if me.materials else None)
    lo = Vector([min(v.co[i] for v in one.vertices) for i in range(3)]); hi = Vector([max(v.co[i] for v in one.vertices) for i in range(3)])
    c = (lo + hi) / 2; one.transform(Matrix.Translation(Vector((-c.x, -c.y, -lo.z))))
    rng = random.Random(seed); heap = bpy.data.objects.new('PILE', None); link(heap, sc); heap.parent = plank.parent
    L = plank.scale.x; x0 = end * (L / 2 - 4.0)
    for i in range(n):
        r = 3.2 * math.sqrt(rng.random()); a = rng.random() * 6.283
        dx, dy = r * math.cos(a), r * math.sin(a) * 0.32
        h = max(0.0, 3.6 * (1 - (r / 3.4) ** 2)) * rng.random() ** 0.5
        o = link(bpy.data.objects.new(f'tiny{i}', one), sc); o.parent = heap
        o.location = (x0 + dx, dy, 0.25 + h); o.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.random() * 6.283)
        o.scale = (scale,) * 3
    return heap

def upright(arm, bones=('Spine', 'Neck', 'Head')):
    """owner rule: no sideways lean of spine/neck/head on any frame (forward/back bend stays).
    Mixamo bone axes: local Z = sideways lean -> zero it on every key."""
    from mathutils import Quaternion
    act = arm.animation_data.action
    for pb in arm.pose.bones:
        if not any(k in pb.name for k in bones) or 'End' in pb.name or pb.name.startswith('Ctrl'): continue
        dp = f'pose.bones["{pb.name}"].rotation_quaternion'
        fc = [act.fcurves.find(dp, index=i) for i in range(4)]
        if any(f is None for f in fc): continue
        for k in range(len(fc[0].keyframe_points)):
            q = Quaternion([f.keyframe_points[k].co[1] for f in fc]); e = q.to_euler('XZY'); e.z = 0.0; q2 = e.to_quaternion()
            for i, f in enumerate(fc): f.keyframe_points[k].co[1] = q2[i]
        for f in fc: f.update()

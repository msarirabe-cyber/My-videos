"""Real-size props for turkey_short (built in code, CLAUDE.md "no boxy stand-ins").

Every function returns its root object (other parts are parented to it) and stores
useful positions as custom properties / child empties. Origins:

  fryer_pot()      origin = centre of the pot's outer bottom (z=0 on the floor/stand).
                   props: inner_radius, outer_radius, height, rim_z (local).
  burner_stand()   origin = floor centre. props: pot_seat_z (where the pot bottom sits),
                   flame_z (top of burner head). child empty 'Burner_Inlet' (hose end).
  propane_tank()   origin = floor centre. child empty 'Tank_Valve_Outlet' (hose end).
  hose(a, b)       rubber hose + regulator between two world points.
  turkey(frost)    origin = centre of the bird's resting base (breast up, neck end = +X,
                   cavity/tail = -X). child empty 'Turkey_Cavity' (cavity opening centre).
                   ~0.38 x 0.28 x 0.19 m (a 6 kg bird).
  fryer_rack()     poultry rack: origin = centre of the rack's base plate bottom.
                   child empty 'Rack_Hook_Loop' (top loop the hook catches).
  lift_hook()      lifting rod: origin = the hook's catching point (put it on Rack_Hook_Loop).
                   child empties 'Hook_Grip_L' / 'Hook_Grip_R' = palm centres on the T-handle.
  smoke_alarm()    origin = top centre (the ceiling mounting face), body hangs down -Z.
                   child 'Alarm_LED' (emission keyable via alarm_blink()).
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler
import common as C


# =============================================================== materials
def mat_brushed_steel(name='BrushedSteel', tint=(0.78, 0.78, 0.80), rough=0.2):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, bs = C.new_mat(name)
    bs.inputs['Base Color'].default_value = (*tint, 1)
    bs.inputs['Metallic'].default_value = 1.0
    bs.inputs['Anisotropic'].default_value = 0.6
    tg = n.new('ShaderNodeTangent', direction_type='RADIAL', axis='Z')
    n.link(tg.outputs['Tangent'], bs.inputs['Tangent'])
    tc = n.new('ShaderNodeTexCoord')
    # circumferential brushing: pattern changes fast along Z, slowly around
    mp = n.new('ShaderNodeMapping', inputs={'Scale': (8, 8, 900)})
    n.link(tc.outputs['Object'], mp.inputs['Vector'])
    no = n.new('ShaderNodeTexNoise', inputs={'Scale': 3.0, 'Detail': 6.0, 'Roughness': 0.6})
    n.link(mp.outputs['Vector'], no.inputs['Vector'])
    # smudges / use marks
    sm = n.new('ShaderNodeTexNoise', inputs={'Scale': 6.0, 'Detail': 3.0})
    n.link(tc.outputs['Object'], sm.inputs['Vector'])
    r = n.math('MULTIPLY_ADD', no.outputs['Fac'], 0.12, rough - 0.06)
    r = n.math('MULTIPLY_ADD', sm.outputs['Fac'], 0.1, r)
    n.link(r, bs.inputs['Roughness'])
    bp = n.new('ShaderNodeBump', inputs={'Strength': 0.05, 'Distance': 0.0002})
    n.link(no.outputs['Fac'], bp.inputs['Height'])
    n.link(bp.outputs['Normal'], bs.inputs['Normal'])
    return m


def mat_paint(name, color, rough=0.45, metal=0.0, wear=0.15):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, bs = C.new_mat(name)
    tc = n.new('ShaderNodeTexCoord')
    no = n.new('ShaderNodeTexNoise', inputs={'Scale': 18.0, 'Detail': 8.0, 'Roughness': 0.65})
    n.link(tc.outputs['Object'], no.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (*color, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = tuple(c * (1 - wear) + 0.04 * wear for c in color) + (1,)
    n.link(no.outputs['Fac'], ramp.inputs['Fac'])
    n.link(ramp.outputs['Color'], bs.inputs['Base Color'])
    n.link(n.math('MULTIPLY_ADD', no.outputs['Fac'], 0.25, rough - 0.1), bs.inputs['Roughness'])
    bs.inputs['Metallic'].default_value = metal
    bp = n.new('ShaderNodeBump', inputs={'Strength': 0.08, 'Distance': 0.0005})
    n.link(no.outputs['Fac'], bp.inputs['Height']); n.link(bp.outputs['Normal'], bs.inputs['Normal'])
    return m


def mat_simple(name, color, rough=0.5, metal=0.0, **extra):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, bs = C.new_mat(name)
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    for k, v in extra.items():
        bs.inputs[k].default_value = v
    return m


def mat_cast_iron():
    if 'CastIron' in bpy.data.materials:
        return bpy.data.materials['CastIron']
    m, n, bs = C.new_mat('CastIron')
    tc = n.new('ShaderNodeTexCoord')
    no = n.new('ShaderNodeTexNoise', inputs={'Scale': 300.0, 'Detail': 4.0})
    n.link(tc.outputs['Object'], no.inputs['Vector'])
    rust = n.new('ShaderNodeTexNoise', inputs={'Scale': 25.0, 'Detail': 6.0})
    n.link(tc.outputs['Object'], rust.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[0].color = (0.035, 0.033, 0.032, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.12, 0.05, 0.025, 1)
    n.link(rust.outputs['Fac'], ramp.inputs['Fac']); n.link(ramp.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Metallic'].default_value = 0.5
    bs.inputs['Roughness'].default_value = 0.75
    bp = n.new('ShaderNodeBump', inputs={'Strength': 0.4, 'Distance': 0.0005})
    n.link(no.outputs['Fac'], bp.inputs['Height']); n.link(bp.outputs['Normal'], bs.inputs['Normal'])
    return m


def mat_rubber():
    return mat_paint('BlackRubber', (0.018, 0.018, 0.019), rough=0.6, wear=0.05)


def mat_brass():
    return mat_simple('Brass', (0.78, 0.6, 0.32), rough=0.28, metal=1.0)


def mat_blue_flame():
    """Emissive blue gas flame with transparent edges (no volume, renders fast)."""
    if 'BlueFlame' in bpy.data.materials:
        return bpy.data.materials['BlueFlame']
    m, n, bs = C.new_mat('BlueFlame')
    nt = m.node_tree; nt.nodes.remove(bs); out = nt.nodes['Material Output']
    m.blend_method = 'BLEND'
    tc = n.new('ShaderNodeTexCoord')
    sep = n.new('ShaderNodeSeparateXYZ'); n.link(tc.outputs['Generated'], sep.inputs[0])
    # Generated Z: 0 at flame base -> 1 at flame tip
    fl = n.new('ShaderNodeTexNoise', inputs={'Scale': 4.0, 'Detail': 2.0}, noise_dimensions='4D')
    n.link(tc.outputs['Object'], fl.inputs['Vector'])
    C.frame_driver(fl.inputs['W'], 'default_value', 'frame/6')
    h = n.math('ADD', sep.outputs['Z'], n.math('MULTIPLY', fl.outputs['Fac'], 0.35))
    ramp = n.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.15, 0.35, 1.0, 1)
    e[1].position = 0.75; e[1].color = (0.05, 0.12, 1.0, 1)
    e3 = e.new(0.95); e3.color = (1.0, 0.45, 0.12, 1)
    n.link(h, ramp.inputs['Fac'])
    em = n.new('ShaderNodeEmission', inputs={'Strength': 25.0})
    n.link(ramp.outputs['Color'], em.inputs['Color'])
    tr = n.new('ShaderNodeBsdfTransparent')
    # opacity: strong near base, fade at the tip; also fade at grazing (facing)
    lw = n.new('ShaderNodeLayerWeight', inputs={'Blend': 0.6})
    a = n.math('SUBTRACT', 1.0, n.math('POWER', h, 1.5), clamp=True)
    a = n.math('MULTIPLY', a, n.math('SUBTRACT', 1.0, lw.outputs['Facing'], clamp=True))
    a = n.math('MULTIPLY', a, 0.85, clamp=True)
    mx = n.new('ShaderNodeMixShader'); n.link(a, mx.inputs[0])
    n.link(tr.outputs[0], mx.inputs[1]); n.link(em.outputs[0], mx.inputs[2])
    n.link(mx.outputs[0], out.inputs['Surface'])
    return m


# =============================================================== turkey fryer pot
POT_R = 0.172      # outer radius (34.4 cm across)
POT_H = 0.39       # height  -> ~34 L brim-full, the usual "30 qt" fryer pot
POT_T = 0.0016     # wall


def fryer_pot(name='FryerPot', segments=128):
    R, H, T = POT_R, POT_H, POT_T
    prof = [(0.0, 0.0), (R - 0.02, 0.0)]
    prof += C.rounded_profile_circle(R - 0.012, 0.012, 0.012, -math.pi / 2, 0, 6)[1:]
    prof += [(R, H * 0.5), (R, H - 0.008)]
    # rolled bead rim (wire-rolled lip, 7 mm)
    prof += C.rounded_profile_circle(R + 0.0005, H - 0.0035, 0.0036, -math.pi * 0.45, math.pi * 1.0, 10)[1:]
    prof += [(R - T, H - 0.006), (R - T, H * 0.5), (R - T, 0.012)]
    prof += C.rounded_profile_circle(R - 0.012, 0.012, 0.012 - T, 0, -math.pi / 2, 6)[1:]
    prof += [(0.0, T)]
    pot = C.lathe(name, prof, segments)
    steel = mat_brushed_steel()
    pot.data.materials.append(steel)
    # two loop handles riveted to the wall, just below the rim (on +X / -X)
    parts = []
    for s in (1, -1):
        zh = H - 0.075
        pts = [(s * (R + 0.002), -0.045, zh - 0.012), (s * (R + 0.022), -0.04, zh + 0.004),
               (s * (R + 0.036), 0.0, zh + 0.010), (s * (R + 0.022), 0.04, zh + 0.004),
               (s * (R + 0.002), 0.045, zh - 0.012)]
        hd = C.tube_curve(f'{name}_Handle', pts, 0.0048, mat=steel)
        parts.append(C.to_mesh(hd))
        for y in (-0.045, 0.045):
            # rivet plate (rounded pad) + rivet heads
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=12,
                                                 location=(s * (R + 0.0005), y, zh - 0.012))
            pad = bpy.context.active_object; pad.scale = (0.003, 0.014, 0.018)
            pad.data.materials.append(steel); C.smooth(pad, None); parts.append(pad)
            for dz in (-0.007, 0.007):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0032, segments=16, ring_count=8,
                                                     location=(-s * (R - T - 0.0003), y, zh - 0.012 + dz))
                rv = bpy.context.active_object; rv.scale = (0.5, 1, 1); rv.location.x = s * (R - T - 0.0002)
                rv.data.materials.append(steel); C.smooth(rv, None); parts.append(rv)
    for p in parts:
        bpy.context.view_layer.update(); C.parent_keep(p, pot)
    pot['inner_radius'] = R - T
    pot['outer_radius'] = R
    pot['height'] = H
    pot['rim_z'] = H
    pot['bottom_inner_z'] = T
    return pot


# =============================================================== burner stand
def burner_stand(name='BurnerStand', top_z=0.305):
    """Tripod turkey-fryer burner: welded steel ring, 3 splayed legs, cast-iron jet burner."""
    paint = mat_paint('StandBlackPaint', (0.025, 0.025, 0.026), rough=0.55, wear=0.35)
    iron = mat_cast_iron()
    root = C.empty(name, (0, 0, 0), size=0.1)
    parts = []
    ring_r = 0.19
    # top ring (flat bar bent into a ring) - torus with a squarish section via scale
    bpy.ops.mesh.primitive_torus_add(major_radius=ring_r, minor_radius=0.009, major_segments=96,
                                     minor_segments=12, location=(0, 0, top_z - 0.009))
    tr = bpy.context.active_object; tr.scale = (1, 1, 1.0); parts.append(tr)
    # three pot-support tabs pointing inward (pot bottom sits on these at top_z)
    legs_ang = [math.radians(a) for a in (90, 210, 330)]
    for a in legs_ang:
        bpy.ops.mesh.primitive_cube_add(size=1, location=((ring_r - 0.04) * math.cos(a + 0.5),
                                                          (ring_r - 0.04) * math.sin(a + 0.5), top_z - 0.006))
        tab = bpy.context.active_object; tab.scale = (0.085, 0.024, 0.012)
        tab.rotation_euler.z = a + 0.5; C.bevel(tab, 0.003, 2); parts.append(tab)
    # legs: round tube 22 mm, ring -> floor, splayed out
    for a in legs_ang:
        top = Vector((ring_r * math.cos(a), ring_r * math.sin(a), top_z - 0.012))
        bot = Vector((0.27 * math.cos(a), 0.27 * math.sin(a), 0.012))
        lg = C.tube_curve(f'{name}_Leg', [tuple(top), tuple((top + bot) / 2), tuple(bot)], 0.011, smooth_pts=False)
        lg.data.use_fill_caps = True
        parts.append(C.to_mesh(lg))
        # rubber-ish foot pad
        bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=0.012, vertices=24, location=(bot.x, bot.y, 0.006))
        ft = bpy.context.active_object; C.bevel(ft, 0.003, 2); parts.append(ft)
        # burner support strut: from leg to centre at z=0.16
        p0 = top.lerp(bot, 0.55)
        st = C.tube_curve(f'{name}_Strut', [tuple(p0), (0.035 * math.cos(a), 0.035 * math.sin(a), 0.155)], 0.007,
                          smooth_pts=False)
        parts.append(C.to_mesh(st))
    # lower brace ring
    bpy.ops.mesh.primitive_torus_add(major_radius=0.248, minor_radius=0.007, major_segments=96,
                                     minor_segments=10, location=(0, 0, 0.075))
    parts.append(bpy.context.active_object)
    for p in parts:
        p.data.materials.append(paint); C.smooth(p, 45)
    # cast iron jet burner head: cup with a ring of ports
    head_prof = [(0.0, 0.15), (0.03, 0.15), (0.034, 0.155), (0.05, 0.19), (0.058, 0.205),
                 (0.058, 0.212), (0.052, 0.214), (0.046, 0.208), (0.0, 0.205)]
    head = C.lathe(f'{name}_BurnerHead', head_prof, 64)
    head.data.materials.append(iron)
    C.bevel(head, 0.0015, 2)
    # jet ports (dark holes) on the rim top: little inset cylinders
    ports = []
    for i in range(16):
        a = i / 16 * math.tau
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0035, depth=0.004, vertices=12,
                                            location=(0.052 * math.cos(a), 0.052 * math.sin(a), 0.2125))
        ports.append(bpy.context.active_object)
    hole = mat_simple('PortHole', (0.005, 0.004, 0.004), 0.9)
    for p in ports:
        p.data.materials.append(hole)
    # gas inlet pipe from burner to outside (toward -Y), needle valve + regulator stub
    inlet = C.tube_curve(f'{name}_InletPipe', [(0, 0, 0.165), (0, -0.06, 0.165), (0, -0.20, 0.15), (0, -0.30, 0.15)],
                         0.0065, smooth_pts=False, mat=mat_brass())
    inlet = C.to_mesh(inlet)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.03, vertices=24, location=(0, -0.26, 0.15),
                                        rotation=(math.pi / 2, 0, 0))
    valve = bpy.context.active_object; valve.data.materials.append(mat_brass()); C.bevel(valve, 0.002, 2)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=0.008, vertices=24, location=(0, -0.26, 0.172))
    knob = bpy.context.active_object; knob.data.materials.append(mat_rubber()); C.bevel(knob, 0.002, 2)
    for p in parts + [head, inlet, valve, knob] + ports:
        p.parent = root
    # flames
    fl = burner_flames(f'{name}_Flame', z=0.212, r=0.052)
    fl.parent = root
    root['pot_seat_z'] = top_z
    root['flame_z'] = 0.212
    root['flame_obj'] = fl.name
    C.empty('Burner_Inlet', (0, -0.31, 0.15), parent=root)
    return root


def burner_flames(name, z, r, n_jets=16, height=0.07):
    """Ring of blue gas jets (a mesh of thin tapered cones, emissive + transparent)."""
    bm = bmesh.new()
    rnd = random.Random(3)
    for i in range(n_jets):
        a = i / n_jets * math.tau
        h = height * rnd.uniform(0.8, 1.15)
        res = bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=10, radius1=0.006,
                                    radius2=0.0012, depth=h)
        lean = Matrix.Rotation(rnd.uniform(-0.1, 0.1), 4, 'X') @ Matrix.Rotation(-0.25, 4, 'Y')
        mtx = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((r, 0, z + h / 2)) @ lean
        bmesh.ops.transform(bm, matrix=mtx, verts=res['verts'])
    # central soft blue glow disc (gas spreading under a pot)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    C.smooth(ob, None)
    ob.data.materials.append(mat_blue_flame())
    ob.visible_shadow = False
    # flicker: displacement by an animated noise
    tex = bpy.data.textures.new(name + '_flick', 'CLOUDS'); tex.noise_scale = 0.02
    sub = ob.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    d = ob.modifiers.new('flicker', 'DISPLACE'); d.texture = tex; d.strength = 0.004; d.texture_coords = 'GLOBAL'
    C.frame_driver(tex, 'noise_depth', '2')  # constant, keeps tex in depsgraph
    lt = bpy.data.lights.new(name + '_light', 'POINT'); lt.energy = 6; lt.color = (0.35, 0.5, 1.0)
    lt.shadow_soft_size = 0.05
    lo = bpy.data.objects.new(name + '_light', lt); bpy.context.scene.collection.objects.link(lo)
    lo.location = (0, 0, z + 0.03); lo.parent = ob
    return ob


# =============================================================== propane tank (20 lb)
def propane_tank(name='PropaneTank', color=(0.82, 0.82, 0.80)):
    R = 0.1525
    paint = mat_paint('TankPaint', color, rough=0.35, wear=0.12)
    prof = [(0.0, 0.035)]
    # lower ellipsoidal head
    for i in range(1, 11):
        a = -math.pi / 2 + i / 10 * math.pi / 2
        prof.append((R * math.cos(a), 0.085 + 0.055 * math.sin(a)))
    prof += [(R, 0.25)]
    for i in range(0, 11):
        a = i / 10 * math.pi / 2
        prof.append((R * math.cos(a) if i < 10 else 0.0, 0.335 + 0.07 * math.sin(a)))
    body = C.lathe(f'{name}', prof, 96)
    body.data.materials.append(paint)
    # seam weld bead around the middle
    bpy.ops.mesh.primitive_torus_add(major_radius=R + 0.0005, minor_radius=0.002, major_segments=96,
                                     minor_segments=8, location=(0, 0, 0.25))
    seam = bpy.context.active_object; seam.data.materials.append(paint)
    # foot ring
    foot = C.lathe(f'{name}_Foot', [(0.118, 0.0), (0.123, 0.0), (0.123, 0.042), (0.118, 0.045), (0.113, 0.042),
                                    (0.113, 0.002)], 96)
    foot.data.materials.append(paint)
    # collar (protective guard ring with two handle cut-outs)
    collar = C.lathe(f'{name}_Collar', [(0.098, 0.38), (0.098, 0.505), (0.102, 0.508), (0.106, 0.505),
                                        (0.106, 0.375)], 96)
    collar.data.materials.append(paint)
    for a in (0, math.pi):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.102 * math.cos(a), 0.102 * math.sin(a), 0.475))
        cut = bpy.context.active_object; cut.scale = (0.04, 0.11, 0.03); cut.rotation_euler.z = a
        C.bevel(cut, 0.012, 6, 60)
        b = collar.modifiers.new('cut', 'BOOLEAN'); b.object = cut; b.solver = 'EXACT'
        bpy.context.view_layer.update()
        C.apply_mods(collar)
        bpy.data.objects.remove(cut)
    C.bevel(collar, 0.0015, 2)
    # valve: brass body + outlet + black handwheel
    brass = mat_brass()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.07, vertices=32, location=(0, 0, 0.435))
    vb = bpy.context.active_object; vb.data.materials.append(brass); C.bevel(vb, 0.002, 2)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.011, depth=0.04, vertices=24, location=(0, -0.03, 0.44),
                                        rotation=(math.pi / 2, 0, 0))
    vo = bpy.context.active_object; vo.data.materials.append(brass); C.bevel(vo, 0.0015, 2)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.07, vertices=16, location=(0.0, 0, 0.49))
    st = bpy.context.active_object; st.data.materials.append(brass)
    # handwheel: rounded triangle-ish wheel
    bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.006, major_segments=48, minor_segments=10,
                                     location=(0, 0, 0.525))
    hw = bpy.context.active_object; hw.data.materials.append(mat_rubber())
    spokes = []
    for i in range(3):
        a = i / 3 * math.tau
        sp = C.tube_curve('spoke', [(0, 0, 0.525), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.525)], 0.004,
                          smooth_pts=False, mat=mat_rubber())
        spokes.append(C.to_mesh(sp))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.009, depth=0.014, vertices=24, location=(0, 0, 0.525))
    hub = bpy.context.active_object; hub.data.materials.append(mat_rubber())
    for p in [seam, foot, collar, vb, vo, st, hw, hub] + spokes:
        p.parent = body
        C.smooth(p, 45) if p.type == 'MESH' else None
    C.empty('Tank_Valve_Outlet', (0, -0.05, 0.44), parent=body)
    return body


def hose(name, a, b, sag=0.08):
    """Black LP hose with a regulator (grey dome) near the tank end. a, b: world points."""
    a, b = Vector(a), Vector(b)
    mid = (a + b) / 2; mid.z = min(a.z, b.z) - sag
    pts = [a, a.lerp(mid, 0.5) + Vector((0, 0, -sag * 0.3)), mid, b.lerp(mid, 0.5) + Vector((0, 0, -sag * 0.3)), b]
    pts[0] = a; pts[-1] = b
    for p in pts[1:-1]:
        p.z = max(p.z, 0.0085)  # lies on the floor, never through it
    h = C.tube_curve(name, [tuple(p) for p in pts], 0.0065, resolution=24, mat=mat_rubber())
    h = C.to_mesh(h)
    # regulator near the tank end
    rp = a.lerp(b, 0.12); rp.z = max(rp.z, 0.04)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, segments=32, ring_count=16, location=rp)
    reg = bpy.context.active_object; reg.scale = (1, 1, 0.6)
    reg.data.materials.append(mat_paint('RegulatorGrey', (0.35, 0.36, 0.37), rough=0.4, metal=0.6))
    C.smooth(reg, None); reg.parent = h
    reg.matrix_parent_inverse = h.matrix_world.inverted()
    return h


# =============================================================== raw turkey
def mat_raw_turkey():
    if 'RawTurkeySkin' in bpy.data.materials:
        return bpy.data.materials['RawTurkeySkin']
    m, n, bs = C.new_mat('RawTurkeySkin')
    tc = n.new('ShaderNodeTexCoord')
    # pale cream-pink skin with blotchy variation (fat under skin is yellower)
    blot = n.new('ShaderNodeTexNoise', inputs={'Scale': 9.0, 'Detail': 6.0, 'Roughness': 0.55})
    n.link(tc.outputs['Object'], blot.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.72, 0.42, 0.30, 1)
    e[1].position = 0.68; e[1].color = (0.80, 0.56, 0.34, 1)
    n.link(blot.outputs['Fac'], ramp.inputs['Fac'])
    n.link(ramp.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Subsurface Weight'].default_value = 0.35
    bs.inputs['Subsurface Radius'].default_value = (1.0, 0.45, 0.3)
    bs.inputs['Subsurface Scale'].default_value = 0.012
    bs.inputs['Roughness'].default_value = 0.38
    bs.inputs['Coat Weight'].default_value = 0.15
    bs.inputs['Coat Roughness'].default_value = 0.25
    # feather follicles (little goose-bump dots) + fine wrinkles
    vor = n.new('ShaderNodeTexVoronoi', inputs={'Scale': 260.0, 'Randomness': 0.9})
    n.link(tc.outputs['Object'], vor.inputs['Vector'])
    bumps = n.math('SUBTRACT', 1.0, n.math('SMOOTH_MIN', vor.outputs['Distance'], 0.35, 0.1))
    wr = n.new('ShaderNodeTexNoise', inputs={'Scale': 60.0, 'Detail': 10.0, 'Roughness': 0.7})
    n.link(tc.outputs['Object'], wr.inputs['Vector'])
    hgt = n.math('MULTIPLY_ADD', wr.outputs['Fac'], 0.6, bumps)
    bp = n.new('ShaderNodeBump', inputs={'Strength': 0.35, 'Distance': 0.0008})
    n.link(hgt, bp.inputs['Height']); n.link(bp.outputs['Normal'], bs.inputs['Normal'])
    return m


def _turkey_metaball(name):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = 0.006; mb.render_resolution = 0.0035; mb.threshold = 0.6
    ob = bpy.data.objects.new(name, mb); bpy.context.scene.collection.objects.link(ob)

    def el(kind, co, r, size=(1, 1, 1), rot=(0, 0, 0), neg=False, stiff=2.0):
        e = mb.elements.new(type=kind); e.co = co; e.radius = r; e.stiffness = stiff
        e.use_negative = neg
        if kind in ('ELLIPSOID', 'CUBE', 'PLANE'):
            e.size_x, e.size_y, e.size_z = size
        elif kind == 'CAPSULE':
            e.size_x = size[0]
        e.rotation = Euler(rot).to_quaternion()
        return e
    # main body + two breast lobes
    el('ELLIPSOID', (0.0, 0.0, 0.085), 0.1, (1.45, 1.05, 0.75), stiff=2.2)
    for s in (1, -1):
        el('ELLIPSOID', (0.03, s * 0.042, 0.12), 0.07, (1.55, 0.95, 0.9), stiff=1.8)
        # thigh
        el('ELLIPSOID', (-0.055, s * 0.088, 0.075), 0.06, (1.2, 0.8, 0.95), rot=(0, 0, s * 0.3), stiff=1.8)
        # drumstick (meaty part -> slim shank) toward the tail, raised
        el('ELLIPSOID', (-0.115, s * 0.085, 0.105), 0.045, (1.5, 0.85, 0.85), rot=(0, -0.35, -s * 0.35), stiff=2.0)
        el('CAPSULE', (-0.175, s * 0.052, 0.13), 0.018, (0.035,), rot=(0, -0.45, -s * 0.5), stiff=2.0)
        el('BALL', (-0.207, s * 0.03, 0.15), 0.024, stiff=2.0)          # knuckle
        # wings tucked against the sides, tips folded under the back
        el('ELLIPSOID', (0.075, s * 0.095, 0.06), 0.045, (1.4, 0.55, 0.75), rot=(0.2 * s, 0, s * 0.25), stiff=2.0)
        el('ELLIPSOID', (0.035, s * 0.09, 0.025), 0.035, (1.5, 0.6, 0.45), rot=(0, 0, -s * 0.2), stiff=2.0)
    # neck skin flap
    el('ELLIPSOID', (0.155, 0.0, 0.085), 0.04, (0.9, 1.05, 0.8), stiff=2.0)
    # tail (parson's nose)
    el('BALL', (-0.15, 0.0, 0.035), 0.026, stiff=2.0)
    # open the cavity at the tail end
    el('ELLIPSOID', (-0.175, 0.0, 0.085), 0.035, (1.4, 0.9, 0.8), neg=True, stiff=1.0)
    return ob


def turkey(frost=True, name='Turkey'):
    """Raw whole turkey (~6 kg, 0.38 x 0.28 x 0.19 m). Mesh from turkey_sdf.py (cached npz)."""
    import turkey_sdf
    v, f = turkey_sdf.get_mesh()
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3))
    me.update(calc_edges=True)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    tk = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(tk)
    C.smooth(tk, None)
    tk.data.materials.append(mat_raw_turkey())
    cav = C.empty('Turkey_Cavity', (-0.194, 0.0, 0.09), parent=tk)
    tk['cavity_local'] = tuple(cav.location)
    tk['mass_kg'] = 6.0
    if frost:
        import frost as F
        F.apply_frost(tk)
    return tk


# =============================================================== fryer rack + lifting hook
def fryer_rack(name='FryerRack'):
    """Poultry rack: perforated round base plate + centre stem (goes into the cavity) + top loop."""
    steel = mat_brushed_steel('RackSteel', (0.72, 0.72, 0.74), 0.3)
    # base plate (15 cm across) with a raised rim
    prof = [(0.0, 0.0), (0.072, 0.0), (0.078, 0.004), (0.079, 0.012), (0.076, 0.013), (0.074, 0.005),
            (0.0, 0.004)]
    plate = C.lathe(name, prof, 64)
    plate.data.materials.append(steel)
    # drain holes via boolean
    holes = []
    for ring_r, cnt in ((0.025, 6), (0.05, 12)):
        for i in range(cnt):
            a = i / cnt * math.tau + ring_r * 10
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0055, depth=0.03, vertices=16,
                                                location=(ring_r * math.cos(a), ring_r * math.sin(a), 0.0))
            holes.append(bpy.context.active_object)
    hj = C.join(holes, 'holes')
    b = plate.modifiers.new('holes', 'BOOLEAN'); b.object = hj; b.solver = 'EXACT'
    C.apply_mods(plate); bpy.data.objects.remove(hj)
    # stem rod + top loop
    stem = C.to_mesh(C.tube_curve(name + '_Stem', [(0, 0, 0.003), (0, 0, 0.32)], 0.005, smooth_pts=False, mat=steel))
    loop_pts = [(0, 0, 0.32)] + [(0.018 * math.sin(t), 0, 0.338 - 0.018 * math.cos(t))
                                 for t in [i / 16 * math.tau for i in range(1, 17)]]
    loop = C.to_mesh(C.tube_curve(name + '_Loop', loop_pts, 0.003, mat=steel))
    # two angled supports (wire) that hold the bird upright
    sup = []
    for s in (1, -1):
        sup.append(C.to_mesh(C.tube_curve(name + '_Wire', [(s * 0.07, 0, 0.012), (s * 0.06, 0, 0.06),
                                                            (s * 0.012, 0, 0.16), (0, 0, 0.17)], 0.0028,
                                          mat=steel)))
    for p in [stem, loop] + sup:
        p.parent = plate
    C.empty('Rack_Hook_Loop', (0, 0, 0.356), parent=plate)
    plate['hook_loop_z'] = 0.356
    return plate


def lift_hook(name='LiftHook', length=0.62, origin='hook'):
    """Steel lifting rod: J-hook at the bottom, T-handle at the top. Works short too
    (length=0.08: T-handle right above the rack loop, held with both hands).
    origin='hook'  : origin = bottom of the hook bend (put it on Rack_Hook_Loop)
    origin='handle': origin = centre of the T-handle (hand pivot); the hook bend is then at
                     (-rc, 0, -handle_z) in local space - see hook['hook_local']."""
    length = max(length, 0.06)
    steel = mat_brushed_steel('RackSteel', (0.72, 0.72, 0.74), 0.3)
    r = 0.004
    rc = 0.012   # hook bend radius; origin = bottom of the bend (where the rack loop rests)
    pts = [(-rc, 0, 0.032), (-rc, 0, rc)]
    pts += [(-rc * math.cos(t), 0, rc - rc * math.sin(t)) for t in [i / 10 * math.pi for i in range(1, 10)]]
    pts += [(rc, 0, rc), (rc, 0, length)]
    hook = C.to_mesh(C.tube_curve(name, pts, r, smooth_pts=False, mat=steel))
    hook.name = name
    # bend the T-handle over the rod (rod is at x = rc)
    # T-handle: wooden grip 14 cm, centred on the rod top
    wood = mat_simple('HandleWood', (0.32, 0.18, 0.08), 0.5)
    prof = [(0.0, -0.07), (0.011, -0.07), (0.0135, -0.066), (0.0145, -0.04), (0.0145, 0.04), (0.0135, 0.066),
            (0.011, 0.07), (0.0, 0.07)]
    grip = C.lathe(name + '_Grip', prof, 32)
    grip.rotation_euler = (math.pi / 2, 0, 0); grip.location = (rc, 0, length + 0.014)
    grip.data.materials.append(wood)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.016, vertices=16, location=(rc, 0, length - 0.004))
    fer = bpy.context.active_object; fer.data.materials.append(steel); C.bevel(fer, 0.001, 2)
    for p in (grip, fer):
        p.parent = hook
    C.empty('Hook_Grip_L', (rc, 0.04, length + 0.014), parent=hook)
    C.empty('Hook_Grip_R', (rc, -0.04, length + 0.014), parent=hook)
    hook['handle_z'] = length + 0.014
    hook['hook_local'] = (0.0, 0.0, 0.0)
    if origin == 'handle':
        from mathutils import Matrix, Vector
        off = Vector((rc, 0, length + 0.014))
        hook.data.transform(Matrix.Translation(-off))
        for ch in hook.children:
            ch.location -= off
        hook['hook_local'] = tuple(-off)
    return hook


# =============================================================== smoke alarm
def smoke_alarm(name='SmokeAlarm'):
    white = mat_simple('AlarmPlastic', (0.86, 0.86, 0.83), 0.45, **{'Subsurface Weight': 0.05})
    prof = [(0.0, 0.0), (0.064, 0.0), (0.066, -0.004), (0.066, -0.018), (0.062, -0.026), (0.05, -0.034),
            (0.035, -0.038), (0.0, -0.039)]
    body = C.lathe(name, prof, 96, smooth_angle=35)
    body.data.materials.append(white)
    # vent slots around the side: boolean cut thin boxes
    cuts = []
    for i in range(24):
        a = i / 24 * math.tau
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.064 * math.cos(a), 0.064 * math.sin(a), -0.012))
        c = bpy.context.active_object; c.scale = (0.012, 0.0035, 0.011); c.rotation_euler.z = a
        cuts.append(c)
    cj = C.join(cuts, 'cuts')
    b = body.modifiers.new('slots', 'BOOLEAN'); b.object = cj; b.solver = 'EXACT'
    C.apply_mods(body); bpy.data.objects.remove(cj)
    # dark inner chamber visible through the slots
    bpy.ops.mesh.primitive_cylinder_add(radius=0.058, depth=0.02, vertices=48, location=(0, 0, -0.012))
    inner = bpy.context.active_object; inner.data.materials.append(mat_simple('AlarmInner', (0.05, 0.05, 0.05), 0.8))
    # test button (slightly domed) and LED
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, segments=32, ring_count=16, location=(0.0, 0.0, -0.037))
    btn = bpy.context.active_object; btn.scale = (1, 1, 0.3)
    btn.data.materials.append(mat_simple('AlarmButton', (0.78, 0.78, 0.76), 0.35)); C.smooth(btn, None)
    # concentric groove ring on the face
    bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.0012, major_segments=64, minor_segments=8,
                                     location=(0, 0, -0.0375))
    gr = bpy.context.active_object; gr.data.materials.append(mat_simple('AlarmGroove', (0.55, 0.55, 0.53), 0.6))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0025, segments=16, ring_count=8, location=(0.022, 0.012, -0.0365))
    led = bpy.context.active_object; led.name = 'Alarm_LED'; C.smooth(led, None)
    lm, n, bs = C.new_mat('AlarmLED')
    bs.inputs['Base Color'].default_value = (0.5, 0.02, 0.02, 1)
    bs.inputs['Emission Color'].default_value = (1, 0.03, 0.02, 1)
    bs.inputs['Emission Strength'].default_value = 0.0
    bs.inputs['Roughness'].default_value = 0.2
    led.data.materials.append(lm)
    for p in (inner, btn, gr, led):
        C.smooth(p, None); p.parent = body
    return body


def alarm_blink(alarm, start, end, period=15, on=6, strength=40.0):
    """Key the LED blinking (red) between start and end frames (alarm sounding)."""
    led = [c for c in alarm.children if c.name.startswith('Alarm_LED')][0]
    bs = led.active_material.node_tree.nodes['Principled BSDF']
    sock = bs.inputs['Emission Strength']
    sock.default_value = 0.0; sock.keyframe_insert('default_value', frame=start - 1)
    f = start
    while f < end:
        sock.default_value = strength; sock.keyframe_insert('default_value', frame=f)
        sock.default_value = 0.0; sock.keyframe_insert('default_value', frame=f + on)
        f += period
    for fc in led.active_material.node_tree.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


# =============================================================== full fryer set-up helper
def fryer_setup(origin=(0, 0, 0), with_tank=True):
    """Burner + pot on top + tank 0.75 m away with hose. Returns dict of objects."""
    ox, oy, oz = origin
    st = burner_stand(); st.location = (ox, oy, oz)
    pot = fryer_pot(); pot.location = (ox, oy, oz + st['pot_seat_z'])
    out = {'stand': st, 'pot': pot}
    if with_tank:
        tk = propane_tank(); tk.location = (ox + 0.35, oy - 0.62, oz)
        bpy.context.view_layer.update()
        a = tk.children[[c.name for c in tk.children].index('Tank_Valve_Outlet')].matrix_world.translation
        b = [c for c in st.children if c.name.startswith('Burner_Inlet')][0].matrix_world.translation
        h = hose('LPHose', a, b)
        out.update(tank=tk, hose=h)
    return out


def mount_on_rack(turkey, rack, hook=None):
    """Stand the bird upright on the rack (cavity down over the stem, drumsticks up), parent it
    to the rack; optionally hang the lifting hook in the rack's top loop. Returns the turkey."""
    from mathutils import Vector
    turkey.parent = None
    turkey.rotation_euler = (0, math.radians(-90), 0)
    turkey.location = (0, 0, 0)
    bpy.context.view_layer.update()
    cav = turkey.matrix_world @ Vector(turkey['cavity_local'])
    zmin = min((turkey.matrix_world @ v.co).z for v in turkey.data.vertices)
    turkey.location = (-cav.x, -cav.y, 0.012 - zmin)      # rests on the plate rim
    turkey.parent = rack
    if hook is not None:
        hook.parent = rack; hook.location = (0, 0, rack['hook_loop_z']); hook.rotation_euler = (0, 0, 0)
    return turkey

"""Turkey short - FIRE effects library (Blender 4.2, Cycles, Mantaflow).

Import this inside your own scene script:

    import sys; sys.path.insert(0, "<repo>/turkey_short/fx/fire")
    import fx_fire                      # also patches Mantaflow (see manta_fix.py)
    fx = fx_fire.garage_fire((0, 0, 0), 2.6, 2.2, 6.0, start_frame=1, end_frame=70)
    fx_fire.bake(fx)                    # bakes into fx["cache"] (skips if already baked)

Every builder returns a dict:
    {"domain": obj | None (sim only, never renders), "volume": Volume object that
     renders the baked VDB sequence, "objects": [...all created objects...],
     "lights": [...], "cache": dir | None, "frame_start": int, "frame_end": int}

Axis convention: Z up.  `outward` is the direction the garage door faces
(from inside the garage to the driveway); one of (+-1,0,0) / (0,+-1,0) so the
smoke domain stays axis aligned (Mantaflow domains must not be rotated).

All sims are deterministic (fixed seeds) and cached as OpenVDB in `cache_dir`
(default: turkey_short/fx/fire/cache/<name>, git-ignored - re-bake by calling
bake()).  No motion blur is ever enabled here.
"""
import math, os, random
import bpy
from mathutils import Vector

import manta_fix
manta_fix.apply()

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_ROOT = os.path.join(HERE, "cache")
FPS = 30


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def _coll(name="FX_fire"):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def _link(obj, coll):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def _box(name, center, size, coll):
    """Axis aligned box mesh with applied scale (fluid objects need that)."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    coll.objects.link(ob)
    return ob


def _basis(outward):
    """(side, out) unit vectors in world space for an axis aligned door."""
    o = Vector(outward).normalized()
    o = Vector((round(o.x), round(o.y), 0))
    if o.length != 1:
        raise ValueError("outward must be +-X or +-Y")
    side = Vector((-o.y, o.x, 0))
    return side, o


def _aabb_box(name, p0, p1, coll):
    c = [(a + b) / 2 for a, b in zip(p0, p1)]
    s = [abs(b - a) for a, b in zip(p0, p1)]
    return _box(name, c, s, coll)


def _cache_dir(name, cache_dir):
    d = cache_dir or os.path.join(CACHE_ROOT, name)
    os.makedirs(d, exist_ok=True)
    return d


def _hide_render(ob):
    ob.hide_render = True
    ob.visible_camera = False
    ob.visible_shadow = False
    ob.display_type = "WIRE"


# --------------------------------------------------------------------------
# flicker curves (smooth, physically plausible - no strobe)
# --------------------------------------------------------------------------
def flicker(n, seed=0, base=1.0, amount=0.3, speed=1.0):
    """n smooth flicker values around `base`.  Sum of a few sines (2-9 Hz)
    plus low-passed noise, like a real flame's light."""
    rnd = random.Random(seed)
    waves = [(rnd.uniform(1.6, 2.6) * speed, rnd.uniform(0, 6.28), 0.45),
             (rnd.uniform(3.5, 5.0) * speed, rnd.uniform(0, 6.28), 0.30),
             (rnd.uniform(6.5, 9.0) * speed, rnd.uniform(0, 6.28), 0.15)]
    out, lp = [], 0.0
    for i in range(n):
        t = i / FPS
        v = sum(a * math.sin(2 * math.pi * f * t + p) for f, p, a in waves)
        lp = 0.65 * lp + 0.35 * rnd.uniform(-1, 1)       # low-passed noise
        v = v / 0.9 * 0.75 + lp * 0.6
        out.append(max(0.05, base * (1.0 + amount * v)))
    return out


def _key_energy(light, f0, values):
    for i, v in enumerate(values):
        light.data.energy = v
        light.data.keyframe_insert("energy", frame=f0 + i)
    for fc in light.data.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def _light(name, kind, loc, color, coll, size=0.5, energy=100.0):
    ld = bpy.data.lights.new(name, kind)
    ld.color = color
    ld.energy = energy
    if kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    elif kind == "AREA":
        ld.shape = "DISK"
        ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    # the fire's own smoke is lit by its emission; a light sitting inside the
    # volume would turn the smoke into glowing pink cotton
    ob.visible_volume_scatter = False
    coll.objects.link(ob)
    return ob


FIRE_RGB = (1.0, 0.42, 0.12)       # ~1900 K blackbody, a little saturated
BLUE_RGB = (0.25, 0.45, 1.0)


# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------
def fire_material(name="FX_fire_vol", smoke_density=4.0, smoke_color=(0.045, 0.043, 0.042),
                  flame_strength=18.0, flame_temp=(900.0, 2300.0), flame_gamma=1.6, suffix="_noise",
                  flame_tint=(1.0, 0.62, 0.22), scatter=2.5, flame_range=(0.0, 1.0),
                  detail=0.0, detail_scale=6.0, density_range=(0.0, 1.0), absorb=0.6):
    """Volume shader for a Mantaflow fire/smoke domain.
    smoke: absorption + scatter (dark grey soot) from the 'density' grid,
    flame: emission coloured by a blackbody whose temperature follows 'flame'."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial"); out.location = (900, 0)
    a_den = N("ShaderNodeAttribute"); a_den.attribute_name = "density" + suffix; a_den.location = (-800, 200)
    a_fl = N("ShaderNodeAttribute"); a_fl.attribute_name = "flame" + suffix; a_fl.location = (-800, -200)
    a_den.attribute_type = a_fl.attribute_type = "GEOMETRY"
    # smoke density (flames burn the soot away a little -> brighter cores)
    inv = N("ShaderNodeMath"); inv.operation = "MULTIPLY_ADD"; inv.location = (-550, 100)
    L(a_fl.outputs["Fac"], inv.inputs[0]); inv.inputs[1].default_value = -0.6; inv.inputs[2].default_value = 1.0
    clampf = N("ShaderNodeClamp"); clampf.location = (-380, 100); L(inv.outputs[0], clampf.inputs[0])
    drg = N("ShaderNodeMapRange"); drg.name = drg.label = "density_range"; drg.location = (-550, 300)
    drg.interpolation_type = "SMOOTHSTEP"
    drg.inputs["From Min"].default_value, drg.inputs["From Max"].default_value = density_range
    L(a_den.outputs["Fac"], drg.inputs["Value"])
    den = N("ShaderNodeMath"); den.operation = "MULTIPLY"; den.location = (-200, 250)
    L(drg.outputs[0], den.inputs[0]); L(clampf.outputs[0], den.inputs[1])
    denk = N("ShaderNodeMath"); denk.operation = "MULTIPLY"; denk.location = (-30, 250)
    L(den.outputs[0], denk.inputs[0]); denk.inputs[1].default_value = smoke_density
    denk.label = "smoke_density"; denk.name = "smoke_density"
    absn = N("ShaderNodeVolumeAbsorption"); absn.location = (200, 300)
    absn.inputs["Color"].default_value = (*[c * absorb for c in smoke_color], 1)
    sca = N("ShaderNodeVolumeScatter"); sca.location = (200, 150)
    sca.inputs["Color"].default_value = (*[min(1, c * scatter) for c in smoke_color], 1)
    sca.inputs["Anisotropy"].default_value = 0.3
    L(denk.outputs[0], absn.inputs["Density"])
    sd = N("ShaderNodeMath"); sd.operation = "MULTIPLY"; sd.inputs[1].default_value = 0.5; sd.location = (30, 120)
    L(denk.outputs[0], sd.inputs[0]); L(sd.outputs[0], sca.inputs["Density"])
    # flame emission
    # contrast: only the hotter part of the flame field glows, broken up by a
    # fine animated noise so it reads as tongues, not as a glowing haze
    fr = N("ShaderNodeMapRange"); fr.name = fr.label = "flame_range"; fr.interpolation_type = "SMOOTHSTEP"
    fr.location = (-1000, -300); L(a_fl.outputs["Fac"], fr.inputs["Value"])
    fr.inputs["From Min"].default_value, fr.inputs["From Max"].default_value = flame_range
    pos = N("ShaderNodeNewGeometry"); pos.location = (-1400, -500)
    dn = N("ShaderNodeTexNoise"); dn.noise_dimensions = "4D"; dn.name = dn.label = "flame_detail"
    dn.location = (-1200, -500); L(pos.outputs["Position"], dn.inputs["Vector"])
    dn.inputs["Scale"].default_value = detail_scale; dn.inputs["Detail"].default_value = 4.0
    dn.inputs["Roughness"].default_value = 0.6
    fcv = dn.inputs["W"].driver_add("default_value")
    fcv.driver.type = "SCRIPTED"; fcv.driver.expression = "frame / 12.0"
    dm = N("ShaderNodeMapRange"); dm.location = (-1000, -500); dm.name = "detail_range"; L(dn.outputs["Fac"], dm.inputs["Value"])
    dm.inputs["From Min"].default_value, dm.inputs["From Max"].default_value = 0.35, 0.65
    dm.inputs["To Min"].default_value, dm.inputs["To Max"].default_value = 1.0 - detail, 1.0 + detail
    fd = N("ShaderNodeMath"); fd.operation = "MULTIPLY"; fd.location = (-800, -350)
    L(fr.outputs[0], fd.inputs[0]); L(dm.outputs[0], fd.inputs[1])
    fpow = N("ShaderNodeMath"); fpow.operation = "POWER"; fpow.location = (-550, -250)
    L(fd.outputs[0], fpow.inputs[0]); fpow.inputs[1].default_value = flame_gamma
    mr = N("ShaderNodeMapRange"); mr.location = (-350, -100); mr.name = mr.label = "flame_temp"
    L(fd.outputs[0], mr.inputs["Value"])
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = flame_temp
    bb = N("ShaderNodeBlackbody"); bb.location = (-150, -100); L(mr.outputs[0], bb.inputs[0])
    # AgX desaturates bright blackbody light towards salmon/pink: push it back to
    # the saturated orange-yellow of a real wood/plastic fire.
    tint = N("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"
    tint.name = tint.label = "flame_tint"; tint.location = (20, -100)
    tint.inputs[0].default_value = 1.0
    L(bb.outputs[0], tint.inputs[6]); tint.inputs[7].default_value = (*flame_tint, 1)
    stren = N("ShaderNodeMath"); stren.operation = "MULTIPLY"; stren.location = (-150, -300)
    L(fpow.outputs[0], stren.inputs[0]); stren.inputs[1].default_value = flame_strength
    stren.label = stren.name = "flame_strength"
    em = N("ShaderNodeEmission"); em.location = (200, -100)
    L(tint.outputs[2], em.inputs["Color"]); L(stren.outputs[0], em.inputs["Strength"])
    add1 = N("ShaderNodeAddShader"); add1.location = (450, 200)
    L(absn.outputs[0], add1.inputs[0]); L(sca.outputs[0], add1.inputs[1])
    add2 = N("ShaderNodeAddShader"); add2.location = (650, 50)
    L(add1.outputs[0], add2.inputs[0]); L(em.outputs[0], add2.inputs[1])
    L(add2.outputs[0], out.inputs["Volume"])
    return m


def _flame_cone_material(name="FX_burner_flame"):
    """Volumetric blue propane jet: bright blue inner cone, faint violet-blue
    outer mantle, tiny orange flecks at the tips, animated turbulence."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial")
    tc = N("ShaderNodeTexCoord")
    sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sep.inputs[0])
    # generated z in [0,1] along the cone (0 = nozzle)
    # radial distance in generated space (0.5,0.5 is the axis)
    sub = N("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    L(tc.outputs["Generated"], sub.inputs[0]); sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    mul = N("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"
    L(sub.outputs[0], mul.inputs[0]); mul.inputs[1].default_value = (2.0, 2.0, 0.0)
    rad = N("ShaderNodeVectorMath"); rad.operation = "LENGTH"; L(mul.outputs[0], rad.inputs[0])
    # cone profile: allowed radius shrinks with height
    allow = N("ShaderNodeMath"); allow.operation = "MULTIPLY_ADD"
    L(sep.outputs["Z"], allow.inputs[0]); allow.inputs[1].default_value = -0.85; allow.inputs[2].default_value = 1.0
    # turbulence (animated through the noise W)
    oinfo = N("ShaderNodeObjectInfo")
    wadd = N("ShaderNodeMath"); wadd.operation = "MULTIPLY_ADD"; wadd.name = "w_time"
    L(oinfo.outputs["Random"], wadd.inputs[0]); wadd.inputs[1].default_value = 37.0
    noi = N("ShaderNodeTexNoise"); noi.noise_dimensions = "4D"; noi.name = "flicker_noise"
    L(wadd.outputs[0], noi.inputs["W"])
    noi.inputs["Scale"].default_value = 60.0; noi.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], noi.inputs["Vector"])
    nmr = N("ShaderNodeMapRange"); L(noi.outputs["Fac"], nmr.inputs["Value"])
    nmr.inputs["From Min"].default_value, nmr.inputs["From Max"].default_value = 0.3, 0.7
    nmr.inputs["To Min"].default_value, nmr.inputs["To Max"].default_value = 0.65, 1.15
    allow2 = N("ShaderNodeMath"); allow2.operation = "MULTIPLY"
    L(allow.outputs[0], allow2.inputs[0]); L(nmr.outputs[0], allow2.inputs[1])
    # inner cone mask (bright core) + outer mantle (faint)
    def edge(lo, hi, src):
        r = N("ShaderNodeMath"); r.operation = "DIVIDE"; L(rad.outputs["Value"], r.inputs[0]); L(src, r.inputs[1])
        mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L(r.outputs[0], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = hi, lo
        return mr.outputs[0]
    inner_src = N("ShaderNodeMath"); inner_src.operation = "MULTIPLY"
    L(allow2.outputs[0], inner_src.inputs[0]); inner_src.inputs[1].default_value = 0.45
    core = edge(0.55, 1.0, inner_src.outputs[0])
    mantle = edge(0.6, 1.0, allow2.outputs[0])
    # core only in the lower 55 % of the jet
    zc = N("ShaderNodeMapRange"); zc.interpolation_type = "SMOOTHSTEP"; L(sep.outputs["Z"], zc.inputs["Value"])
    zc.inputs["From Min"].default_value, zc.inputs["From Max"].default_value = 0.6, 0.15
    corem = N("ShaderNodeMath"); corem.operation = "MULTIPLY"; L(core, corem.inputs[0]); L(zc.outputs[0], corem.inputs[1])
    # fade the mantle towards the tip
    zf = N("ShaderNodeMapRange"); zf.interpolation_type = "SMOOTHSTEP"; L(sep.outputs["Z"], zf.inputs["Value"])
    zf.inputs["From Min"].default_value, zf.inputs["From Max"].default_value = 1.0, 0.25
    mant = N("ShaderNodeMath"); mant.operation = "MULTIPLY"; L(mantle, mant.inputs[0]); L(zf.outputs[0], mant.inputs[1])
    e_core = N("ShaderNodeEmission"); e_core.inputs["Color"].default_value = (0.18, 0.42, 1.0, 1)
    s_core = N("ShaderNodeMath"); s_core.operation = "MULTIPLY"; L(corem.outputs[0], s_core.inputs[0]); s_core.inputs[1].default_value = 260.0
    L(s_core.outputs[0], e_core.inputs["Strength"])
    e_m = N("ShaderNodeEmission"); e_m.inputs["Color"].default_value = (0.35, 0.3, 1.0, 1)
    s_m = N("ShaderNodeMath"); s_m.operation = "MULTIPLY"; L(mant.outputs[0], s_m.inputs[0]); s_m.inputs[1].default_value = 55.0
    L(s_m.outputs[0], e_m.inputs["Strength"])
    # rare orange flecks at the tips (sodium) - very subtle
    tipn = N("ShaderNodeTexNoise"); tipn.noise_dimensions = "4D"; tipn.name = "tip_noise"
    tipn.inputs["Scale"].default_value = 150.0; L(tc.outputs["Object"], tipn.inputs["Vector"])
    L(wadd.outputs[0], tipn.inputs["W"])
    tipm = N("ShaderNodeMapRange"); L(tipn.outputs["Fac"], tipm.inputs["Value"])
    tipm.inputs["From Min"].default_value, tipm.inputs["From Max"].default_value = 0.68, 0.8
    ztip = N("ShaderNodeMapRange"); L(sep.outputs["Z"], ztip.inputs["Value"])
    ztip.inputs["From Min"].default_value, ztip.inputs["From Max"].default_value = 0.6, 0.95
    t1 = N("ShaderNodeMath"); t1.operation = "MULTIPLY"; L(tipm.outputs[0], t1.inputs[0]); L(ztip.outputs[0], t1.inputs[1])
    t2 = N("ShaderNodeMath"); t2.operation = "MULTIPLY"; L(t1.outputs[0], t2.inputs[0]); L(mantle, t2.inputs[1])
    t3 = N("ShaderNodeMath"); t3.operation = "MULTIPLY"; L(t2.outputs[0], t3.inputs[0]); t3.inputs[1].default_value = 30.0
    e_t = N("ShaderNodeEmission"); e_t.inputs["Color"].default_value = (1.0, 0.45, 0.1, 1)
    L(t3.outputs[0], e_t.inputs["Strength"])
    a1 = N("ShaderNodeAddShader"); L(e_core.outputs[0], a1.inputs[0]); L(e_m.outputs[0], a1.inputs[1])
    a2 = N("ShaderNodeAddShader"); L(a1.outputs[0], a2.inputs[0]); L(e_t.outputs[0], a2.inputs[1])
    L(a2.outputs[0], out.inputs["Volume"])
    return m


# --------------------------------------------------------------------------
# Mantaflow plumbing
# --------------------------------------------------------------------------
def _domain(name, p0, p1, coll, res, cache, f0, f1, sh, noise=2, mat=None, **kw):
    """Gas domain baking into <cache>/_manta (scratch) for sim frames f0+sh..f1+sh,
    plus the render-side Volume object that plays <cache>/vdb/<name>_####.vdb
    at scene frames f0..f1.  The domain itself never renders."""
    dom = _aabb_box(name + "_domain", p0, p1, coll)
    md = dom.modifiers.new("Fluid", "FLUID")
    md.fluid_type = "DOMAIN"
    s = md.domain_settings
    s.domain_type = "GAS"
    s.resolution_max = res
    s.cache_directory = os.path.join(cache, "_manta")
    s.cache_type = "ALL"
    s.cache_data_format = "OPENVDB"
    s.openvdb_cache_compress_type = "BLOSC"
    s.openvdb_data_depth = "16"
    s.cache_frame_start = f0 + sh
    s.cache_frame_end = f1 + sh
    s.use_adaptive_timesteps = True
    s.cfl_condition = 3.0
    s.timesteps_max = 8
    s.use_noise = noise > 0
    if noise:
        s.noise_scale = noise
        s.noise_strength = kw.pop("noise_strength", 1.2)
        s.noise_pos_scale = kw.pop("noise_pos_scale", 2.0)
        s.noise_time_anim = kw.pop("noise_time_anim", 0.1)
    else:
        for k in ("noise_strength", "noise_pos_scale", "noise_time_anim"):
            kw.pop(k, None)
    s.highres_sampling = "FULLSAMPLE"
    for k, v in kw.items():
        setattr(s, k, v)
    _hide_render(dom)
    dom.display_type = "BOUNDS"
    md.show_viewport = md.show_render = False   # only switched on inside bake()
    # render side
    vol = bpy.data.volumes.new(name + "_vdb")
    vo = bpy.data.objects.new(name + "_vdb", vol)
    coll.objects.link(vo)
    vol.materials.append(mat or fire_material(suffix="_noise" if noise else ""))
    dom["fx_name"] = name
    dom["fx_vdb_dir"] = os.path.join(cache, "vdb")
    dom["fx_scene_f0"] = f0
    dom["fx_scene_f1"] = f1
    dom["fx_shift"] = sh
    dom["fx_noise"] = noise
    dom["fx_volume"] = vo.name
    _hook_volume(dom)
    return dom, vo


def _vdb_path(dom, sim_frame):
    return os.path.join(dom["fx_vdb_dir"], f"{dom['fx_name']}_{sim_frame:04d}.vdb")


def _hook_volume(dom):
    """Point the Volume object at the baked VDB sequence and place it on the domain."""
    vo = bpy.data.objects[dom["fx_volume"]]
    vol = vo.data
    f0, f1, sh = dom["fx_scene_f0"], dom["fx_scene_f1"], dom["fx_shift"]
    first = _vdb_path(dom, f0 + sh)
    vol.filepath = first
    vol.is_sequence = True
    vol.sequence_mode = "CLIP"
    vol.frame_start = f0
    vol.frame_duration = f1 - f0 + 1
    vol.frame_offset = f0 + sh - 1
    if not os.path.exists(first):
        return False
    s = dom.modifiers["Fluid"].domain_settings
    vox = None
    for f in range(f1 + sh, f0 + sh - 1, -1):     # first frames may hold empty grids
        pth = _vdb_path(dom, f)
        if not os.path.exists(pth):
            continue
        tmp = bpy.data.volumes.new("_fx_probe")
        tmp.filepath = pth
        tmp.grids.load()
        g = tmp.grids.get("density_noise") or tmp.grids.get("density")
        if g is not None:
            vox = g.matrix_object[0][0]
        bpy.data.volumes.remove(tmp)
        if vox:
            break
    if not vox:
        return False
    mw = dom.matrix_basis if dom.parent is None else dom.matrix_world
    bb = [mw @ v.co for v in dom.data.vertices]
    lo = Vector([min(c[i] for c in bb) for i in range(3)])
    hi = Vector([max(c[i] for c in bb) for i in range(3)])
    dxw = max(hi - lo) / s.resolution_max / (dom["fx_noise"] or 1)
    sc = dxw / vox
    vo.matrix_world = __import__("mathutils").Matrix.Translation(lo + Vector((0.5, 0.5, 0.5)) * dxw) @ \
        __import__("mathutils").Matrix.Diagonal((sc, sc, sc, 1.0))
    return True


def _flow(ob, kind="BOTH", fuel=1.0, temp=1.0, density=1.0, smoke_color=(0.05, 0.05, 0.05),
          surface=1.5, velocity=None, texture_seed=None, tex_size=1.0, subframes=0):
    md = ob.modifiers.new("Fluid", "FLUID")
    md.fluid_type = "FLOW"
    f = md.flow_settings
    f.flow_type = kind
    f.flow_behavior = "INFLOW"
    f.flow_source = "MESH"
    f.surface_distance = surface
    f.volume_density = 1.0
    f.use_plane_init = False
    f.subframes = subframes
    if kind in ("FIRE", "BOTH"):
        f.fuel_amount = fuel
    f.temperature = temp
    if kind in ("SMOKE", "BOTH"):
        f.density = density
        f.smoke_color = smoke_color
    if velocity is not None:
        f.use_initial_velocity = True
        f.velocity_coord = velocity
        f.velocity_factor = 1.0
    if texture_seed is not None:
        tex = bpy.data.textures.new(ob.name + "_tex", "CLOUDS")
        tex.noise_scale = 0.35
        tex.noise_depth = 2
        tex.noise_basis = "BLENDER_ORIGINAL"
        f.use_texture = True
        f.noise_texture = tex
        f.texture_map_type = "AUTO"
        f.texture_size = tex_size
        f.texture_offset = texture_seed * 0.37
    _hide_render(ob)
    return f


def _animate_texture_offset(flow_settings, f0, f1, speed=0.02):
    """Scroll the emission texture so the inflow is never the same twice."""
    o0 = flow_settings.texture_offset
    flow_settings.texture_offset = o0
    flow_settings.id_data.keyframe_insert(
        f'modifiers["Fluid"].flow_settings.texture_offset', frame=f0)
    flow_settings.texture_offset = o0 + speed * (f1 - f0)
    flow_settings.id_data.keyframe_insert(
        f'modifiers["Fluid"].flow_settings.texture_offset', frame=f1)
    for fc in flow_settings.id_data.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def _collider(ob, thickness=1.0):
    md = ob.modifiers.new("Fluid", "FLUID")
    md.fluid_type = "EFFECTOR"
    e = md.effector_settings
    e.effector_type = "COLLISION"
    e.surface_distance = thickness * 0.05
    e.use_effector = True
    return e


def add_colliders(objs):
    """Make existing scene meshes (house walls, roof, garage ceiling) block the gas.
    Call this on your real house meshes BEFORE bake() for the best result."""
    for ob in objs:
        if ob.type == "MESH" and not any(m.type == "FLUID" for m in ob.modifiers):
            _collider(ob)


def bake(fx, force=False, keep_manta=False, retries=2):
    """Bake a builder's sim (skipped if its VDB sequence already exists), copy the
    render grids to <cache>/vdb/ and hook the Volume object up.  Returns seconds."""
    import shutil, time
    dom = fx.get("domain")
    if dom is None:
        return 0.0
    s = dom.modifiers["Fluid"].domain_settings
    sh = dom["fx_shift"]
    last = _vdb_path(dom, dom["fx_scene_f1"] + sh)
    if os.path.exists(last) and not force:
        print(f"[fx_fire] vdb ok: {dom['fx_vdb_dir']}")
        _hook_volume(dom)
        return 0.0
    manta = bpy.path.abspath(s.cache_directory)
    md = dom.modifiers["Fluid"]
    md.show_viewport = md.show_render = True
    t = time.time()
    for attempt in range(retries + 1):
        shutil.rmtree(manta, ignore_errors=True)
        vl = bpy.context.view_layer
        for o in vl.objects:
            o.select_set(False)
        vl.objects.active = dom
        dom.select_set(True)
        try:
            with bpy.context.temp_override(object=dom, active_object=dom, selected_objects=[dom]):
                bpy.ops.fluid.bake_all()
            break
        except Exception as e:  # the patched Mantaflow very rarely fails on its first frame
            print(f"[fx_fire] bake attempt {attempt} failed: {e}")
            if attempt == retries:
                raise
    dt = time.time() - t
    sub, pre = ("noise", "fluid_noise_") if dom["fx_noise"] else ("data", "fluid_data_")
    vdir = dom["fx_vdb_dir"]
    shutil.rmtree(vdir, ignore_errors=True)
    os.makedirs(vdir)
    n = 0
    for f in range(s.cache_frame_start, s.cache_frame_end + 1):
        src = os.path.join(manta, sub, f"{pre}{f:04d}.vdb")
        if os.path.exists(src):
            shutil.copy2(src, _vdb_path(dom, f))
            n += 1
    md.show_viewport = md.show_render = False
    if not keep_manta:
        shutil.rmtree(manta, ignore_errors=True)
    _hook_volume(dom)
    print(f"[fx_fire] baked {dom.name} sim frames {s.cache_frame_start}-{s.cache_frame_end} "
          f"({n} vdb files) in {dt:.0f}s")
    return dt


# --------------------------------------------------------------------------
# 1a. garage fire
# --------------------------------------------------------------------------
def garage_fire(door_center, door_width, door_height, depth, start_frame, end_frame,
                outward=(0, -1, 0), wall_height=None, preroll=45, res=144, noise=2,
                make_colliders=True, cache_dir=None, roof_flames=True, lights=True,
                intensity=1.0, name="garage_fire"):
    """Flames pour out of the top of an open garage door and lick over the roof
    edge; thick dark-grey smoke rolls and curls upward.

    door_center : world point at the BOTTOM-middle of the door opening (on the floor,
                  in the plane of the front wall's outer face).
    depth       : garage depth (inside, metres) - only the front ~2.5 m is simulated.
    outward     : direction the door faces.
    wall_height : height of the eave above the floor (default door_height + 0.75).
    preroll     : frames simulated before start_frame so the fire is already
                  fully developed at start_frame.
    make_colliders : build invisible wall/ceiling colliders (render-hidden) so the
                  gas has to leave through the door top.  Use False and call
                  add_colliders([...]) with your real house meshes instead if they
                  are closed solids.
    Returns dict (see module doc)."""
    coll = _coll()
    side, out = _basis(outward)
    C = Vector(door_center)
    wh = wall_height or door_height + 0.75
    f0 = start_frame - preroll
    f1 = end_frame

    def W(s_, o_, z_):            # local (side, out, up) -> world
        return C + side * s_ + out * o_ + Vector((0, 0, z_))

    def aabb(a, b):
        pa, pb = W(*a), W(*b)
        return (tuple(min(x, y) for x, y in zip(pa, pb)), tuple(max(x, y) for x, y in zip(pa, pb)))

    inside = min(depth, 2.6)
    half = door_width / 2 + 1.6
    p0, p1 = aabb((-half, -inside, 0.0), (half, 2.4, wh + 4.2))
    cache = _cache_dir(name, cache_dir)
    sh = max(0, 1 - f0)
    dom, vo = _domain(name, p0, p1, coll, res, cache, f0, f1, sh, noise=noise,
                  mat=fire_material(name + "_mat", smoke_density=2.5 * intensity,
                                    flame_strength=30.0 * intensity, flame_temp=(1000.0, 2500.0),
                                    flame_gamma=1.6, flame_range=(0.3, 0.95), detail=0.6,
                                    detail_scale=5.0, density_range=(0.08, 0.6),
                                    suffix="_noise" if noise else ""),
                  vorticity=0.2, alpha=0.0, beta=4.5, burning_rate=0.75,
                  flame_smoke=1.4, flame_vorticity=0.7, flame_ignition=1.4,
                  flame_max_temp=2.0, flame_smoke_color=(0.06, 0.058, 0.055),
                  use_dissolve_smoke=True, dissolve_speed=90, use_dissolve_smoke_log=True,
                  use_collision_border_bottom=True)
    objs = [dom, vo]
    # invisible colliders: front wall with the door hole, ceiling, side walls
    if make_colliders:
        t = 0.22
        cols = [
            aabb((-half - 1, -t, 0), (-door_width / 2, 0, wh)),          # wall left of door
            aabb((door_width / 2, -t, 0), (half + 1, 0, wh)),           # wall right of door
            aabb((-half - 1, -t, door_height), (half + 1, 0, wh)),      # lintel above door
            aabb((-half - 1, -inside - 1, wh), (half + 1, 0.05, wh + t)),  # ceiling / roof deck
            aabb((-door_width / 2 - 0.45, -inside - 1, 0), (-door_width / 2 - 0.25, 0, wh)),  # inner side walls
            aabb((door_width / 2 + 0.25, -inside - 1, 0), (door_width / 2 + 0.45, 0, wh)),
        ]
        for i, (a, b) in enumerate(cols):
            c = _aabb_box(f"{name}_collider{i}", a, b, coll)
            _collider(c)
            _hide_render(c)
            objs.append(c)
    # fuel: burning contents filling the upper garage + floor fire behind the door
    a, b = aabb((-door_width * 0.35, -inside + 0.3, 0.05), (door_width * 0.35, -0.6, 0.45))
    e1 = _aabb_box(f"{name}_emit_floor", a, b, coll)
    fl1 = _flow(e1, "BOTH", fuel=0.9 * intensity, temp=2.0, density=1.0,
                smoke_color=(0.05, 0.05, 0.05), texture_seed=1, tex_size=1.2)
    _animate_texture_offset(fl1, f0 + sh, f1 + sh, 0.03)
    a, b = aabb((-door_width * 0.42, -1.4, door_height - 0.25), (door_width * 0.42, -0.35, wh - 0.12))
    e2 = _aabb_box(f"{name}_emit_upper", a, b, coll)
    fl2 = _flow(e2, "BOTH", fuel=0.8 * intensity, temp=1.6, density=0.8,
                smoke_color=(0.05, 0.05, 0.05), texture_seed=2, tex_size=0.9,
                velocity=tuple(out * 1.6 + Vector((0, 0, 0.3))))
    _animate_texture_offset(fl2, f0 + sh, f1 + sh, 0.025)
    objs += [e1, e2]
    if roof_flames:
        a, b = aabb((-door_width / 2 - 0.3, 0.02, wh + 0.02), (door_width / 2 + 0.3, 0.35, wh + 0.2))
        e3 = _aabb_box(f"{name}_emit_roof", a, b, coll)
        fl3 = _flow(e3, "BOTH", fuel=0.6 * intensity, temp=1.4, density=0.7,
                    texture_seed=3, tex_size=0.35)
        _animate_texture_offset(fl3, f0 + sh, f1 + sh, 0.04)
        objs.append(e3)
    lts = []
    if lights:
        n = end_frame - f0 + 1
        specs = [("door_top", W(0, 0.6, door_height - 0.1), 2200, 1.2, 11),
                 ("door_low", W(0, 0.3, 0.9), 1200, 1.0, 12),
                 ("roof_edge", W(0, 0.7, wh + 0.9), 1500, 1.4, 13)]
        for nm, loc, e, sz, seed in specs:
            lo = _light(f"{name}_light_{nm}", "POINT", loc, FIRE_RGB, coll, size=sz)
            vals = flicker(n, seed=seed, base=e * intensity, amount=0.28)
            ramp = [min(1.0, i / max(1, preroll * 0.6)) for i in range(n)]
            _key_energy(lo, f0, [v * r for v, r in zip(vals, ramp)])
            lts.append(lo)
        objs += lts
    return {"domain": dom, "volume": vo, "objects": objs, "lights": lts, "cache": cache,
            "frame_start": f0, "frame_end": f1}


# --------------------------------------------------------------------------
# 1b. fireball (oil overflow hits the burner)
# --------------------------------------------------------------------------
def fireball(pos, start_frame, duration=40, preroll=0, linger=True, res=128, noise=2,
             size=1.0, cache_dir=None, light=True, name="fireball"):
    """Fast fireball bursting UP from `pos` (the burner/pot rim) at start_frame:
    ~1 m tall in ~0.3 s, rolling, dying into lower flames + smoke within ~1 s.
    linger=True keeps a small oil fire burning on the burner afterwards.
    size scales the whole effect (1.0 = ~1 m tall ball)."""
    coll = _coll()
    P = Vector(pos)
    f0 = start_frame - 2 - preroll
    f1 = start_frame + duration
    r = 1.15 * size
    p0 = P + Vector((-r, -r, -0.15 * size))
    p1 = P + Vector((r, r, 2.6 * size))
    cache = _cache_dir(name, cache_dir)
    sh = max(0, 1 - f0)
    dom, vo = _domain(name, tuple(p0), tuple(p1), coll, res, cache, f0, f1, sh,
                  noise=noise, noise_strength=1.4,
                  mat=fire_material(name + "_mat", smoke_density=6.0, flame_strength=45.0,
                                    flame_temp=(1000.0, 2700.0), flame_gamma=1.5,
                                    flame_range=(0.5, 1.0), detail=0.8, detail_scale=9.0,
                                    suffix="_noise" if noise else ""),
                  vorticity=0.35, alpha=0.0, beta=2.0, burning_rate=0.6,
                  flame_smoke=1.0, flame_vorticity=1.0, flame_ignition=1.2,
                  flame_max_temp=2.4, flame_smoke_color=(0.07, 0.065, 0.06),
                  use_dissolve_smoke=True, dissolve_speed=35, use_dissolve_smoke_log=True,
                  time_scale=1.0, use_collision_border_bottom=True)
    objs = [dom, vo]
    # burst: a flattened sphere of fuel vapour with strong upward + outward velocity,
    # emitting for 4 frames, then parked outside the domain.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2 * size, location=P + Vector((0, 0, 0.12 * size)),
                                         segments=24, ring_count=12)
    burst = _link(bpy.context.object, coll)
    burst.name = name + "_emit_burst"
    burst.scale = (1.25, 1.25, 0.7)
    bpy.context.view_layer.objects.active = burst
    bpy.ops.object.transform_apply(scale=True)
    fb = _flow(burst, "BOTH", fuel=1.3, temp=2.2, density=0.6, smoke_color=(0.06, 0.06, 0.06),
               velocity=(0, 0, 2.6 * math.sqrt(size)), surface=2.0, texture_seed=7, tex_size=0.5,
               subframes=2)
    # stationary emitter (moving it would inject its motion as velocity): switch the
    # emission on for 6 frames by keyframing the amounts (constant interpolation)
    dp = 'modifiers["Fluid"].flow_settings.'
    on = {"fuel_amount": 1.3, "density": 1.0, "temperature": 2.2, "velocity_coord": fb.velocity_coord[:]}
    off = {"fuel_amount": 0.0, "density": 0.0, "temperature": 0.0, "velocity_coord": (0.0, 0.0, 0.0)}
    for fr, vals in ((f0 + sh, off), (start_frame + sh, on), (start_frame + 6 + sh, off)):
        for k, v in vals.items():
            setattr(fb, k, v)
            burst.keyframe_insert(dp + k, frame=fr)
    for fc in burst.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"
    objs.append(burst)
    if linger:
        # burning oil on the burner/pot side: a ring that keeps feeding flames
        bpy.ops.mesh.primitive_torus_add(major_radius=0.2 * size, minor_radius=0.05 * size,
                                         location=P + Vector((0, 0, 0.03)))
        ring = _link(bpy.context.object, coll)
        ring.name = name + "_emit_linger"
        fr_ = _flow(ring, "BOTH", fuel=0.9, temp=1.4, density=0.8, texture_seed=8, tex_size=0.4)
        _animate_texture_offset(fr_, f0 + sh, f1 + sh, 0.05)
        # starts with the burst and calms down
        for fr, v in ((f0, 0.0), (start_frame - 1, 0.0), (start_frame, 1.4), (start_frame + 12, 1.0),
                      (start_frame + 30, 0.7)):
            fr_.fuel_amount = v
            fr_.density = 0.8 if v else 0.0
            fr_.temperature = 1.4 if v else 0.0
            for k in ("fuel_amount", "density", "temperature"):
                ring.keyframe_insert(f'modifiers["Fluid"].flow_settings.{k}', frame=fr + sh)
        objs.append(ring)
    lts = []
    if light:
        lo = _light(name + "_flash", "POINT", P + Vector((0, 0, 0.7 * size)), FIRE_RGB, coll, size=0.5 * size)
        n = f1 - f0 + 1
        base = flicker(n, seed=21, base=1.0, amount=0.22, speed=1.3)
        vals = []
        for i in range(n):
            t = (f0 + i - start_frame) / FPS
            if t < 0:
                env = 0.0
            elif t < 0.1:
                env = t / 0.1 * 2000
            else:
                env = 400 + 1600 * math.exp(-(t - 0.1) / 0.3)
            if not linger and t > 0.6:
                env *= max(0.0, 1 - (t - 0.6) / 0.5)
            vals.append(env * (base[i] if t > 0.15 else 1.0) * size * size)
        _key_energy(lo, f0, vals)
        lts.append(lo)
        objs.append(lo)
    return {"domain": dom, "volume": vo, "objects": objs, "lights": lts, "cache": cache,
            "frame_start": f0, "frame_end": f1}


# --------------------------------------------------------------------------
# 1c. propane burner ring flame (no sim: volumetric jets, renders anywhere)
# --------------------------------------------------------------------------
def burner_flame(pos, radius=0.085, jets=28, jet_height=0.05, start_frame=1, end_frame=600,
                 light=True, name="burner_flame"):
    """Ring of small blue propane jets centred on `pos` (top of the burner head,
    under the pot).  Animated turbulence + light flicker.  Returns dict."""
    import bmesh
    from mathutils import Matrix
    coll = _coll()
    P = Vector(pos)
    mat = _flame_cone_material()
    root = bpy.data.objects.new(name, None)
    root.location = P
    root.empty_display_size = radius
    coll.objects.link(root)
    rnd = random.Random(5)
    jets_obs = []
    for i in range(jets):
        a = 2 * math.pi * i / jets
        h = jet_height * rnd.uniform(0.85, 1.15)
        rb = jet_height * 0.22
        me = bpy.data.meshes.new(f"{name}_jet{i}")
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=rb, radius2=rb * 0.15, depth=h)
        for v in bm.verts:
            v.co.z += h / 2
        bm.to_mesh(me)
        bm.free()
        jo = bpy.data.objects.new(f"{name}_jet{i}", me)
        jo.data.materials.append(mat)
        coll.objects.link(jo)
        jo.parent = root
        # sit on the ring, lean ~20 deg outward like a real ring burner
        jo.matrix_parent_inverse = Matrix.Identity(4)
        jo.location = (math.cos(a) * radius, math.sin(a) * radius, 0)
        jo.rotation_euler = (0, math.radians(rnd.uniform(18, 30)), a)
        jo.visible_shadow = False
        jets_obs.append(jo)
    # flicker: animate the noise W through a driver-free keyframe
    for nd_name in ("w_time",):
        nd = mat.node_tree.nodes[nd_name]
        w = nd.inputs[2]
        w.default_value = 0.0
        w.keyframe_insert("default_value", frame=start_frame)
        w.default_value = (end_frame - start_frame) / FPS * 2.5
        w.keyframe_insert("default_value", frame=end_frame)
    for fc in mat.node_tree.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    objs, lts = [root] + jets_obs, []
    if light:
        lo = _light(name + "_light", "POINT", P + Vector((0, 0, 0.02)), BLUE_RGB, coll, size=radius)
        _key_energy(lo, start_frame, flicker(end_frame - start_frame + 1, seed=31, base=6.0, amount=0.12,
                                             speed=2.0))
        lts.append(lo)
        objs.append(lo)
    return {"domain": None, "objects": objs, "lights": lts, "cache": None,
            "frame_start": start_frame, "frame_end": end_frame}


# --------------------------------------------------------------------------
# 1d. smoke plume (after the fire, lawn beat)
# --------------------------------------------------------------------------
def smoke_plume(pos, start_frame, end_frame, width=3.2, outward=(0, -1, 0), height=9.0,
                preroll=60, res=128, noise=2, glow=True, cache_dir=None, name="smoke_plume"):
    """Smoking garage after the fire: grey-black smoke rising from the door top and
    roof edge at `pos` (bottom-middle of the door opening), with a soft flickering
    orange glow from inside the doorway.  Returns dict."""
    coll = _coll()
    side, out = _basis(outward)
    C = Vector(pos)
    f0 = start_frame - preroll
    f1 = end_frame
    half = width / 2 + 2.2

    def W(s_, o_, z_):
        return C + side * s_ + out * o_ + Vector((0, 0, z_))

    pa, pb = W(-half, -1.6, 0.0), W(half, 3.4, height)
    p0 = tuple(min(a, b) for a, b in zip(pa, pb))
    p1 = tuple(max(a, b) for a, b in zip(pa, pb))
    cache = _cache_dir(name, cache_dir)
    mat = fire_material(name + "_mat", smoke_density=3.0, smoke_color=(0.16, 0.156, 0.152),
                        flame_strength=8.0, suffix="_noise" if noise else "",
                        density_range=(0.15, 0.7), scatter=2.5, absorb=1.56)
    sh = max(0, 1 - f0)
    dom, vo = _domain(name, p0, p1, coll, res, cache, f0, f1, sh, noise=noise,
                  noise_strength=1.0, mat=mat, vorticity=0.25, alpha=0.0, beta=3.5,
                  use_dissolve_smoke=True, dissolve_speed=120, use_dissolve_smoke_log=True,
                  burning_rate=0.5, flame_smoke=1.0, flame_max_temp=1.6,
                  use_collision_border_bottom=True)
    objs = [dom, vo]
    # smoke pours from under the door lintel and from the roof edge
    pa, pb = W(-width / 2, -0.5, 1.6), W(width / 2, 0.15, 2.15)
    e1 = _aabb_box(name + "_emit_door", tuple(min(a, b) for a, b in zip(pa, pb)),
                   tuple(max(a, b) for a, b in zip(pa, pb)), coll)
    s1 = _flow(e1, "SMOKE", temp=2.2, density=1.0, smoke_color=(0.1, 0.1, 0.1), texture_seed=4,
               tex_size=0.8)
    _animate_texture_offset(s1, f0 + sh, f1 + sh, 0.03)
    pa, pb = W(-width / 2 - 0.4, 0.0, 2.9), W(width / 2 + 0.4, 0.4, 3.1)
    e2 = _aabb_box(name + "_emit_roof", tuple(min(a, b) for a, b in zip(pa, pb)),
                   tuple(max(a, b) for a, b in zip(pa, pb)), coll)
    s2 = _flow(e2, "SMOKE", temp=1.8, density=0.7, smoke_color=(0.12, 0.12, 0.12), texture_seed=5,
               tex_size=0.6)
    _animate_texture_offset(s2, f0 + sh, f1 + sh, 0.04)
    objs += [e1, e2]
    lts = []
    if glow:
        n = f1 - f0 + 1
        for nm, loc, e, seed in (("glow_in", W(0, -0.8, 0.8), 500, 41), ("glow_top", W(0, 0.4, 2.3), 350, 42)):
            lo = _light(f"{name}_{nm}", "POINT", loc, FIRE_RGB, coll, size=0.9)
            _key_energy(lo, f0, flicker(n, seed=seed, base=e, amount=0.22, speed=0.8))
            lts.append(lo)
            objs.append(lo)
    return {"domain": dom, "volume": vo, "objects": objs, "lights": lts, "cache": cache,
            "frame_start": f0, "frame_end": f1}


# --------------------------------------------------------------------------
# render settings that suit these volumes (call on the final scene if wanted)
# --------------------------------------------------------------------------
def volume_render_settings(scene=None, samples=64):
    sc = scene or bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_denoising = True
    cy.volume_bounces = 0
    cy.volume_step_rate = 2.0
    cy.volume_max_steps = 256
    sc.render.use_motion_blur = False
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    return sc

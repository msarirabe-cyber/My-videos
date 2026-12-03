"""scene 13 helpers (lights out): lit windows that die in a wave, Nishita sunset sky, hill terrain, circling plane,
street lamps along the scenes 10-11 street."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))

def _wave_value(nt, keys):
    v = nt.nodes.new('ShaderNodeValue'); v.name = 'WAVE'
    for f, x in keys: v.outputs[0].default_value = x; v.outputs[0].keyframe_insert('default_value', frame=f)
    return v

def windows_wave(objs, keys, axis='Y', color=(1.0, 0.72, 0.4), strength=3.0, density=0.55, uv_cells=9.0, mode='facade',
                 voronoi_scale=None, lit_below=True):
    """warm lit windows on textured facades. mode 'facade': a window = bright, not-reddish texel (glass) inside a
    random 'lit' cell of the UV grid; mode 'city': lit cells of a fine voronoi in object space (tiny windows far away).
    The light is on while the object's world position along `axis` (Object Info location for 'facade', the shaded
    point for 'city') is below the keyed WAVE value (keys: [(frame, value)]); the wave moving down = lights die
    from far to near."""
    done = set()
    for o in objs:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            m = s.material
            if not m or m.name in done or not m.use_nodes: continue
            done.add(m.name); nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
            if b is None: continue
            tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.outputs[0].is_linked), None)
            L = nt.links
            if mode == 'facade' and (tex is None or tex.image is None or not tex.image.name.lower().startswith(('building', 'brick'))):
                continue
            if mode == 'facade' and tex is not None:
                sep = nt.nodes.new('ShaderNodeSeparateColor'); L.new(tex.outputs[0], sep.inputs[0])
                # glass: blue >= red - 0.03 and brightness > 0.42
                d = nt.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; L.new(sep.outputs[2], d.inputs[0]); L.new(sep.outputs[0], d.inputs[1])
                g1 = nt.nodes.new('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; g1.inputs[1].default_value = 0.015; L.new(d.outputs[0], g1.inputs[0])
                g2a = nt.nodes.new('ShaderNodeMath'); g2a.operation = 'GREATER_THAN'; g2a.inputs[1].default_value = 0.16; L.new(sep.outputs[1], g2a.inputs[0])
                g2b = nt.nodes.new('ShaderNodeMath'); g2b.operation = 'LESS_THAN'; g2b.inputs[1].default_value = 0.6; L.new(sep.outputs[1], g2b.inputs[0])
                g2 = nt.nodes.new('ShaderNodeMath'); g2.operation = 'MULTIPLY'; L.new(g2a.outputs[0], g2.inputs[0]); L.new(g2b.outputs[0], g2.inputs[1])
                gl = nt.nodes.new('ShaderNodeMath'); gl.operation = 'MULTIPLY'; L.new(g1.outputs[0], gl.inputs[0]); L.new(g2.outputs[0], gl.inputs[1])
                uv = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = uv_cells
                L.new(uv.outputs['UV'], vo.inputs['Vector']); cell = vo.outputs['Color']
                lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = density; L.new(cell, lt.inputs[0])
                lit = nt.nodes.new('ShaderNodeMath'); lit.operation = 'MULTIPLY'; L.new(gl.outputs[0], lit.inputs[0]); L.new(lt.outputs[0], lit.inputs[1]); lit = lit.outputs[0]
                oi = nt.nodes.new('ShaderNodeObjectInfo'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(oi.outputs['Location'], sp.inputs[0])
            else:
                tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = voronoi_scale or 90.0
                L.new(tc.outputs['Object'], vo.inputs['Vector'])
                lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = density; L.new(vo.outputs['Color'], lt.inputs[0]); lit = lt.outputs[0]
                ge = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], sp.inputs[0])
            w = _wave_value(nt, keys)
            c = nt.nodes.new('ShaderNodeMath'); c.operation = 'LESS_THAN' if lit_below else 'GREATER_THAN'
            L.new(sp.outputs['XYZ'.index(axis)], c.inputs[0]); L.new(w.outputs[0], c.inputs[1])
            mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(lit, mu.inputs[0]); L.new(c.outputs[0], mu.inputs[1])
            st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength; L.new(mu.outputs[0], st.inputs[0])
            b.inputs['Emission Color'].default_value = (*color, 1); L.new(st.outputs[0], b.inputs['Emission Strength'])
            if nt.animation_data and nt.animation_data.action:
                for fc in nt.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def nishita(keys_elev, rot_deg=0.0, strength=0.6, keys_strength=None, blue_keys=None):
    """physical sky with the sun disc; keys_elev [(frame, elevation deg)] - the sun sets below the horizon."""
    w = bpy.data.worlds.new('SKY'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA'
    sk.sun_disc = True; sk.sun_size = math.radians(3.0); sk.sun_intensity = 0.6; sk.altitude = 30; sk.air_density = 1.4; sk.dust_density = 3.0
    sk.sun_rotation = math.radians(rot_deg)
    for f, e in keys_elev: sk.sun_elevation = math.radians(e); sk.keyframe_insert('sun_elevation', frame=f)
    ad = nt.nodes.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; ad.name = 'BLUE'
    ad.inputs[7].default_value = (0.05, 0.09, 0.28, 1); ad.inputs['Factor'].default_value = 0.0
    for f, k in (blue_keys or []): ad.inputs['Factor'].default_value = k; ad.inputs['Factor'].keyframe_insert('default_value', frame=f)
    nt.links.new(sk.outputs[0], ad.inputs[6]); nt.links.new(ad.outputs[2], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    for f, s in (keys_strength or []): bg.inputs['Strength'].default_value = s; bg.inputs['Strength'].keyframe_insert('default_value', frame=f)
    return w, sk, bg

def hill(name='HILL', size=3000.0, top=7.0, radius=45.0, res=120):
    """grass hill (top at the origin) on a wide plain that runs out to the horizon."""
    import bmesh
    from build import mat, noise_image
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=res, y_segments=res, size=1.0)
    for v in bm.verts:
        x, y = v.co.x, v.co.y; s = np.sign(x) * abs(x) ** 2.2, np.sign(y) * abs(y) ** 2.2   # dense in the middle
        X, Y = s[0] * size / 2, s[1] * size / 2; r = math.hypot(X, Y)
        v.co = Vector((X, Y, top * math.exp(-(r / radius) ** 2) + 0.15 * math.sin(X * 0.21) * math.cos(Y * 0.17)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat('grass', (0.17, 0.26, 0.08), rough=0.95, img=noise_image('grassn', (0.17, 0.26, 0.08), 0.05, 32, 3)))
    for p in me.polygons: p.use_smooth = True
    return o

def ground_at(x, y, objs=None):
    dg = bpy.context.evaluated_depsgraph_get()
    r = bpy.context.scene.ray_cast(dg, Vector((x, y, 200)), Vector((0, 0, -1)))
    return r[1].z if r[0] else 0.0

def circle_plane(obj, f0, f1, center, radius, z, deg0, deg_per_s, fps=24, bank=18.0):
    """fly obj (nose along its local -Y? measured below) on a circle, banked into the turn."""
    for f in range(f0, f1 + 1, 2):
        a = math.radians(deg0 + deg_per_s * (f - f0) / fps)
        p = Vector(center) + Vector((radius * math.cos(a), radius * math.sin(a), z))
        tan = Vector((-math.sin(a), math.cos(a), 0)) * (1 if deg_per_s > 0 else -1)
        obj.location = p
        obj.rotation_euler = (0, math.radians(-bank if deg_per_s > 0 else bank), math.atan2(tan.y, tan.x) + obj.get('nose_off', 0.0))
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def eevee_glass(names=('TW_glass', 'PP_glass'), alpha=0.12):
    """EEVEE refracts only the world probe through transmissive glass (the plane / tower outside vanished):
    make the window glass a thin alpha-blended pane instead."""
    for n in names:
        m = bpy.data.materials.get(n)
        if m is None: continue
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 0.0
        b.inputs['Alpha'].default_value = alpha; b.inputs['Roughness'].default_value = 0.05
        if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
        if hasattr(m, 'blend_method'): m.blend_method = 'BLEND'
        m.use_backface_culling = False

def finish_cycles(OUT, F0, F1, MODE, set_objs, other_objs, char_meshes, STEP=1, samples=12):
    """shot34.finish with Cycles (CPU) instead of EEVEE: EEVEE on this container's software GL is far slower.
    Same PS1 pass, Standard view, no motion blur, OpenImageDenoise."""
    import shot34
    from build import ps1_apply, ps1
    sc = bpy.context.scene
    shot34.smooth_heads()
    if MODE in ('ps1', 'blend', 'final'):
        ps1_apply([o for o in set_objs if o.type == 'MESH'], 128, 0.5)
        oo = [o for o in other_objs if o.type == 'MESH']
        ps1.textures(oo, 64); ps1.wobble(oo + char_meshes)
    if MODE == 'blend':
        sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'shot.blend')); os._exit(0)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4; sc.cycles.use_adaptive_sampling = True
    sc.render.use_motion_blur = False; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
    sc.render.filter_size = 0.01 if MODE == 'final' else 1.5     # final: no anti-aliasing
    W, H = (480, 270) if MODE == 'ps1' else (960, 540)
    sc.render.resolution_x, sc.render.resolution_y = W, H
    os.makedirs(os.path.join(OUT, 'lo'), exist_ok=True); os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
    for f in range(F0, F1 + 1, STEP):
        sc.frame_set(f); p = os.path.join(OUT, 'lo', '%04d.png' % f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        ps1.post(p, os.path.join(OUT, 'frames', '%04d.png' % f), (960, 540))
    os._exit(0)

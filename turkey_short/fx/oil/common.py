"""Shared helpers for the turkey_short oil / frost FX scripts (Blender 4.2, bpy module).

Units: metres, Z up, 30 fps. Nothing here builds characters.
Poly Haven (CC0) files are cached in ~/.cache/polyhaven (not in the repo).
"""
import bpy, bmesh, math, os, subprocess, urllib.request
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PH_CACHE = os.path.expanduser("~/.cache/polyhaven")
FPS = 30


# --------------------------------------------------------------------- scene
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.unit_settings.system = 'METRIC'
    return sc


def setup_render(res=(720, 1280), samples=64, engine='CYCLES', look='AgX - Punchy'):
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False          # CLAUDE.md: never motion blur
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 10
    sc.cycles.transmission_bounces = 10
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.volume_bounces = 1
    sc.cycles.volume_step_rate = 1.0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.render.threads_mode = 'AUTO'
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = look
    except TypeError:
        pass
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    return sc


def ph_file(asset, url_kind, fname):
    """Download a Poly Haven file (CC0) into the cache, return the local path."""
    os.makedirs(PH_CACHE, exist_ok=True)
    p = os.path.join(PH_CACHE, fname)
    if not os.path.exists(p):
        url = f"https://dl.polyhaven.org/file/ph-assets/{url_kind}/{fname}"
        if url_kind == 'HDRIs':
            url = f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/{fname.split('_')[-1].split('.')[0]}/{fname}"
        urllib.request.urlretrieve(url, p)
    return p


def ph_hdri(name, res='2k'):
    return ph_file(name, 'HDRIs', f"{name}_{res}.hdr")


def ph_tex(name, kind, res='2k', ext='jpg'):
    """kind: diff, nor_gl, rough, disp, arm"""
    fname = f"{name}_{kind}_{res}.{ext}"
    os.makedirs(PH_CACHE, exist_ok=True)
    p = os.path.join(PH_CACHE, fname)
    if not os.path.exists(p):
        url = f"https://dl.polyhaven.org/file/ph-assets/Textures/{ext}/{res}/{name}/{fname}"
        urllib.request.urlretrieve(url, p)
    return p


def world_hdri(name='abandoned_garage', strength=1.0, rot_z=0.0, res='2k'):
    w = bpy.data.worlds.new('World') if not bpy.context.scene.world else bpy.context.scene.world
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value[2] = rot_z
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(ph_hdri(name, res), check_existing=True)
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    return w


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def add_camera(loc, target, lens=50, dof_dist=None, fstop=2.8, name='Cam'):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cd.sensor_width = 36; cd.sensor_fit = 'AUTO'
    cd.clip_start = 0.01
    cam = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(cam)
    cam.location = loc; look_at(cam, target)
    if dof_dist is not None:
        cd.dof.use_dof = True; cd.dof.focus_distance = dof_dist; cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = cam
    return cam


def key_cam(cam, frame, loc, target, focus=None):
    cam.location = loc; look_at(cam, target)
    cam.keyframe_insert('location', frame=frame); cam.keyframe_insert('rotation_euler', frame=frame)
    if focus is not None:
        cam.data.dof.focus_distance = focus
        cam.data.dof.keyframe_insert('focus_distance', frame=frame)


def ease_all(obj, interp='BEZIER'):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = interp; k.easing = 'AUTO'


def area_light(name, loc, target, power, size=1.0, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.size = size; ld.color = color
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o)
    o.location = loc; look_at(o, target); return o


def floor_plane(size=6, tex='concrete_floor_worn_001', z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    f = bpy.context.active_object; f.name = 'Floor'
    m = bpy.data.materials.new('Floor'); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (size / 2.0,) * 3
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    try:
        d = nt.nodes.new('ShaderNodeTexImage'); d.image = bpy.data.images.load(ph_tex(tex, 'diff'))
        r = nt.nodes.new('ShaderNodeTexImage'); r.image = bpy.data.images.load(ph_tex(tex, 'rough'))
        r.image.colorspace_settings.name = 'Non-Color'
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(ph_tex(tex, 'nor_gl'))
        n.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        for t in (d, r, n):
            nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        nt.links.new(d.outputs['Color'], bs.inputs['Base Color'])
        nt.links.new(r.outputs['Color'], bs.inputs['Roughness'])
        nt.links.new(n.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    except Exception as e:
        print('floor texture failed', e)
        bs.inputs['Base Color'].default_value = (0.3, 0.3, 0.3, 1)
    f.data.materials.append(m)
    return f


# --------------------------------------------------------------------- mesh helpers
def lathe(name, profile, segments=96, closed=False, smooth_angle=40):
    """Spin a (r, z) profile around Z. Returns the object (origin at 0,0,0)."""
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0, z)) for r, z in profile]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    if closed:
        edges.append(bm.edges.new((verts[-1], verts[0])))
    geom = verts + edges
    bmesh.ops.spin(bm, geom=geom, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau,
                   steps=segments, use_merge=True, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    smooth(ob, smooth_angle)
    return ob


def smooth(ob, angle=40):
    for p in ob.data.polygons:
        p.use_smooth = True
    if angle is not None and hasattr(ob.data, 'set_sharp_from_angle'):
        ob.data.set_sharp_from_angle(angle=math.radians(angle))


def rounded_profile_circle(cx, cz, r, a0, a1, n=8):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def tube_curve(name, points, radius, resolution=12, mat=None, bevel_res=4, smooth_pts=True):
    """A round tube (pipe, rod, hose) along points. points are world-space tuples."""
    cd = bpy.data.curves.new(name, 'CURVE'); cd.dimensions = '3D'
    cd.bevel_depth = radius; cd.bevel_resolution = bevel_res; cd.use_fill_caps = True
    cd.resolution_u = resolution
    sp = cd.splines.new('BEZIER' if smooth_pts else 'POLY')
    if smooth_pts:
        sp.bezier_points.add(len(points) - 1)
        for bp, p in zip(sp.bezier_points, points):
            bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    else:
        sp.points.add(len(points) - 1)
        for bp, p in zip(sp.points, points):
            bp.co = (*p, 1)
    ob = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(ob)
    if mat:
        cd.materials.append(mat)
    return ob


def to_mesh(ob):
    """Convert curve/metaball/anything to a real mesh object (modifiers applied)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    new = bpy.data.objects.new(ob.name, me)
    bpy.context.scene.collection.objects.link(new)
    new.matrix_world = ob.matrix_world.copy()
    mats = [s.material for s in ob.material_slots]
    name = ob.name
    bpy.data.objects.remove(ob)
    new.name = name
    if not me.materials:
        for m in mats:
            me.materials.append(m)
    return new


def bevel(ob, width=0.002, segments=3, angle=30):
    m = ob.modifiers.new('Bevel', 'BEVEL'); m.width = width; m.segments = segments
    m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); m.harden_normals = False
    return m


def subsurf(ob, levels=1, render=2):
    m = ob.modifiers.new('Subsurf', 'SUBSURF'); m.levels = levels; m.render_levels = render
    return m


def join(objs, name):
    objs = [o for o in objs if o]
    for o in objs:
        if o.type != 'MESH':
            objs[objs.index(o)] = to_mesh(o)
    base = objs[0]
    with bpy.context.temp_override(active_object=base, selected_editable_objects=objs,
                                   object=base, selected_objects=objs):
        bpy.ops.object.join()
    base.name = name
    return base


def apply_mods(ob):
    for m in list(ob.modifiers):
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=m.name)


def parent_keep(child, parent):
    mw = child.matrix_world.copy(); child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted(); child.matrix_world = mw


def empty(name, loc, parent=None, size=0.02):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size
    bpy.context.scene.collection.objects.link(e); e.location = loc
    if parent:
        e.parent = parent
    return e


# --------------------------------------------------------------------- node helpers
class NT:
    """Tiny node-tree builder: n = NT(tree); a = n.new('ShaderNodeMath', operation='MULTIPLY', inputs={1: 2.0})"""
    def __init__(self, tree):
        self.t = tree; self.x = 0

    def new(self, typ, inputs=None, **props):
        nd = self.t.nodes.new(typ)
        nd.location = (self.x, 0); self.x += 180
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (inputs or {}).items():
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, nd.inputs[k])
            else:
                nd.inputs[k].default_value = v
        return nd

    def link(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.t.nodes.new('ShaderNodeMath'); nd.operation = op; nd.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, nd.inputs[i])
            else:
                nd.inputs[i].default_value = v
        return nd.outputs[0]

    def vmath(self, op, a, b=None, scale=None, c=None):
        nd = self.t.nodes.new('ShaderNodeVectorMath'); nd.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, nd.inputs[i])
            else:
                nd.inputs[i].default_value = v
        if scale is not None:
            if isinstance(scale, bpy.types.NodeSocket):
                self.t.links.new(scale, nd.inputs['Scale'])
            else:
                nd.inputs['Scale'].default_value = scale
        return nd.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else nd.outputs['Vector']


def frame_driver(socket_owner, data_path, expr='frame/30', index=-1):
    """Drive a property with the frame number (simple expression -> works without autoexec)."""
    fc = socket_owner.driver_add(data_path, index) if index >= 0 else socket_owner.driver_add(data_path)
    fc.driver.type = 'SCRIPTED'; fc.driver.expression = expr
    return fc


def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, NT(m.node_tree), m.node_tree.nodes['Principled BSDF']


# --------------------------------------------------------------------- render
def render_still(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def render_mp4(path, f0, f1, tmpdir=None, crf=18):
    sc = bpy.context.scene
    tmpdir = tmpdir or os.path.splitext(path)[0] + '_frames'
    os.makedirs(tmpdir, exist_ok=True)
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.filepath = os.path.join(tmpdir, 'f_')
    bpy.ops.render.render(animation=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-start_number', str(f0),
                    '-i', os.path.join(tmpdir, 'f_%04d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', str(crf), path], check=True)
    return path, tmpdir


def contact_sheet(frames_dir, out, cols=6, every=1):
    """Tile all frames into one image with frame numbers (uses ffmpeg)."""
    files = sorted(f for f in os.listdir(frames_dir) if f.endswith('.png'))[::every]
    rows = math.ceil(len(files) / cols)
    first = int(files[0][2:6])
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-start_number', str(first), '-framerate', '30',
                    '-i', os.path.join(frames_dir, 'f_%04d.png'),
                    '-vf', f"select='not(mod(n\\,{every}))',scale=180:-1,drawtext=text='%{{eif\\:n*{every}+{first}\\:d}}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black,tile={cols}x{rows}",
                    '-frames:v', '1', out], check=True)
    return out


def shadow_pass(mat, tint=(1, 1, 1)):
    """Let shadow rays pass a refractive surface (light reaches what is under clear oil / ice
    without needing caustics). Wraps the current Surface output in a mix with a transparent BSDF."""
    nt = mat.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    lk = out.inputs['Surface'].links[0]
    src = lk.from_socket
    lp = nt.nodes.new('ShaderNodeLightPath')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint, 1)
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0])
    nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return mat

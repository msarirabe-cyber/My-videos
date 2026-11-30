"""Oven Phone short - shared scene builder (apartment, Cool Man, props, lights).
Run with the bpy==4.2.0 python. Units: metres. Apartment floor = z 0."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

REPO = '/home/user/My-videos'
VID = REPO + '/oven_phone_short'
sys.path.insert(0, REPO + '/mocap'); sys.path.insert(0, REPO + '/mocap/examples')
import mocap
import scene_utils as su

APT_SCALE = 0.0115          # model units (cm, slightly small) -> metres; counter top 0.87 m, table 0.77 m
APT_FLOOR = 13.88           # model floor height


def A(x, y, z=None):
    """model coordinates (cm) -> world metres"""
    if z is None:
        return Vector((x * APT_SCALE, y * APT_SCALE))
    return Vector((x * APT_SCALE, y * APT_SCALE, (z - APT_FLOOR) * APT_SCALE))


# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------
def pmat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0, trans=0.0, ior=1.45, coat=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Coat Weight'].default_value = coat
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


def brushed_steel(name='steel'):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = pmat(name, (0.62, 0.63, 0.64), 0.32, 1.0)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 400)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 2
    ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['To Min'].default_value = 0.25; ramp.inputs['To Max'].default_value = 0.4
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Value']); nt.links.new(ramp.outputs['Result'], b.inputs['Roughness'])
    return m


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def mesh_obj(name, bm, mat=None, parent=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    if mat:
        if isinstance(mat, (list, tuple)):
            for mm in mat:
                me.materials.append(mm)
        else:
            me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def rbox(name, size, loc=(0, 0, 0), bevel=0.004, mat=None, parent=None, segs=3, rot=(0, 0, 0)):
    """rounded (bevelled) box, size = full extents"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = mesh_obj(name, bm, mat, parent)
    o.location = loc; o.rotation_euler = rot
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = segs; md.limit_method = 'NONE'
        md.harden_normals = False
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


def cyl(name, r, h, loc=(0, 0, 0), mat=None, parent=None, segs=48, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=h)
    o = mesh_obj(name, bm, mat, parent, smooth=True)
    o.location = loc; o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


# --------------------------------------------------------------------------
# apartment
# --------------------------------------------------------------------------
def load_apartment():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=REPO + '/assets/buildings/modern_apartment_interior/Modern_apartment_interior.usdz')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('Apartment', None); link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    # 'Material2' is a corrupted copy of the room shell (USD 65534-vertex truncation: faces
    # join the wrong vertices -> black/white stripes and triangles everywhere). The intact
    # shell is 'Material2.001', so drop the broken one.
    # 'Material2.001' (black, downward-facing) lies exactly on the counter/table tops -> z-fighting ribs.
    for nm in ('Material2', 'Material2.001'):
        bad = bpy.data.objects.get(nm)
        if bad:
            new = [o for o in new if o != bad]
            bpy.data.objects.remove(bad, do_unlink=True)
    root.scale = (APT_SCALE,) * 3
    root.location = (0, 0, -APT_FLOOR * APT_SCALE)
    bpy.context.view_layer.update()
    for o in new:
        if o.type == 'MESH':
            # the USD's custom normals are broken on many faces (black/white triangles): use real face normals
            me = o.data
            if me.has_custom_normals:
                me.free_normals_split() if hasattr(me, 'free_normals_split') else None
                bpy.context.view_layer.objects.active = o
                with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
                    bpy.ops.mesh.customdata_custom_splitnormals_clear()
            for p in me.polygons:
                p.use_smooth = False
            for ms in o.material_slots:
                if ms.material and ms.material.use_nodes:
                    b = ms.material.node_tree.nodes.get('Principled BSDF') or next(
                        (n for n in ms.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if b and b.inputs['Roughness'].default_value < 0.25 and not b.inputs['Roughness'].is_linked:
                        b.inputs['Roughness'].default_value = 0.35
    return root, new


def apt_obj(name):
    """the USD import names meshes Material2/Material3.0xx after their prim"""
    return bpy.data.objects.get(name)


# --------------------------------------------------------------------------
# The Fool (the idiot) - assets/characters/the_fool (FBX, Rigify metarig)
# --------------------------------------------------------------------------
FOOL = REPO + '/assets/characters/the_fool'
BONE_RENAME = {'spine': 'Hips', 'spine.001': 'Spine', 'spine.002': 'Spine1', 'spine.003': 'Spine2',
               'spine.004': 'Neck', 'spine.006': 'Head'}


def load_man(at=(0, 0, 0), height=1.78, name='Fool'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=FOOL + '/source/The Fool Character Model.fbx')
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == 'ARMATURE')
    arm.name = name
    # bone names the mocap retarget understands (vertex groups follow the rename)
    for old, nw in BONE_RENAME.items():
        if old in arm.data.bones:
            arm.data.bones[old].name = nw
    # drop the rig's own idle clip (mocap replaces it)
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
    for a in list(bpy.data.actions):
        if a.name.startswith('metarig') and 'idle' in a.name:     # only the FBX's own clip
            bpy.data.actions.remove(a)
    # relink textures (the FBX names differ from the files on disk)
    tex = {'BaseColor': 'Base', 'Normal': 'Norm', 'Roughness': 'Roug', 'Metallic': 'Meta'}
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                nm = n.image.name
                f = None
                if 'Teeth' in nm:
                    f = 'Teeth_Base_Color.png'
                else:
                    for k, v in tex.items():
                        if k in nm:
                            f = f'The_Fool_Character_Model_(1)_Material_{v}.png'
                if f:
                    n.image.filepath = FOOL + '/textures/' + f
                    n.image.reload()
                    if f.endswith(('Norm.png', 'Roug.png', 'Meta.png')):
                        n.image.colorspace_settings.name = 'Non-Color'
    meshes = [o for o in new if o.type == 'MESH']
    natural_colors(arm, meshes)
    import fingers
    body = next(o for o in meshes if any(m and 'Fool' in m.name for m in o.data.materials))
    fingers.rig_fingers(arm, body)       # the rig has no finger bones: add them (see fingers.py)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes)
    s = height / (hi[2] - lo[2])
    arm.scale = [v * s for v in arm.scale]
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes)
    c = (lo + hi) / 2
    arm.location = arm.location + Vector((at[0] - c[0], at[1] - c[1], at[2] - lo[2]))
    bpy.context.view_layer.update()
    return arm, arm, meshes


def tint(m, color, keep_detail=0.4, rough=None):
    """replace the texture's colour with `color`, keeping its shading detail (folds, pores)"""
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    lk = b.inputs['Base Color'].links
    src = lk[0].from_socket if lk else None
    rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*color, 1)
    if src is not None:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.6
        mr.inputs['To Min'].default_value = 1 - keep_detail; mr.inputs['To Max'].default_value = 1 + keep_detail * 0.6
        nt.links.new(bw.outputs[0], mr.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        nt.links.new(rgb.outputs[0], mul.inputs[6]); nt.links.new(mr.outputs['Result'], mul.inputs[7])
        nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(rgb.outputs[0], b.inputs['Base Color'])
    if rough is not None:
        b.inputs['Roughness'].default_value = rough


SKIN = (0.44, 0.21, 0.115)
HAIR = (0.045, 0.028, 0.016)
IRIS = (0.16, 0.08, 0.03)


def natural_colors(arm, meshes):
    """The Fool is authored grey-skinned with white hair and orange eyes. Give him a normal
    skin tone, brown hair and brown eyes: the head/neck/hand faces get their own skin
    material (texture shading kept), the crest of the head gets a hair material."""
    body = next(o for o in meshes if any(m and 'Fool' in m.name for m in o.data.materials))
    base = body.data.materials[0]
    skin = base.copy(); skin.name = 'Fool: Skin'
    hair = base.copy(); hair.name = 'Fool: Hair'
    tint(skin, SKIN, keep_detail=0.35)
    tint(hair, HAIR, keep_detail=0.5, rough=0.55)
    for m, sss in ((skin, 0.15), (hair, 0.0)):
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for k in ('Metallic',):
            for l in list(b.inputs[k].links):
                m.node_tree.links.remove(l)
            b.inputs[k].default_value = 0.0
        b.inputs['Subsurface Weight'].default_value = sss
        for n in m.node_tree.nodes:
            if n.type == 'NORMAL_MAP':
                n.inputs['Strength'].default_value = 0.25   # the baked normal map shows hard facets on the skin
        b.inputs['Subsurface Radius'].default_value = (0.01, 0.004, 0.002)
    body.data.materials.append(skin); body.data.materials.append(hair)
    i_skin, i_hair = len(body.data.materials) - 2, len(body.data.materials) - 1
    me = body.data
    gname = {g.index: g.name for g in body.vertex_groups}
    skin_bones = {'Head', 'spine.005', 'Neck', 'Jaw', 'hand.L', 'hand.R', 'Eyeball.L', 'Eyeball.R'}
    dom = []
    for v in me.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        dom.append(gname.get(best.group) if best else None)
    # classify in world space (rest pose: up = +Z, he faces -Y)
    mw = body.matrix_world
    W = [mw @ v.co for v in me.vertices]
    hv = [w for w, d in zip(W, dom) if d in ('Head', 'Jaw')]
    top, low = max(w.z for w in hv), min(w.z for w in hv)
    yc = sum(w.y for w in hv) / len(hv)
    xc = sum(w.x for w in hv) / len(hv)
    half = max(abs(w.x - xc) for w in hv)
    brow = low + (top - low) * 0.66
    ear = low + (top - low) * 0.36
    # original texture colour per face: the skin/hair were painted light, neutral grey
    img = next(n.image for n in base.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'Base' in n.image.filepath)
    iw, ih = img.size
    px = np.empty(iw * ih * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(ih, iw, 4)
    uvd = me.uv_layers.active.data

    def neutral_light(p):
        cs = []
        for li in p.loop_indices:
            u, v = uvd[li].uv
            cs.append(px[min(ih - 1, max(0, int(v * ih))), min(iw - 1, max(0, int(u * iw))), :3])
        u = sum(uvd[li].uv.x for li in p.loop_indices) / p.loop_total
        v = sum(uvd[li].uv.y for li in p.loop_indices) / p.loop_total
        cs.append(px[min(ih - 1, max(0, int(v * ih))), min(iw - 1, max(0, int(u * iw))), :3])
        c = np.mean(cs, 0)
        return c.max() - c.min() < 0.08 and c.mean() > 0.35
    for p in me.polygons:
        ds = [dom[i] for i in p.vertices]
        if sum(d in skin_bones for d in ds) * 2 < len(ds):
            continue
        if any(d in ('hand.L', 'hand.R', 'Neck') for d in ds) and not neutral_light(p):
            continue
        hd = next((d for d in ds if d in ('hand.L', 'hand.R')), None)
        if hd:
            bn = arm.data.bones[hd]
            hh, tt = arm.matrix_world @ bn.head_local, arm.matrix_world @ bn.tail_local
            ax = (tt - hh).normalized()
            cc = sum((W[i] for i in p.vertices), Vector()) / len(p.vertices)
            if (cc - hh).dot(ax) < 0.012 * (tt - hh).length / 0.08:     # sleeve cuff around the wrist
                continue
        c = sum((W[i] for i in p.vertices), Vector()) / len(p.vertices)
        head = any(d in ('Head', 'Jaw') for d in ds)
        if head and (c.z > brow or (c.z > ear and c.y > yc + 0.02 * (top - low) / 0.25 and abs(c.x - xc) < 0.62 * half) or (c.z > low + 0.22 * (top - low) and c.y > yc + 0.25 * (top - low) / 0.25 * 0.1 + 0.03 * (top - low) / 0.25 and abs(c.x - xc) < 0.7 * half)):
            p.material_index = i_hair
        else:
            p.material_index = i_skin
    for p in me.polygons:
        p.use_smooth = True
    if me.has_custom_normals:
        with bpy.context.temp_override(object=body, active_object=body, selected_objects=[body], selected_editable_objects=[body]):
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for m in bpy.data.materials:
        if m.name.startswith('Eye: Iris'):
            b = m.node_tree.nodes.get('Principled BSDF')
            if b and not b.inputs['Base Color'].is_linked:
                b.inputs['Base Color'].default_value = (*IRIS, 1)


# --------------------------------------------------------------------------
# render settings / lights
# --------------------------------------------------------------------------
def render_setup(res=(720, 1280), samples=32):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = samples
    scn.cycles.use_light_tree = False          # ~20% faster here, same look
    scn.cycles.use_adaptive_sampling = True
    scn.cycles.adaptive_threshold = 0.05
    scn.cycles.use_denoising = True
    scn.cycles.denoiser = 'OPENIMAGEDENOISE'
    scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2
    scn.cycles.transmission_bounces = 4; scn.cycles.volume_bounces = 0
    scn.cycles.caustics_reflective = False; scn.cycles.caustics_refractive = False
    scn.cycles.blur_glossy = 1.0
    scn.render.use_motion_blur = False
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.fps = 30
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
    scn.render.film_transparent = False
    w = bpy.data.worlds.new('night'); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.012, 0.02, 0.05, 1); bg.inputs[1].default_value = 1.0


def area(name, loc, rot, size, energy, color, shape='RECTANGLE', size_y=None, spread=None):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.color = color
    L.shape = shape; L.size = size; L.size_y = size_y if size_y else size
    if spread:
        L.spread = math.radians(spread)
    o = bpy.data.objects.new(name, L); link(o); o.location = loc; o.rotation_euler = rot
    return o


def point(name, loc, energy, color, radius=0.05):
    L = bpy.data.lights.new(name, 'POINT'); L.energy = energy; L.color = color; L.shadow_soft_size = radius
    o = bpy.data.objects.new(name, L); link(o); o.location = loc
    return o


def spot(name, loc, target, energy, color, size_deg=60, blend=0.6, radius=0.1):
    L = bpy.data.lights.new(name, 'SPOT'); L.energy = energy; L.color = color
    L.spot_size = math.radians(size_deg); L.spot_blend = blend; L.shadow_soft_size = radius
    o = bpy.data.objects.new(name, L); link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def aim(cam, loc, target, lens=35, roll=0.0):
    cam.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    if roll:
        cam.rotation_euler.rotate_axis('Z', math.radians(roll))
    cam.data.lens = lens


def make_cam(name='Cam'):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); link(c)
    c.data.sensor_width = 36; c.data.clip_start = 0.01; c.data.clip_end = 100
    bpy.context.scene.camera = c
    return c

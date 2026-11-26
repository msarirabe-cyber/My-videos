"""Cool Man re-clothed for the TV short: plain t-shirt, grey sweatpants, socks.
The model has no skin under its coat, so the coat mesh itself becomes the shirt:
hood and coat skirt removed, one plain cotton colour, gloves turned to skin."""
import bpy, bmesh, sys, os, numpy as np
from mathutils import Vector
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import scene_utils as su

GLTF = os.path.join(REPO, 'assets/characters/cool_man/scene.gltf')


def _noise_mat(name, base, dark, scale=180.0, rough=0.85, bump=0.15, normal_img=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*dark, 1); ramp.color_ramp.elements[1].color = (*base, 1)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.65
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    if normal_img is not None:
        it = nt.nodes.new('ShaderNodeTexImage'); it.image = normal_img; it.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
        nt.links.new(it.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bp.inputs['Normal'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _img_of(mat):
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'normal' not in n.image.name.lower():
            return n.image


def dress(meshes):
    by = {o.data.materials[0].name.split('.')[0]: o for o in meshes if o.data.materials}
    top, bottom, foot = by['Wolf3D_Outfit_Top'], by['Wolf3D_Outfit_Bottom'], by['Wolf3D_Outfit_Footwear']
    skin_img = _img_of(by['Wolf3D_Body'].data.materials[0])
    # skin tone = median of the (non-transparent) finger texture
    px = np.array(skin_img.pixels[:]).reshape(-1, 4)
    px = px[(px[:, 3] > 0.5) & (px[:, :3].mean(1) > 0.1)]
    tone = np.median(px[:, :3], 0)
    tone = tone ** 2.2 if tone.max() > 0.5 else tone   # pixels are sRGB-encoded
    skin = bpy.data.materials.new('TV_skin_hands'); skin.use_nodes = True
    sb = skin.node_tree.nodes['Principled BSDF']; sb.inputs['Base Color'].default_value = (*tone, 1)
    sb.inputs['Roughness'].default_value = 0.55
    sb.inputs['Subsurface Weight'].default_value = 0.15
    shirt = _noise_mat('TV_tshirt', (0.16, 0.27, 0.42), (0.13, 0.22, 0.35), scale=260, bump=0.08)
    # --- top: classify faces by texture colour + position (rest pose, world)
    img = _img_of(top.data.materials[0])
    tp = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)
    th, tw = tp.shape[:2]
    mw = top.matrix_world
    mwi = mw.inverted()
    hand_groups = {g.index for g in top.vertex_groups if 'Hand' in g.name}
    bm = bmesh.new(); bm.from_mesh(top.data)
    uv = bm.loops.layers.uv.active
    dl = bm.verts.layers.deform.verify()
    top.data.materials.append(skin)   # slot 1
    top.data.materials[0] = shirt

    def cut(z, keep_above):
        co = mwi @ Vector((0, 0, z)); no = (mwi.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
        kill = [f for f in bm.faces if ((mw @ f.calc_center_median()).z < z) == keep_above]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
    cut(0.95, True)    # shirt hem just below the belt line (coat skirt gone)
    cut(1.475, False)  # collar line (hood top gone)
    kill = []
    for f in bm.faces:
        u = sum(l[uv].uv.x for l in f.loops) / len(f.loops); v = sum(l[uv].uv.y for l in f.loops) / len(f.loops)
        c = tp[min(th - 1, int(v * th)) % th, min(tw - 1, int(u * tw)) % tw, :3]
        p = mw @ f.calc_center_median()
        hw = sum(sum(w for g, w in v[dl].items() if g in hand_groups) for v in f.verts) / len(f.verts)
        if hw > 0.5:                                      # gloves -> bare hands
            f.material_index = 1
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(top.data); bm.free()
    # --- sweatpants
    nimg = None
    for n in bottom.data.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'normal' in n.image.name.lower():
            nimg = n.image
    bottom.data.materials[0] = _noise_mat('TV_sweatpants', (0.30, 0.30, 0.31), (0.24, 0.24, 0.25), scale=300, bump=0.1, normal_img=nimg)
    # --- socks (boot mesh, recoloured soft knit)
    foot.data.materials[0] = _noise_mat('TV_socks', (0.34, 0.35, 0.37), (0.27, 0.28, 0.30), scale=400, rough=0.95, bump=0.2)
    return dict(top=top, bottom=bottom, foot=foot)


def load(height=1.78, at=(0, 0, 0), name='CoolMan'):
    root, arm, meshes = su.import_character(GLTF, height, at, name)
    parts = dress(meshes)
    return root, arm, meshes, parts

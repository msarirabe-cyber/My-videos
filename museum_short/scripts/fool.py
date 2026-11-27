"""The Fool (assets/characters/the_fool, CC BY 4.0) loader for the TV short.
FBX Rigify meta-rig -> rename the spine chain to Mixamo-style names so
mocap.py maps it, drop the built-in idle clip, relink textures, scale to 1.78 m."""
import bpy, os, sys
from mathutils import Vector
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import scene_utils as su

FBX = os.path.join(REPO, 'assets/characters/the_fool/source/The Fool Character Model.fbx')
TEX = os.path.join(REPO, 'assets/characters/the_fool/textures')
RENAME = {'spine': 'Hips', 'spine.001': 'Spine', 'spine.002': 'Spine1', 'spine.003': 'Spine2',
          'spine.004': 'Neck', 'spine.006': 'Head'}


def load(height=1.78, at=(0, 0, 0), name='Fool'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=FBX)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
            for t in list(o.animation_data.nla_tracks): o.animation_data.nla_tracks.remove(t)
    arm.name = name; arm.rotation_euler = (0, 0, 0); arm.scale = (1, 1, 1); arm.location = (0, 0, 0)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    for old, nw in RENAME.items():
        if old in arm.data.bones:
            arm.data.bones[old].name = nw
    tex = {'BaseColor': 'Base', 'Normal': 'Norm', 'Roughness': 'Roug', 'Metallic': 'Meta'}
    for im in bpy.data.images:
        for k, v in tex.items():
            if k in im.name and 'Fool' in im.name:
                im.filepath = os.path.join(TEX, f'The_Fool_Character_Model_(1)_Material_{v}.png'); im.reload()
        if 'Teeth' in im.name:
            im.filepath = os.path.join(TEX, 'Teeth_Base_Color.png'); im.reload()
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    allm = [o for o in new if o.type == 'MESH']
    lo, hi = su.mesh_bounds(meshes)
    s = height / (hi[2] - lo[2]); arm.scale = (s, s, s); bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes); c = (lo + hi) / 2
    arm.location = Vector((at[0] - c[0], at[1] - c[1], at[2] - lo[2])); bpy.context.view_layer.update()
    return arm, arm, allm


def _tinted(src, name, tint, rough=None):
    """copy of the Fool material whose base colour is multiplied by `tint`"""
    m = src.copy(); m.name = name
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    link = b.inputs['Base Color'].links[0]; col = link.from_socket
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0; mix.inputs['B'].default_value = (*tint, 1)
    nt.links.new(col, mix.inputs['A']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    if rough is not None:
        for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
        b.inputs['Roughness'].default_value = rough
    if 'Subsurface Weight' in b.inputs and 'skin' in name:
        b.inputs['Subsurface Weight'].default_value = 0.12
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
    return m


SKIN = (0.80, 0.52, 0.38)      # multiplied onto the white skin paint -> natural light-tan skin
HAIR = (0.07, 0.038, 0.02)      # dark brown


def humanize(meshes, arm):
    """natural skin on face/neck/hands, brown hair, brown eyes"""
    import bmesh, numpy as np
    lp = [o for o in meshes if o.name.startswith('LP')][0]
    src = lp.data.materials[0]
    img = [n.image for n in src.node_tree.nodes if n.type == 'TEX_IMAGE' and 'Base' in n.image.name][0]
    W, H = img.size; px = np.array(img.pixels[:]).reshape(H, W, 4)[:, :, :3]
    skin = _tinted(src, 'Fool_skin', SKIN, 0.5); hair = _tinted(src, 'Fool_hair', HAIR, 0.55)
    hb = [n for n in hair.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for l in list(hb.inputs['Base Color'].links): hair.node_tree.links.remove(l)
    hb.inputs['Base Color'].default_value = (*HAIR, 1)      # solid brown (the painted hair has grey patches)
    lp.data.materials.append(skin); lp.data.materials.append(hair)
    si, hi_ = len(lp.data.materials) - 2, len(lp.data.materials) - 1
    names = [g.name for g in lp.vertex_groups]
    skin_g = {i for i, n in enumerate(names) if n in ('Head', 'Neck', 'spine.005', 'Jaw') or n.startswith('hand.') or n.startswith('Eyeball')}
    head_g = {i for i, n in enumerate(names) if n in ('Head',)}
    hy = (arm.matrix_world @ arm.data.bones['Eyeball.L'].head_local).y + 0.075
    bm = bmesh.new(); bm.from_mesh(lp.data)
    uv = bm.loops.layers.uv.active; dl = bm.verts.layers.deform.verify()
    mw = lp.matrix_world
    eye_z = max((arm.matrix_world @ arm.data.bones[b].head_local).z for b in ('Eyeball.L', 'Eyeball.R'))
    for f in bm.faces:
        if (mw @ f.calc_center_median()).z > eye_z + 0.07:          # everything above the brow line is hair
            f.material_index = hi_; continue
        ws = sum(sum(w for g, w in v[dl].items() if g in skin_g) for v in f.verts) / len(f.verts)
        if ws < 0.5: continue
        u = sum(l[uv].uv.x for l in f.loops) / len(f.loops); v = sum(l[uv].uv.y for l in f.loops) / len(f.loops)
        c = px[min(H - 1, int(v * H)) % H, min(W - 1, int(u * W)) % W]
        p = mw @ f.calc_center_median()
        wh = sum(sum(w for g, w in vv[dl].items() if g in head_g) for vv in f.verts) / len(f.verts)
        is_hair = wh > 0.5 and (p.z > eye_z + 0.045 or (p.z > eye_z - 0.035 and p.y > hy))
        if is_hair:
            f.material_index = hi_; continue
        if c.mean() < 0.45 or c.max() - c.min() > 0.12: continue     # clothes / dark paint stay
        f.material_index = hi_ if is_hair else si
    bm.to_mesh(lp.data); bm.free()
    # eyes: orange iris -> brown
    for o in meshes:
        for m in o.data.materials:
            if m and m.name.startswith('Eye: Iris'):
                b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
                b.inputs['Base Color'].default_value = (0.12, 0.06, 0.025, 1)

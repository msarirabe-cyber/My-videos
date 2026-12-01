"""Load a PSX character into a clean Blender scene. Usage: import psx_load; arm, meshes = psx_load.load(name)"""
import bpy, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = {
 'psx_high_school': 'psx_high_school/source/Sketchfab_2020_12_11_17_17_43.fbx',
 'psx_walk_cycle_man': 'psx_walk_cycle_man/source/Player walk.fbx',
 'psx_man': 'psx_man/source/misha.rar',
 'psx_rigged_low_poly': 'psx_rigged_low_poly/source/rigged character low poly.blend',
 'psx_soviet_schoolgirl': 'psx_soviet_schoolgirl/source/pioner_anim.blend',
 'psx_male_02': 'psx_male_02/source/Walking.fbx',
}
TEX = {
 'psx_high_school': 'psx_high_school/textures/HS_CHARA_TEXTURE.jpg',
 'psx_walk_cycle_man': 'psx_walk_cycle_man/textures/Vitalik_edit_2.png',
 'psx_man': 'psx_man/textures/Misha.png',
 'psx_soviet_schoolgirl': 'psx_soviet_schoolgirl/textures/color_pionerka.png',
 'psx_male_02': 'psx_male_02/textures/Male_Jacket.png',
}

def _rar(path):
    import subprocess, tempfile
    d = tempfile.mkdtemp()
    subprocess.run(['unar', '-q', '-o', d, path], check=True)
    f = glob.glob(d + '/**/*.fbx', recursive=True)
    return f[0]

def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = os.path.join(ROOT, SRC[name])
    if src.endswith('.blend'):
        with bpy.data.libraries.load(src) as (a, b):
            b.objects = a.objects
        for o in b.objects:
            if o is not None and o.type in ('MESH', 'ARMATURE', 'EMPTY'):
                bpy.context.scene.collection.objects.link(o)
    else:
        if src.endswith('.rar'):
            src = _rar(src)
        bpy.ops.import_scene.fbx(filepath=src)
    # stop any built-in animation: rest pose
    for o in bpy.context.scene.objects:
        if o.animation_data:
            o.animation_data.action = None
        if o.type == 'ARMATURE':
            for pb in o.pose.bones:
                pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
                pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    # relink textures to repo copies where an image is missing
    texdir = os.path.join(ROOT, name, 'textures')
    files = {os.path.splitext(os.path.basename(f))[0].lower(): f for f in glob.glob(texdir + '/*')}
    for im in bpy.data.images:
        if im.source == 'FILE' and not os.path.exists(bpy.path.abspath(im.filepath)):
            key = os.path.splitext(os.path.basename(im.filepath))[0].lower()
            f = files.get(key) or (os.path.join(ROOT, TEX[name]) if name in TEX else None)
            if f:
                im.filepath = f; im.reload()
    if name == 'psx_high_school':   # FBX material has no image node: wire the texture in
        mat = bpy.data.materials['Chara_mat']; nt = mat.node_tree
        bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.join(ROOT, TEX[name]))
        tn.interpolation = 'Closest'
        nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
    for im in bpy.data.images:
        pass
    for mat in bpy.data.materials:
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.interpolation = 'Closest'   # keep the PS1 pixel look
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    arms = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
    return (arms[0] if arms else None), meshes

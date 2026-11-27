"""Alligator: real size (~1.2 m), red patches removed from the textures."""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
reset()
objs = import_any(ASSETS + '/animals/alligator/source/AlligatorALL-BigMouth.fbx')
arm = [o for o in objs if o.type == 'ARMATURE'][0]
mesh = [o for o in objs if o.type == 'MESH'][0]
bpy.context.view_layer.update()
mn, mx = bounds([mesh])
s = 1.2 / (mx.x - mn.x)
root = wrap(objs, 'GATOR')
root.scale = (s, s, s)
bpy.context.view_layer.update()
mn, mx = bounds([mesh])
root.location.z -= mn.z
print('GATOR', mn, mx, 'scale', s)
for m in mesh.data.materials:
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            stem = os.path.basename(n.image.filepath).rsplit('.', 1)[0]
            for f in os.listdir(TEX + '/gator'):
                if f.rsplit('.', 1)[0] == stem:
                    cs = n.image.colorspace_settings.name
                    n.image = bpy.data.images.load(TEX + '/gator/' + f); n.image.colorspace_settings.name = cs
for m in mesh.data.materials:
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': print(m.name, n.image.name, n.image.filepath)
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Roughness'].default_value = 0.55
arm.name = 'GATOR_RIG'; mesh.name = 'GATOR_MESH'
save(BUILD + '/gator.blend')

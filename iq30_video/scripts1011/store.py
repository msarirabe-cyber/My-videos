"""Scene 10 grocery store = assets/buildings/convenience_store (OBJ, no MTL shipped: materials mapped here).
All packaging/sign text is blanked: big_colour/big_transparent come from convenience_store/blank_text/."""
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE + '/../scripts')
from build import A
D = A + '/buildings/convenience_store'
SRC = '/tmp/claude-0/store/cute_convenience_store_interior.obj'
TEX = {'lambert6SG': 'blank_text/big_colour.png', 'pasted__lambert6SG8': 'blank_text/big_colour.png',
       'pasted__lambert6SG7': 'blank_text/big_transparent.png', 'lambert2SG': 'textures/floor_tile.png',
       'phong1SG': 'textures/trim.png', 'phong2SG': 'textures/window.png', 'lambert4SG': 'textures/256x256.png'}
FLAT = {'lambert3SG': (0.92, 0.91, 0.88), 'aiStandardSurface1SG': (1.0, 0.98, 0.92)}

def load_store():
    if not os.path.exists(SRC):
        os.makedirs(os.path.dirname(SRC), exist_ok=True)
        os.system('cd %s && unzip -oq "%s/source/cute_convenience_store_interior.zip"' % (os.path.dirname(SRC), D))
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=SRC, global_scale=0.01)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        o.name = 'STORE'
        for s in o.material_slots:
            m = s.material; m.use_nodes = True; nt = m.node_tree
            b = nt.nodes['Principled BSDF']
            for l in list(nt.links):
                if l.to_node == b: nt.links.remove(l)
            b.inputs['Roughness'].default_value = 0.85; b.inputs['Specular IOR Level'].default_value = 0.15
            if m.name in TEX:
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + '/' + TEX[m.name], check_existing=True)
                t.interpolation = 'Closest'; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
                if 'transparent' in TEX[m.name]:
                    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'HASHED'
            elif m.name in FLAT:
                b.inputs['Base Color'].default_value = (*FLAT[m.name], 1)
                if m.name.startswith('ai'):
                    b.inputs['Emission Color'].default_value = (*FLAT[m.name], 1); b.inputs['Emission Strength'].default_value = 1.5
    return objs

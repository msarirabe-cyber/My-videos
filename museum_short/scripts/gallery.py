"""Gallery set: "Richard's Art Gallery - Audio Tour" by shinymagic (CC BY 4.0),
assets/buildings/art_gallery/gallery.glb. We use the east rotunda (x 8.2..16.5) only.
Removed: light-beam / lens-flare / projection planes (they render as white shards),
the curtain animation. Baked textures are kept; MODE decides how they are shaded."""
import bpy, os, math
from mathutils import Vector
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
GLB = os.path.join(REPO, 'assets/buildings/art_gallery/gallery.glb')
DROP_MATS = ('Material_49', 'light_beam', 'lens_flare', 'projection_1')
# rotunda A
CENTER = Vector((12.37, 0.05, 0.0))
FLOOR_FIX = 0.0064          # the model's floor is at -6.4 mm: lift the set so the floor is at z = 0


def load(mode='baked'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o not in before]
    keep = []
    for o in list(new):
        if o.animation_data: o.animation_data_clear()
        if o.type == 'MESH' and o.data.materials and any(o.data.materials[0].name.startswith(d) for d in DROP_MATS):
            bpy.data.objects.remove(o); continue
        keep.append(o)
    for o in keep:
        if o.parent is None or o.parent not in keep:
            o.location.z += FLOOR_FIX
    objs = keep
    shade(objs, mode)
    return objs


def shade(objs, mode):
    """baked: the baked colour is emitted (exact look of the model) and also used as diffuse
    so characters still cast shadows onto it; mix controls how much light it needs."""
    done = set()
    for o in objs:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if m is None or m.name in done: continue
            done.add(m.name)
            nt = m.node_tree
            b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b is None: continue
            src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
            if mode == 'baked' and src is not None:
                nt.links.new(src, b.inputs['Emission Color'])
                b.inputs['Emission Strength'].default_value = 0.55
                b.inputs['Specular IOR Level'].default_value = 0.25

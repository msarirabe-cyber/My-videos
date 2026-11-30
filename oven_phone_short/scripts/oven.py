"""Retro Oven (assets/props/retro_oven, CC BY 4.0 dylanheyes) set into the apartment's back kitchen counter.
- scaled to real size (hob at counter height 0.869 m, ~68 cm wide)
- the script word under the window (raised metal letters) is deleted: no text on screen
- the door is split off and hinged at its bottom edge so it opens downward
- a slot is cut into the counter cabinets so the range stands flush between them."""
from scene import *

OVEN_FBX = REPO + '/assets/props/retro_oven/Retro Oven.fbx'
S_OV = 0.869 / (1.6207 + 0.999)      # model hob z 1.62, floor -0.999
OVEN_X = 3.33
WALL_Y = 2.703


def _islands(bm):
    bm.verts.ensure_lookup_table()
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen:
            continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index); st.append(y)
        out.append(comp)
    return out


def _split(src, keep_idx, name):
    """copy of `src` holding only the vertices in keep_idx (others deleted)"""
    me = src.data.copy(); o = bpy.data.objects.new(name, me); link(o)
    o.matrix_world = src.matrix_world.copy()
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep_idx], context='VERTS')
    bm.to_mesh(me); bm.free()
    return o


def _clean_top_texture():
    """the hob texture carries a script word: write a copy with it erased"""
    from PIL import Image
    src = REPO + '/assets/props/retro_oven/Retro Oven.fbm/Top Texture.png'
    out = VID + '/build/oven_top_clean.png'
    if not os.path.exists(out):
        os.makedirs(VID + '/build', exist_ok=True)
        im = Image.open(src).convert('RGBA'); W, H = im.size
        box = (int(0.36 * W), int(0.76 * H), int(0.52 * W), int(0.86 * H))
        patch = im.crop((box[0], int(0.62 * H), box[2], int(0.62 * H) + box[3] - box[1]))
        im.paste(patch, box[:2]); im.save(out)
    return out


def oven_materials():
    """deep red enamel, dark tinted window glass, clean hob texture (no word)"""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b is None:
            continue
        if m.name.startswith('Body'):
            for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = (0.20, 0.012, 0.010, 1)
            b.inputs['Roughness'].default_value = 0.22; b.inputs['Coat Weight'].default_value = 0.8
        elif m.name.startswith('Window'):
            for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = (0.01, 0.009, 0.008, 1)
            b.inputs['Roughness'].default_value = 0.04; b.inputs['Coat Weight'].default_value = 1.0
            b.inputs['Alpha'].default_value = 0.55; m.blend_method = 'HASHED'
        elif m.name.startswith('Top Texture'):
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    n.image = bpy.data.images.load(_clean_top_texture())
        elif m.name.startswith('Inside'):
            for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1); b.inputs['Roughness'].default_value = 0.35


def load_oven(x=OVEN_X, wall_y=WALL_Y):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=OVEN_FBX)
    new = [o for o in bpy.data.objects if o not in before]
    src = [o for o in new if o.type == 'MESH'][0]
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = src; src.select_set(True)
    src.parent = None
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in new:
        if o != src:
            bpy.data.objects.remove(o, do_unlink=True)
    bm = bmesh.new(); bm.from_mesh(src.data)
    mats = [m.name for m in src.data.materials]
    text, door = set(), set()
    for comp in _islands(bm):
        ys = [v.co.y for v in comp]; zs = [v.co.z for v in comp]
        fm = {mats[f.material_index] for v in comp for f in v.link_faces}
        if fm == {'Metal'} and min(ys) > 0.95 and -0.3 < min(zs) and max(zs) < -0.18:
            text |= {v.index for v in comp}                 # script word under the window
        elif min(ys) >= 0.879 and min(zs) >= -0.37 and max(zs) <= 0.96 and not (max(ys) < 0.93 and fm == {'Metal'} and False):
            door |= {v.index for v in comp}
    n = len(bm.verts); bm.free()
    body = _split(src, set(range(n)) - text - door, 'Oven_body')
    dr = _split(src, door, 'Oven_door')
    bpy.data.objects.remove(src, do_unlink=True)
    oven_materials()
    root = bpy.data.objects.new('Oven', None); link(root)
    root.scale = (S_OV,) * 3
    root.rotation_euler = (0, 0, math.pi)               # model front +Y -> world -Y (into the aisle)
    root.location = (x, wall_y - 1.022 * S_OV - 0.004, 0.999 * S_OV)
    hinge = bpy.data.objects.new('Oven_hinge', None); link(hinge); hinge.parent = root
    hinge.location = (0, 0.94, -0.36)                   # bottom front edge of the door (model units)
    body.parent = root
    dr.parent = hinge; dr.location = (0, -0.94, 0.36)
    for o in (body, dr):
        for p in o.data.polygons:
            p.use_smooth = True
    bpy.context.view_layer.update()
    # rack (upper grill) top surface in world: model z 0.50
    rack_z = root.matrix_world @ Vector((0, 0, 0.50))
    return dict(root=root, body=body, door=dr, hinge=hinge, rack_z=rack_z.z,
                cavity=dict(x=(-0.74, 0.74), y=(-0.91, 0.97), z=(-0.13, 0.75)), s=S_OV)


def door_angle(oven, deg, frame=None):
    """open the door downward by deg (0 closed, 90 flat)"""
    oven['hinge'].rotation_euler = (math.radians(-deg), 0, 0)
    if frame is not None:
        oven['hinge'].keyframe_insert('rotation_euler', frame=frame)


def cut_counter(oven, margin=0.004):
    """boolean slot in the counter cabinets / top where the range stands"""
    bb = [oven['root'].matrix_world @ Vector(c) for c in
          [(sx * 1.023, sy, sz) for sx in (-1, 1) for sy in (-1.03, 1.07) for sz in (-1.0, 1.62)]]
    x0 = min(v.x for v in bb) - margin; x1 = max(v.x for v in bb) + margin
    x0 += 0.012; x1 -= 0.012               # tight fit: counter sides touch the range (no gap showing the cabinet inside)
    y0 = min(v.y for v in bb) - 0.3; y1 = WALL_Y - 0.002
    z1 = max(v.z for v in bb) + 0.012
    cutter = rbox('OvenSlot', (x1 - x0, y1 - y0, z1 + 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, (z1 - 0.05) / 2), 0.0)
    cutter.hide_render = True; cutter.hide_viewport = True; cutter.display_type = 'WIRE'
    n = 0
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.name.startswith(('Oven', 'OvenSlot')) or o.hide_render:
            continue
        w = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(v.x for v in w) - min(v.x for v in w) > 6.0 or max(v.z for v in w) < 0.02:
            continue                                     # room shell / floor untouched (cutter stops at the hob)
        if max(v.x for v in w) < x0 or min(v.x for v in w) > x1 or max(v.y for v in w) < y0 or min(v.y for v in w) > y1:
            continue
        m = o.modifiers.new('ovenslot', 'BOOLEAN'); m.object = cutter; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
        n += 1
    print('oven slot cut into', n, 'counter meshes')
    return cutter

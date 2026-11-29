"""The GREY CAR: assets/vehicles/police_car_modern (CC BY, SpatialNeglect) made into a plain unmarked grey sedan.
- scaled to a real Crown Victoria (5.4 m), front = -Y, driver (left) side = +X
- light bar + roof lights deleted, POLICE / 911 / number markings painted over (textures/greycar_baseColor.jpg)
- metallic grey paint with clear coat, dark-tinted windows
- the driver door (shell, handle, mirror, its window) split into its own objects on a hinge empty:
  open_door(car, degrees, frame) keys it
- interior light (warm point light + small lens) that can be switched on/off with keys
    import car; C = car.build(); car.open_door(C, 65, frame=170)"""
import os, math, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import assets_load

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
TEX = os.path.join(HERE, "..", "textures")
USDZ = os.path.join(ROOT, "assets", "vehicles", "police_car_modern", "Police_car.usdz")

# driver front door box (world, car at origin): parts fully inside it belong to the door
DOOR_BOX = dict(xmin=0.55, ymin=-0.985, ymax=0.305, zmin=0.235, zmax=1.42)
HINGE = Vector((0.90, -0.94, 0.0))


def _components(obj):
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    mw = obj.matrix_world
    seen = np.zeros(len(bm.verts), bool); comps = []
    for v in bm.verts:
        if seen[v.index]:
            continue
        st = [v]; c = []; seen[v.index] = True
        while st:
            x = st.pop(); c.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if not seen[y.index]:
                    seen[y.index] = True; st.append(y)
        comps.append(c)
    co = np.array([(mw @ v.co)[:] for v in bm.verts])
    bm.free()
    return comps, co


def _split(obj, verts, name):
    """move the given vertex indices (whole islands) of obj into a new object"""
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    me = obj.data
    sel = np.zeros(len(me.vertices), bool); sel[list(verts)] = True
    me.vertices.foreach_set("select", sel)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='VERT')
    bpy.ops.object.mode_set(mode='OBJECT')
    me.vertices.foreach_set("select", sel)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.separate(type='SELECTED')
    bpy.ops.object.mode_set(mode='OBJECT')
    new = [o for o in bpy.context.selected_objects if o != obj][0]
    new.name = name
    return new


def _door_islands(obj):
    comps, co = _components(obj)
    out = []
    B = DOOR_BOX
    for c in comps:
        P = co[c]; mn = P.min(0); mx = P.max(0)
        if mn[0] >= B["xmin"] and mn[1] >= B["ymin"] and mx[1] <= B["ymax"] and mn[2] >= B["zmin"] and mx[2] <= B["zmax"]:
            out += c
    return out


FLAP_PULL = 0.015      # the model's handle flap sits flush: give it a real finger gap behind it


def _flap_gap(body):
    comps, co = _components(body)
    me = body.data
    moved = 0
    for c in comps:
        P = co[c]; mn = P.min(0); mx = P.max(0)
        if mn[0] >= 0.895 and mn[1] >= -0.03 and mx[1] <= 0.085 and mn[2] >= 0.789 and mx[2] <= 0.84:
            for i in c:
                me.vertices[i].co.x += FLAP_PULL
            moved += len(c)
    me.update()
    return moved


def _roomier_cabin(interior, push=0.17, wheel_up=0.10):
    """the model's cabin is a cramped, partly solid tub (no footwell): move the dash, steering wheel,
    laptop and firewall pieces forward (into space hidden inside the body) and lift the wheel, so a seated
    adult's knees and feet fit without going through anything. Floor and seats stay."""
    comps, co = _components(interior)
    me = interior.data
    n = 0
    for c in comps:
        P = co[c]; mn = P.min(0); mx = P.max(0)
        if mx[1] < -0.44:
            wheel = 0.15 < mn[0] and mx[0] < 0.7 and mn[1] > -0.66 and mn[2] > 0.68
            for i in c:
                me.vertices[i].co.y -= push
                if wheel:
                    me.vertices[i].co.z += wheel_up
            n += len(c)
        # driver seat (cushion, backrest, headrest) 5 cm lower: head clearance under the roof for a 1.78 m man
        elif 0.15 < mn[0] and mx[0] < 0.7 and mn[1] > -0.55 and mx[1] < 0.3 and mn[2] > 0.4:
            for i in c:
                me.vertices[i].co.z -= 0.05
            n += len(c)
    me.update()
    return n


def _paint(body):
    for m in body.data.materials:
        nt = m.node_tree
        bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
        for n in list(nt.nodes):
            if n.bl_idname == 'ShaderNodeTexImage' and n.image and 'baseColor' in n.image.name:
                n.image = bpy.data.images.load(os.path.join(TEX, "greycar_baseColor.jpg"), check_existing=True)
        mask = nt.nodes.new('ShaderNodeTexImage')
        mask.image = bpy.data.images.load(os.path.join(TEX, "greycar_paintmask.png"), check_existing=True)
        mask.image.colorspace_settings.name = 'Non-Color'
        uv = [l.from_node for l in nt.links if l.to_node.bl_idname == 'ShaderNodeTexImage' and l.to_socket.name == 'Vector']
        if uv:
            nt.links.new(uv[0].outputs[0], mask.inputs[0])
        # paint = metallic grey with a clear coat; non-paint keeps the model's own values
        for sock, a, b in (('Metallic', 0.0, 0.55), ('Roughness', 0.6, 0.32), ('Coat Weight', 0.0, 1.0)):
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'FLOAT'
            mix.inputs[2].default_value = a; mix.inputs[3].default_value = b
            old = [l for l in nt.links if l.to_socket == bs.inputs[sock]]
            if old and sock == 'Roughness':
                nt.links.new(old[0].from_socket, mix.inputs[2])
            for l in old:
                nt.links.remove(l)
            nt.links.new(mask.outputs[0], mix.inputs[0]); nt.links.new(mix.outputs[0], bs.inputs[sock])
        bs.inputs['Coat Roughness'].default_value = 0.05


def _glass(glass):
    m = bpy.data.materials.new("tinted_glass"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (0.02, 0.025, 0.03, 1)
    b.inputs['Roughness'].default_value = 0.02
    b.inputs['Transmission Weight'].default_value = 0.08     # dark tint: the inside stays hidden at night
    b.inputs['IOR'].default_value = 1.05
    b.inputs['Specular IOR Level'].default_value = 0.8
    glass.data.materials.clear(); glass.data.materials.append(m)


def build():
    root, ms = assets_load.load_usdz(USDZ, "GreyCar", length=5.4)
    by = {o.name.rsplit("_0", 1)[0]: o for o in ms}
    gone = [x for x in ms if x.name.startswith(("Roof_light_bar", "roof_lights"))]
    ms = [x for x in ms if x not in gone]
    for x in gone:
        bpy.data.objects.remove(x)
    body = [o for o in ms if o.name.startswith("CrownVic_Body")][0]
    glass = [o for o in ms if o.name.startswith("windows_glass")][0]
    interior = [o for o in ms if o.name.startswith("interior")][0]
    # bake transforms so world == local for splitting
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in ms:
        o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
    print("FLAP verts moved", _flap_gap(body))
    print("CABIN verts moved", _roomier_cabin(interior))
    _paint(body)
    _glass(glass)
    door_parts = []
    for o, nm in ((body, "Door_shell"), (glass, "Door_glass"), (interior, "Door_inner")):
        v = _door_islands(o)
        if v:
            door_parts.append(_split(o, v, nm))
    hinge = bpy.data.objects.new("Door_hinge", None)
    bpy.context.scene.collection.objects.link(hinge)
    hinge.parent = root; hinge.matrix_parent_inverse = root.matrix_world.inverted(); hinge.location = HINGE
    bpy.context.view_layer.update()
    for p in door_parts:
        mw = p.matrix_world.copy(); p.parent = hinge; p.matrix_world = mw
    # interior light: small warm lens in the headliner + a point light under it
    lamp = bpy.data.lights.new("InteriorLight", 'POINT'); lamp.energy = 0.0; lamp.color = (1.0, 0.82, 0.6)
    lamp.shadow_soft_size = 0.08
    lo = bpy.data.objects.new("InteriorLight", lamp); bpy.context.scene.collection.objects.link(lo)
    lo.parent = root; lo.matrix_parent_inverse = root.matrix_world.inverted(); lo.location = (0.0, -0.05, 1.24)
    lo.visible_camera = False; lo.visible_glossy = False
    meshes = [o for o in bpy.data.objects if o.parent in (root, hinge) and o.type == 'MESH']
    for o in meshes:
        for p in o.data.polygons:
            p.use_smooth = True
    return dict(root=root, body=body, glass=glass, interior=interior, hinge=hinge, door=door_parts,
                light=lo, meshes=meshes)


def open_door(C, deg, frame=None):
    C["hinge"].rotation_euler = (0, 0, -math.radians(deg))
    if frame is not None:
        C["hinge"].keyframe_insert("rotation_euler", frame=frame)


def interior_light(C, on, frame=None, energy=30.0):
    C["light"].data.energy = energy if on else 0.0
    if frame is not None:
        C["light"].data.keyframe_insert("energy", frame=frame)

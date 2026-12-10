"""pigeon_short set: living room at night (assets/buildings/living_room, CC BY), the retro TV (assets/props/retro_tv, CC BY)
on the TV cabinet in place of the room's flat TV, generic wall art instead of the room's real movie posters, and the owner's
pigeon (assets/animals/pigeon, CC BY kenchoo) on the rug facing the TV. Units: metres, Z up. The sofa is at +Y, the TV at -Y."""
import bpy, math, os
from mathutils import Vector, Matrix
VID = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(os.path.dirname(VID), 'assets')
POSTERS = {'Object_26': 0, 'Object_27': 1, 'Object_28': 2, 'Object_29': 3, 'Object_17': 4}   # real movie posters (text, brands) -> generic art (owner OK 2026-12-10)
HIDE = ['Object_3', 'Object_14', 'Object_25']      # the room's flat TV (streaming-service screen), game console (real logo), small photo frame
RUG_Z = 0.0572; CAB_TOP = 0.769                         # rug top, TV cabinet top
TV_W = 0.62                                             # retro TV width (m)
TV_POS = Vector((1.98, -4.66, CAB_TOP))
PIG_POS = Vector((1.95, -3.35, RUG_Z)); PIG_SCALE = 0.40 / 0.871      # a real rock pigeon is ~32-37 cm long; model is 0.871


def bbox(objs):
    ps = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])


def img_mat(name, path, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path) if isinstance(path, str) else path
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    if emit:
        nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    b.inputs['Roughness'].default_value = 0.5
    return m, t


def room():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=f'{A}/buildings/living_room/Living_Room.usdz', scale=0.01)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.name in HIDE: o.hide_render = True; o.hide_viewport = True
        if o.name in POSTERS:
            m, _ = img_mat(f'art_{POSTERS[o.name]}', f'{VID}/textures/art_{POSTERS[o.name]}.png')
            o.data.materials.clear(); o.data.materials.append(m)
    return objs


def retro_tv():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=f'{A}/props/retro_tv/Retro_TV.usdz')
    objs = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('TV_ROOT', None); bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    for o in objs:
        if o.name.startswith('Text'): o.hide_render = True; o.hide_viewport = True     # the model's little brand-name text: no text on screen
    meshes = [o for o in objs if o.type == 'MESH' and not o.hide_render]
    scr = next(o for o in meshes if o.name.startswith('Cube_001_screen'))
    lo, hi = bbox(meshes); c = (lo + hi) / 2
    sc_ = (bbox([scr])[0] + bbox([scr])[1]) / 2
    front = sc_ - c; front.z = 0                         # the screen sits on the front of the cabinet
    ang = math.atan2(front.y, front.x)
    root.rotation_euler = (0, 0, math.pi / 2 - ang)      # turn the front to +Y (toward the sofa and the pigeon)
    bpy.context.view_layer.update()
    lo, hi = bbox(meshes); s = TV_W / (hi.x - lo.x)
    root.scale = (s, s, s); bpy.context.view_layer.update()
    lo, hi = bbox(meshes)
    root.location += Vector((TV_POS.x - (lo.x + hi.x) / 2, TV_POS.y - (lo.y + hi.y) / 2, TV_POS.z - lo.z))
    bpy.context.view_layer.update()
    return root, meshes, scr


def tv_screen(scr, image, strength=1.0):
    """put a picture (bpy image) on the TV screen as a glowing picture; returns the image node so a video can swap frames"""
    m, t = img_mat('TV_PICTURE', image, emit=strength)
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    m.node_tree.links.remove(b.inputs['Base Color'].links[0]); b.inputs['Roughness'].default_value = 0.15   # glass: glow only, glossy
    scr.data.materials.clear(); scr.data.materials.append(m)
    # the screen's own UVs cover only part of the image: re-project the picture flat onto the screen's front face
    me = scr.data; uv = me.uv_layers.active or me.uv_layers.new()
    ws = [scr.matrix_world @ v.co for v in me.vertices]
    root = scr.parent
    while root and root.parent: root = root.parent
    fwd = Vector((0, 1, 0)); right = Vector((1, 0, 0))     # the TV faces +Y after retro_tv(); picture x = world +X? (seen from +Y, image right = world -X)
    xs = [-w_.x for w_ in ws]; zs = [w_.z for w_ in ws]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    for poly in me.polygons:
        for li in poly.loop_indices:
            w_ = ws[me.loops[li].vertex_index]; uv.data[li].uv = ((-w_.x - x0) / (x1 - x0), (w_.z - z0) / (z1 - z0))
    return t


def pigeon(pos=PIG_POS, heading=-math.pi / 2):
    """owner's pigeon; heading = direction the beak points (rad, 0 = +X). Default faces the TV (-Y)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{A}/animals/pigeon/source/Pigeon.glb')
    objs = [o for o in bpy.data.objects if o not in before]
    for o in list(objs):
        if o.name.startswith('Icosphere'): objs.remove(o); bpy.data.objects.remove(o)
    rig = next(o for o in objs if o.type == 'ARMATURE'); body = next(o for o in objs if o.type == 'MESH' and o.parent == rig)
    act = rig.animation_data.action if rig.animation_data else None
    if act:      # the built-in clip also keys the rig OBJECT (snaps it back to the origin every frame) - keep only bone keys
        for fc in [fc for fc in act.fcurves if not fc.data_path.startswith('pose.bones')]: act.fcurves.remove(fc)
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    head = rig.matrix_world @ rig.pose.bones['Chicken_Head_JawSHJnt'].head; tail = rig.matrix_world @ rig.pose.bones['Chicken_Tail_01_01SHJnt'].head
    fwd = head - tail; fwd.z = 0; a0 = math.atan2(fwd.y, fwd.x)
    rig.rotation_mode = 'XYZ'; rig.rotation_euler.z += heading - a0
    rig.scale = [x * PIG_SCALE for x in rig.scale]; bpy.context.view_layer.update()
    lo, hi = bbox([body]); rig.location += Vector((pos.x - (lo.x + hi.x) / 2, pos.y - (lo.y + hi.y) / 2, pos.z - lo.z))
    bpy.context.view_layer.update()
    return rig, body


def lights(rig_target=None):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('NIGHT'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.05, 0.07, 0.14, 1); bg.inputs[1].default_value = 0.35
    def L(name, typ, energy, loc, col, size=0.5, track=None):
        l = bpy.data.objects.new(name, bpy.data.lights.new(name, typ)); l.data.energy = energy; l.data.color = col; l.location = loc
        if typ == 'AREA': l.data.size = size
        sc.collection.objects.link(l)
        if track:
            c = l.constraints.new('TRACK_TO'); c.target = track; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        return l
    out = {}
    out['tv'] = L('TV_GLOW', 'AREA', 60, TV_POS + Vector((0, 0.45, 0.30)), (0.70, 0.82, 1.0), 0.5, track=rig_target)   # cool light from the screen
    out['lamp'] = L('LAMP', 'POINT', 70, Vector((-0.05, -1.25, 1.05)), (1.0, 0.62, 0.32))                                 # warm floor lamp by the sofa
    out['rim'] = L('RIM', 'AREA', 25, PIG_POS + Vector((-0.6, 0.7, 0.6)), (1.0, 0.8, 0.6), 0.6, track=rig_target)          # rim behind the pigeon
    out['moon'] = L('MOON', 'SUN', 0.25, Vector((0, 0, 5)), (0.55, 0.65, 1.0)); out['moon'].rotation_euler = (0.9, 0.3, 2.4)
    return out


def ball_scene_image(path, x=0.0, w=320, h=240):
    """the TV programme: a red ball on grass under a blue sky (built in code: ground, ball). Run in its OWN process on an
    empty file (tvshow.py): it builds into the current scene and renders it."""
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE_NEXT'; s.render.resolution_x, s.render.resolution_y = w, h
    wd = bpy.data.worlds.new('SKY'); s.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.6, 1.0, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    me = bpy.data.meshes.new('g'); me.from_pydata([(-20, -5, 0), (20, -5, 0), (20, 30, 0), (-20, 30, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('GRASS', me); s.collection.objects.link(g)
    gm = bpy.data.materials.new('grass'); gm.use_nodes = True; nt = gm.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 40
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (0.10, 0.35, 0.06, 1); r.color_ramp.elements[1].color = (0.30, 0.65, 0.12, 1)
    nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); g.data.materials.append(gm)
    bm = bpy.data.meshes.new('ball'); import bmesh; b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=32, v_segments=16, radius=0.5); b.to_mesh(bm); b.free()
    for p in bm.polygons: p.use_smooth = True
    ball = bpy.data.objects.new('BALL', bm); s.collection.objects.link(ball)
    bmat = bpy.data.materials.new('ball'); bmat.use_nodes = True; bb = bmat.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = (0.85, 0.05, 0.03, 1); bb.inputs['Roughness'].default_value = 0.25
    ball.data.materials.append(bmat); ball.location = (x, 4, 0.5)
    sun = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')); sun.data.energy = 4; sun.rotation_euler = (0.6, 0.2, 0.5); s.collection.objects.link(sun)
    cam = bpy.data.objects.new('TVCAM', bpy.data.cameras.new('TVCAM')); s.collection.objects.link(cam); s.camera = cam
    cam.location = (0, -2, 1.2); cam.rotation_euler = (math.radians(80), 0, 0); cam.data.lens = 28
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return s, ball, cam

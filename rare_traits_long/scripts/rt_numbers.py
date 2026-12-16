"""rare_traits_long - the big 3D numbers ("1 in 25") that rise up out of the ground before each pull back.
Solo's one exception to the no-text rule (Dec 16): in every shot, as the camera glides back, the count rises first,
then the pull back shows that many people.
Look: chunky yellow 3D letters like the Slimey Films logo (yellow faces, darker olive sides), Inter Display Black.
They stand ON the ground (nothing floats): they rise out of the paving (ease out, small settle) and sink back into it
after the camera has left them."""
import bpy, math
from mathutils import Vector

FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
YELLOW = (0.70, 0.40, 0.008)          # the logo yellow (linear; deeper than it looks, the low sun and AgX lift it)
OLIVE = (0.22, 0.17, 0.012)           # the logo's darker sides


def material():
    m = bpy.data.materials.get('rt_number')
    if m: return m
    m = bpy.data.materials.new('rt_number'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], sep.inputs[0])
    # object-space normal: the text faces -Y after it is stood up, so -Y faces are the bright front, the rest the sides
    ab = N.new('ShaderNodeMath'); ab.operation = 'MULTIPLY'; ab.inputs[1].default_value = -1.0; L.new(sep.outputs['Z'], ab.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.55; mr.inputs['From Max'].default_value = 0.9
    L.new(sep.outputs['Z'], mr.inputs['Value'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = OLIVE + (1,); mix.inputs['B'].default_value = YELLOW + (1,)
    L.new(mr.outputs[0], mix.inputs['Factor']); L.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    b.inputs['Specular IOR Level'].default_value = 0.35
    return m


def make(text, at, height=3.0, yaw=0.0, name=None, depth=0.32):
    """a standing 3D number: `at` = the middle of its base on the ground (x, y, z), `height` = cap height in metres,
    `yaw` = degrees (0 = it reads from the -Y side). Returns the object (its origin is at the base centre)."""
    cu = bpy.data.curves.new(name or ('num_' + text), 'FONT'); cu.body = text
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.align_x = 'CENTER'; cu.align_y = 'BOTTOM_BASELINE'
    cu.size = 1.0; cu.extrude = depth / height * 1.0; cu.bevel_depth = 0.018; cu.bevel_resolution = 2
    cu.resolution_u = 6; cu.space_word = 1.7
    ob = bpy.data.objects.new(name or ('num_' + text), cu); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(material())
    # cap height of Inter is ~0.73 of the em: scale so the digits are `height` tall
    s = height / 0.73
    ob.scale = (s, s, s)
    ob.rotation_euler = (math.radians(90), 0, math.radians(yaw))
    ob.location = Vector(at)
    ob['base'] = tuple(at); ob['height'] = height
    ob.visible_shadow = True
    return ob


def ease_out(u): return 1 - (1 - u) ** 3


def key_rise(ob, f_up, f_down=None, rise=0.9, sink=0.7, fps=24, hide_before=True):
    """rises from fully under the ground (base at -height-0.1) to standing on it, over `rise` s from frame f_up, with a
    small settle; sinks back over `sink` s from frame f_down. Hidden (hide_render) while fully under the ground."""
    bx, by, bz = ob['base']; H = ob['height'] * 1.08 + 0.15
    n = max(2, int(round(rise * fps)))
    pts = []
    for i in range(n + 1):
        u = i / n
        z = bz - H * (1 - ease_out(u))
        pts.append((f_up + i, z))
    pts.append((f_up + n + 3, bz + 0.04)); pts.append((f_up + n + 7, bz))          # tiny settle (it lands, not floats)
    if f_down:
        m = max(2, int(round(sink * fps)))
        pts.append((f_down, bz))
        for i in range(1, m + 1):
            u = i / m; pts.append((f_down + i, bz - H * (u * u)))
    for f, z in pts:
        ob.location = (bx, by, z); ob.keyframe_insert('location', index=2, frame=f)
    if ob.animation_data:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    if hide_before:
        for f, h in ((f_up - 1, True), (f_up, False)) + (((f_down + m + 1, True),) if f_down else ()):
            ob.hide_render = h; ob.keyframe_insert('hide_render', frame=f)
    return ob

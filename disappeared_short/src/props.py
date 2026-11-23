"""small props built in code (allowed by CLAUDE.md: realistic shapes, bevels, real sizes)"""
import bpy, bmesh, math
from mathutils import Vector
from common import mat, emission_mat

def bevel_box(name, size, loc, material, width=0.004, segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = width; b.segments = segs; b.limit_method = 'NONE'
    o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = True
    return o

def window_unit(name, x0, x1, z0, z1, y, frame_mat, glass_mat, mullions=(1, 1)):
    """wooden window frame with glass, in the plane y (wall), sizes in metres"""
    objs = []
    t = 0.07; d = 0.10
    w = x1 - x0; h = z1 - z0; cx = (x0 + x1) / 2; cz = (z0 + z1) / 2
    for nm, sz, lc in (('top', (w, d, t), (cx, y, z1 - t / 2)), ('bot', (w + 0.06, d + 0.06, t), (cx, y - 0.03, z0 + t / 2)),
                       ('l', (t, d, h), (x0 + t / 2, y, cz)), ('r', (t, d, h), (x1 - t / 2, y, cz))):
        objs.append(bevel_box(f'{name}_{nm}', sz, lc, frame_mat, 0.008))
    nx, nz = mullions
    for i in range(1, nx + 1):
        objs.append(bevel_box(f'{name}_mv{i}', (0.04, d * 0.8, h), (x0 + w * i / (nx + 1), y, cz), frame_mat, 0.006))
    for i in range(1, nz + 1):
        objs.append(bevel_box(f'{name}_mh{i}', (w, d * 0.8, 0.04), (cx, y, z0 + h * i / (nz + 1)), frame_mat, 0.006))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, y, cz), rotation=(math.radians(90), 0, 0))
    g = bpy.context.object; g.name = f'{name}_glass'; g.scale = (w - 0.1, h - 0.1, 1); g.data.materials.append(glass_mat)
    objs.append(g)
    return objs

def glass_mat(name='glass_clear', tint=(0.9, 0.95, 1.0), rough=0.03):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.05
    return m

def mirror_ball(loc, radius=0.22, drop=0.5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=loc)
    b = bpy.context.object; b.name = 'MirrorBall'
    b.data.materials.append(mat('mirrorball', (0.9, 0.9, 0.95), 0.04, 1.0))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=drop, location=(loc[0], loc[1], loc[2] + radius + drop / 2))
    r = bpy.context.object; r.name = 'MirrorBallRod'; r.data.materials.append(mat('chrome', (0.6, 0.6, 0.6), 0.2, 1.0))
    return b

def laser_rig(origin, targets, color, name='Laser', radius=0.006, strength=40):
    m = emission_mat(name + '_m', color, strength)
    beams = []
    for i, t in enumerate(targets):
        o, t = Vector(origin), Vector(t); d = t - o
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=radius, depth=1, location=(0, 0, 0))
        c = bpy.context.object; c.name = f'{name}{i}'
        c.data.materials.append(m)
        # pivot at origin, beam along local +Z
        for v in c.data.vertices: v.co.z += 0.5
        c.location = o; c.scale = (1, 1, d.length)
        c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        c.visible_shadow = False
        beams.append(c)
    return beams, m

def phone(name='Phone', screen_strength=3.0):
    """6.1-inch phone: 147 x 71 x 7.8 mm, rounded body, dark glass screen that glows"""
    body = bevel_box(name, (0.071, 0.0078, 0.147), (0, 0, 0), mat('phone_body', (0.02, 0.02, 0.025), 0.3, 0.6), 0.0035, 4)
    scr = emission_mat('phone_screen', (0.55, 0.7, 1.0), screen_strength)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.0040, 0), rotation=(math.radians(90), 0, 0))
    s = bpy.context.object; s.name = name + '_screen'; s.scale = (0.064, 0.139, 1); s.data.materials.append(scr); s.parent = body
    return body, s, scr

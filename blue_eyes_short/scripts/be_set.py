"""blue_eyes_short - the set: the one in a million town square (om_set: same buildings, paving, lamps, trees, road,
cars) plus a big open plaza north of the square's north buildings for the huge crowd at the end.
  square   x -22..22, y -20..22   (row of 10 at y -5, crowd of 50 east, crowd of 100 west)
  plaza    x -46..46, y 38..124   (huge crowd), no town blocks there
The row of 10 stands in shade (an awning-like shadow caster high up that the camera never sees) with one gap in it,
so only Jake stands in the sunlight."""
import bpy, math, random, sys
from mathutils import Vector
sys.path[:0] = ['/home/user/My-videos/one_in_a_million_short/scripts', '/home/user/My-videos/blue_eyes_short/scripts']
import om_common as C, om_set

PLAZA = (-46.0, 46.0, 38.0, 124.0)


def town(roots, step=34.0, reach=300.0, seed=3):
    """om_set.town with the plaza kept clear and everything on flat ground (no small Earth here)"""
    rnd = random.Random(seed); keys = sorted(roots)
    sd = C.sun_dir(); az = math.atan2(sd.y, sd.x)
    n = 0; k = int(reach // step)
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            x = i * step + rnd.uniform(-3, 3); y = j * step + rnd.uniform(-3, 3)
            if -64 < x < 64 and -60 < y < 140: continue
            a = math.atan2(y + 5.0, x)
            if abs((a - az + math.pi) % (2 * math.pi) - math.pi) < math.radians(22): continue
            src = roots[rnd.choice(keys)]; e = C.link(bpy.data.objects.new(f'town_{n}', None))
            for o in src.children:
                c = o.copy(); C.link(c); c.parent = e; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
            e.scale = src.scale; e.rotation_euler = (0, 0, math.radians(90 * rnd.randrange(4))); e.location = (x, y, 0.0)
            n += 1
    print('TOWN buildings', n)


def plaza_ring(roots):
    """buildings round the plaza's far sides (west, east, north) so the plaza reads as a city space from above"""
    keys = sorted(roots); rnd = random.Random(9); n = 0
    spots = [(-58.0, y, 90) for y in (48.0, 72.0, 96.0, 120.0)] + [(58.0, y, -90) for y in (48.0, 72.0, 96.0, 120.0)] + \
            [(x, 138.0, 0) for x in (-40.0, -14.0, 12.0, 38.0)]
    for x, y, yaw in spots:
        src = roots[keys[rnd.randrange(len(keys))]]; e = C.link(bpy.data.objects.new(f'plaza_bld_{n}', None))
        for o in src.children:
            c = o.copy(); C.link(c); c.parent = e; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        e.scale = src.scale; e.rotation_euler = (0, 0, math.radians(yaw)); e.location = (x, y, 0.0); n += 1


def shade(jake_xy, row_x=(-7.5, 8.5), row_y=(-9.0, -1.5), z_top=2.05, h=5.5, gap=0.42):
    """shadow caster (seen by no camera ray, casts shadow only): its shadow covers the row of 10 (the box row_x x row_y
    x 0..z_top) except a slanted gap whose sunbeam falls exactly on Jake's vertical strip (jake x +- gap, 0..z_top)."""
    s = C.sun_dir()
    def proj(p):      # point -> where its line toward the sun meets the plane z = h
        p = Vector(p); return p + s * ((h - p.z) / s.z)
    box = [proj((x, y, z)) for x in row_x for y in row_y for z in (0.0, z_top)]
    lo = Vector((min(p.x for p in box) - 0.6, min(p.y for p in box) - 0.6, h)); hi = Vector((max(p.x for p in box) + 0.6, max(p.y for p in box) + 0.6, h))
    jx, jy = jake_xy
    # Jake's strip: a vertical rectangle through his body (front and back faces, so his depth is lit too)
    hole = []
    for yy in (jy - 0.22, jy + 0.22):
        hole.append([proj((jx - gap, yy, 0.0)), proj((jx + gap, yy, 0.0)), proj((jx + gap, yy, z_top + 0.25)), proj((jx - gap, yy, z_top + 0.25))])
    hp = hole[0] + hole[1]
    # convex hull of both projected rectangles (2D) = the gap
    pts = sorted({(round(p.x, 4), round(p.y, 4)) for p in hp})
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0: lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0: upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    # mesh: a fine grid over the outer rectangle with every cell inside the gap (the hull) left out
    def inside(x, y):
        for k in range(len(hull)):
            (x0, y0), (x1, y1) = hull[k], hull[(k + 1) % len(hull)]
            if (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) < 0: return False
        return True
    import bmesh
    bm = bmesh.new(); cell = 0.05
    nx = int((hi.x - lo.x) / cell) + 1; ny = int((hi.y - lo.y) / cell) + 1
    V = [[bm.verts.new((lo.x + i * cell, lo.y + j * cell, h)) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            if inside(lo.x + (i + 0.5) * cell, lo.y + (j + 0.5) * cell): continue
            bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    me = bpy.data.meshes.new('shade'); bm.to_mesh(me); bm.free()
    ob = C.link(bpy.data.objects.new('shade_caster', me))
    m = bpy.data.materials.new('shade_caster'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.1, 0.1, 0.1, 1)
    ob.data.materials.append(m)
    ob.visible_camera = False; ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_transmission = False
    ob.visible_volume_scatter = False; ob.visible_shadow = True
    return ob


def sunbeam(objs, energy=5.0):
    """extra sun from the same direction that lights only Jake (Cycles light linking), so he reads as the one in the
    sunlight against the sky fill on the others; it is blocked by the same shade caster, so only his strip gets it"""
    col = bpy.data.collections.new('sunbeam_receivers')
    for o in objs: col.objects.link(o)
    l = C.link(bpy.data.objects.new('sunbeam', bpy.data.lights.new('sunbeam', 'SUN')))
    l.data.energy = energy; l.data.angle = math.radians(1.5); l.data.color = (1.0, 0.93, 0.82)
    l.rotation_euler = (-C.sun_dir()).to_track_quat('-Z', 'Y').to_euler()
    l.light_linking.receiver_collection = col
    return l


def beam(jake_xy, t_off=None, radius=0.5, length=16.0, strength=1.6):
    """a soft visible shaft of sunlight down onto Jake (camera rays only, casts nothing): makes 'only he is in the
    sun' read at a glance. It fades out after the row shot (t_off = (start fade, end fade) in frames)"""
    s = C.sun_dir(); base = Vector((jake_xy[0], jake_xy[1], 0.0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=length, location=base + s * (length / 2), end_fill_type='NOTHING')
    ob = bpy.context.object; ob.name = 'sunbeam_shaft'
    ob.rotation_euler = s.to_track_quat('Z', 'Y').to_euler()
    m = bpy.data.materials.new('sunbeam_shaft'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.9, 0.72, 1); em.inputs['Strength'].default_value = strength
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(lw.outputs['Facing'], inv.inputs[1])                      # 1 at the shaft's middle, 0 at its edges
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0; L.new(inv.outputs[0], pw.inputs[0])
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    fade = N.new('ShaderNodeMapRange'); fade.inputs['From Min'].default_value = 0.0; fade.inputs['From Max'].default_value = 1.0
    fade.inputs['To Min'].default_value = 1.0; fade.inputs['To Max'].default_value = 0.0; L.new(sep.outputs['Z'], fade.inputs['Value'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(pw.outputs[0], mul.inputs[0]); L.new(fade.outputs[0], mul.inputs[1])
    amt = N.new('ShaderNodeMath'); amt.operation = 'MULTIPLY'; amt.name = 'amount'; amt.inputs[1].default_value = 0.22
    L.new(mul.outputs[0], amt.inputs[0])
    L.new(amt.outputs[0], mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    m.blend_method = 'BLEND'; ob.data.materials.append(m)
    ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_transmission = False
    ob.visible_volume_scatter = False; ob.visible_shadow = False
    if t_off:
        for f, v in ((t_off[0], 0.22), (t_off[1], 0.0)):
            amt.inputs[1].default_value = v; amt.inputs[1].keyframe_insert('default_value', frame=f)
    return ob


def canopy(x0=-7.5, x1=9.0, y0=-8.4, y1=-1.6, z=4.6):
    """an unseen roof over the row (shadow rays only): it takes the open-sky light off the row, so they stand in real
    shade and Jake in his sunbeam pops. Jake's ray to the low sun passes under its south edge."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=((x0 + x1) / 2, (y0 + y1) / 2, z))
    ob = bpy.context.object; ob.name = 'shade_canopy'; ob.scale = (x1 - x0, y1 - y0, 1.0)
    ob.visible_camera = False; ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_transmission = False
    ob.visible_volume_scatter = False; ob.visible_shadow = True
    return ob


def build(jake_xy):
    C.sunny_world()
    pav = om_set.paving(size=700.0)
    roots = om_set.buildings(); om_set.use_clean_shops()
    om_set.south_row(roots)
    town(roots)
    plaza_ring(roots)
    om_set.street()
    sh = shade(jake_xy); canopy()
    return dict(paving=pav, buildings=roots, shade=sh)

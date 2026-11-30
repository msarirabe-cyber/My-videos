"""Prairie set: ground (Poly Haven CC0 textures), wind-swaying grass (Poly Haven CC0 grass clumps scattered with
Geometry Nodes, sway from Scene Time), low rolling hills, golden-hour sky (bloem_field_sunrise HDRI, CC0) + sun."""
import bpy, math, os
from common import *


def ground_mat():
    m, nt, out = new_mat("prairie_ground")
    bs = node(nt, 'ShaderNodeBsdfPrincipled', (300, 0)); nt.links.new(bs.outputs[0], out.inputs[0])
    tc = node(nt, 'ShaderNodeTexCoord', (-1000, 0))
    mp = node(nt, 'ShaderNodeMapping', (-800, 0)); mp.inputs['Scale'].default_value = (0.18, 0.18, 0.18)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    def tex(fn, loc, col=True):
        n = node(nt, 'ShaderNodeTexImage', loc); n.image = bpy.data.images.load(os.path.join(PH, fn), check_existing=True)
        n.image.colorspace_settings.name = 'sRGB' if col else 'Non-Color'; nt.links.new(mp.outputs[0], n.inputs[0]); return n
    g1 = tex("aerial_grass_rock/aerial_grass_rock_Diffuse.jpg", (-500, 200))
    mp2 = node(nt, 'ShaderNodeMapping', (-800, -400)); mp2.inputs['Scale'].default_value = (0.043, 0.043, 0.043)
    mp2.inputs['Rotation'].default_value = (0, 0, 0.7); nt.links.new(tc.outputs['Object'], mp2.inputs[0])
    g2 = node(nt, 'ShaderNodeTexImage', (-500, 350)); g2.image = g1.image; nt.links.new(mp2.outputs[0], g2.inputs[0])
    nb = node(nt, 'ShaderNodeTexNoise', (-500, 650)); nb.inputs['Scale'].default_value = 0.03; nt.links.new(tc.outputs['Object'], nb.inputs[0])
    gm = node(nt, 'ShaderNodeMix', (-250, 300), data_type='RGBA'); nt.links.new(nb.outputs['Fac'], gm.inputs[0])
    nt.links.new(g1.outputs[0], gm.inputs[6]); nt.links.new(g2.outputs[0], gm.inputs[7])
    class _G: outputs = [gm.outputs[2]]
    g = _G
    d = tex("dry_ground_rocks/dry_ground_rocks_Diffuse.jpg", (-500, -50))
    nz = node(nt, 'ShaderNodeTexNoise', (-500, 450)); nz.inputs['Scale'].default_value = 0.08; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], nz.inputs[0])
    # bare trodden earth near the lodge (radius ~3 m), grass elsewhere
    geo = node(nt, 'ShaderNodeNewGeometry', (-800, 500))
    ln = node(nt, 'ShaderNodeVectorMath', (-600, 600), operation='LENGTH'); nt.links.new(geo.outputs['Position'], ln.inputs[0])
    mr = node(nt, 'ShaderNodeMapRange', (-300, 600)); mr.inputs['From Min'].default_value = 2.4; mr.inputs['From Max'].default_value = 4.2
    nt.links.new(ln.outputs['Value'], mr.inputs[0])
    mx = node(nt, 'ShaderNodeMix', (0, 200), data_type='RGBA'); nt.links.new(mr.outputs[0], mx.inputs[0])
    nt.links.new(d.outputs[0], mx.inputs[6]); nt.links.new(g.outputs[0], mx.inputs[7])
    hs = node(nt, 'ShaderNodeHueSaturation', (150, 200)); hs.inputs['Hue'].default_value = 0.5
    hs.inputs['Saturation'].default_value = 0.75; hs.inputs['Value'].default_value = 0.8
    nt.links.new(mx.outputs[2], hs.inputs['Color']); nt.links.new(hs.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.95
    n = tex("dry_ground_rocks/dry_ground_rocks_nor_gl.jpg", (-500, -300), False)
    nm = node(nt, 'ShaderNodeNormalMap', (100, -300)); nm.inputs['Strength'].default_value = 0.6
    nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    return m


def ground():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=200, y_subdivisions=200, size=700)
    g = bpy.context.active_object; g.name = "ground"
    # gentle rolling hills far away (flat within 25 m of the lodge so feet stay on z = 0)
    import numpy as np
    co = np.empty(len(g.data.vertices) * 3); g.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    r = np.hypot(co[:, 0], co[:, 1])
    hill = (np.sin(co[:, 0] * 0.045 + 1.3) * np.cos(co[:, 1] * 0.06) * 2.2 + np.sin(co[:, 0] * 0.11) * 0.8)
    hill = hill + np.sin(co[:, 0] * 0.012 + 0.4) * np.cos(co[:, 1] * 0.01) * 9.0
    co[:, 2] = hill * np.clip((r - 30) / 40, 0, 1)
    g.data.vertices.foreach_set("co", co.ravel()); g.data.update()
    g.data.materials.append(ground_mat())
    for p in g.data.polygons:
        p.use_smooth = True
    return g


def grass_collection():
    coll = bpy.data.collections.new("grass_src"); bpy.context.scene.collection.children.link(coll)
    keep = []
    for m in ["grass_medium_01", "grass_medium_02"]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(PH, m, m + ".gltf"))
        for o in set(bpy.data.objects) - before:
            for c in o.users_collection:
                c.objects.unlink(o)
            if o.type == 'MESH' and not any(s in o.name for s in ("tiny",)):
                o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
                coll.objects.link(o); keep.append(o)
                for s in o.material_slots:          # warmer, drier prairie grass
                    mt = s.material
                    if mt and mt.use_nodes and not mt.get("dry"):
                        mt["dry"] = 1
                        bs = mt.node_tree.nodes.get("Principled BSDF")
                        if bs and bs.inputs['Base Color'].links:
                            l = bs.inputs['Base Color'].links[0]
                            hs = mt.node_tree.nodes.new('ShaderNodeHueSaturation')
                            hs.inputs['Hue'].default_value = 0.42; hs.inputs['Saturation'].default_value = 0.85
                            hs.inputs['Value'].default_value = 1.45
                            mt.node_tree.links.new(l.from_socket, hs.inputs['Color'])
                            mt.node_tree.links.new(hs.outputs[0], bs.inputs['Base Color'])
            elif o.type == 'MESH':
                bpy.data.objects.remove(o)
    coll.hide_render = True; coll.hide_viewport = True
    return coll


def grass(ground_obj, coll, density=60.0, area=64.0):
    """GN scatter on a separate flat patch: denser + taller away from the lodge, none on the bare floor,
    sway = Rotate Instances by an animated noise (Scene Time), stronger in the wind beats"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=area)
    pad = bpy.context.active_object; pad.name = "grass"
    ng = bpy.data.node_groups.new("grass_gn", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    s = ng.interface.new_socket("Wind", in_out='INPUT', socket_type='NodeSocketFloat'); s.default_value = 0.15
    N = ng.nodes; Lk = ng.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'POISSON'
    dist.inputs['Distance Min'].default_value = 0.06; dist.inputs['Density Max'].default_value = density
    Lk(gi.outputs[0], dist.inputs['Mesh'])
    pos = N.new('GeometryNodeInputPosition')
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; Lk(pos.outputs[0], ln.inputs[0])
    # density fades out softly toward the patch edge (no visible border), patchy with noise
    fo = N.new('ShaderNodeMapRange'); fo.inputs['From Min'].default_value = 20.0; fo.inputs['From Max'].default_value = 31.0
    fo.inputs['To Min'].default_value = 1.0; fo.inputs['To Max'].default_value = 0.0; Lk(ln.outputs['Value'], fo.inputs['Value'])
    pn = N.new('ShaderNodeTexNoise'); pn.inputs['Scale'].default_value = 0.25; Lk(pos.outputs[0], pn.inputs['Vector'])
    pm_ = N.new('ShaderNodeMapRange'); pm_.inputs['From Min'].default_value = 0.35; pm_.inputs['From Max'].default_value = 0.6
    pm_.inputs['To Min'].default_value = 0.45; Lk(pn.outputs['Fac'], pm_.inputs['Value'])
    dm = N.new('ShaderNodeMath'); dm.operation = 'MULTIPLY'; Lk(fo.outputs[0], dm.inputs[0]); Lk(pm_.outputs[0], dm.inputs[1])
    Lk(dm.outputs[0], dist.inputs['Density Factor'])
    cmp = N.new('FunctionNodeCompare'); cmp.data_type = 'FLOAT'; cmp.operation = 'LESS_THAN'
    cmp.inputs['B'].default_value = 2.75; Lk(ln.outputs['Value'], cmp.inputs['A'])
    # also keep her walking line (y = -2.4, west of the lodge) clear, so the pole bundle sliding behind her is seen
    sep0 = N.new('ShaderNodeSeparateXYZ'); Lk(pos.outputs[0], sep0.inputs[0])
    dy = N.new('ShaderNodeMath'); dy.operation = 'ADD'; dy.inputs[1].default_value = 2.4; Lk(sep0.outputs[1], dy.inputs[0])
    ady = N.new('ShaderNodeMath'); ady.operation = 'ABSOLUTE'; Lk(dy.outputs[0], ady.inputs[0])
    inb = N.new('ShaderNodeMath'); inb.operation = 'LESS_THAN'; inb.inputs[1].default_value = 0.45; Lk(ady.outputs[0], inb.inputs[0])
    west = N.new('ShaderNodeMath'); west.operation = 'LESS_THAN'; west.inputs[1].default_value = -2.6; Lk(sep0.outputs[0], west.inputs[0])
    band = N.new('ShaderNodeMath'); band.operation = 'MULTIPLY'; Lk(inb.outputs[0], band.inputs[0]); Lk(west.outputs[0], band.inputs[1])
    orr = N.new('FunctionNodeBooleanMath'); orr.operation = 'OR'; Lk(cmp.outputs['Result'], orr.inputs[0]); Lk(band.outputs[0], orr.inputs[1])
    dele = N.new('GeometryNodeDeleteGeometry'); Lk(dist.outputs['Points'], dele.inputs['Geometry']); Lk(orr.outputs[0], dele.inputs['Selection'])
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = coll
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    inst = N.new('GeometryNodeInstanceOnPoints'); inst.inputs['Pick Instance'].default_value = True
    Lk(dele.outputs[0], inst.inputs['Points']); Lk(ci.outputs[0], inst.inputs['Instance'])
    rnd = N.new('FunctionNodeRandomValue'); rnd.data_type = 'INT'; rnd.inputs['Min'].default_value = 0; rnd.inputs['Max'].default_value = 40
    Lk(rnd.outputs['Value'], inst.inputs['Instance Index'])
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs['Min'].default_value = (0, 0, 0); rr.inputs['Max'].default_value = (0, 0, 6.28); rr.inputs['Seed'].default_value = 3
    Lk(rr.outputs['Value'], inst.inputs['Rotation'])
    # scale: 0.9 near the lodge (short trodden grass) .. 2.2 far out (tall prairie grass), random
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 3.0; mr.inputs['From Max'].default_value = 9.0
    mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 2.4; Lk(ln.outputs['Value'], mr.inputs['Value'])
    rs = N.new('FunctionNodeRandomValue'); rs.inputs['Min'].default_value = 0.75; rs.inputs['Max'].default_value = 1.25; rs.inputs['Seed'].default_value = 7
    ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; Lk(mr.outputs[0], ml.inputs[0]); Lk(rs.outputs[1], ml.inputs[1])
    Lk(ml.outputs[0], inst.inputs['Scale'])
    # wind sway: rotate each clump about X/Y by noise(position, time) * Wind
    st = N.new('GeometryNodeInputSceneTime')
    cx = N.new('ShaderNodeVectorMath'); cx.operation = 'SCALE'; cx.inputs['Scale'].default_value = 0.35
    Lk(pos.outputs[0], cx.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 1.0
    Lk(cx.outputs[0], nz.inputs['Vector'])
    tm = N.new('ShaderNodeMath'); tm.operation = 'MULTIPLY'; tm.inputs[1].default_value = 0.9; Lk(st.outputs['Seconds'], tm.inputs[0])
    Lk(tm.outputs[0], nz.inputs['W'])
    sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    Lk(nz.outputs['Color'], sub.inputs[0])
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; Lk(sub.outputs[0], sc.inputs[0]); Lk(gi.outputs['Wind'], sc.inputs['Scale'])
    sep = N.new('ShaderNodeSeparateXYZ'); Lk(sc.outputs[0], sep.inputs[0])
    # lean mostly away from the west (+X) when the wind blows: bias on Y-rotation
    bias = N.new('ShaderNodeMath'); bias.operation = 'MULTIPLY_ADD'; bias.inputs[1].default_value = 1.0
    Lk(sep.outputs[1], bias.inputs[0]); Lk(gi.outputs['Wind'], bias.inputs[2])
    cb = N.new('ShaderNodeCombineXYZ'); Lk(sep.outputs[0], cb.inputs[0]); Lk(bias.outputs[0], cb.inputs[1])
    rot = N.new('GeometryNodeRotateInstances'); rot.inputs['Local Space'].default_value = False
    Lk(inst.outputs[0], rot.inputs['Instances']); Lk(cb.outputs[0], rot.inputs['Rotation'])
    Lk(rot.outputs[0], go.inputs[0])
    md = pad.modifiers.new("grass", 'NODES'); md.node_group = ng
    pad.data.materials.clear()
    return pad, md


def sky_and_sun():
    """physical (Nishita) sky: clear golden-hour sky, sun direction keyed with the sun lamp"""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]
    sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA'; sk.sun_disc = True; sk.sun_size = math.radians(1.2)
    sk.air_density = 1.2; sk.dust_density = 2.5; sk.ozone_density = 1.0; sk.altitude = 300
    nt.links.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); link(sun)
    sun.data.energy = 3.2; sun.data.color = (1.0, 0.78, 0.52); sun.data.angle = math.radians(1.5)
    sun.rotation_mode = 'QUATERNION'
    return sun, bg, sk

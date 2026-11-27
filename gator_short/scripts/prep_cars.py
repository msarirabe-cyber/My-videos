"""His car (the 70s sedan re-painted plain, police gear removed, driver window down) and the modern police car."""
import bpy, bmesh, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

def scale_to_length(objs, root, L):
    bpy.context.view_layer.update()
    mn, mx = bounds(objs)
    s = L / max(mx.x - mn.x, mx.y - mn.y)
    root.scale = [c * s for c in root.scale]
    bpy.context.view_layer.update()
    mn, mx = bounds(objs)
    root.location -= Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bpy.context.view_layer.update()
    return bounds(objs)

def apply_all(objs):
    """bake transforms into the meshes (keeps hierarchy simple)"""
    ms = [o for o in objs if o.type == 'MESH']
    for o in ms:
        mw = o.matrix_world.copy()
        o.parent = None; o.matrix_world = mw
    for o in objs:
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
    for o in ms:
        o.data = o.data.copy()
        o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    return ms

def sedan():
    reset()
    objs = import_any(ASSETS + '/vehicles/police_cruiser_70s/Generic_70s_Police_Cruiser.usdz')
    root = wrap(objs, 'tmp')
    mn, mx = scale_to_length(objs, root, 5.45)
    ms = apply_all(objs + [root])
    print('SEDAN', mn, mx)
    by = {o.data.materials[0].name: o for o in ms}
    body = by['Sedan_Body']
    bmn, bmx = bounds([body])
    roof = bmx.z
    print('roof', roof)
    # remove the roof light bar / beacons / sirens: anything above the roof skin
    for o in [x for x in ms if x.data.materials[0].name in ('Chrome_Details', 'Plastic_Details', 'GlassLights', 'Sedan_Body', 'Interior')]:
        n = o.name; bm = bmesh.new(); bm.from_mesh(o.data)
        # islands
        seen = set(); dele = []
        for f in bm.faces:
            if f.index in seen: continue
            st = [f]; isl = []; seen.add(f.index)
            while st:
                x = st.pop(); isl.append(x)
                for e in x.edges:
                    for y in e.link_faces:
                        if y.index not in seen: seen.add(y.index); st.append(y)
            zs = [v.co.z for ff in isl for v in ff.verts]
            xs = [v.co.x for ff in isl for v in ff.verts]
            if min(zs) > 1.43 or max(zs) > 1.47 or (max(zs) > 1.36 and len(isl) < 400 and max(abs(min(xs)), abs(max(xs))) < 0.55):
                dele += isl
        bmesh.ops.delete(bm, geom=list(set(dele)), context='FACES'); bm.to_mesh(o.data); bm.free()
        print('removed above roof', n, len(dele))
    for o in [x for x in ms if x.data.materials[0].name in ('Chrome_Details', 'Plastic_Details')]:
        n = o.name; bm = bmesh.new(); bm.from_mesh(o.data)
        d = [f for f in bm.faces if (lambda c: c.z > 1.37 and 0.45 < abs(c.x) < 0.75 and -0.45 < c.y < 0.5)(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(o.data); bm.free(); print('roof faces', n, len(d))
    # driver window (left = +X side, front door) wound down: delete that glass pane
    o = by['GlassLights']; bm = bmesh.new(); bm.from_mesh(o.data)
    d = [f for f in bm.faces if (lambda c: c.x > 0.7 and c.z > 1.0 and -1.1 < c.y < 0.35)(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(o.data); bm.free(); print('window faces', len(d))
    # pull the steering wheel (rim, spokes, hub) and its column 0.14 m towards the driver
    o = [x for x in ms if x.data.materials[0].name == 'Interior'][0]
    bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); moved = 0
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; isl = []; seen.add(f.index)
        while st:
            x = st.pop(); isl.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y.index not in seen: seen.add(y.index); st.append(y)
        vs = list({v for ff in isl for v in ff.verts})
        xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
        wheel = min(xs) > 0.15 and max(xs) < 0.66 and min(ys) > -0.69 and max(ys) < -0.42 and min(zs) > 0.6 and max(zs) < 1.05
        column = min(xs) > 0.34 and max(xs) < 0.46 and min(ys) > -0.96 and max(ys) < -0.58 and min(zs) > 0.58 and max(zs) < 0.85
        if wheel or column:
            for v in vs: v.co.y += 0.14
            moved += 1
    bm.to_mesh(o.data); bm.free(); print('wheel islands moved', moved)
    # plain paint: solid colour instead of the black/white police livery with badges
    m = body.data.materials[0]; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
    b.inputs['Base Color'].default_value = (0.16, 0.025, 0.02, 1)   # dark maroon
    b.inputs['Metallic'].default_value = 0.0
    for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
    b.inputs['Roughness'].default_value = 0.32
    b.inputs['Coat Weight'].default_value = 0.6
    for o in ms: o.name = 'CAR_' + o.data.materials[0].name
    wrap(ms, 'CAR')
    save(BUILD + '/car.blend')

def police():
    reset()
    objs = import_any(ASSETS + '/vehicles/police_car_modern/Police_car.usdz')
    root = wrap(objs, 'tmp')
    mn, mx = scale_to_length(objs, root, 5.2)
    print('POLICE', mn, mx)
    ms = apply_all(objs + [root])
    for o in ms: o.name = 'POL_' + o.data.materials[0].name
    wrap(ms, 'POLICE')
    save(BUILD + '/police.blend')

if __name__ == '__main__':
    sedan(); police()

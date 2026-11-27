"""Set for stickshift_short: parking lot, shopping centre, the old lady's sedan
(+ a second parked sedan), sky and sun. Units: metres. Car local frame: front -Y,
driver (left) side +X, origin on the ground at the car's centre."""
import bpy, bmesh, os, math, numpy as np
from mathutils import Vector, Matrix

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TEX = os.path.join(REPO, 'stickshift_short', 'tex')
CAR_USDZ = os.path.join(REPO, 'assets', 'vehicles', 'police_cruiser_70s', 'Generic_70s_Police_Cruiser.usdz')
SHOP_USDZ = os.path.join(REPO, 'assets', 'buildings', 'drive_thru_shopping_center', 'Shopping_Center.usdz')
CAR_SCALE = 5.75 / 941.0         # model units -> metres (a 5.75 m 1970s land-yacht sedan)


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def move_to(objs, c):
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)


def new_objs(before):
    return [o for o in bpy.data.objects if o not in before]


def islands(bm):
    seen = set(); out = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; comp = []; seen.add(v)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        out.append(comp)
    return out


def car_paint(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = 0.32
    b.inputs['Metallic'].default_value = 0.0
    b.inputs['Coat Weight'].default_value = 0.6
    b.inputs['Coat Roughness'].default_value = 0.08
    return m


# --------------------------------------------------------------------------
def build_car(name='Car', color=(0.55, 0.68, 0.60), at=(0, 0), heading=0.0, doors=True):
    """import the sedan, strip the police parts, plain paint, separate doors.
    Returns dict(root=empty, parts=[...], doors={'FL','FR','RL','RR'} -> (obj, hinge_x_sign))"""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=CAR_USDZ)
    new = new_objs(before)
    meshes = [o for o in new if o.type == 'MESH']
    # bake transforms into the meshes, metres, car frame
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(Matrix.Scale(CAR_SCALE, 4) @ mw)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o)
    # floor: lowest wheel point at z = 0
    zmin = min(min((v.co.z for v in o.data.vertices)) for o in meshes)
    for o in meshes:
        o.data.transform(Matrix.Translation((0, 0, -zmin)))
    roof = 1.20 + (-zmin) * 0   # computed below
    ztop = max(v.co.z for v in meshes[0].data.vertices)  # Object_0 = body
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = []
        for comp in islands(bm):
            zs = [v.co.z for v in comp]
            if max(zs) > ztop + 0.02:                     # light bar, roof spotlights, siren, antenna
                kill += comp
        bmesh.ops.delete(bm, geom=list(set(kill)), context='VERTS')
        bm.to_mesh(o.data); bm.free()
    body = [o for o in meshes if o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith('Sedan_Body')][0]
    paint = car_paint(name + 'Paint', color)
    for i in range(len(body.material_slots)):
        body.material_slots[i].material = paint
    for o in meshes:
        o.name = name + '_' + (o.material_slots[0].material.name.split('.')[0] if o.material_slots else 'part')
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in meshes: o.parent = root
    out = dict(root=root, parts=meshes, body=body, doors={})
    if doors:
        out['doors'] = split_doors(name, meshes)
        for piv, sx, door in out['doors'].values():
            piv.parent = root
    root.location = (at[0], at[1], 0); root.rotation_euler = (0, 0, math.radians(heading))
    move_to([root] + meshes + [d[0] for d in out['doors'].values()] + [d[2] for d in out['doors'].values()], coll(name))
    return out


# door boxes in the car frame (x side, y range, z range) - measured from the model
DOOR_Y = {'F': (-0.92, 0.065), 'R': (0.065, 0.85)}
DOOR_Z = (0.26, 1.315)


def split_doors(name, meshes):
    doors = {}
    for side, sx in (('L', 1), ('R', -1)):
        for fr, (y0, y1) in DOOR_Y.items():
            key = fr + side
            pieces = []
            for o in meshes:
                if 'Wheel' in o.name or 'Interior' in o.name: continue
                bm = bmesh.new(); bm.from_mesh(o.data)
                sel = [f for f in bm.faces if all(
                    (v.co.x * sx) > 0.62 and y0 <= v.co.y <= y1 and DOOR_Z[0] <= v.co.z <= DOOR_Z[1] for v in f.verts)]
                if not sel:
                    bm.free(); continue
                nb = bmesh.new()
                vmap = {}
                for f in sel:
                    vs = []
                    for v in f.verts:
                        if v not in vmap: vmap[v] = nb.verts.new(v.co)
                        vs.append(vmap[v])
                    try: nf = nb.faces.new(vs); nf.material_index = f.material_index; nf.smooth = f.smooth
                    except ValueError: pass
                # copy uvs
                me = bpy.data.meshes.new(f'{name}_door{key}_{o.name}')
                nb.to_mesh(me); nb.free()
                if o.data.uv_layers:
                    me.uv_layers.new(name=o.data.uv_layers[0].name)
                    src_uv = o.data.uv_layers[0].data
                    # rebuild uv per new loop in face order
                    bm2 = bmesh.new(); bm2.from_mesh(o.data); bm2.faces.ensure_lookup_table()
                    uvl = bm2.loops.layers.uv.active
                    uvs = [l[uvl].uv.copy() for f in [bm2.faces[f.index] for f in sel] for l in f.loops]
                    for i, ld in enumerate(me.uv_layers[0].data):
                        if i < len(uvs): ld.uv = uvs[i]
                    bm2.free()
                for m in o.data.materials: me.materials.append(m)
                bmesh.ops.delete(bm, geom=sel, context='FACES_ONLY')
                bm.to_mesh(o.data); bm.free()
                pieces.append(me)
            if not pieces: continue
            # join pieces into one door object, pivot = hinge at the door's front edge
            objs = []
            for me in pieces:
                ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob); objs.append(ob)
            bpy.ops.object.select_all(action='DESELECT')
            for ob in objs: ob.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            if len(objs) > 1: bpy.ops.object.join()
            door = bpy.context.view_layer.objects.active; door.name = f'{name}_door{key}'
            co = np.array([v.co for v in door.data.vertices])
            hinge = Vector((co[:, 0].max() * 0 + (co[:, 0].max() if sx > 0 else co[:, 0].min()) - 0.03 * sx, co[:, 1].min() + 0.02, 0.6))
            piv = bpy.data.objects.new(f'{name}_hinge{key}', None); bpy.context.scene.collection.objects.link(piv)
            piv.location = hinge
            door.data.transform(Matrix.Translation(-hinge)); door.parent = piv
            doors[key] = (piv, sx, door)
    return doors


def open_door(car, key, frame, angle_deg, interp='BEZIER'):
    piv, sx, door = car['doors'][key]
    piv.rotation_euler = (0, 0, -math.radians(angle_deg) * sx)
    piv.keyframe_insert('rotation_euler', frame=frame)
    for fc in piv.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            if k.co.x == frame: k.interpolation = interp


# --------------------------------------------------------------------------
def build_world(strength=1.0, sun=4.5):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('Sky'); w.use_nodes = True; sc.world = w
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(TEX, 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(110))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    L = bpy.data.lights.new('Sun', 'SUN'); L.energy = sun; L.angle = math.radians(1.5)
    L.color = (1.0, 0.96, 0.90)
    so = bpy.data.objects.new('Sun', L); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(42), 0, math.radians(-35))
    return so


def build_lot(size=160):
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    g = bpy.context.object; g.name = 'Lot'
    m = bpy.data.materials.new('Asphalt'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / 4.0,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(f, cs):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(TEX, f))
        n.image.colorspace_settings.name = cs; nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img('asphalt_02_diff_2k.jpg', 'sRGB'); r = img('asphalt_02_rough_2k.jpg', 'Non-Color'); nm = img('asphalt_02_nor_gl_2k.jpg', 'Non-Color')
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Value'].default_value = 1.15; hsv.inputs['Saturation'].default_value = 0.6
    nt.links.new(d.outputs['Color'], hsv.inputs['Color']); nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    nmap = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], b.inputs['Normal'])
    g.data.materials.append(m)
    # painted bay lines (worn white paint, slightly raised)
    pm = bpy.data.materials.new('LinePaint'); pm.use_nodes = True; pb = pm.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value = (0.82, 0.82, 0.78, 1); pb.inputs['Roughness'].default_value = 0.7
    lines = []
    # bays for cars parked along X: row A around car A (y >= -4.35), row B around car B (y <= -7.15)
    for (x0, x1), ys in (((-3.2, 2.7), [1.45 + 2.9 * k for k in range(-2, 4)]),
                         ((-7.0, -0.9), [-8.6 + 1.45 + 2.9 * k for k in range(-3, 1)])):
        for y in ys:
            bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, y, 0.003))
            l = bpy.context.object; l.scale = (x1 - x0, 0.11, 1); l.data.materials.append(pm); lines.append(l)
    bpy.ops.object.select_all(action='DESELECT')
    for l in lines: l.select_set(True)
    bpy.context.view_layer.objects.active = lines[0]; bpy.ops.object.join(); bpy.ops.object.transform_apply(scale=True)
    lines[0].name = 'BayLines'
    move_to([g, lines[0]], coll('Set'))
    return g


def _generic_logo(src_path, dst_path):
    """replace the coffee-chain emblems with a made-up one (cup + steam, no letters)
    and blank every letter decal"""
    from PIL import Image, ImageDraw
    im = Image.open(src_path).convert('RGB'); W, H = im.size
    im = Image.new('RGB', (W, H), (40, 40, 40))
    d = ImageDraw.Draw(im)
    s = W / 600.0
    for (cx, cy, r) in ((107, 105, 88), (297, 88, 66), (107, 320, 88)):
        cx, cy, r = cx * s, cy * s, r * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(120, 52, 30))
        d.ellipse([cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8], fill=(240, 232, 214))
        # cup
        d.rounded_rectangle([cx - r * 0.35, cy - r * 0.05, cx + r * 0.25, cy + r * 0.45], radius=r * 0.1, fill=(120, 52, 30))
        d.arc([cx + r * 0.12, cy + r * 0.02, cx + r * 0.45, cy + r * 0.32], -90, 90, fill=(120, 52, 30), width=int(r * 0.07))
        for k in (-0.18, 0.0, 0.18):
            d.arc([cx + r * (k - 0.1), cy - r * 0.45, cx + r * (k + 0.1), cy - r * 0.12], 200, 340, fill=(120, 52, 30), width=int(r * 0.05))
    im.save(dst_path)


def build_shop(at=(0, 24), heading=180, height=7.4):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=SHOP_USDZ)
    new = new_objs(before)
    meshes = [o for o in new if o.type == 'MESH']
    # no brand: the wall texture (lettering baked in) is replaced by a blurred clean copy,
    # the emblem texture by a made-up cup emblem; letter decals are deleted
    rep = {'Body_baseColor': 'shop_body_clean.jpg', 'Logos_baseColor': 'generic_coffee_logos.png'}
    for mat in bpy.data.materials:
        if not mat.node_tree: continue
        for nd in mat.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image:
                for key, f in rep.items():
                    if key in nd.image.name:
                        nd.image = bpy.data.images.load(os.path.join(TEX, f), check_existing=True)
                if 'Logos_emissive' in nd.image.name or 'Body_emissive' in nd.image.name:
                    for l in list(nd.outputs[0].links): mat.node_tree.links.remove(l)
    for o in meshes:
        for s_ in o.material_slots:
            if s_.material and s_.material.name.startswith('Logos'):
                _delete_letter_faces(o, s_.material)
    root = [o for o in new if o.parent is None][0]
    bpy.context.view_layer.update()
    pts = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
    mn, mx = pts.min(0), pts.max(0)
    s = height / (mx[2] - mn[2])
    holder = bpy.data.objects.new('Shop', None); bpy.context.scene.collection.objects.link(holder)
    root.parent = holder
    c = (mn + mx) / 2
    root.location = (-c[0], -c[1], -mn[2]) if root.parent else root.location
    root.matrix_parent_inverse = Matrix.Identity(4)
    holder.scale = (s, s, s)
    root.location = Vector((-c[0], -c[1], -mn[2]))
    holder.location = (at[0], at[1], 0); holder.rotation_euler = (0, 0, math.radians(heading))
    move_to(new + [holder], coll('Set'))
    return holder


def _delete_letter_faces(o, mat):
    """keep only faces of the logo material whose UVs fall in an emblem circle"""
    idx = [i for i, s in enumerate(o.material_slots) if s.material == mat]
    me = o.data; uv = me.uv_layers.active.data
    circ = [(107 / 600, 1 - 105 / 600, 92 / 600), (297 / 600, 1 - 88 / 600, 70 / 600), (107 / 600, 1 - 320 / 600, 92 / 600)]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    kill = []
    for f in bm.faces:
        if f.material_index not in idx: continue
        u = np.mean([l[uvl].uv[0] for l in f.loops]); v = np.mean([l[uvl].uv[1] for l in f.loops])
        if not any((u - cx) ** 2 + (v - cy) ** 2 < r * r for cx, cy, r in circ):
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(me); bm.free()


K = CAR_SCALE / (5.45 / 941.0)      # measurements below were taken at the 5.45 m scale


def wheel_info(car):
    """steering wheel rim in the car's LOCAL frame: centre, plane normal (toward
    the driver), radius"""
    o = [p for p in car['parts'] if 'Interior' in p.name][0]
    co = np.array([v.co for v in o.data.vertices])
    lo = np.array([0.15, -0.75, 0.60]) * K; hi = np.array([0.66, -0.45, 1.05]) * K
    m = np.all((co > lo) & (co < hi), axis=1)
    best = co[m]
    c = best.mean(0); u, s, vt = np.linalg.svd(best - c, full_matrices=False)
    n = vt[2]
    if n[1] < 0: n = -n            # toward the driver (+Y = rearward)
    r = np.median(np.linalg.norm((best - c) - np.outer((best - c) @ n, n), axis=1))
    return dict(center=c, normal=n, radius=r)


SEAT_Z = 0.57 * K          # front cushion top (local)
FLOOR_Z = 0.366 * K        # front footwell floor
TUNNEL_Z = 0.472 * K

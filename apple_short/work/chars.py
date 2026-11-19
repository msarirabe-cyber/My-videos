"""The two characters, re-dressed per PROMPT.md, plus a pose toolkit (IK arms, hand aim, finger curls)."""
import bpy, bmesh, math, os, re
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from lib import *
from PIL import Image, ImageDraw, ImageFont

TEX = os.path.join(HERE, 'tex'); os.makedirs(TEX, exist_ok=True)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


class Char:
    pass


def _bones(arm):
    B = {}
    for pb in arm.pose.bones:
        m = re.match(r'mixamorig:([A-Za-z0-9]+?)_\d+$', pb.name)
        if m: B[m.group(1)] = pb
    return B


def load_char(kind, name):
    objs = import_gltf(os.path.join(A, kind, 'scene.gltf'))
    c = Char(); c.kind = kind; c.name = name
    c.arm = [o for o in objs if o.type == 'ARMATURE'][0]
    c.meshes = [o for o in objs if o.type == 'MESH']
    top = [o for o in objs if o.parent is None][0]
    ctrl = bpy.data.objects.new(name, None); link(ctrl); c.ctrl = ctrl
    top.parent = ctrl
    if kind == 'mr_man_walking':
        top.scale = top.scale * (1.80 / 3.15)
    c.B = _bones(c.arm)
    c.actions = {a.name: a for a in bpy.data.actions if a.users == 0 or True}
    for o in c.meshes:
        o.name = f'{name}_{o.data.materials[0].name.split(".")[0]}'
    c.arm.name = f'{name}_rig'
    c.base_action = c.arm.animation_data.action if c.arm.animation_data else None
    # base pose for finger / leaf bones: their identity pose is degenerate in this export, so take the
    # rig's own first animation frame for them and layer our finger curls on top
    c.base = {}
    if c.base_action is not None and kind == 'mr_man_walking':
        sc = bpy.context.scene
        sc.frame_set(int(c.base_action.frame_range[0]))
        for pb in c.arm.pose.bones:
            if any(k in pb.name for k in FINGERS) or pb.name.split(':')[-1].startswith(('HeadTop', 'LeftToe_End', 'RightToe_End', 'LeftEye', 'RightEye')):
                c.base[pb.name] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())
    return c


def mesh_by_mat(c, key):
    for o in c.meshes:
        if key in o.data.materials[0].name: return o
    raise KeyError(key)


def img_node(nt, path, noncolor=False):
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path)
    if noncolor: n.image.colorspace_settings.name = 'Non-Color'
    return n


# ------------------------------------------------------------------ New Yorker outfit
def _uv_frame(o, pred):
    """UV-space center and the UV directions of world +X and +Z for the faces matching pred(world_center, normal)."""
    me = o.data; uvl = me.uv_layers.active.data
    mw = o.matrix_world
    pts = []; uvs = []
    for p in me.polygons:
        wc = mw @ p.center; wn = (mw.to_3x3() @ p.normal).normalized()
        if pred(wc, wn):
            for li in p.loop_indices:
                pts.append(tuple(mw @ me.vertices[me.loops[li].vertex_index].co)); uvs.append(tuple(uvl[li].uv))
    P = np.array(pts); U = np.array(uvs)
    # least squares: uv = a + Jx*x + Jz*z
    M = np.c_[np.ones(len(P)), P[:, 0], P[:, 2]]
    sol, *_ = np.linalg.lstsq(M, U, rcond=None)
    ctr = P.mean(0)
    return ctr, sol  # sol rows: const, d/dx, d/dz


def newyorker_textures(c):
    top = mesh_by_mat(c, 'Outfit_Top')
    src = os.path.join(A, 'cool_man', 'textures', 'Wolf3D_Outfit_Top.003_baseColor.jpeg')
    im = np.array(Image.open(src).convert('RGB')).astype(np.float32) / 255
    mx = im.max(-1); mn = im.min(-1); sat = (mx - mn) / (mx + 1e-6)
    lum = im.mean(-1)
    # coat = warm beige (saturated); inner shirt = the dark low-saturation parts
    coat = np.clip((sat - 0.12) / 0.08, 0, 1) * np.clip((mx - 0.12) / 0.08, 0, 1)
    rel = lum / max(np.median(lum[coat > 0.5]), 1e-3)
    H, W = mx.shape
    rest = c.arm.data.pose_position; c.arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    me = top.data; uvl = me.uv_layers.active.data; mw = top.matrix_world
    teeimg = Image.new('L', (W, H), 0); dt = ImageDraw.Draw(teeimg)
    chest = []
    for p in me.polygons:
        wc = mw @ p.center
        uvs = [tuple(uvl[li].uv) for li in p.loop_indices]
        uc = np.mean(uvs, 0); px = int(np.clip(uc[0] * W, 0, W - 1)); py = int(np.clip((1 - uc[1]) * H, 0, H - 1))
        if coat[py, px] > 0.5: continue
        if 0.95 < wc.z < 1.52 and math.hypot(wc.x, wc.y - 0.02) < 0.2:
            dt.polygon([(u * W, (1 - v) * H) for u, v in uvs], fill=255)
            wn = (mw.to_3x3() @ p.normal).normalized()
            if abs(wc.x) < 0.06 and 1.2 < wc.z < 1.42 and wn.y < -0.6: chest.append(p.index)
    tee_m = np.array(teeimg).astype(np.float32) / 255
    leather = np.stack([0.075 * rel, 0.06 * rel, 0.055 * rel], -1)
    tee = np.clip(np.stack([0.80 + 0.15 * np.clip(rel, 0, 1.3)] * 3, -1), 0, 1)
    lining = np.stack([0.12 * rel, 0.12 * rel, 0.13 * rel], -1)
    other = tee_m[..., None] * tee + (1 - tee_m[..., None]) * lining
    out = coat[..., None] * leather + (1 - coat[..., None]) * other
    rough = coat * 0.32 + (1 - coat) * 0.85
    pil = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS)
    # "I <3 NY" print, mapped through the UVs of the visible chest faces
    pts = []; uvs = []
    for pi in chest:
        p = me.polygons[pi]
        for li in p.loop_indices:
            pts.append(tuple(mw @ me.vertices[me.loops[li].vertex_index].co)); uvs.append(tuple(uvl[li].uv))
    P = np.array(pts); U = np.array(uvs)
    sol, *_ = np.linalg.lstsq(np.c_[np.ones(len(P)), P[:, 0], P[:, 2]], U, rcond=None)
    print('PRINT faces', len(chest), 'x range', P[:, 0].min(), P[:, 0].max(), 'z', P[:, 2].min(), P[:, 2].max())
    c.arm.data.pose_position = rest
    zc = float(P[:, 2].mean()) + 0.01
    u0 = sol[0] + sol[2] * zc
    du_dx, du_dz = sol[1], sol[2]
    lay = Image.new('RGBA', (400, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f = ImageFont.truetype(FONT, 120)
    d.text((40, 20), 'I', font=f, fill=(15, 15, 15, 255))
    hx, hy, r = 200, 95, 52
    d.ellipse([hx - 2 * r + 4, hy - r, hx + 4, hy + r], fill=(200, 10, 30, 255)); d.ellipse([hx - 4, hy - r, hx + 2 * r - 4, hy + r], fill=(200, 10, 30, 255))
    d.polygon([(hx - 2 * r + 7, hy + 22), (hx + 2 * r - 7, hy + 22), (hx, hy + 2 * r + 42)], fill=(200, 10, 30, 255))
    d.text((90, 160), 'NY', font=f, fill=(15, 15, 15, 255))
    pw, ph = 0.10, 0.075
    A_ = np.zeros((2, 3))
    for k in range(2):
        A_[k, 0] = du_dx[k] * pw / 400   # seen from the front (camera at -Y), image-right is world +X
        A_[k, 1] = -du_dz[k] * ph / 300
        A_[k, 2] = u0[k] - (A_[k, 0] * 200 + A_[k, 1] * 150)
    # forward map uv(px) ; Image.transform needs inverse: px from tex pixel
    F = np.array([[A_[0, 0] * W, A_[0, 1] * W, A_[0, 2] * W], [-A_[1, 0] * H, -A_[1, 1] * H, (1 - A_[1, 2]) * H], [0, 0, 1]])
    Fi = np.linalg.inv(F)
    W = H = 2048
    F = np.array([[A_[0, 0] * W, A_[0, 1] * W, A_[0, 2] * W], [-A_[1, 0] * H, -A_[1, 1] * H, (1 - A_[1, 2]) * H], [0, 0, 1]])
    Fi = np.linalg.inv(F)
    lay = lay.resize((1600, 1200), Image.LANCZOS) if False else lay
    warped = lay.transform((W, H), Image.AFFINE, tuple(Fi[:2].ravel()), resample=Image.BICUBIC)
    pil = pil.convert('RGBA'); pil.alpha_composite(warped); pil = pil.convert('RGB')
    p_col = os.path.join(TEX, 'ny_top.png'); pil.save(p_col)
    p_r = os.path.join(TEX, 'ny_top_rough.png'); Image.fromarray((rough * 255).astype(np.uint8)).save(p_r)
    m, nt, outn = node_mat('NY_top')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    t = img_node(nt, p_col); r = img_node(nt, p_r, True)
    nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = 0.6
    nt.links.new(b.outputs[0], outn.inputs[0])
    assign(top, m)
    # sunglasses: opaque glossy black lenses + frame
    g = mesh_by_mat(c, 'Glasses')
    assign(g, principled('NY_sunglasses', (0.01, 0.01, 0.012), 0.08, 0.3))
    rest = c.arm.data.pose_position; c.arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    G = np.array([tuple(g.matrix_world @ v.co) for v in g.data.vertices])
    lens_m = principled('NY_lens', (0.004, 0.004, 0.006), 0.04, 0.6)
    yfront = float(G[:, 1].min())
    for o in c.meshes:
        if 'Eye' in o.name:
            E = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]); ec = (E.min(0) + E.max(0)) / 2
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1, depth=0.003, location=(ec[0], yfront + 0.006, ec[2] - 0.002), rotation=(math.pi / 2, 0, 0))
            L = bpy.context.active_object; L.name = f'{c.name}_lens'; L.scale = (0.0255, 0.0205, 1)
            bpy.ops.object.transform_apply(scale=True); L.data.polygons.foreach_set('use_smooth', [True] * len(L.data.polygons))
            assign(L, lens_m)
            mwo = L.matrix_world.copy(); L.parent = c.arm; L.parent_type = 'BONE'; L.parent_bone = c.B['Head'].name
            bpy.context.view_layer.update(); L.matrix_world = mwo
    c.arm.data.pose_position = rest
    # dark jeans
    bot = mesh_by_mat(c, 'Outfit_Bottom')
    mb = bot.data.materials[0]
    try:
        bsdf = [n for n in mb.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        tex = bsdf.inputs['Base Color'].links[0].from_node
        mix = mb.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (0.35, 0.45, 0.8, 1)
        mb.node_tree.links.new(tex.outputs[0], mix.inputs[6]); mb.node_tree.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    except Exception as e:
        print('jeans recolor skipped', e)


def coffee_cup():
    """Paper to-go cup with lid and sleeve: 9.5 cm tall, 4 cm radius at the top. Origin at the cup centre."""
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.031, radius2=0.04, depth=0.095, end_fill_type='NOTHING')
    cup = bpy.context.active_object; cup.name = 'cup'
    bpy.ops.object.modifier_add(type='SOLIDIFY'); cup.modifiers[-1].thickness = 0.002
    bpy.ops.object.shade_smooth()
    assign(cup, principled('cup_white', (0.92, 0.9, 0.86), 0.5))
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.0365, depth=0.04, location=(0, 0, -0.005))
    sl = bpy.context.active_object; sl.name = 'cup_sleeve'; sl.scale = (1, 1, 1); bpy.ops.object.shade_smooth()
    # taper sleeve to follow the cone
    for v in sl.data.vertices:
        z = v.co.z; rr = 0.031 + (0.04 - 0.031) * ((z - 0.0) + 0.0475 + (-0.005)) / 0.095 + 0.0018
        k = rr / 0.0365; v.co.x *= k; v.co.y *= k
    sl.data.polygons.foreach_set('use_smooth', [True] * len(sl.data.polygons))
    assign(sl, principled('cup_sleeve', (0.42, 0.26, 0.14), 0.8))
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.042, depth=0.008, location=(0, 0, 0.0505))
    lid = bpy.context.active_object; lid.name = 'cup_lid'
    bpy.ops.object.modifier_add(type='BEVEL'); lid.modifiers[-1].width = 0.002; lid.modifiers[-1].segments = 2
    bpy.ops.object.shade_smooth()
    assign(lid, principled('cup_lid', (0.05, 0.05, 0.05), 0.35))
    for o in (sl, lid): o.parent = cup
    # sleeve/lid world positions: parented with identity => offsets already in cup space
    return cup


# ------------------------------------------------------------------ Minnesotan outfit
def plaid_texture(path, size=512):
    x = np.arange(size)
    def bands(period, widths):
        v = np.zeros(size)
        for w, val in widths: v = np.maximum(v, ((x % period) < w) * val)
        return v
    a = bands(64, [(24, 1.0), (30, 0.0)])
    b = bands(64, [(4, 0.6)])
    A_ = a[None, :] + a[:, None]; Bv = b[None, :] + b[:, None]
    red = np.array([0.62, 0.06, 0.06]); black = np.array([0.05, 0.04, 0.04]); light = np.array([0.85, 0.78, 0.7])
    img = np.zeros((size, size, 3))
    img[:] = red
    img[A_ >= 1.0] = red * 0.55 + black * 0.45
    img[A_ >= 2.0] = black
    img[Bv > 0.5] = light * 0.6 + img[Bv > 0.5] * 0.4
    n = np.random.default_rng(3).random((size, size, 1)) * 0.06
    Image.fromarray((np.clip(img + n - 0.03, 0, 1) * 255).astype(np.uint8)).save(path)


def knit_mat(name, col, scale=180.0, rib_axis='Z'):
    m, nt, out = node_mat(name)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = 0.95; b.inputs['Sheen Weight'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'; w.bands_direction = rib_axis if rib_axis in 'XYZ' else 'X'; w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 1.5
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5; bump.inputs['Distance'].default_value = 0.002
    nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(w.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], b.inputs['Normal']); nt.links.new(b.outputs[0], out.inputs[0])
    return m


def puffy_mat(name, col):
    """Quilted down-jacket nylon: horizontal baffles (bump) + soft sheen."""
    m, nt, out = node_mat(name)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = 0.38; b.inputs['Coat Weight'].default_value = 0.15
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY'; mth.inputs[1].default_value = 2 * math.pi / 0.12
    sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.35
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.9; bump.inputs['Distance'].default_value = 0.012
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    # baffles follow world-ish height of the rest pose: use the undeformed (Generated) coords via attribute 'orco'
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    gen_scale = nt.nodes.new('ShaderNodeMath'); gen_scale.operation = 'MULTIPLY'; gen_scale.inputs[1].default_value = 1.0
    nt.links.new(sep.outputs[2], mth.inputs[0])
    nt.links.new(mth.outputs[0], sn.inputs[0]); nt.links.new(sn.outputs[0], ab.inputs[0]); nt.links.new(ab.outputs[0], pw.inputs[0])
    nt.links.new(pw.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])
    nt.links.new(b.outputs[0], out.inputs[0])
    return m, mth


def _dup_faces(o, name, keep_vert):
    """Duplicate mesh object o keeping faces whose verts all satisfy keep_vert(index, rest_world_co)."""
    d = o.copy(); d.data = o.data.copy(); d.name = name
    for col in o.users_collection: col.objects.link(d)
    mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(d.data); bm.verts.ensure_lookup_table()
    dead = [f for f in bm.faces if not all(keep_vert(v.index, mw @ v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(d.data); bm.free()
    return d


def _group_weight_fn(o, names):
    idx = {g.index for g in o.vertex_groups if any(n in g.name for n in names)}
    W = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in idx: W[v.index] += g.weight
    return W


def minnesotan_outfit(c):
    rest = c.arm.data.pose_position; c.arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    top = mesh_by_mat(c, 'Topmat')
    # flannel shirt texture
    p = os.path.join(TEX, 'plaid.png'); plaid_texture(p)
    mt = top.data.materials[0]
    bsdf = [n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    lk = bsdf.inputs['Base Color'].links
    old = lk[0].from_node if lk else None
    t = img_node(mt.node_tree, p)
    if old is not None and old.type == 'TEX_IMAGE':
        mt.node_tree.links.new(old.inputs[0].links[0].from_socket if old.inputs[0].links else mt.node_tree.nodes.new('ShaderNodeUVMap').outputs[0], t.inputs[0])
    mt.node_tree.links.new(t.outputs[0], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.9
    for inp in ('Specular IOR Level',):
        if inp in bsdf.inputs: bsdf.inputs[inp].default_value = 0.2
    # puffy coat: inflated, open-front copy of the shirt
    mw = top.matrix_world
    zs = [(mw @ v.co).z for v in top.data.vertices]
    zmax = max(zs)
    neck_z = zmax - 0.03
    def keep(i, w):
        front_open = abs(w.x) < 0.055 and w.y < -0.02 and w.z > 1.0 and w.z < neck_z - 0.02
        return not front_open and w.z < neck_z
    coat = _dup_faces(top, f'{c.name}_coat', keep)
    m, _ = puffy_mat('MN_puffy', (0.012, 0.03, 0.13))
    assign(coat, m)
    k = 1.0 / coat.matrix_world.to_scale().x
    dm = coat.modifiers.new('inflate', 'DISPLACE'); dm.strength = 0.03 * k; dm.mid_level = 0.0
    dm.direction = 'NORMAL'
    sm = coat.modifiers.new('thick', 'SOLIDIFY'); sm.thickness = 0.012 * k; sm.offset = 1
    sub = coat.modifiers.new('smooth', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    coat.data.polygons.foreach_set('use_smooth', [True] * len(coat.data.polygons))
    # mittens from the hand region of the body mesh
    body = max([o for o in c.meshes if 'Bodymat' in o.data.materials[0].name], key=lambda o: len(o.data.vertices))
    Wh = _group_weight_fn(body, ['Hand'])
    bw = body.matrix_world
    zw = Wh
    mit = _dup_faces(body, f'{c.name}_mittens', lambda i, w: Wh[i] > 0.35)
    assign(mit, knit_mat('MN_mitten', (0.25, 0.02, 0.035), 260))
    dm = mit.modifiers.new('inflate', 'DISPLACE'); dm.strength = 0.006 * k; dm.mid_level = 0.0
    sm = mit.modifiers.new('thick', 'SOLIDIFY'); sm.thickness = 0.004 * k; sm.offset = 1
    sub = mit.modifiers.new('smooth', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    mit.data.polygons.foreach_set('use_smooth', [True] * len(mit.data.polygons))
    # cuff of the mitten: knit band at the wrist
    # knit hat with pom-pom, fitted to the hair
    hair = mesh_by_mat(c, 'Hairmat')
    Whd = _group_weight_fn(body, ['Head'])
    Hb = np.array([tuple(bw @ v.co) for v in body.data.vertices if Whd[v.index] > 0.9])
    Hh = np.array([tuple(hair.matrix_world @ v.co) for v in hair.data.vertices])
    head = c.B['Head']
    top_z = max(Hb[:, 2].max(), Hh[:, 2].max())
    sel = Hb[Hb[:, 2] > top_z - 0.09]
    rx = (sel[:, 0].max() - sel[:, 0].min()) / 2 + 0.02
    ry = (sel[:, 1].max() - sel[:, 1].min()) / 2 + 0.02
    hc = Vector((float((sel[:, 0].max() + sel[:, 0].min()) / 2), float((sel[:, 1].max() + sel[:, 1].min()) / 2), top_z - 0.068))
    print('HAT', rx, ry, tuple(hc), top_z)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=hc)
    hat = bpy.context.active_object; hat.name = f'{c.name}_hat'
    hat.scale = (rx, ry, 0.095)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new(); bm.from_mesh(hat.data)
    cut = hc.z - 0.01 + 0.0
    # tilt the brim: lower at the back
    dead = [v for v in bm.verts if v.co.z < -0.01 + (0.03 if v.co.y < 0 else -0.01) * min(1, abs(v.co.y) / ry)]
    bmesh.ops.delete(bm, geom=dead, context='VERTS'); bm.to_mesh(hat.data); bm.free()
    sm = hat.modifiers.new('thick', 'SOLIDIFY'); sm.thickness = 0.008; sm.offset = 1
    hat.data.polygons.foreach_set('use_smooth', [True] * len(hat.data.polygons))
    assign(hat, knit_mat('MN_hat', (0.22, 0.015, 0.03), 320, 'X'))
    # cuff band
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.03, location=(hc.x, hc.y, hc.z + 0.005))
    cuff = bpy.context.active_object; cuff.name = f'{c.name}_hatcuff'
    cuff.scale = (rx + 0.004, ry + 0.004, 0.7); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    cuff.data.polygons.foreach_set('use_smooth', [True] * len(cuff.data.polygons))
    assign(cuff, knit_mat('MN_hatcuff', (0.75, 0.5, 0.05), 400, 'X'))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.045, location=(hc.x, hc.y, hc.z + 0.095 + 0.03))
    pom = bpy.context.active_object; pom.name = f'{c.name}_pompom'
    tx = bpy.data.textures.new('pomnoise', 'CLOUDS'); tx.noise_scale = 0.08
    dmp = pom.modifiers.new('fluff', 'DISPLACE'); dmp.texture = tx; dmp.strength = 0.012
    pom.data.polygons.foreach_set('use_smooth', [True] * len(pom.data.polygons))
    assign(pom, knit_mat('MN_pom', (0.8, 0.55, 0.06), 900, 'X'))
    for o in (hat, cuff, pom):
        mwo = o.matrix_world.copy()
        o.parent = c.arm; o.parent_type = 'BONE'; o.parent_bone = head.name
        bpy.context.view_layer.update()
        o.matrix_world = mwo
    # hide hair that would poke through (keep sideburn/back hair below the hat)
    hair.hide_render = False
    eyew = mesh_by_mat(c, 'Eyewearmat'); eyew.hide_render = True; eyew.hide_viewport = True
    c.arm.data.pose_position = rest
    c.hat = hat; c.coat = coat; c.mittens = mit
    return c


# ------------------------------------------------------------------ pose toolkit
def world_bone(c, name):
    pb = c.B[name]; return c.arm.matrix_world @ pb.matrix


def add_arm_ik(c, side):
    """IK on <side>ForeArm (chain 2) to an empty; Copy Rotation of the hand from the same empty. Influences start at 0."""
    S = 'Left' if side == 'L' else 'Right'
    tgt = bpy.data.objects.new(f'{c.name}_ik{side}', None); link(tgt); tgt.empty_display_size = 0.05
    pole = bpy.data.objects.new(f'{c.name}_pole{side}', None); link(pole)
    fa = c.B[f'{S}ForeArm']; hd = c.B[f'{S}Hand']
    ik = fa.constraints.new('IK'); ik.target = tgt; ik.pole_target = pole; ik.chain_count = 2
    ik.pole_angle = math.radians(-90); ik.influence = 0.0; ik.use_tail = True
    cr = hd.constraints.new('COPY_ROTATION'); cr.target = tgt; cr.influence = 0.0
    cr.target_space = 'WORLD'; cr.owner_space = 'WORLD'
    setattr(c, f'ik{side}', (tgt, pole, ik, cr))
    return tgt, pole, ik, cr


def hand_matrix(fingers_dir, palm_normal, wrist):
    y = Vector(fingers_dir).normalized(); z = Vector(palm_normal)
    z = (z - y * z.dot(y)).normalized(); x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(wrist)
    return M


def key_ik(c, side, f, wrist=None, fingers=None, palm=None, pole=None, infl=1.0, rot_infl=None):
    """Key the IK target (wrist position + hand orientation) for a side at frame f (in the character's ctrl space)."""
    tgt, pl, ik, cr = getattr(c, f'ik{side}')
    P = c.ctrl.matrix_world
    if wrist is not None:
        M = hand_matrix((P.to_3x3() @ Vector(fingers)), (P.to_3x3() @ Vector(palm)), P @ Vector(wrist))
        tgt.matrix_world = M
        tgt.keyframe_insert('location', frame=f); tgt.keyframe_insert('rotation_euler', frame=f)
    if pole is not None:
        pl.location = P @ Vector(pole); pl.keyframe_insert('location', frame=f)
    ik.influence = infl; ik.keyframe_insert('influence', frame=f)
    cr.influence = infl if rot_infl is None else rot_infl; cr.keyframe_insert('influence', frame=f)


FINGERS = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']


def key_fingers(c, side, f, curls, spread=None):
    """curls: dict finger -> (a1,a2,a3) degrees of flexion. Rotation about the bone's local X axis."""
    S = 'Left' if side == 'L' else 'Right'
    for fn, angs in curls.items():
        for j, a in enumerate(angs):
            pb = c.B.get(f'{S}Hand{fn}{j + 1}')
            if pb is None: continue
            pb.rotation_mode = 'QUATERNION'
            ax = Vector((1, 0, 0))
            q = Quaternion(ax, math.radians(a))
            if fn == 'Thumb' and spread is not None and j == 0:
                q = Quaternion(Vector((0, 0, 1)), math.radians(spread)) @ q
            b = c.base.get(pb.name)
            if b is not None:
                pb.location = b[0]; pb.scale = b[2]
                q = b[1] @ q
                pb.keyframe_insert('location', frame=f)
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=f)


def finger_tip(c, side, finger):
    S = 'Left' if side == 'L' else 'Right'
    pb = c.B.get(f'{S}Hand{finger}4') or c.B.get(f'{S}Hand{finger}3')
    return c.arm.matrix_world @ (pb.head if pb.name.endswith('4') or '4_' in pb.name else pb.tail)


def reset_pose(c):
    for pb in c.arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        if pb.name in c.base:
            pb.location, pb.rotation_quaternion, pb.scale = c.base[pb.name]
        else:
            pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)


def set_action(c, name):
    c.arm.animation_data_create()
    c.arm.animation_data.action = None
    reset_pose(c)
    c.arm.animation_data.action = bpy.data.actions[name] if name else None


def bake_action_to_new(c, src_name, frames_map, new_name):
    """Create a fresh action where frame F takes the pose of src action at frames_map(F). Returns the action.
    Only deform bones (mixamorig) are baked."""
    src = bpy.data.actions[src_name]
    act = bpy.data.actions.new(new_name)
    c.arm.animation_data.action = src
    s = bpy.context.scene
    poses = {}
    for F, sf in frames_map:
        s.frame_set(int(math.floor(sf))); fr = sf - math.floor(sf)
        s.frame_current = int(math.floor(sf)); s.frame_set(int(math.floor(sf)), subframe=fr)
        poses[F] = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in c.arm.pose.bones}
    c.arm.animation_data.action = act
    for F, ps in poses.items():
        for pb in c.arm.pose.bones:
            if pb.name not in ps: continue
            pb.location, pb.rotation_quaternion = ps[pb.name]
            pb.keyframe_insert('location', frame=F); pb.keyframe_insert('rotation_quaternion', frame=F)
    return act


def bone_world(c, bone_key):
    pb = c.B[bone_key]
    return c.arm.matrix_world @ pb.matrix


def attach_to_bone(c, o, bone_key, M_rel):
    """Parent o to the bone with relative transform M_rel (bone-world -> object-world)."""
    pb = c.B[bone_key]
    o.parent = c.arm; o.parent_type = 'BONE'; o.parent_bone = pb.name
    bpy.context.view_layer.update()
    o.matrix_world = bone_world(c, bone_key) @ M_rel


CUP_GRIP = None


def cup_rel(side='R'):
    """Cup pose relative to the hand bone: centre in front of the palm (+Z) and along the fingers (+Y);
    cup axis along the knuckle line (X)."""
    sgn = 1 if side == 'R' else -1
    R = Matrix(((0, 0, sgn), (0, 1, 0), (-sgn, 0, 0))).to_4x4()   # cup local Z -> hand X (sign by side)
    # cup local: Z up; place centre at palm offset
    R = Matrix.Rotation(0, 4, 'Z')
    rot = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()  # placeholder, replaced below
    return None


def grip_cup(c, cup, side='R', along=0.075, out=0.045, up_sign=1):
    """Parent cup to the hand: cup axis = hand X * up_sign, centre = wrist + Y*along + Z*out."""
    S = 'Left' if side == 'L' else 'Right'
    bw = bone_world(c, f'{S}Hand')
    sc = bw.to_scale()
    Rb = bw.to_3x3().normalized()
    X, Y, Z = Rb.col[0], Rb.col[1], Rb.col[2]
    up = X * up_sign
    fwd = Z  # cup local -Y faces the palm? keep the sleeve toward the camera; any perpendicular works
    zc = up.normalized(); xc = Y.cross(zc).normalized(); yc = zc.cross(xc)
    Mw = Matrix((xc, yc, zc)).transposed().to_4x4()
    Mw.translation = bw.translation + Y.normalized() * along + Z.normalized() * out
    Mrel = bw.inverted() @ Mw
    attach_to_bone(c, cup, f'{S}Hand', Mrel)
    return Mrel


def key_ik_world(c, side, f, M_hand_world, pole_world=None, infl=1.0):
    tgt, pl, ik, cr = getattr(c, f'ik{side}')
    M = M_hand_world.normalized() if hasattr(M_hand_world, 'normalized') else M_hand_world
    loc, rot, _ = M_hand_world.decompose()
    tgt.location = loc; tgt.rotation_mode = 'QUATERNION'; tgt.rotation_quaternion = rot
    tgt.keyframe_insert('location', frame=f); tgt.keyframe_insert('rotation_quaternion', frame=f)
    if pole_world is not None:
        pl.location = pole_world; pl.keyframe_insert('location', frame=f)
    ik.influence = infl; ik.keyframe_insert('influence', frame=f)
    cr.influence = infl; cr.keyframe_insert('influence', frame=f)

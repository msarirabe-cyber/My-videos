"""Characters: Larry (cool_man) and everyone else (mr_man_walking copies). Only re-colour / re-clothe, accessories in code."""
from lib import *
import bmesh, mocap
from scene_utils import import_character

COOL = A + '/characters/cool_man/scene.gltf'; MR = A + '/characters/mr_man_walking/scene.gltf'

def by_mat(ms, key):
    return [o for o in ms if o.data.materials and key.lower() in o.data.materials[0].name.lower()]

def dom_groups(o, bm):
    dl = bm.verts.layers.deform.verify(); names = [re.sub(r'_\d+$', '', g.name.replace('mixamorig:', '')) for g in o.vertex_groups]
    out = []
    for v in bm.verts:
        d = v[dl]; out.append(names[max(d.keys(), key=lambda k: d[k])] if len(d.keys()) else '')
    return out

def components(bm):
    seen = set(); parts = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        parts.append(comp)
    return parts

def bone_head_w(arm, canon):
    for b in arm.data.bones:
        if mocap.canonical(b.name) == canon: return arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local, b.name
    raise KeyError(canon)

def tex_median(m):
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'baseColor' in n.image.name or n.type == 'TEX_IMAGE' and n.image and 'diffuse' in n.image.name:
            px = np.array(n.image.pixels[:]).reshape(-1, 4)[:, :3]; return np.median(px[px.sum(1) > 0.3], axis=0)
    return np.array([.8, .6, .5])

def hand_skin(o):
    """skin colour sampled from the base-colour texture at the UVs of the hand / finger vertices"""
    img = None
    for n in o.data.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and ('baseColor' in n.image.name or 'diffuse' in n.image.name): img = n.image
    w, h = img.size; px = np.array(img.pixels[:]).reshape(h, w, 4)
    names = [g.name for g in o.vertex_groups]; uv = o.data.uv_layers[0].data; cols = []
    for l in o.data.loops:
        v = o.data.vertices[l.vertex_index]
        if not v.groups: continue
        g = names[max(v.groups, key=lambda x: x.weight).group]
        if 'Hand' in g:
            u = uv[l.index].uv; cols.append(px[int(u[1] % 1 * (h - 1)), int(u[0] % 1 * (w - 1)), :3])
    return np.median(np.array(cols), axis=0)

def plaid_mat(name, base=(.62, .08, .07), dark=(.06, .05, .07), light=(.9, .86, .75), scale=14.0):
    """woven plaid from rest-position (Generated) coords, so it sticks to the cloth when it deforms"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = bsdf(m); b.inputs['Roughness'].default_value = .85
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    def band(sock, freq, width, off=0.0):
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = freq; mu.inputs[2].default_value = off; nt.links.new(sock, mu.inputs[0])
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(mu.outputs[0], fr.inputs[0])
        lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = width; nt.links.new(fr.outputs[0], lt.inputs[0]); return lt.outputs[0]
    def mix(a, b_, fac, blend='MIX', f=1.0):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = blend
        if isinstance(fac, float): mx.inputs[0].default_value = fac
        else:
            mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = f; nt.links.new(fac, mm.inputs[0]); nt.links.new(mm.outputs[0], mx.inputs[0])
        for s, v in ((6, a), (7, b_)):
            if isinstance(v, tuple): mx.inputs[s].default_value = (*v, 1)
            else: nt.links.new(v, mx.inputs[s])
        return mx.outputs[2]
    X = sep.outputs['X']; Z = sep.outputs['Z']
    c = mix(base, dark, band(X, scale, .38), f=.62)
    c = mix(c, dark, band(Z, scale * 1.9, .38), f=.62)
    c = mix(c, light, band(X, scale, .06, .28), f=.9)
    c = mix(c, light, band(Z, scale * 1.9, .06, .28), f=.9)
    nt.links.new(c, b.inputs['Base Color']); return m

def skin_mat(name, col):
    return new_mat(name, tuple(np.array(col) * np.array([.93, .78, .70])), rough=.6)

def reskin_arms(o, arm, skin, sleeve_t=0.55, delete=False, radii=(.051, .045, .034), tank=False):
    """short sleeves: cloth below mid upper-arm becomes bare arm (skin material, slimmed to arm size) or is removed"""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); dg = dom_groups(o, bm)
    mwi = o.matrix_world.inverted(); mw = o.matrix_world
    o.data.materials.append(skin); si = len(o.data.materials) - 1; mark = set()
    for side in ('Left', 'Right'):
        sh, el, _ = bone_head_w(arm, side + 'Arm'); el2, wr, _ = bone_head_w(arm, side + 'ForeArm'); el = el2
        for v in bm.verts:
            g = dg[v.index]
            if not g.startswith(side): continue
            p = mw @ v.co
            if g.endswith('ForeArm'):
                ax0, ax1, r0, r1 = el, wr, radii[1], radii[2]
            elif g.endswith('Arm') or (tank and g.endswith('Shoulder')):
                ax0, ax1, r0, r1 = sh, el, radii[0], radii[1]
            else: continue
            d = ax1 - ax0; t = (p - ax0).dot(d) / d.length_squared
            if g.endswith('Arm') and not g.endswith('ForeArm') and t < (-.2 if tank else sleeve_t): continue
            mark.add(v.index)
            if not delete:
                tt = min(max(t, 0), 1); c = ax0 + d * tt; rad = p - c; r = r0 + (r1 - r0) * tt
                if rad.length > 1e-5: v.co = mwi @ (c + rad.normalized() * min(rad.length, r) * (1 if rad.length < r else 1) if rad.length <= r else c + rad.normalized() * r)
    if delete:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in mark], context='VERTS')
    else:
        for f in bm.faces:
            if all(v.index in mark for v in f.verts): f.material_index = si
    bm.to_mesh(o.data); bm.free(); o.data.update()

def to_head(obj, arm):
    """bone-parent an accessory to the head, keeping its world position"""
    _, _, hn = bone_head_w(arm, 'Head'); bpy.context.view_layer.update(); mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = hn; bpy.context.view_layer.update(); obj.matrix_world = mw

def to_bone(obj, arm, canon):
    _, _, hn = bone_head_w(arm, canon); bpy.context.view_layer.update(); mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = hn; bpy.context.view_layer.update(); obj.matrix_world = mw

def curve_tube(name, pts, r, mat, cyclic=False, res=3):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res; cu.resolution_u = 8
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    sp.use_cyclic_u = cyclic; sp.use_endpoint_u = not cyclic; sp.order_u = 3
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat); return o

def aviators(c, eye_dx=.032, temple_x=.076, ear_y=.105, s=1.0, name='aviators'):
    """c = point between the eyes on the lens plane (world). Thin gold wire frame, teardrop dark lenses, double bridge."""
    gold = new_mat('av_gold', (.83, .62, .22), rough=.25, metal=1.0)
    lens = new_mat('av_lens', (.03, .05, .04), rough=.06, metal=.0, spec=1.0, coat=1.0)
    objs = []; cx, cy, cz = c
    def outline(sx):
        pts = []
        for i in range(28):
            a = 2 * math.pi * i / 28; ca, sa = math.cos(a), math.sin(a)
            w = .030 * s; h = (.022 if sa > 0 else .028) * s
            x = w * ca * (1 - .18 * (sa < 0) * abs(sa) * (1 if ca * 1 < 0 else -.4))   # teardrop: inner-lower corner pulled in
            z = h * sa
            xx = x * 1.0; yy = .010 * (abs(xx + .0) / .03) ** 2 * 1.0                   # wrap-around curve
            pts.append((cx + sx * (eye_dx * s + xx), cy + yy * (1 if True else 0) + .012 * max(0, (eye_dx * s + xx) / .06) ** 2, cz + z - .004 * s))
        return pts
    for sx in (-1, 1):
        pts = outline(sx)
        objs.append(curve_tube('av_rim', pts, .0011 * s, gold, cyclic=True))
        ctr = np.mean(np.array(pts), 0)
        vs = [tuple(ctr)] + pts; fs = [(0, 1 + i, 1 + (i + 1) % len(pts)) for i in range(len(pts))]
        lo = mesh_obj('av_lens', vs, fs, lens); objs.append(lo)
        # temple arm: hinge -> over the ear -> hook down
        hx = cx + sx * temple_x * s; hz = cz + .010 * s; p0 = max(pts, key=lambda p: sx * p[0])
        objs.append(curve_tube('av_arm', [(p0[0], p0[1], hz), (hx, cy + .02, hz), (hx + sx * .002, cy + ear_y * .6, hz + .002), (hx, cy + ear_y, hz - .002), (hx - sx * .002, cy + ear_y + .018, hz - .022)], .0010 * s, gold))
    for dz in (.012, .002):
        objs.append(curve_tube('av_bridge', [(cx - (eye_dx - .028) * s, cy + .0005, cz + dz * s), (cx, cy - .002, cz + (dz + .002) * s), (cx + (eye_dx - .028) * s, cy + .0005, cz + dz * s)], .0010 * s, gold))
    for o in objs:
        if o.type == 'CURVE':
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH')
    o = join(objs, name)
    for p in o.data.polygons: p.use_smooth = True
    return o

def lathe(name, profile, mat, seg=32, cap=True):
    """profile: list of (r, z)"""
    vs = []; fs = []
    for r, z in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg; vs.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(profile) - 1):
        for i in range(seg):
            a = j * seg + i; b = j * seg + (i + 1) % seg; fs.append((a, b, b + seg, a + seg))
    if cap:
        fs.append(tuple(reversed(range(seg)))); fs.append(tuple(range((len(profile) - 1) * seg, len(profile) * seg)))
    o = mesh_obj(name, vs, fs, mat)
    for p in o.data.polygons: p.use_smooth = True
    return o

def head_dims(arm, ms):
    """head centre / top / half-widths from the skinned mesh around the head bone (rest pose, world)"""
    h, t, _ = bone_head_w(arm, 'Head'); pts = []
    for o in ms:
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); mw = np.array(o.matrix_world)
        p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; pts.append(p[p[:, 2] > h[2] + .03])
    p = np.concatenate(pts); return p.min(0), p.max(0)

def ball_cap(arm, ms, color=(.7, .1, .08), name='cap'):
    lo, hi = head_dims(arm, ms); cx = (lo[0] + hi[0]) / 2; cy = (lo[1] + hi[1]) / 2 + .008; top = hi[2]
    rx = (hi[0] - lo[0]) / 2 + .006; ry = (hi[1] - lo[1]) / 2 + .004; zb = top - .085
    m = new_mat(name + '_cloth', color, rough=.9)
    vs = []; fs = []; n = 32; rings = 8
    for j in range(rings + 1):
        ph = (math.pi / 2) * j / rings; r = math.cos(ph) ** .8; z = zb + (top + .012 - zb) * math.sin(ph)
        for i in range(n):
            a = 2 * math.pi * i / n; vs.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a), z))
    for j in range(rings):
        for i in range(n):
            a = j * n + i; b = j * n + (i + 1) % n; fs.append((a, b, b + n, a + n))
    crown = mesh_obj(name, vs, fs, m)
    # curved bill at the front (-Y)
    bv = []; bf = []; k = 14; rows = 5
    for j in range(rows + 1):
        e = j / rows
        for i in range(k + 1):
            a = math.pi * (1.18 + .64 * i / k); cc = math.cos(a); ss = math.sin(a)
            x = cx + (rx + .0 + e * .012) * cc * (1 - .25 * e); y = cy + ry * ss - e * .085 * (1 - (2 * i / k - 1) ** 2 * .55)
            z = zb + .004 - e * .016 - .012 * (2 * i / k - 1) ** 2 * e
            bv.append((x, y, z))
    for j in range(rows):
        for i in range(k):
            a = j * (k + 1) + i; bf.append((a, a + 1, a + k + 2, a + k + 1))
    bill = mesh_obj(name + '_bill', bv, bf, m); md = bill.modifiers.new('s', 'SOLIDIFY'); md.thickness = .004
    btn = lathe(name + '_btn', [(.0, .0), (.007, .0), (.006, .004), (0, .005)], m, 12, cap=False); btn.location = (cx, cy, top + .011)
    for o in (crown, bill):
        for p in o.data.polygons: p.use_smooth = True
    md = crown.modifiers.new('s', 'SOLIDIFY'); md.thickness = .003
    o = join([crown, bill, btn], name); to_head(o, arm); return o

def peaked_cap(arm, ms, band=(.02, .02, .03), top=(.95, .95, .95), badge=True, name='hat', peak=(.02, .02, .02)):
    """captain / police peaked cap: band, flared crown, shiny visor, small plain metal badge (no text)"""
    lo, hi = head_dims(arm, ms); cx = (lo[0] + hi[0]) / 2; cy = (lo[1] + hi[1]) / 2 + .006; t = hi[2]
    rx = (hi[0] - lo[0]) / 2 + .007; ry = (hi[1] - lo[1]) / 2 + .005; zb = t - .075
    mb = new_mat(name + '_band', band, rough=.7); mt = new_mat(name + '_top', top, rough=.85); mp = new_mat(name + '_peak', peak, rough=.15, coat=1)
    def ring(sx, sy, z, tilt=0.0, n=40): return [(cx + rx * sx * math.cos(2 * math.pi * i / n), cy + ry * sy * math.sin(2 * math.pi * i / n) + 0, z + tilt * math.sin(2 * math.pi * i / n)) for i in range(n)]
    n = 40
    def loft(rings, mat, nm, capit=False):
        vs = [p for r in rings for p in r]; fs = []
        for j in range(len(rings) - 1):
            for i in range(n):
                a = j * n + i; b = j * n + (i + 1) % n; fs.append((a, b, b + n, a + n))
        if capit: fs.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
        o = mesh_obj(nm, vs, fs, mat)
        for p in o.data.polygons: p.use_smooth = True
        return o
    bo = loft([ring(1, 1, zb), ring(1.005, 1.005, zb + .042)], mb, name + '_b')
    cr = loft([ring(1.005, 1.005, zb + .042), ring(1.2, 1.15, zb + .082, -.012), ring(1.22, 1.17, zb + .092, -.012), ring(1.1, 1.06, zb + .102, -.012), ring(.6, .6, zb + .106, -.012), ring(.02, .02, zb + .107, -.012)], mt, name + '_c')
    bv = []; bf = []; k = 16; rows = 5
    for j in range(rows + 1):
        e = j / rows
        for i in range(k + 1):
            a = math.pi * (1.14 + .72 * i / k); u = 2 * i / k - 1
            bv.append((cx + rx * math.cos(a) * (1 + .02 * e), cy + ry * math.sin(a) - e * .062 * (1 - u * u * .6), zb + .006 - e * .03 - .010 * u * u * e))
    for j in range(rows):
        for i in range(k): a = j * (k + 1) + i; bf.append((a, a + 1, a + k + 2, a + k + 1))
    vi = mesh_obj(name + '_v', bv, bf, mp); md = vi.modifiers.new('s', 'SOLIDIFY'); md.thickness = .004
    for p in vi.data.polygons: p.use_smooth = True
    parts = [bo, cr, vi]
    if badge:
        g = new_mat(name + '_gold', (.85, .65, .2), rough=.3, metal=1)
        bd = lathe(name + '_badge', [(0, 0), (.017, 0), (.019, .003), (.012, .006), (0, .007)], g, 8, cap=False)
        bd.rotation_euler = (math.radians(100), 0, 0); bd.scale = (1, 1.25, 1); bd.location = (cx, cy - ry * 1.07, zb + .06); parts.append(bd)
    o = join(parts, name); to_head(o, arm); return o

def headset(arm, ms, name='headset'):
    lo, hi = head_dims(arm, ms); cx = (lo[0] + hi[0]) / 2; cy = (lo[1] + hi[1]) / 2 + .01; t = hi[2]; rx = (hi[0] - lo[0]) / 2
    ez = t - .125; blk = new_mat('hs_black', (.02, .02, .02), rough=.45); gry = new_mat('hs_grey', (.25, .25, .27), rough=.4, metal=.6)
    parts = []
    band = [(cx + (rx + .012) * math.cos(a), cy + .012, ez + (t + .112 - ez) * math.sin(a) * .98) for a in np.linspace(-0.05, math.pi + .05, 15)]
    parts.append(curve_tube('hs_band', band, .0045, gry))
    for sx in (-1, 1):
        cup = lathe('hs_cup', [(0, 0), (.03, 0), (.034, .006), (.034, .02), (.028, .028), (0, .03)], blk, 20, cap=False)
        cup.rotation_euler = (0, math.radians(90) * sx, 0); cup.scale = (1.25, 1, 1); cup.location = (cx + sx * (rx - .004), cy + .012, ez); parts.append(cup)
    mic = [(cx - rx - .01, cy + .0, ez - .02), (cx - rx - .012, cy - .05, ez - .055), (cx - rx * .75, cy - .10, ez - .068), (cx - .028, cy - .118, ez - .068)]
    parts.append(curve_tube('hs_boom', mic, .0025, blk))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.009, segments=12, ring_count=8, location=mic[-1]); f = bpy.context.object; f.scale = (1.4, 1, 1); assign(f, blk); parts.append(f)
    for o in parts:
        if o.type == 'CURVE':
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH')
    o = join(parts, name)
    for p in o.data.polygons: p.use_smooth = True
    to_head(o, arm); return o

# ------------------------------------------------------------------------------------------ Larry
def make_larry(at=(0, 0, 0), name='Larry', frost=0.0):
    root, arm, ms = import_character(COOL, height=1.80, at=at, name=name)
    bpy.context.view_layer.update(); z0 = at[2]
    top = by_mat(ms, 'Outfit_Top')[0]; body = by_mat(ms, 'Body')[0]
    skin_col = hand_skin(body); skin = skin_mat('larry_skin', skin_col)
    plaid = plaid_mat('larry_plaid'); tee = new_mat('larry_tee', (.9, .9, .88), rough=.9)
    bm = bmesh.new(); bm.from_mesh(top.data); bm.verts.ensure_lookup_table(); dg = dom_groups(top, bm); mw = top.matrix_world
    kill = []; teev = set(); glove = set()
    for comp in components(bm):
        p = np.array([mw @ v.co for v in comp]) - np.array(at); lo, hi = p.min(0), p.max(0)
        gs = [dg[v.index] for v in comp]; hand = sum('Hand' in g for g in gs) / len(gs)
        if hand > .5: glove |= {v.index for v in comp}; continue
        if hi[1] > .17 and lo[2] > 1.3: kill += comp; continue                      # hood
        if lo[0] > -.17 and hi[0] < .17 and hi[1] < .11 and lo[2] > .9 and not any('Arm' in g for g in gs): teev |= {v.index for v in comp}; continue
        kill += [v for v in comp if (mw @ v.co).z - z0 < .90 and 'Arm' not in dg[v.index]]     # long coat -> shirt length
    top.data.materials.clear()
    for m in (plaid, tee, skin): top.data.materials.append(m)
    for f in bm.faces:
        ids = [v.index for v in f.verts]
        f.material_index = 2 if all(i in glove for i in ids) else (1 if all(i in teev for i in ids) else 0)
    bmesh.ops.delete(bm, geom=list(set(kill)), context='VERTS'); bm.to_mesh(top.data); bm.free()
    reskin_arms(top, arm, skin, sleeve_t=.5)
    top.data.materials.pop(index=3) if len(top.data.materials) > 3 and False else None
    # reskin_arms appended skin again as slot 3 - fine
    tint(by_mat(ms, 'Bottom')[0].data.materials[0], (.30, .50, .95), val=6.0)       # blue jeans
    tint(by_mat(ms, 'Footwear')[0].data.materials[0], (.92, .92, .9), val=3.0)       # white sneakers
    tint(by_mat(ms, 'Hair')[0].data.materials[0], (.5, .28, .13), val=3.2)          # brown hair
    g = by_mat(ms, 'Glasses')[0]; glo, ghi = wbounds([g]); ms = [o for o in ms if o != g]; bpy.data.objects.remove(g)
    eyes = by_mat(ms, 'Eye'); elo, ehi = wbounds(eyes); ec = (elo + ehi) / 2
    av = aviators((ec[0], glo[1] - .001, ec[2] - .002), eye_dx=(ehi[0] - elo[0]) / 2 - .008, temple_x=(ghi[0] - glo[0]) / 2 - .002, ear_y=.10)
    to_head(av, arm)
    # thick moustache: the Moustache mesh of the other allowed model (mr_man_walking), fitted under Larry's nose
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MR); new = [o for o in bpy.data.objects if o not in before]
    mo = [o for o in new if o.type == 'MESH' and o.data.materials and 'Moustache' in o.data.materials[0].name][0]
    bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); ev = mo.evaluated_get(dg_); em = ev.to_mesh()
    co = np.empty(len(em.vertices) * 3); em.vertices.foreach_get('co', co); mwm = np.array(ev.matrix_world)
    co = co.reshape(-1, 3) @ mwm[:3, :3].T + mwm[:3, 3]; ev.to_mesh_clear()
    for md in list(mo.modifiers): mo.modifiers.remove(md)
    mo.parent = None; mo.matrix_world = Matrix.Identity(4); mo.data.vertices.foreach_set('co', co.ravel()); mo.data.update()
    for o in new:
        if o != mo: bpy.data.objects.remove(o)
    lo, hi = wbounds([mo]); c = (lo + hi) / 2; s = .074 / (hi[0] - lo[0])
    mo.data.transform(Matrix.Translation((-c[0], -hi[1] * 0 - lo[1], -c[2])) )
    hz = (hi[2] - lo[2]) * s
    mo.data.transform(Matrix.Diagonal((s, s * .8, .026 / hz * s, 1)))
    teeth = by_mat(ms, 'Teeth'); tlo, thi = wbounds(teeth); sk = by_mat(ms, 'Skin')[0]
    co = np.array([sk.matrix_world @ v.co for v in sk.data.vertices]); zc = thi[2] - .010
    front = co[(abs(co[:, 2] - zc) < .008) & (abs(co[:, 0] - ec[0]) < .012)][:, 1].min()
    mo.location = (ec[0], front - .009, zc)
    mm = new_mat('larry_stache', (.10, .055, .03), rough=.8); assign(mo, mm)
    for p in mo.data.polygons: p.use_smooth = True; mo.name = name + '_moustache'
    to_head(mo, arm)
    if frost:
        fm = new_mat('frost', (.92, .96, 1.0), rough=.5)
    return root, arm, ms + [av, mo]

# ------------------------------------------------------------------------------------------ extras
LOOKS = {
 'friend_cap':  dict(h=1.76, top=(.95, .55, .12), sleeves='tee', bottom=((.20, .33, .6), 2.2), shoes=((.9, .9, .9), 2.5), hair=((.75, .6, .35), 2.0), keep=(), cap=(.12, .25, .6)),
 'friend_tank': dict(h=1.84, top=(.92, .92, .9), sleeves='tank', bottom=((.5, .38, .22), 2.2), shoes=((.5, .3, .15), 1.5), hair=((.12, .1, .09), 1.0), keep=('Beard', 'Moustache')),
 'pilot':       dict(h=1.82, top=(.97, .97, .97), sleeves='tee', bottom=((.05, .06, .12), 1.0), shoes=((.05, .05, .05), 1.0), hair=((.3, .3, .3), 1.8), keep=('Moustache',), hat='captain', headset=True, epaulettes=4),
 'copilot':     dict(h=1.76, top=(.97, .97, .97), sleeves='tee', bottom=((.05, .06, .12), 1.0), shoes=((.05, .05, .05), 1.0), hair=((.7, .5, .25), 2.0), keep=(), hat='captain', headset=True, epaulettes=3),
 'police_a':    dict(h=1.85, top=(.72, .62, .42), sleeves='tee', bottom=((.33, .36, .22), 2.0), shoes=((.04, .04, .04), 1.0), hair=((.1, .08, .07), 1.0), keep=('Moustache',), hat='police', badge=True),
 'police_b':    dict(h=1.77, top=(.72, .62, .42), sleeves='tee', bottom=((.33, .36, .22), 2.0), shoes=((.04, .04, .04), 1.0), hair=((.5, .3, .15), 2.0), keep=(), hat='police', badge=True),
}

def make_extra(kind, at=(0, 0, 0), name=None):
    L = LOOKS[kind]; name = name or kind
    root, arm, ms = import_character(MR, height=L['h'], at=at, name=name)
    for o in list(ms):                       # each copy gets its own materials
        o.data.materials[0] = o.data.materials[0].copy()
    for part in ('Eyewear', 'Beard', 'Moustache'):
        if part not in L.get('keep', ()):
            for o in by_mat(ms, part + 'mat'): ms.remove(o); bpy.data.objects.remove(o)
    top = by_mat(ms, 'Topmat')[0]; body = [o for o in by_mat(ms, 'Bodymat') if len(o.data.polygons) > 5000][0]
    m = top.data.materials[0]; b = bsdf(m)
    for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = (*L['top'], 1); b.inputs['Roughness'].default_value = .85
    for nm in ('Metallic', 'Specular IOR Level'):
        for l in list(b.inputs[nm].links): m.node_tree.links.remove(l)
    b.inputs['Metallic'].default_value = 0; b.inputs['Specular IOR Level'].default_value = .3
    skin = skin_mat(name + '_skin', hand_skin(body))
    reskin_arms(top, arm, skin, sleeve_t=.5, tank=(L['sleeves'] == 'tank'), radii=(.050, .044, .033))
    c, v = L['bottom']; tint(by_mat(ms, 'Bottommat')[0].data.materials[0], c, val=v)
    c, v = L['shoes']; tint(by_mat(ms, 'Shoesmat')[0].data.materials[0], c, val=v)
    c, v = L['hair']
    for part in ('Hairmat', 'Beardmat', 'Moustachemat'):
        for o in by_mat(ms, part): tint(o.data.materials[0], c, val=v)
    acc = []; headms = [body] + by_mat(ms, 'Hairmat')
    if L.get('cap'): acc.append(ball_cap(arm, headms, L['cap'], name + '_cap'))
    if L.get('hat') == 'captain': acc.append(peaked_cap(arm, headms, band=(.02, .02, .04), top=(.95, .95, .95), name=name + '_hat'))
    if L.get('hat') == 'police': acc.append(peaked_cap(arm, headms, band=(.25, .2, .12), top=(.62, .52, .34), name=name + '_hat'))
    if L.get('headset'): acc.append(headset(arm, headms, name + '_headset'))
    return root, arm, ms + acc

def idle_pose(arm, at, heading=0, clip='idle_standing', t=1.0, frame=1):
    seq = mocap.Sequence(fps=30); seq.add(clip, start=t, end=t + .2)
    res = mocap.apply(arm, seq, start_frame=frame, at=(at[0], at[1]), heading=heading, floor_z=at[2] if len(at) > 2 else 0.0)
    return res

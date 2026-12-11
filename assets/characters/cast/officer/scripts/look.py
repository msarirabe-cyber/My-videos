"""Materials + built props for the cast officer (MakeHuman/MPFB CC0 textures, Poly Haven CC0 micro detail).
    import look; look.apply(rig)
skin: young_caucasian_male (CC0), smooth game-realistic shader, clean-shaven (no stubble)
police: navy uniform, shield badge (no text) on the chest, holster + cuff case on the belt
fire  : tan turnout coat + trousers (slightly bulkier), lime/silver reflective bands, black boots,
        traditional fire helmet (built here) sitting ON the head
casual: plain heather-grey tee, dark jeans, brown leather shoes"""
import os, math, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import look_cast
from look_cast import (smooth_skin, suit_material, hair_material, metal, plastic, badge, belt_kit, _bone_parent,
                       _rest_coords, _link)
import mhlook
from mhlook import _new, _fresh, _tex, img, eye_material, simple_material

HERE = os.path.dirname(os.path.abspath(__file__))
mhlook.TEX = os.path.join(HERE, "..", "textures")
HAIR_RGB = (0.085, 0.055, 0.032)          # medium-dark brown


def fire_material(mat):
    """tan turnout canvas + reflective trim: 'band' vertex attribute (0..1 across a band) -> lime | silver | lime"""
    suit_material(mat, "fire_suit_diffuse.png", "male_casualsuit01_normal.png")
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    link = [l for l in nt.links if l.to_socket == bs.inputs['Base Color']][0]
    src = link.from_socket
    nt.links.remove(link)
    attr = _new(nt, 'ShaderNodeAttribute', (-700, 700)); attr.attribute_name = "band"
    att2 = _new(nt, 'ShaderNodeAttribute', (-700, 500)); att2.attribute_name = "band_on"
    # silver centre where band in (0.33, 0.67)
    c1 = _new(nt, 'ShaderNodeMath', (-450, 700), operation='GREATER_THAN'); c1.inputs[1].default_value = 0.34
    c2 = _new(nt, 'ShaderNodeMath', (-450, 600), operation='LESS_THAN'); c2.inputs[1].default_value = 0.66
    nt.links.new(attr.outputs['Fac'], c1.inputs[0]); nt.links.new(attr.outputs['Fac'], c2.inputs[0])
    mid = _new(nt, 'ShaderNodeMath', (-250, 650), operation='MULTIPLY')
    nt.links.new(c1.outputs[0], mid.inputs[0]); nt.links.new(c2.outputs[0], mid.inputs[1])
    o1 = _new(nt, 'ShaderNodeMath', (-450, 450), operation='GREATER_THAN'); o1.inputs[1].default_value = 0.0
    o2 = _new(nt, 'ShaderNodeMath', (-450, 350), operation='LESS_THAN'); o2.inputs[1].default_value = 1.0
    nt.links.new(attr.outputs['Fac'], o1.inputs[0]); nt.links.new(attr.outputs['Fac'], o2.inputs[0])
    on0 = _new(nt, 'ShaderNodeMath', (-300, 500), operation='MULTIPLY')
    nt.links.new(o1.outputs[0], on0.inputs[0]); nt.links.new(o2.outputs[0], on0.inputs[1])
    va = _new(nt, 'ShaderNodeMath', (-300, 300), operation='GREATER_THAN'); va.inputs[1].default_value = 0.995
    nt.links.new(att2.outputs['Fac'], va.inputs[0])
    on = _new(nt, 'ShaderNodeMath', (-150, 500), operation='MULTIPLY')
    nt.links.new(on0.outputs[0], on.inputs[0]); nt.links.new(va.outputs[0], on.inputs[1])
    trim = _new(nt, 'ShaderNodeMix', (0, 650), data_type='RGBA')
    trim.inputs[6].default_value = (0.62, 0.78, 0.05, 1)      # lime-yellow
    trim.inputs[7].default_value = (0.72, 0.72, 0.70, 1)      # silver
    nt.links.new(mid.outputs[0], trim.inputs['Factor'])
    m = _new(nt, 'ShaderNodeMix', (250, 500), data_type='RGBA')
    nt.links.new(on.outputs[0], m.inputs['Factor'])
    nt.links.new(src, m.inputs[6]); nt.links.new(trim.outputs[2], m.inputs[7])
    nt.links.new(m.outputs[2], bs.inputs['Base Color'])
    # trim is a bit shinier
    rr = _new(nt, 'ShaderNodeMapRange', (250, 300))
    rr.inputs['To Min'].default_value = 0.85; rr.inputs['To Max'].default_value = 0.4
    nt.links.new(on.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], bs.inputs['Roughness'])


def fire_bands(rig, suit):
    """rest-pose vertex attribute 'band' = continuous coordinate across the nearest reflective band
    (0..1 inside the band, linear across faces so the edges stay straight): chest + waist bands on the coat,
    a band round each forearm above the cuff and each upper arm, two bands round each shin of the trousers"""
    mw = np.array(suit.matrix_world)
    V = _rest_coords(suit) @ mw[:3, :3].T + mw[:3, 3]
    W = lambda b: np.array(rig.matrix_world @ rig.data.bones[b].head_local)
    width = 0.05
    coord = np.full(len(V), 9.0)
    best = np.full(len(V), 9.0)

    def ring_along(p0, p1, at, radius, sel_extra=None):
        ax = (p1 - p0) / np.linalg.norm(p1 - p0)
        c = p0 + ax * at
        d = V - c
        a = d @ ax
        r = np.linalg.norm(d - np.outer(a, ax), axis=1)
        sel = (np.abs(a) < 0.07) & (r < radius) & (np.abs(a) < best)
        if sel_extra is not None:
            sel &= sel_extra
        coord[sel] = a[sel] / width + 0.5
        best[sel] = np.abs(a[sel])

    sh = W("Spine2"); hips = W("Hips")
    for side, sx in (("Left", 1), ("Right", -1)):
        e, w = W(side + "ForeArm"), W(side + "Hand")
        s = W(side + "Arm")
        armside = (V[:, 0] - hips[0]) * sx > 0.17
        ring_along(e, w, np.linalg.norm(w - e) - 0.09, 0.09, armside)
        ring_along(s, e, np.linalg.norm(e - s) * 0.55, 0.10, armside)
        k, an = W(side + "Leg"), W(side + "Foot")
        Lk = np.linalg.norm(an - k)
        legside = (V[:, 0] - hips[0]) * sx > -0.01
        ring_along(k, an, Lk * 0.45, 0.13, legside)
        ring_along(k, an, Lk * 0.70, 0.13, legside)
    torso = np.abs(V[:, 0] - hips[0]) < 0.19
    for zc in (sh[2] - 0.07, hips[2] + 0.14):
        a = V[:, 2] - zc
        sel = torso & (np.abs(a) < 0.07) & (np.abs(a) < best)
        coord[sel] = a[sel] / width + 0.5
        best[sel] = np.abs(a[sel])
    me = suit.data
    on = (best < 8).astype(np.float32)          # 1 where the band coordinate is valid
    for nm, vals in (("band", coord), ("band_on", on)):
        at = me.attributes.get(nm) or me.attributes.new(nm, 'FLOAT', 'POINT')
        at.data.foreach_set("value", vals.astype(np.float32))


def inflate(obj, d):
    """push a garment out along its normals by d metres in every shape key (bulky turnout cloth)"""
    me = obj.data
    n = len(me.vertices)
    nr = np.empty(n * 3); me.vertices.foreach_get("normal", nr); nr = nr.reshape(n, 3)
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            c = np.empty(n * 3); kb.data.foreach_get("co", c)
            kb.data.foreach_set("co", (c.reshape(n, 3) + nr * d).ravel())
    co = np.empty(n * 3); me.vertices.foreach_get("co", co)
    me.vertices.foreach_set("co", (co.reshape(n, 3) + nr * d).ravel())
    me.update()


# ---------------------------------------------------------------- fire helmet
def helmet(rig, body, hair, margin=0.003):
    """traditional fire helmet: smooth composite dome with a raised comb and 4 ribs a side, brim short at the
    front and long + sloping down at the back, plain front shield (no text). The inner surface is fitted around the
    scalp + hair (every point above the rim stays inside with `margin`), so it rests ON the hair."""
    hd = rig.data.bones["Head"]
    H0 = Vector(rig.matrix_world @ hd.head_local); H1 = Vector(rig.matrix_world @ hd.tail_local)
    eL = rig.matrix_world @ rig.data.bones["eye.L"].head_local
    eR = rig.matrix_world @ rig.data.bones["eye.R"].head_local
    eyes = (eL + eR) / 2
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in (body, hair):                 # evaluated (rest pose, helper geometry masked away)
        e = o.evaluated_get(dg); me = e.to_mesh()
        P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", P)
        mw = np.array(e.matrix_world)
        P = P.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        e.to_mesh_clear()
        pts.append(P[(P[:, 2] > eyes.z + 0.02) & (np.abs(P[:, 0] - eyes.x) < 0.2)])
    P = np.concatenate(pts)
    top = P[:, 2].max()
    # rim plane: 2.8 cm above the eyes at the front, sloping down to ~ear-top level at the back
    front_z = eyes.z + 0.028
    yfront = P[:, 1].min(); yback = P[:, 1].max()
    slope = 0.035 / max(yback - yfront, 1e-3)

    def rim_z(y):
        return front_z - (y - yfront) * slope
    inside = P[P[:, 2] > rim_z(P[:, 1]) - 0.004]
    c = np.array([eyes.x, (yfront + yback) / 2 + 0.004, front_z - 0.01])
    r = np.array([(P[:, 0].max() - P[:, 0].min()) / 2, (yback - yfront) / 2, top - c[2]])
    q = (inside - c) / r
    k = np.sqrt((q ** 2).sum(1)).max()
    print("HELMET radii", r.round(3), "k", round(float(k), 3))
    # conforming inner radius: for each dome direction the farthest scalp/hair point near it + margin, smoothed
    nu, nv = 64, 28
    nd = 22                                   # dome rows (v <= 0.78)
    D = inside - c
    Dn = D / r
    Dn /= np.linalg.norm(Dn, axis=1, keepdims=True)
    dist = np.linalg.norm(D / r, axis=1)      # in ellipsoid units
    RT = np.ones((nu, nd + 1))
    for i in range(nu):
        phi = 2 * math.pi * i / nu
        for j in range(nd + 1):
            lat = (j / nd) * (math.pi / 2)
            dvec = np.array([math.sin(lat) * math.sin(phi), -math.sin(lat) * math.cos(phi), math.cos(lat)])
            near = Dn @ dvec > math.cos(math.radians(14))
            RT[i, j] = dist[near].max() if near.any() else 0.9
    from scipy.ndimage import gaussian_filter, maximum_filter
    raw = RT.copy()
    RT = maximum_filter(RT, size=5, mode=('wrap', 'nearest'))
    for _ in range(6):
        RT = np.maximum(gaussian_filter(RT, (3.0, 2.0), mode=('wrap', 'nearest')), raw)
    RT = gaussian_filter(RT, (2.0, 1.2), mode=('wrap', 'nearest')) + 0.012
    r_in = r + margin
    th = 0.006                                       # shell thickness
    bm = bmesh.new()

    def surf(u, v, outer):
        """u around (0 = front), v from crown (0) to brim edge (1)"""
        phi = 2 * math.pi * u
        dx, dy = math.sin(phi), -math.cos(phi)           # front = -Y
        fi = (u * nu) % nu
        i0 = int(fi) % nu; i1 = (i0 + 1) % nu; w = fi - int(fi)
        jj = min(v, 0.78) / 0.78 * nd
        j0 = min(int(jj), nd); j1 = min(j0 + 1, nd); wj = jj - int(jj)
        kscale = ((1 - w) * ((1 - wj) * RT[i0, j0] + wj * RT[i0, j1]) + w * ((1 - wj) * RT[i1, j0] + wj * RT[i1, j1]))
        rr = r * kscale + margin + (th if outer else 0.0)
        if v <= 0.78:
            lat = (v / 0.78) * (math.pi / 2)            # 0 at the crown -> 90 deg at the equator
            s, cz = math.sin(lat), math.cos(lat)
            p = c + np.array([rr[0] * s * dx, rr[1] * s * dy, rr[2] * cz])
            # comb along the centre line + ribs: small raised ridges on the outer shell
            if outer:
                ridge = 0.0
                for ang in (0.0, math.pi):
                    dd = math.atan2(math.sin(phi - ang), math.cos(phi - ang))
                    ridge += 0.006 * math.exp(-(dd / 0.07) ** 2)
                for kk in range(1, 5):
                    for sgn in (1, -1):
                        dd = math.atan2(math.sin(phi - sgn * kk * 0.55), math.cos(phi - sgn * kk * 0.55))
                        ridge += 0.0025 * math.exp(-(dd / 0.05) ** 2)
                p = p + np.array([s * dx, s * dy, cz]) * ridge * min(1.0, (0.78 - v) * 6)
            p[2] = max(p[2], rim_z(p[1]) - 0.0)      # dome meets the rim plane
            return p
        # brim: from the equator outward; short in front (3.5 cm), long behind (10 cm), drooping at the back
        t = (v - 0.78) / 0.22
        back = 0.5 - 0.5 * math.cos(phi)                    # 0 front, 1 back
        length = 0.03 + 0.06 * back ** 1.5
        droop = 0.01 + 0.035 * back ** 2
        e = c + np.array([rr[0] * dx, rr[1] * dy, 0])
        e[2] = rim_z(e[1])
        out = e + np.array([dx, dy, 0]) * length * t
        out[2] = e[2] - droop * t ** 1.3 + (0.006 if outer else 0.0) * (1 - t) * 0 + (th * 0.5 if outer else -th * 0.5)
        return out

    grid = {}
    for side in (0, 1):
        for j in range(nv + 1):
            for i in range(nu):
                grid[(side, i, j)] = bm.verts.new(surf(i / nu, j / nv * 1.0 if j else 0.0005, side == 1))
    for side in (0, 1):
        for j in range(nv):
            for i in range(nu):
                a, b = grid[(side, i, j)], grid[(side, (i + 1) % nu, j)]
                cc, d = grid[(side, (i + 1) % nu, j + 1)], grid[(side, i, j + 1)]
                f = bm.faces.new((a, b, cc, d) if side else (d, cc, b, a))
    for i in range(nu):        # close the brim edge
        bm.faces.new((grid[(0, i, nv)], grid[(0, (i + 1) % nu, nv)], grid[(1, (i + 1) % nu, nv)], grid[(1, i, nv)]))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
    me = bpy.data.meshes.new("helmet"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = _link(bpy.data.objects.new("Officer.fire.helmet", me))
    md = o.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    me.materials.append(plastic("helmet_shell", (0.012, 0.012, 0.013), 0.28))
    # front shield: plain rounded leather plate standing on the front of the brim/dome
    fr = c + np.array([0, -(r_in[1] + th), 0])
    sb = bmesh.new()
    outline = [(-0.032, 0.006), (-0.037, 0.03), (-0.028, 0.052), (0.0, 0.062), (0.028, 0.052), (0.037, 0.03), (0.032, 0.006),
               (0.0, 0.0)]
    vs = [sb.verts.new((x, 0, z)) for x, z in outline]
    f = sb.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(sb, geom=[f])
    for v in [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]:
        v.co.y -= 0.004
    bmesh.ops.bevel(sb, geom=list(sb.edges), offset=0.0012, segments=2, affect='EDGES')
    sm = bpy.data.meshes.new("shield"); sb.to_mesh(sm); sb.free()
    for p in sm.polygons:
        p.use_smooth = True
    sh = _link(bpy.data.objects.new("Officer.fire.helmet_shield", sm))
    sm.materials.append(plastic("helmet_shield_leather", (0.32, 0.03, 0.025), 0.45))
    # lean the plate back with the dome and put it just in front of the shell
    pa = np.array(surf(0.0, 0.78, True)); pb = np.array(surf(0.0, 0.55, True))
    tilt = math.atan2(pb[1] - pa[1], pb[2] - pa[2])          # lean of the dome front (top goes back = +Y)
    sh.matrix_world = Matrix.Translation((pa[0], pa[1] - 0.0045, pa[2] + 0.002)) @ Matrix.Rotation(-tilt, 4, 'X')
    bpy.context.view_layer.update()
    # bend the plate onto the dome: every vertex goes to the nearest shell point + 1.5 mm (+4 mm thickness for
    # the front face) along the shell normal -> it rests ON the helmet, curved with it, no gap, no intersection
    from safebvh import world_bvh
    tree = world_bvh([o])
    smw = sh.matrix_world.copy(); inv = smw.inverted()
    for v in sm.vertices:
        pw = smw @ v.co
        h = tree.find_nearest(pw)
        n = h[1] if (pw - h[0]).dot(h[1]) >= 0 or True else -h[1]
        if n.dot(Vector((0, -1, 0.3))) < 0:
            n = -n
        off = 0.0015 + (0.004 if v.co.y < -0.002 else 0.0)
        v.co = inv @ (h[0] + n * off)
    sm.update()
    for x in (o, sh):
        _bone_parent(x, rig, "Head")
        x["outfit"] = "fire"
    return o, sh


def scalp_mask(body, hair):
    """rest-pose vertex attribute 'scalp' (0..1): skin under the hair gets the hair colour so no pale scalp shows
    between the hair cards"""
    from safebvh import world_bvh
    dg = bpy.context.evaluated_depsgraph_get()
    tree = world_bvh([hair])
    mw = np.array(body.matrix_world)
    P = _rest_coords(body) @ mw[:3, :3].T + mw[:3, 3]
    val = np.zeros(len(P), np.float32)
    zc = P[:, 2].max() - 0.16
    for i in np.nonzero(P[:, 2] > zc)[0]:
        h = tree.find_nearest(Vector(P[i]))
        if h[0] is not None:
            val[i] = float(np.clip((0.02 - h[3]) / 0.012, 0, 1))
    a = body.data.attributes.get("scalp_tint") or body.data.attributes.new("scalp_tint", 'FLOAT', 'POINT')
    a.data.foreach_set("value", val)


def scalp_tint(mat):
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    link = [l for l in nt.links if l.to_socket == bs.inputs['Base Color']][0]
    src = link.from_socket; nt.links.remove(link)
    at = _new(nt, 'ShaderNodeAttribute', (0, 700)); at.attribute_name = "scalp_tint"
    mx = _new(nt, 'ShaderNodeMix', (350, 600), data_type='RGBA')
    mx.inputs[7].default_value = (HAIR_RGB[0] * 0.8, HAIR_RGB[1] * 0.8, HAIR_RGB[2] * 0.8, 1)
    nt.links.new(at.outputs['Fac'], mx.inputs['Factor']); nt.links.new(src, mx.inputs[6])
    nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
    # less plastic: a bit more pore normal, rougher, weaker specular / coat
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeNormalMap':
            n.inputs['Strength'].default_value = 0.16
        if n.bl_idname == 'ShaderNodeMapRange' and abs(n.inputs['To Min'].default_value - 0.38) < 1e-3:
            n.inputs['To Min'].default_value = 0.5; n.inputs['To Max'].default_value = 0.68
    bs.inputs['Specular IOR Level'].default_value = 0.32
    bs.inputs['Coat Weight'].default_value = 0.0
    hs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeHueSaturation']
    if hs:
        hs[0].inputs['Value'].default_value = 0.9
        hs[0].inputs['Saturation'].default_value = 1.12


def apply(rig):
    body = bpy.data.objects["Officer"]
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]:
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None:
                continue
            if m.users > 1:                       # outfits share MPFB materials: give each its own
                m = m.copy(); s.material = m
            m.use_nodes = True
            if o == body:
                part = m.name.split(".")[-1]
                smooth_skin(m, "young_lightskinned_male_diffuse.png", "lips" if "lips" in part else "body", stubble=False)
                scalp_tint(m)
            elif "high-poly" in n:
                eye_material(m, "bluegreen_eye.png")
            elif n == "Officer.police.suit":
                suit_material(m, "police_suit_diffuse.png", "male_casualsuit01_normal.png")
            elif n == "Officer.fire.suit":
                fire_material(m)
            elif n == "Officer.casual.suit":
                suit_material(m, "casual_suit_diffuse.png", "male_casualsuit06_normal.png")
            elif n in ("Officer.police.shoes", "Officer.fire.shoes"):
                simple_material(m, "shoes04_diffuse.png", 0.4, tint=(0.18, 0.18, 0.18))
            elif n == "Officer.casual.shoes":
                simple_material(m, "shoes04_diffuse.png", 0.5, tint=(0.75, 0.55, 0.42))
            elif "short01" in n:
                hair_material(m, "short01_diffuse.png", HAIR_RGB)
            elif "eyebrow" in n:
                simple_material(m, "eyebrow001.png", 0.7, tint=(0.22, 0.15, 0.10)); m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                simple_material(m, "eyelashes01.png", 0.6, tint=(0.12, 0.12, 0.12)); m.blend_method = 'HASHED'
            elif "teeth" in n:
                simple_material(m, "teeth.png", 0.25)
            elif "tongue" in n:
                simple_material(m, "tongue01_diffuse.png", 0.35)
    for o in bpy.data.objects:
        for md in getattr(o, 'modifiers', []):
            if md.type == 'SUBSURF':
                md.render_levels = 2
    if not any(md.type == 'SUBSURF' for md in body.modifiers):
        md = body.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    pol = bpy.data.objects["Officer.police.suit"]
    fire = bpy.data.objects["Officer.fire.suit"]
    hair = bpy.data.objects["Officer.short01"]
    b = badge(rig, pol); b.name = "Officer.police.badge"
    kit = belt_kit(rig, pol)
    kit[0].name = "Officer.police.holster"; kit[1].name = "Officer.police.cuffcase"
    for x in [b] + kit:
        x["outfit"] = "police"
    inflate(fire, 0.004)
    fire_bands(rig, fire)
    helmet(rig, body, hair)
    scalp_mask(body, hair)
    rig.data.pose_position = pp
    bpy.context.view_layer.update()

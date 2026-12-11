"""Materials, short curly hair and outfit switching for cast/friend_man (MakeHuman/MPFB, CC0 textures).
    import look_friend
    look_friend.apply()                  # materials + curly hair (idempotent)
    look_friend.set_outfit("casual")     # "casual" | "shirt" | "jacket"
Skin: MakeHuman CC0 young_african_male (dark skin), random-walk SSS, Poly Haven micro detail.
Hair: very short tight curls = the MakeHuman short01 cap (dark scalp base, soft hairline) + Blender particle
      hair (short coiled strands, Principled Hair BSDF, black-brown melanin) emitted from that cap, so it covers
      the scalp completely and deforms with the head."""
import os, json, math, bpy
from mathutils import Vector
import mhlook
from mhlook import _new, _fresh, _tex, img, skin_material, eye_material, simple_material

HERE = os.path.dirname(os.path.abspath(__file__))
mhlook.TEX = os.path.join(HERE, "..", "textures")
NAME = "FriendMan"
SUIT = {"male_casualsuit06": ("fm_casual_diffuse.png", "male_casualsuit06_normal.png"),
        "male_casualsuit03": ("fm_shirt_diffuse.png", "male_casualsuit03_normal.png"),
        "male_casualsuit05": ("fm_jacket_diffuse.png", "male_casualsuit05_normal.png")}
SHOES = {"shoes06": ("shoes06_diffuse.png", (0.85, 0.85, 0.85), None),        # white/grey sneakers
         "shoes03": ("shoes03_diffuse.png", (0.45, 0.32, 0.24), None),        # brown leather shoes
         "shoes04": ("shoes04_diffuse.png", (0.55, 0.42, 0.30), "shoes04_normal.png")}   # boots
OUTFITS = ("casual", "shirt", "jacket")


def rig_obj():
    return bpy.data.objects[NAME + ".rig"]


def dark_skin(mat, diffuse, part):
    skin_material(mat, diffuse, part)
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeNormalMap':
            n.inputs['Strength'].default_value = 0.08
        if n.bl_idname == 'ShaderNodeHueSaturation':
            n.inputs['Saturation'].default_value = 1.05
            n.inputs['Value'].default_value = 1.0
    # low, short subsurface (dark skin scatters little; strong SSS made ears / nose tip glow orange in the rim light)
    bs.inputs['Subsurface Weight'].default_value = 0.06
    bs.inputs['Subsurface Radius'].default_value = (0.5, 0.2, 0.12)
    bs.inputs['Subsurface Scale'].default_value = 0.006
    bs.inputs['Specular IOR Level'].default_value = 0.28
    bs.inputs['Coat Weight'].default_value = 0.0 if part != "lips" else 0.05
    for n in nt.nodes:          # matte, natural skin (not lacquered): higher roughness range
        if n.bl_idname == 'ShaderNodeMapRange' and n.outputs[0].links and n.outputs[0].links[0].to_socket.name == 'Roughness':
            n.inputs['To Min'].default_value = 0.58 if part != "lips" else 0.40
            n.inputs['To Max'].default_value = 0.78 if part != "lips" else 0.55
        if n.bl_idname == 'ShaderNodeHueSaturation':
            n.inputs['Saturation'].default_value = 0.92
        # lips: natural darker mauve-brown with a touch of lip-line detail (the MakeHuman texture read grey-lavender)
        if part == "lips" and n.bl_idname == 'ShaderNodeMix' and n.data_type == 'RGBA' and n.blend_type == 'MULTIPLY':
            n.inputs['Factor'].default_value = 0.55
            n.inputs[7].default_value = (0.42, 0.22, 0.20, 1)
    if part == "lips":
        vn = _new(nt, 'ShaderNodeTexWave', (-600, -900)); vn.wave_type = 'BANDS'; vn.bands_direction = 'X'
        vn.inputs['Scale'].default_value = 160.0; vn.inputs['Distortion'].default_value = 3.0
        bump = _new(nt, 'ShaderNodeBump', (-200, -900)); bump.inputs['Strength'].default_value = 0.12
        nt.links.new(vn.outputs[1], bump.inputs['Height'])
        nm = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeNormalMap'][0]
        nt.links.new(nm.outputs[0], bump.inputs['Normal'])
        nt.links.new(bump.outputs[0], bs.inputs['Normal'])


def suit_material(mat, diffuse, normal):
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse), (-400, 200))
    nt.links.new(d.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.84
    bs.inputs['Sheen Weight'].default_value = 0.1
    bs.inputs['Sheen Roughness'].default_value = 0.5
    n = _tex(nt, img(normal, False), (-400, -200))
    nm = _new(nt, 'ShaderNodeNormalMap', (0, -200)); nm.inputs['Strength'].default_value = 0.8
    nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])


def cap_material(mat):
    """the short01 cap = scalp shadow under the curls: near-black, fine curly bump, soft hairline from the
    texture alpha (so the hairline is not a hard edge)"""
    nt, bs = _fresh(mat)
    d = _tex(nt, img("short01_diffuse.png"), (-600, 200))
    bs.inputs['Base Color'].default_value = (0.012, 0.009, 0.008, 1)
    bs.inputs['Roughness'].default_value = 0.8
    bs.inputs['Specular IOR Level'].default_value = 0.2
    # alpha: texture alpha boosted (dense cap) but still feathered at the hairline
    mr = _new(nt, 'ShaderNodeMapRange', (-200, -100))
    mr.inputs['From Min'].default_value = 0.2; mr.inputs['From Max'].default_value = 0.85   # soft, thin edge at the hairline
    nt.links.new(d.outputs['Alpha'], mr.inputs[0]); nt.links.new(mr.outputs[0], bs.inputs['Alpha'])
    vor = _new(nt, 'ShaderNodeTexVoronoi', (-600, -400)); vor.inputs['Scale'].default_value = 900.0
    bump = _new(nt, 'ShaderNodeBump', (200, -300)); bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.001
    nt.links.new(vor.outputs['Distance'], bump.inputs['Height']); nt.links.new(bump.outputs[0], bs.inputs['Normal'])
    mat.blend_method = 'HASHED'


def strand_material(mat):
    nt = mat.node_tree
    nt.nodes.clear()
    out = _new(nt, 'ShaderNodeOutputMaterial', (400, 0))
    h = _new(nt, 'ShaderNodeBsdfHairPrincipled', (0, 0))
    h.parametrization = 'MELANIN'
    h.inputs['Melanin'].default_value = 0.96
    h.inputs['Melanin Redness'].default_value = 0.08
    h.inputs['Roughness'].default_value = 0.45
    h.inputs['Radial Roughness'].default_value = 0.6
    h.inputs['Coat'].default_value = 0.1
    # a little per-strand variation
    info = _new(nt, 'ShaderNodeHairInfo', (-400, 0))
    mr = _new(nt, 'ShaderNodeMapRange', (-200, -150))
    mr.inputs['To Min'].default_value = 0.42; mr.inputs['To Max'].default_value = 0.6
    nt.links.new(info.outputs['Random'], mr.inputs[0]); nt.links.new(mr.outputs[0], h.inputs['Roughness'])
    mm = _new(nt, 'ShaderNodeMapRange', (-200, 150))
    mm.inputs['To Min'].default_value = 0.9; mm.inputs['To Max'].default_value = 0.99      # per-strand melanin variation
    nt.links.new(info.outputs['Random'], mm.inputs[0]); nt.links.new(mm.outputs[0], h.inputs['Melanin'])
    nt.links.new(h.outputs[0], out.inputs[0])


def _cap_rest(cap):
    """evaluated cap triangles in REST pose (world space) + per-triangle UVs"""
    import numpy as np
    rig = rig_obj()
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    e = cap.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co)
    mw = np.array(e.matrix_world)
    co = co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]
    nt = len(me.loop_triangles)
    tri = np.empty(nt * 3, int); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(nt, 3)
    tl = np.empty(nt * 3, int); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(nt, 3)
    uvl = me.uv_layers.active
    uv = np.empty(len(me.loops) * 2); uvl.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    out = co[tri], uv[tl]
    e.to_mesh_clear()
    rig.data.pose_position = pp
    bpy.context.view_layer.update()
    return out


def curly_hair(cap, count=60000, seed=7):
    """short, tight curls (about 5-7 mm off the scalp) as a Cycles hair-curves object parented to the Head bone.
    Strand roots are sampled on the MakeHuman short01 cap (so the hairline follows the cap and its texture alpha),
    each strand is a small coil leaning back over the scalp."""
    import numpy as np
    if bpy.data.objects.get(NAME + ".curls"):
        return bpy.data.objects[NAME + ".curls"]
    rng = np.random.default_rng(seed)
    T, UV = _cap_rest(cap)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    idx = rng.choice(len(T), size=count * 2, p=area / area.sum())
    r1 = np.sqrt(rng.random(len(idx))); r2 = rng.random(len(idx))
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    P = (T[idx] * w[..., None]).sum(1)
    uv = (UV[idx] * w[..., None]).sum(1)
    nrm = np.cross(b - a, c - a)[idx]; nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    # make normals point away from the head centre
    rig = rig_obj()
    hc = np.array(rig.matrix_world @ rig.data.bones["Head"].tail_local) * 0.5 + \
        np.array(rig.matrix_world @ rig.data.bones["Head"].head_local) * 0.5
    flip = ((P - hc) * nrm).sum(1) < 0
    nrm[flip] *= -1
    # hairline: keep strands where the short01 texture has hair (alpha), feathered
    im = img("short01_diffuse.png")
    W, H = im.size
    px = np.array(im.pixels[:]).reshape(H, W, 4)
    ix = np.clip((uv[:, 0] % 1.0) * (W - 1), 0, W - 1).astype(int)
    iy = np.clip((uv[:, 1] % 1.0) * (H - 1), 0, H - 1).astype(int)
    alpha = px[iy, ix, 3]
    # soft, slightly irregular hairline: density ramps up over the cap's alpha edge, with fine noise
    ramp = np.clip((alpha - 0.08) / 0.6, 0, 1) ** 1.3
    keep = rng.random(len(P)) < ramp
    P, nrm, alpha = P[keep][:count], nrm[keep][:count], alpha[keep][:count]
    zlow = np.clip((P[:, 2] - P[:, 2].min()) / 0.05, 0.0, 1.0)
    keep2 = rng.random(len(P)) < 0.35 + 0.65 * zlow                     # thinner right at the nape edge
    P, nrm, alpha = P[keep2], nrm[keep2], alpha[keep2]
    N = len(P)
    # comb direction: backwards/down over the head (world +Y back, -Z down), projected onto the tangent plane
    comb = np.array([0.0, 1.0, -0.35]); comb /= np.linalg.norm(comb)
    t = comb - (nrm @ comb)[:, None] * nrm
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    bvec = np.cross(nrm, t)
    K = 8                                   # points per strand
    turns = rng.uniform(1.2, 2.0, N)
    rad = rng.uniform(0.0007, 0.0013, N)    # coil radius
    # height of the curl off the scalp: shorter toward the hairline (natural taper), low-frequency patches so the
    # top does not read as one uniform shell
    patch = (np.sin(P[:, 0] * 61 + 1.3) * np.sin(P[:, 1] * 47 + 0.7) * np.sin(P[:, 2] * 53 + 2.1)) * 0.18 + 1.0
    lift = rng.uniform(0.0022, 0.0045, N) * np.clip(alpha * 1.25, 0.35, 1.0) * patch
    # tapered sides and nape (a short fade): the lower 7 cm of the cap get shorter and sparser toward the edge
    taper = np.clip((P[:, 2] - P[:, 2].min()) / 0.07, 0.2, 1.0)
    lift = lift * taper
    lean = rng.uniform(0.001, 0.003, N)
    ph = rng.uniform(0, 2 * np.pi, N)
    s = np.linspace(0, 1, K)
    pts = np.empty((N, K, 3))
    for k in range(K):
        ang = ph + 2 * np.pi * turns * s[k]
        h = lift * (1 - (1 - s[k]) ** 2)          # rises quickly, then coils
        rr = rad * min(1.0, s[k] * 3)
        pts[:, k] = (P - nrm * 0.0008 + nrm * h[:, None] + t * (lean * s[k])[:, None]
                     + t * (rr * np.cos(ang))[:, None] + bvec * (rr * np.sin(ang))[:, None])
    hc_ = bpy.data.hair_curves.new(NAME + ".curls")
    hc_.add_curves([K] * N)
    hc_.position_data.foreach_set("vector", pts.reshape(-1).astype(np.float32))
    radius = hc_.attributes.get("radius") or hc_.attributes.new("radius", 'FLOAT', 'POINT')
    rv = np.repeat(np.linspace(0.00009, 0.00005, K)[None], N, 0).reshape(-1)
    radius.data.foreach_set("value", rv.astype(np.float32))
    ob = bpy.data.objects.new(NAME + ".curls", hc_)
    bpy.context.scene.collection.objects.link(ob)
    sm = bpy.data.materials.get("fm_hair_strands") or bpy.data.materials.new("fm_hair_strands")
    sm.use_nodes = True
    strand_material(sm)
    hc_.materials.append(sm)
    # parent to the Head bone keeping the rest-pose placement
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = "Head"
    bpy.context.view_layer.update()
    ob.matrix_world = mw
    rig.data.pose_position = pp
    bpy.context.view_layer.update()
    return ob


def apply():
    rig = rig_obj()
    body = bpy.data.objects[NAME]
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]:
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None or m.name == "fm_hair_strands":
                continue
            m.use_nodes = True
            if o == body:
                part = m.name.split(".")[-1]
                dark_skin(m, "young_darkskinned_male_diffuse.png", "lips" if part == "lips" else "body")
            elif "high-poly" in n:
                eye_material(m, "fm_eye.png")
            elif any(k in n for k in SUIT):
                k = [k for k in SUIT if k in n][0]
                suit_material(m, *SUIT[k])
            elif "short01" in n:
                cap_material(m)
            elif any(k in n for k in SHOES):
                k = [k for k in SHOES if k in n][0]
                tex, tint, nor = SHOES[k]
                simple_material(m, tex, 0.5, tint=tint)
            elif "eyebrow" in n:
                simple_material(m, "eyebrow001.png", 0.7, tint=(0.03, 0.024, 0.02)); m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                simple_material(m, "eyelashes01.png", 0.6, tint=(0.05, 0.05, 0.05)); m.blend_method = 'HASHED'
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
    cap = [o for o in bpy.data.objects if "short01" in o.name and o.type == 'MESH'][0]
    curly_hair(cap)
    return rig


def outfit_map():
    return json.loads(rig_obj()["outfits"])


def set_outfit(name):
    """show one outfit (suit + shoes) and only that outfit's body masks"""
    om = outfit_map()
    body = bpy.data.objects[NAME]
    for oname, objs in om.items():
        on = oname == name
        for n in objs:
            o = bpy.data.objects[n]
            o.hide_render = not on; o.hide_viewport = not on
            md = body.modifiers.get("Delete." + n.split(".", 1)[1])
            if md:
                md.show_viewport = on; md.show_render = on
    rig_obj()["outfit"] = name


def shoe_lifts():
    """per outfit: how far the rig must be raised (rest pose) so that outfit's shoe soles touch z=0"""
    import numpy as np
    rig = rig_obj()
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'
    loc0 = rig.location.z
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for oname, objs in outfit_map().items():
        sh = [bpy.data.objects[n] for n in objs if "shoes" in n][0]
        e = sh.evaluated_get(dg); me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
        e.to_mesh_clear()
        out[oname] = float(loc0 - c[:, 2].min())
    rig.data.pose_position = pp
    return out


def set_outfit_grounded(name):
    """set_outfit + move the rig up/down by the difference in sole thickness between the outfits"""
    rig = rig_obj()
    lifts = json.loads(rig["shoe_lifts"])
    cur = rig.get("outfit", name)
    rig.location.z += lifts[name] - lifts[cur]
    set_outfit(name)


def extend_masks(margin=0.004):
    """hide body skin that lies UNDER each outfit's cloth (rest pose) so the arm/shoulder can never poke through a
    sleeve: body vertices inside the garment surface or within `margin` of its inside are added to that outfit's
    MPFB 'Delete.<garment>' vertex group (the Mask modifier already uses it)."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    rig = rig_obj()
    body = bpy.data.objects[NAME]
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'
    mods = {m.name: m.show_viewport for m in body.modifiers}
    for m in body.modifiers:
        if m.type in ('MASK', 'SUBSURF'):
            m.show_viewport = False          # same vertex indices as the vertex groups
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eb = body.evaluated_get(dg); mb = eb.to_mesh()
    assert len(mb.vertices) == len(body.data.vertices)
    co = [eb.matrix_world @ v.co for v in mb.vertices]
    nb = [(eb.matrix_world.to_3x3() @ v.normal).normalized() for v in mb.vertices]
    eb.to_mesh_clear()
    # only arm / shoulder skin (sleeves); the chest and neck stay (open collars must show skin, never a hole)
    arm_groups = {g.index for g in body.vertex_groups if any(k in g.name for k in ("Arm", "upperarm", "shoulder", "Shoulder"))
                  and "Fore" not in g.name and "lowerarm" not in g.name}
    is_arm = []
    for v in body.data.vertices:
        gs = [q for q in v.groups if q.group in arm_groups and q.weight > 0.5]
        is_arm.append(bool(gs))
    added = {}
    for oname, objs in outfit_map().items():
        for n in objs:
            if "shoes" in n:
                continue
            g = body.vertex_groups.get("Delete." + n.split(".", 1)[1])
            if g is None:
                continue
            o = bpy.data.objects[n]
            hv = o.hide_viewport
            o.hide_viewport = False
            bpy.context.view_layer.update()
            from safebvh import world_bvh
            t = world_bvh([o])
            o.hide_viewport = hv
            idx = []
            for i, p in enumerate(co):
                if not is_arm[i]:
                    continue
                hit = t.find_nearest(p, 0.03)
                if hit[0] is None:
                    continue
                # skin is covered if the cloth lies outward along the skin normal, close by
                if t.ray_cast(p - nb[i] * margin, nb[i], 0.03)[0] is not None:
                    idx.append(i)
            g.add(idx, 1.0, 'REPLACE')
            added[n] = len(idx)
    for m in body.modifiers:
        if m.name in mods:
            m.show_viewport = mods[m.name]
    rig.data.pose_position = pp
    bpy.context.view_layer.update()
    return added


def cap_shrink(keep=0.45, min_gap=0.0015):
    """pull the short01 hair cap closer to the scalp (MakeHuman fits it ~1 cm off the skull, which together with the
    curls read as a helmet). Each cap vertex moves toward its nearest scalp point to `keep` of its gap (>= min_gap)."""
    import numpy as np
    from safebvh import world_bvh
    rig = rig_obj()
    cap = [o for o in bpy.data.objects if "short01" in o.name and o.type == 'MESH'][0]
    body = bpy.data.objects[NAME]
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    tb = world_bvh([body])
    me = cap.data
    mw = cap.matrix_world
    inv = mw.inverted().to_3x3()
    kbs = me.shape_keys.key_blocks if me.shape_keys else None
    basis = kbs[0].data if kbs else me.vertices
    moved = 0
    deltas = []
    for i, v in enumerate(basis):
        p = mw @ v.co
        hit = tb.find_nearest(p, 0.05)
        if hit[0] is None:
            deltas.append(None); continue
        gap = (p - hit[0]).length
        new_gap = max(min_gap, gap * keep)
        target = hit[0] + (p - hit[0]).normalized() * new_gap
        deltas.append(inv @ (target - p)); moved += 1
    blocks = list(kbs) if kbs else [None]
    for kb in blocks:
        data = kb.data if kb else me.vertices
        for i, d in enumerate(deltas):
            if d is not None:
                data[i].co = data[i].co + d
    me.update()
    rig.data.pose_position = pp
    bpy.context.view_layer.update()
    return moved

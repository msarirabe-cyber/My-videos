# exec'd inside film.py after poses.py: baking of characters, props, lights and cameras.
def bake(ch, poses, frames):
    arm = ch["arm"]; ad = arm.animation_data_create()
    act = bpy.data.actions.new(ch["name"] + "_bake"); ad.action = act
    names = [pb.name for pb in arm.pose.bones]
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    for n in names:
        rots = []; locs = []; prev = None
        for f, p in zip(frames, poses):
            q, l = p.get(n, (Quaternion(), Vector()))
            if prev is not None and prev.dot(q) < 0: q = -q
            prev = q; rots.append((f, q)); locs.append((f, l))
        for i in range(4):
            fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].rotation_quaternion', index=i)
            co = []
            for f, q in rots: co += [f, q[i]]
            fc.keyframe_points.add(len(rots)); fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(rots))
        if any(l.length > 1e-6 for _, l in locs):
            for i in range(3):
                fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].location', index=i)
                co = []
                for f, l in locs: co += [f, l[i]]
                fc.keyframe_points.add(len(locs)); fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(locs))

def lin(idb):
    if not idb.animation_data or not idb.animation_data.action: return
    act = idb.animation_data.action
    for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"

def const(idb):
    if not idb.animation_data or not idb.animation_data.action: return
    act = idb.animation_data.action
    for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
        for k in fc.keyframe_points: k.interpolation = "CONSTANT"

def bake_root(ch, states, frames):
    r = ch["root"]; prev = None
    for f, (loc, rz) in zip(frames, states):
        r.location = loc; r.rotation_euler = (0, 0, rz)
        r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_euler", frame=f)
    lin(r)

PERM_HIDDEN = set()
def vis_keys(objs, frames, visf):
    objs = [o for o in objs if o.name not in PERM_HIDDEN]
    prev = None
    for f in frames:
        v = bool(visf(f))
        if v != prev:
            for o in objs:
                o.hide_render = not v; o.hide_viewport = not v
                o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)
            prev = v

def char_objs(ch):
    return [o for o in ch["col"].all_objects if o.type in ("MESH", "CURVE", "FONT")]

def key_xform(o, f, loc=None, rot=None, scale=None, mat_=None):
    if mat_ is not None:
        o.matrix_world = mat_; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        if scale is not None: o.scale = scale; o.keyframe_insert("scale", frame=f)
        return
    if loc is not None: o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert("scale", frame=f)

def frame_mat(origin, x, y, z):
    m = Matrix.Identity(4)
    m.col[0][:3] = x; m.col[1][:3] = y; m.col[2][:3] = z; m.col[3][:3] = origin
    return m
def ortho(x, z):
    """right-handed frame with exact z, x projected"""
    z = z.normalized(); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); return x, y, z

def bake_everything(frames):
    global PERM_HIDDEN, EYE_CROSSED
    for o in W["goofy"]: o.hide_render = False
    PERM_HIDDEN = {o.name for o in bpy.data.objects if o.hide_render}
    w_place(W_A); apply_pose(W, {}); cross_eyes(W, 1.0); EYE_CROSSED = [e.rotation_euler.copy() for e in W["eyes"]]
    for e, r0 in zip(W["eyes"], W["eye_rest"]): e.rotation_euler = r0
    t0 = time.time()
    shot = {f: shot_at(f)[0] for f in frames}
    # ---------------- Wheeler ----------------
    WS = [W_state(f) for f in frames]
    print("wheeler states", round(time.time() - t0, 1), flush=True)
    bake(W, [s[0] for s in WS], frames); bake_root(W, [(s[1], s[2]) for s in WS], frames)
    head_objs = [W["head"], W["hair"], W["teeth"]] + W["eyes"] + [o for o in W["col"].all_objects if o.name.endswith("_mouthcav")]
    vis_keys([o for o in char_objs(W) if o not in head_objs and o not in W["goofy"]], frames, lambda f: WS[f - 1][3])
    vis_keys(head_objs, frames, lambda f: WS[f - 1][3] and not WS[f - 1][4]["headless"])
    vis_keys(W["goofy"], frames, lambda f: WS[f - 1][3] and WS[f - 1][4]["goofy"])
    for f in frames:
        ex = WS[f - 1][4]
        W["juice"].default_value = ex["juice"]; W["juice"].keyframe_insert("default_value", frame=f)
        set_face(W, f, **ex["face"])
    # eyes: cross + scale (keyed on the rigid eye objects)
    for f in frames:
        ex = WS[f - 1][4]
        for e, r0, r1, s0 in zip(W["eyes"], W["eye_rest"], EYE_CROSSED, W["eye_scale"]):
            e.rotation_euler = Euler([lerp(r0[i], r1[i], ex["cross"]) for i in range(3)])
            e.scale = s0 * ex["eye"]; e.keyframe_insert("rotation_euler", frame=f); e.keyframe_insert("scale", frame=f)
    print("wheeler baked", round(time.time() - t0, 1), flush=True)
    # ---------------- everyone else ----------------
    SS = {}
    for ch in PEOPLE_CH.values():
        st = [simple_state(ch, f) for f in frames]; SS[ch["name"]] = st
        bake(ch, [s[0] for s in st], frames); bake_root(ch, [(s[1], s[2]) for s in st], frames)
        vis_keys(char_objs(ch), frames, lambda f, st=st: st[f - 1][3])
        if ch is VW:
            for f in frames: set_face(VW, f, **st[f - 1][4]["face"])
        print(ch["name"], "baked", round(time.time() - t0, 1), flush=True)
    bake_props(frames, shot, WS, SS)
    bake_lights(frames, shot)
    print("props+lights baked", round(time.time() - t0, 1), flush=True)

# ======================================================================
def make_props():
    P = {}
    # mugshot board
    bw = MUG_W - 0.03
    b = box("mugboard", (0, 0, 0), (bw, 0.012, 0.27), S.M["black"], PROPS)
    face = add_prim("plane", "mugboard_face", loc=(0, -0.0065, 0), rot=(math.pi / 2, 0, 0), scale=(bw / 2 - 0.004, 0.13, 1), col=PROPS)
    face.data.materials.append(imgmat("mugboard_m", S.TEX + "mugboard.png", box=False, rough=0.5)); face.parent = b
    P["mugboard"] = b
    P["lemon_hand"] = half_lemon("lemon_hand", Vector((0, 0, 0)), PROPS)
    P["drops"] = [add_prim("sphere", f"drop{i}", scale=(0.004, 0.004, 0.006), m=mat("juice_drop", (1.0, 0.92, 0.5), 0.02), col=PROPS, segments=8, ring_count=6) for i in range(6)]
    for d in P["drops"]:
        n = d.data.materials[0].node_tree.nodes["Principled BSDF"]; n.inputs["Transmission Weight"].default_value = 0.8
    # brush
    br = bpy.data.objects.new("brush", None); PROPS.objects.link(br)
    h = cyl("brush_handle", (0, 0, 0.095), 0.0045, 0.17, S.M["wood_dark"], PROPS, verts=10); h.parent = br
    fer = cyl("brush_ferrule", (0, 0, 0.012), 0.0048, 0.012, S.M["chrome"], PROPS, verts=10); fer.parent = br
    bri = add_prim("cone", "brush_bristles", loc=(0, 0, -0.006), rot=(math.pi, 0, 0), m=mat("bristle", (0.85, 0.75, 0.4), 0.6), col=PROPS, vertices=10, radius1=0.0045, radius2=0.0005, depth=0.022)
    bri.parent = br
    P["brush"] = br       # local +z = handle direction, origin at the ferrule bottom (tip 0.017 below)
    # papers + letters
    pf = box("paper_flat", PAPER_C3 - Vector((0, 0, 0.0004)), (0.21, 0.297, 0.0008), S.M["paper"], PROPS, rot=0.0)
    P["paper_flat"] = pf
    P["wet"] = []
    for i, ch_ in enumerate(C3_LETTERS):
        m = bpy.data.materials.new(f"wet{i}"); m.use_nodes = True; bn = m.node_tree.nodes["Principled BSDF"]
        bn.inputs["Base Color"].default_value = (0.75, 0.68, 0.35, 1); bn.inputs["Roughness"].default_value = 0.04; bn.inputs["Alpha"].default_value = 0.0
        tx = text_obj(f"wet_letter{i}", ch_, 0.032, letter_pos(i), (0, 0, math.pi), m, col=PROPS)
        P["wet"].append(tx)
    ph_ = box("paper_held", PAPER_D, (0.21, 0.0008, 0.297), S.M["paper"], PROPS)
    P["paper_held"] = ph_
    P["brown"] = []
    for i, ch_ in enumerate(C3_LETTERS):
        m = bpy.data.materials.new(f"brown{i}"); m.use_nodes = True; bn = m.node_tree.nodes["Principled BSDF"]
        bn.inputs["Base Color"].default_value = (0.32, 0.17, 0.05, 1); bn.inputs["Roughness"].default_value = 0.8; bn.inputs["Alpha"].default_value = 0.0
        tx = text_obj(f"brown_letter{i}", ch_, 0.032, PAPER_D + Vector((0.075 - i * 0.03, 0.0006, 0.03)), (math.pi / 2, 0, math.pi), m, col=PROPS)
        P["brown"].append(tx)
    P["polaroid"] = polaroid("polaroid", PROPS)
    P["photo"] = photo("photo", PROPS)
    P["pistol"] = pistol("pistol", PROPS)
    P["bag"] = money_bag("money_bag", PROPS)
    P["bag_cash"] = cash_stack("bag_cash", (0, 0, 0), PROPS, 2)
    for o in P["bag_cash"]: o.parent = P["bag"]; o.location += Vector((0.0, 0.0, 0.2)); o.rotation_euler.x = 0.5
    P["cash_hand"] = cash_stack("hand_cash", (0, 0, 0), PROPS, 1)
    P["cuffs"] = handcuffs("cuffs", PROPS)
    nw = box("newspaper", (0, 0, 0), (NEWS_W, 0.003, NEWS_H), S.M["paper"], PROPS)
    nf = add_prim("plane", "newspaper_front", loc=(0, -0.0018, 0), rot=(math.pi / 2, 0, 0), scale=(NEWS_W / 2, NEWS_H / 2, 1), col=PROPS)
    nf.data.materials.append(imgmat("news_m", S.TEX + "newspaper.png", box=False, rough=0.7)); nf.parent = nw
    P["newspaper"] = nw
    mk = bpy.data.objects.new("marker", None); PROPS.objects.link(mk)
    mb = cyl("marker_body", (0, 0, 0.065), 0.009, 0.11, S.M["white_plastic"], PROPS, verts=12); mb.parent = mk
    mc = cyl("marker_cap", (0, 0, 0.125), 0.0095, 0.02, S.M["marker_blue"], PROPS, verts=12); mc.parent = mk
    mt = add_prim("cone", "marker_tip", loc=(0, 0, 0.004), m=S.M["marker_blue"], col=PROPS, vertices=10, radius1=0.004, radius2=0.0012, depth=0.012); mt.rotation_euler = (math.pi, 0, 0); mt.parent = mk
    P["marker"] = mk
    P["phone"] = phone("phone", PROPS)
    P["bulb"] = SETOBJ["idea_bulb"]
    # whiteboard drawing: axes, curve, labels
    def poly_curve(name, pts, m):
        cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.006; cu.bevel_resolution = 2
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for i, q in enumerate(pts): sp.points[i].co = (*q, 1)
        o = bpy.data.objects.new(name, cu); PROPS.objects.link(o); cu.materials.append(m); cu.bevel_factor_end = 0.0
        return o
    P["axes"] = poly_curve("wb_axes", [board_pt(0, 1.0), board_pt(0, 0), board_pt(1.0, 0)], S.M["marker_blue"])
    P["dk"] = poly_curve("wb_curve", [board_pt(*dk_curve(i / 60)) for i in range(61)], S.M["marker_red"])
    P["lbl_smart"] = text_obj("wb_smart", "THINKS HE'S SMART", 0.055, board_pt(0.24, 1.07) + Vector((0, -0.002, 0)), (math.pi / 2, 0, 0), S.M["marker_blue"], col=PROPS, align="LEFT")
    P["lbl_dumb"] = text_obj("wb_dumb", "DUMB", 0.06, board_pt(0.02, -0.1) + Vector((0, -0.002, 0)), (math.pi / 2, 0, 0), S.M["marker_blue"], col=PROPS, align="LEFT")
    P["lbl_arrow"] = poly_curve("wb_arrow", [board_pt(0.235, 1.03), board_pt(0.16, 0.99), board_pt(0.19, 0.99), board_pt(0.16, 0.99), board_pt(0.17, 1.02)], S.M["marker_blue"])
    return P

def bake_props(frames, shot, WS, SS):
    P = make_props()
    for k in ("lbl_smart", "lbl_dumb"):
        P[k].data.body = P[k].data.body
    sc = bpy.context.scene
    def vis(objs, fn):
        if not isinstance(objs, (list, tuple)): objs = [objs]
        allo = []
        for o in objs: allo += [o] + list(o.children_recursive)
        vis_keys([o for o in allo if o.type != "EMPTY"], frames, fn)
    vis(P["mugboard"], lambda f: shot[f] == "A")
    vis(P["lemon_hand"], lambda f: shot[f] == "B" and T(f) < 3.15)
    vis(P["drops"], lambda f: shot[f] == "B" and 2.3 < T(f) < 3.2)
    vis(P["brush"], lambda f: shot[f] == "C3")
    vis(P["paper_flat"], lambda f: shot[f] == "C3")
    vis(P["wet"], lambda f: shot[f] == "C3")
    vis([P["paper_held"]] + P["brown"], lambda f: shot[f] == "D")
    vis(P["polaroid"], lambda f: shot[f] in ("F2", "F3", "G1", "G2"))
    vis(P["photo"], lambda f: (shot[f] == "F3" and T(f) > 18.45) or shot[f] in ("G1", "G2"))
    vis(P["pistol"], lambda f: shot[f] in ("H1", "H2", "H3"))
    vis([P["bag"]] + P["bag_cash"], lambda f: shot[f] == "H2")
    vis(P["cash_hand"], lambda f: shot[f] == "H2" and T(f) < 25.06)
    vis(P["cuffs"], lambda f: shot[f] == "I3")
    vis(P["newspaper"], lambda f: shot[f] == "I4")
    vis([P["marker"], P["axes"], P["dk"], P["lbl_arrow"]], lambda f: shot[f] == "J1")
    vis(P["lbl_smart"], lambda f: shot[f] == "J1" and T(f) > 34.32)
    vis(P["lbl_dumb"], lambda f: shot[f] == "J1" and T(f) > 34.68)
    vis(P["phone"], lambda f: shot[f] in ("K1", "K2", "K3"))
    vis(P["bulb"], lambda f: shot[f] in ("K2", "K3") and T(f) > 40.15)
    scrA = bpy.data.objects[P["phone"]["scrA"]]; scrB = bpy.data.objects[P["phone"]["scrB"]]
    vis_keys([scrA], frames, lambda f: shot[f] in ("K1", "K2", "K3") and T(f) < 42.42)
    vis_keys([scrB], frames, lambda f: shot[f] in ("K3",) and T(f) >= 42.42)
    # whiteboard drawing progress
    for f in frames:
        t = T(f)
        P["axes"].data.bevel_factor_end = seg(t, 33.15, 33.45) if t < 33.45 else 1.0
        P["axes"].data.keyframe_insert("bevel_factor_end", frame=f)
        P["dk"].data.bevel_factor_end = max(0.0, min(1.0, (t - 33.45) / 0.85))
        P["dk"].data.keyframe_insert("bevel_factor_end", frame=f)
        P["lbl_arrow"].data.bevel_factor_end = max(0.0, min(1.0, (t - 34.3) / 0.12))
        P["lbl_arrow"].data.keyframe_insert("bevel_factor_end", frame=f)
        P["lbl_smart"].scale = (max(0.001, min(1.0, (t - 34.3) / 0.35)), 1, 1); P["lbl_smart"].keyframe_insert("scale", frame=f)
        P["lbl_dumb"].scale = (max(0.001, min(1.0, (t - 34.65) / 0.3)), 1, 1); P["lbl_dumb"].keyframe_insert("scale", frame=f)
    # letters: wet ink appears behind the brush, then dries invisible ; brown letters appear over the lamp
    for i in range(6):
        wa = bpy.data.materials[f"wet{i}"].node_tree.nodes["Principled BSDF"].inputs["Alpha"]
        ba = bpy.data.materials[f"brown{i}"].node_tree.nodes["Principled BSDF"].inputs["Alpha"]
        t_on = 7.75 + (i + 0.6) / 6 * 1.4
        for f in frames:
            t = T(f)
            wa.default_value = 0.85 * seg(t, t_on - 0.05, t_on + 0.05) * (1 - seg(t, t_on + 0.35, t_on + 0.9)); wa.keyframe_insert("default_value", frame=f)
            ba.default_value = seg(t, 10.0 + i * 0.07, 10.45 + i * 0.07); ba.keyframe_insert("default_value", frame=f)
    # ---------- per-frame hand-held props ----------
    def hand(ch, side): pb = ch["arm"].pose.bones[ch["bmap"][side + "Hand"]]; return ch["arm"].matrix_world @ pb.matrix
    t0 = time.time()
    flash_mat = bpy.data.materials["flash_lens"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f in frames:
        n = shot[f]; t = T(f)
        if n not in ("A", "B", "C3", "F2", "F3", "G1", "G2", "H1", "H2", "H3", "I3", "I4", "J1", "K1", "K2", "K3"): continue
        sc.frame_set(f)
        if n == "A":
            pl, pr = palm_center(W, "Left"), palm_center(W, "Right"); a = char_axes(W)
            x = (pl - pr).normalized(); c = (pl + pr) / 2
            hm = (hand(W, "Left").to_3x3() @ Vector((0, 1, 0)) + hand(W, "Right").to_3x3() @ Vector((0, 1, 0))).normalized()
            x, y, z = ortho(x, a["up"] * 0.85 + hm * 0.15)
            if y.dot(a["fwd"]) > 0: pass
            key_xform(P["mugboard"], f, mat_=frame_mat(c + a["fwd"] * 0.0, x, -(z.cross(x)) if False else y, z))
        elif n == "B":
            a = char_axes(W); pc = palm_center(W, "Right"); pn = palm_normal(W, "Right")
            c = pc + pn * 0.062
            x, y, z = ortho(bone_dir(W, "RightHand"), -pn)
            key_xform(P["lemon_hand"], f, mat_=frame_mat(c, x, y, z) @ Matrix.Rotation(math.pi, 4, "X"))
            # drops fall from the cut face toward his face
            fc = W["head"]; hp = head_pt(W)
            for i, d in enumerate(P["drops"]):
                ph = ((t - 2.3) * 3.2 + i / 6) % 1.0
                start = c + pn * 0.01 + Vector((0.008 * math.cos(i * 2.1), 0.008 * math.sin(i * 2.1), 0))
                end = hp + a["fwd"] * 0.09 + Vector((0.01 * math.cos(i), 0, -0.02 + 0.01 * math.sin(i)))
                key_xform(d, f, loc=start.lerp(end, ph * ph))
        elif n == "C3":
            tip, bdir = WS[f - 1][4]["props"]["brush"]
            x, y, z = ortho(Vector((1, 0, 0)), bdir)
            key_xform(P["brush"], f, mat_=frame_mat(tip + bdir * 0.017, x, y, z))
        elif n in ("F2", "F3", "G1", "G2"):
            a = char_axes(W); pol = P["polaroid"]
            pl, pr = palm_center(W, "Left"), palm_center(W, "Right")
            vanity = BATH + Vector((-0.3, 1.12, 0.88 + 0.05))
            if n == "F2" or (n == "F3" and t < 18.9):
                if n == "F2" and t < 16.75:
                    w_ = seg(t, 16.55, 16.75)
                    c = vanity.lerp((pl + pr) / 2, w_) if False else (pl + pr) / 2
                c = (pl + pr) / 2
                x, y, z = ortho((pl - pr).normalized(), a["fwd"])     # local -y (lens) -> up
                m = frame_mat(c, x, -a["up"], a["fwd"])
                xx = (pl - pr).normalized(); zz = a["fwd"]; yy = zz.cross(xx)
                # lens (-y local) must point up: choose y = -up, z = x cross y
                yy = -a["up"]; xx = (xx - yy * xx.dot(yy)).normalized(); zz = xx.cross(yy)
                key_xform(pol, f, mat_=frame_mat(c, xx, yy, zz))
            elif n == "F3" and t < 19.6:
                pc = palm_center(W, "Left")
                c = pc - a["left"] * 0.093
                yy = -a["fwd"]; xx = a["left"]; zz = xx.cross(yy)
                k_ = seg(t, 18.9, 19.25)
                # rotate from lens-up to lens-forward as he lowers it
                up_m = frame_mat(Vector(), xx, -a["up"], xx.cross(-a["up"])).to_quaternion()
                fw_m = frame_mat(Vector(), xx, yy, zz).to_quaternion()
                q = up_m.slerp(fw_m, k_)
                mm = q.to_matrix().to_4x4(); mm.translation = c
                key_xform(pol, f, mat_=mm)
            else:
                mm = Matrix.Translation(vanity + Vector((0, 0, 0.0))) @ Matrix.Rotation(math.pi + 0.3, 4, "Z")
                key_xform(pol, f, mat_=mm)
            # flash
            flash_mat.default_value = 80.0 if (n == "F3" and 18.38 <= t < 18.5) else 0.0
            flash_mat.keyframe_insert("default_value", frame=f)
            # photo
            ph = P["photo"]
            if n == "F3" and t < 19.45:
                pm = pol.matrix_world
                e = seg(t, 18.5, 18.95)
                loc = pm @ Vector((0, -0.058, -0.04 - 0.088 * e))
                key_xform(ph, f, mat_=Matrix.Translation(loc) @ pm.to_3x3().to_4x4())
            elif n in ("F3", "G1", "G2"):
                it = finger_tip(W, "Right", "Index"); th = finger_tip(W, "Right", "Thumb")
                c = (it + th) / 2 - Vector((0, 0, 0.004))
                zz = (a["up"] * 0.9 - a["fwd"] * 0.25).normalized(); yy = a["fwd"]   # image (-y) faces him
                xx = yy.cross(zz).normalized(); yy = zz.cross(xx)
                key_xform(ph, f, mat_=frame_mat(c - zz * 0.012, xx, yy, zz))
        elif n in ("H1", "H2", "H3"):
            a = char_axes(W); pc = palm_center(W, "Right"); pn = palm_normal(W, "Right"); d = bone_dir(W, "RightHand")
            l = (bone_world(W, "RightHandIndex1") - bone_world(W, "RightHandPinky1")).normalized()
            bar = pn.cross(l).normalized()
            if bar.dot(a["fwd"]) < 0: bar = -bar
            zz = (l - bar * l.dot(bar)).normalized(); yy = zz.cross(bar)
            key_xform(P["pistol"], f, mat_=frame_mat(pc + pn * 0.016 + zz * 0.03, bar, yy, zz))
            if n == "H2":
                bp, lifted = bag_pos(t)
                if lifted and t > 25.55:
                    pc2 = palm_center(W, "Left"); pn2 = palm_normal(W, "Left")
                    loc = pc2 + pn2 * 0.02 - Vector((0, 0, 0.255))
                    w_ = seg(t, 25.55, 25.65); loc = bp.lerp(loc, w_)
                else: loc = bp
                key_xform(P["bag"], f, loc=loc, rot=(0, 0, 0))
                if t < 25.06:
                    pc3 = palm_center(TL2, "Right")
                    for o in P["cash_hand"]: pass
                    for k_, o in enumerate(P["cash_hand"]):
                        key_xform(o, f, loc=pc3 - Vector((0, 0, 0.035)), rot=(0, 0, 0.3))
        elif n == "I3":
            pts = {}
            for side in ("Left", "Right"):
                fa = bone_dir(W, side + "ForeArm"); w_ = bone_world(W, side + "Hand") - fa * 0.035
                pts[side] = (w_, fa)
            cuf = P["cuffs"]; c = (pts["Left"][0] + pts["Right"][0]) / 2
            xx = (pts["Left"][0] - pts["Right"][0]).normalized()
            tight = 1.0 if t > 29.62 else 1.25
            rings = [o for o in cuf.children if "_ring" in o.name]; chain = [o for o in cuf.children if "_chain" in o.name][0]
            key_xform(cuf, f, mat_=Matrix.Identity(4))
            for o, side in zip(rings, ("Right", "Left")):
                w_, fa = pts[side]
                zz = fa; xx2, yy2, zz2 = ortho(xx, zz)
                o.matrix_world = frame_mat(w_, xx2, yy2, zz2) @ Matrix.Diagonal((tight, tight, 1.0, 1.0))
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f); o.keyframe_insert("scale", frame=f)
            gap = (pts["Left"][0] - pts["Right"][0])
            zc = gap.normalized(); xc, yc, zc = ortho(Vector((0, 0, 1)), zc)
            chain.matrix_world = frame_mat(c, xc, yc, zc) @ Matrix.Diagonal((1, 1, max(0.2, gap.length / 0.02 - 4.5), 1))
            chain.keyframe_insert("location", frame=f); chain.keyframe_insert("rotation_euler", frame=f); chain.keyframe_insert("scale", frame=f)
        elif n == "I4":
            a = char_axes(SC1); pl, pr = palm_center(SC1, "Left"), palm_center(SC1, "Right")
            c = (pl + pr) / 2 - a["up"] * 0.05
            xx = (pl - pr).normalized(); zz = (a["up"] - xx * a["up"].dot(xx)).normalized(); yy = zz.cross(xx)
            if yy.dot(a["fwd"]) > 0: yy = -yy; xx = -xx
            # front (-y local) faces away from him (toward the camera)
            key_xform(P["newspaper"], f, mat_=frame_mat(c - a["fwd"] * 0.012, -xx, -yy, zz) if False else frame_mat(c + a["fwd"] * 0.012, xx, -a["fwd"] if False else yy, zz))
        elif n == "J1":
            tip, pen_dir = SS["sci2"][f - 1][4]["props"]["marker"]
            x, y, z = ortho(Vector((1, 0, 0)), pen_dir)
            key_xform(P["marker"], f, mat_=frame_mat(tip + pen_dir * 0.002, x, y, z))
        elif n in ("K1", "K2", "K3"):
            a = char_axes(VW); pc = palm_center(VW, "Right"); pn = palm_normal(VW, "Right")
            c = pc + pn * 0.022
            hd = head_pt(VW); sn = (hd - c).normalized()
            zz = (a["up"] - sn * a["up"].dot(sn)).normalized(); yy = -sn; xx = yy.cross(zz)
            key_xform(P["phone"], f, mat_=frame_mat(c, xx, yy, zz))
            bt = hd + Vector((0, 0, 0.3))
            k_ = seg(T(f), 40.15, 40.35); s_ = 0.001 + k_ * (1.0 + 0.25 * math.sin(k_ * math.pi))
            key_xform(P["bulb"], f, loc=bt, scale=(s_, s_, s_))
    print("hand props", round(time.time() - t0, 1), flush=True)
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action and o.name.startswith(("mugboard", "lemon_hand", "drop", "brush", "polaroid", "photo", "pistol", "money_bag", "hand_cash", "cuffs", "newspaper", "marker", "phone", "idea_bulb")):
            lin(o)

# ======================================================================
def bake_lights(frames, shot):
    sun_c = SETOBJ["city_sun"]; sun_s = SETOBJ["street_sun"]
    mugf = SETOBJ["mug_flash"]
    flashface = bpy.data.materials["flashface"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    FLASH_T = [0.12, 0.5, 0.9, 1.3, 1.72]
    leds = [l for cams in (SETOBJ["bank1_cams"], SETOBJ["bank2_cams"]) for _, l in cams]
    ledm = bpy.data.materials["red_led"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    bath_key = bpy.data.objects["bath_key"].data; bk0 = bath_key.energy
    for f in frames:
        n = shot[f]; t = T(f)
        sun_c.data.energy = 4.0 if n == "C1" else 0.0; sun_c.data.keyframe_insert("energy", frame=f)
        sun_s.data.energy = 4.0 if n == "C2" else 0.0; sun_s.data.keyframe_insert("energy", frame=f)
        fl = any(ft <= t < ft + 3 / FPS for ft in FLASH_T) and n == "A"
        mugf.data.energy = 900 if fl else 0; mugf.data.keyframe_insert("energy", frame=f)
        flashface.default_value = 60 if fl else 0; flashface.keyframe_insert("default_value", frame=f)
        ledm.default_value = 40 if (t * 2) % 1.0 < 0.5 else 2; ledm.keyframe_insert("default_value", frame=f)
        bath_key.energy = bk0 * (6.0 if (n == "F3" and 18.38 <= t < 18.5) else 1.0); bath_key.keyframe_insert("energy", frame=f)
        # world
        if n in ("C1", "C2"): col, stg = (0.5, 0.66, 0.95), 1.0
        elif n in ("I1", "I2", "I3", "J2"): col, stg = (0.02, 0.03, 0.08), 0.3
        elif n == "E2": col, stg = (0.8, 0.82, 1.0), 1.0
        else: col, stg = (0.6, 0.65, 0.75), 0.25
        BG.inputs[0].default_value = (*col, 1); BG.inputs[1].default_value = stg
        BG.inputs[0].keyframe_insert("default_value", frame=f); BG.inputs[1].keyframe_insert("default_value", frame=f)
        # door
        HINGE.rotation_euler = (0, 0, math.radians(door_angle(t) if n == "I2" else (-100 if n == "I3" else 0)))
        HINGE.keyframe_insert("rotation_euler", frame=f)
    for idb in (sun_c.data, sun_s.data, mugf.data, bath_key): const(idb)
    for m in ("flashface", "red_led", "flash_lens"):
        nt = bpy.data.materials[m].node_tree
        if nt.animation_data and nt.animation_data.action:
            act = nt.animation_data.action
            for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
                for k in fc.keyframe_points: k.interpolation = "CONSTANT"
    lin(HINGE)

# ======================================================================
# cameras
def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 2.2
def ease_in(u): u = max(0.0, min(1.0, u)); return u ** 1.8
def sp(a, b, u): return Vector(a).lerp(Vector(b), u)
def orbit(c, r, ang, h): return Vector(c) + Vector((math.cos(math.radians(ang)) * r, math.sin(math.radians(ang)) * r, h))
CAMF = {}
def cam(name):
    def deco(fn): CAMF[name] = fn; return fn
    return deco
def headp(ch, f):
    bpy.context.scene.frame_set(f); return head_pt(ch)
# precomputed head positions (set after bake)
HP = {}

@cam("A")
def _(t, f):
    u = t / 2.2
    face = HP["W"][f] + Vector((0, -0.07, -0.02))
    loc = sp(BOOK + Vector((1.6, -3.4, 0.9)), face + Vector((0.04, -0.42, 0.04)), ease_out(u ** 0.85))
    return loc, face + Vector((0, 0, -0.12 * (1 - u))), 0, 22 + 30 * ease(u)
@cam("B")
def _(t, f):
    u = (t - 2.2) / 2.0
    c = HP["W"][f] + Vector((0, -0.04, 0.05))
    ang = -135 + 95 * ease(u)
    r = 0.75 - 0.2 * ease(u)
    loc = orbit(c, r, ang, 0.32 - 0.22 * u)
    tgt = sp(LEMON_B, c, seg(t, 3.0, 3.4))
    return loc, tgt, 0, 30
@cam("C1")
def _(t, f):
    u = (t - 4.2) / 1.6
    loc = sp(CITY + Vector((-1100, -700, 620)), CITY + Vector((-230, -260, 95)), ease_out(u))
    tgt = sp(CITY + Vector((150, 0, 0)), CITY + Vector((360, 40, 40)), ease(u))
    return loc, tgt, 0, 24
@cam("C2")
def _(t, f):
    u = (t - 5.8) / 1.8
    h = HP["W"][f]
    loc = h + Vector((1.6 - 0.5 * u, -2.2 + 1.0 * ease(u), -0.25 + 0.15 * u))
    return loc, h + Vector((0.1, 0, -0.35 + 0.2 * u)), 0, 28
@cam("C3")
def _(t, f):
    u = (t - 7.6) / 2.15
    c = PAPER_C3 + Vector((0, -0.03, 0))
    loc = c + Vector((0.32 - 0.45 * ease(u), -0.42 + 0.12 * u, 0.3 - 0.08 * u))
    return loc, c + Vector((0.02 - 0.06 * u, 0, 0.02)), 0, 32
@cam("D")
def _(t, f):
    u = (t - 9.75) / 1.5
    c = PAPER_D + Vector((0, 0, -0.08))
    loc = sp(c + Vector((0.62, 0.62, 0.12)), c + Vector((0.36, 0.42, -0.02)), ease_out(u))
    return loc, c + Vector((0, 0, -0.06 * (1 - u))), 0, 26
@cam("E1")
def _(t, f):
    u = (t - 11.25) / 1.7
    h = HP["W"][f]
    loc = h + Vector((0.35 - 0.3 * u, -1.2 + 0.45 * ease_out(u), 0.0 + 0.25 * ease(u)))
    return loc, h + Vector((0, 0, 0.05 + 0.3 * ease(u))), 0, 30
@cam("E2")
def _(t, f):
    u = (t - 12.95) / 1.05
    h = HP["W"][f]
    loc = orbit(h - Vector((0, 0, 0.5)), 3.0 - 0.5 * u, -120 + 70 * ease(u), 0.6)
    return loc, h + Vector((0, 0, -0.4)), 0, 28
@cam("E3")
def _(t, f):
    u = (t - 14.0) / 0.75
    h = HP["W"][f]
    loc = h + Vector((0.05, -0.55 - 0.6 * ease_out(u), -0.05))
    return loc, h + Vector((0, 0, -0.1 * u)), 0, 32
@cam("F1")
def _(t, f):
    u = (t - 14.75) / 1.9
    h = HP["W"][f]
    loc = h + Vector((0.55 - 0.35 * ease(u), -0.75 + 0.15 * u, 0.12))
    tgt = sp(h + Vector((0, 0.5, -0.05)), h + Vector((-0.05, 0.35, -0.05)), ease(u))
    return loc, tgt, 0, 26
@cam("F2")
def _(t, f):
    u = (t - 16.65) / 1.65
    h = HP["W"][f]
    ang = 60 - 190 * ease(u)                  # front-left (between him and the mirror) -> around behind him
    r = 0.62 + 0.18 * u
    loc = orbit(h + Vector((0, 0.08, 0)), r, ang, -0.2 + 0.55 * ease(u))
    loc.y = min(loc.y, BATH.y + 1.25)
    return loc, CAM_F + Vector((0, 0, -0.05 + 0.08 * u)), 0, 24
@cam("F3")
def _(t, f):
    u = (t - 18.3) / 2.1
    h = HP["W"][f]
    loc = sp(h + Vector((0.45, -0.35, 0.45)), h + Vector((0.42, 0.62, 0.05)), ease(u))
    loc.y = min(loc.y, BATH.y + 1.25)
    tgt = sp(CAM_F, h + Vector((0, 0.05, -0.12)), ease(seg(t, 18.6, 19.6)))
    return loc, tgt, 0, 24
@cam("G1")
def _(t, f):
    u = (t - 20.4) / 1.55
    h = HP["W"][f]
    tgt = PH_HAND + Vector((0, 0.0, 0.07))
    loc = h + Vector((0.24 - 0.1 * ease(u), -0.16 + 0.1 * ease(u), 0.06 - 0.06 * u))
    return loc, tgt, 0, 32 + 6 * u
@cam("G2")
def _(t, f):
    u = (t - 21.95) / 1.6
    h = HP["W"][f]
    loc = h + Vector((0.12 - 0.3 * u, 0.85 - 0.5 * ease_out(seg(t, 21.95, 22.3)) + 0.35 * seg(t, 22.5, 23.4), -0.08 - 0.1 * seg(t, 22.5, 23.4)))
    loc.y = min(loc.y, BATH.y + 1.3)
    return loc, h + Vector((0, 0, -0.08 - 0.12 * seg(t, 22.5, 23.4))), 0, 26
@cam("H1")
def _(t, f):
    u = (t - 23.55) / 1.2
    h = HP["W"][f]
    loc = h + Vector((0.9 - 0.4 * u, 2.4 - 0.3 * u, -0.9 + 0.2 * u))
    return loc, h + Vector((0, 0, -0.35)), 0, 22
@cam("H2")
def _(t, f):
    u = (t - 24.75) / 1.1
    c = H2_BAG_COUNTER + Vector((0, 0.25, 0.2))
    loc = BANK2 + Vector((-0.05 + 0.4 * ease(u), 0.35 + 0.15 * u, 1.78 - 0.1 * u))
    return loc, sp(c, c + Vector((0, -0.4, 0)), ease(seg(t, 25.45, 25.85))), 0, 22
@cam("H3")
def _(t, f):
    u = (t - 25.85) / 1.55
    o = BANK1 + Vector((0.0, -4.4, 3.75))
    h = HP["W"][f]
    return o, h + Vector((0.25 * (1 - u), 0, -0.3 + 0.1 * u)), 0, 30 + 14 * ease(u)
@cam("I1")
def _(t, f):
    u = (t - 27.4) / 0.8
    s = TVROOM + Vector((-0.06, 1.315, 0.92))
    loc = sp(TVROOM + Vector((0.9, -1.6, 1.35)), s + Vector((0.08, -0.62, 0.05)), ease_out(u))
    return loc, s, 0, 30
@cam("I2")
def _(t, f):
    u = (t - 28.2) / 1.1
    d = DOOR + Vector((0, 0, 1.45))
    loc = d + Vector((0.95 - 0.55 * ease(u), -2.0 + 0.35 * u, 0.15 - 0.1 * u))
    tgt = sp(d + Vector((-0.1, 0, -0.05)), d + Vector((-0.25, 0.5, 0.15)), ease(seg(t, 28.6, 29.1)))
    return loc, tgt, 0, 24
@cam("I3")
def _(t, f):
    u = (t - 29.3) / 1.25
    w = (WRISTS_I3["Left"] + WRISTS_I3["Right"]) / 2
    h = HP["W"][f]
    loc = sp(w + Vector((0.55, -0.55, -0.1)), h + Vector((0.95, 0.35, 0.05)), ease(u))
    tgt = sp(w, h + Vector((0, 0, -0.2)), ease(seg(t, 29.75, 30.4)))
    return loc, tgt, 0, 26
@cam("I4")
def _(t, f):
    u = (t - 30.55) / 2.5
    c = NEWS_C + Vector((0.18, -0.01, 0.0))
    loc = c + Vector((0.55 - 0.6 * ease(u), -2.1 + 1.05 * ease_out(u), -0.05 + 0.15 * u))
    return loc, sp(c + Vector((0.15, 0, 0.1)), c + Vector((-0.12, 0, 0.04)), ease(u)), 0, 24 + 8 * ease(u)
@cam("J1")
def _(t, f):
    u = (t - 33.05) / 2.05
    c = board_pt(0.45, 0.5)
    loc = c + Vector((1.25 - 1.1 * ease(u), -1.75 + 0.45 * u, 0.1))
    return loc, sp(c, board_pt(0.3, 0.75), ease(seg(t, 34.0, 34.9))), 0, 24
@cam("J2")
def _(t, f):
    u = (t - 35.1) / 2.15
    h = HP["W"][f]
    loc = JAIL + Vector((-1.0 + 1.4 * ease(u), -2.15 + 0.5 * ease_out(u), 1.55))
    return loc, h + Vector((0, 0, -0.12)), 0, 30
@cam("K1")
def _(t, f):
    u = (t - 37.25) / 2.85
    h = HP["VW"][f]
    loc = orbit(h + Vector((0, 0, -0.2)), 1.45 - 0.25 * u, -60 - 50 * ease(u), 0.15)
    return loc, h + Vector((0, 0, -0.25)), 0, 28
@cam("K2")
def _(t, f):
    u = (t - 40.1) / 1.9
    h = HP["VW"][f]
    loc = h + Vector((-0.4 + 0.3 * u, -1.1 + 0.45 * ease_out(u), 0.1 + 0.05 * u))
    return loc, h + Vector((0, 0, 0.1 * (1 - seg(t, 40.6, 41.2)))), 0, 30
@cam("K3")
def _(t, f):
    u = (t - 42.0) / 2.65
    ph = PHONE_TAP[0]
    h = HP["VW"][f]
    loc = sp(ph + Vector((0.3, -0.35, 0.18)), h + Vector((1.1, -1.9, 0.3)), ease(seg(t, 42.6, 44.6)))
    tgt = sp(ph, h + Vector((0, 0, -0.25)), ease(seg(t, 42.6, 43.4)))
    return loc, tgt, 0, 30 - 4 * u

WHIP = 3
def cam_at(f):
    n, a, b = shot_at(f); t = T(f)
    loc, tgt, roll, lens = CAMF[n](t, f)
    d = (Vector(tgt) - Vector(loc)).normalized()
    yaw = 0.0; fa, fb = F(a), F(b)
    if n != "A" and f - fa < WHIP: yaw = -26 * (1 - (f - fa) / WHIP) ** 2
    if fb - f <= WHIP and n not in ("K3",): yaw = 26 * (1 - (fb - f) / WHIP) ** 2
    if n == "H3": yaw = 0.0
    if yaw: d = Matrix.Rotation(math.radians(yaw), 3, "Z") @ d
    q = d.to_track_quat("-Z", "Y")
    if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return Vector(loc), q.to_euler(), lens

camo = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM")); sc.collection.objects.link(camo); sc.camera = camo
camo.data.sensor_width = 36; camo.data.clip_start = 0.02; camo.data.clip_end = 6000

def bake_camera(frames):
    HP["W"] = {}; HP["VW"] = {}
    for f in frames:
        sc.frame_set(f); HP["W"][f] = head_pt(W); HP["VW"][f] = head_pt(VW)
    prev = None
    for f in frames:
        loc, rot, lens = cam_at(f)
        camo.location = loc
        if prev is not None: rot.make_compatible(prev)
        camo.rotation_euler = rot; prev = rot.copy(); camo.data.lens = lens
        camo.keyframe_insert("location", frame=f); camo.keyframe_insert("rotation_euler", frame=f); camo.data.keyframe_insert("lens", frame=f)
    lin(camo); lin(camo.data)

def export_overlay(frames, path):
    from bpy_extras.object_utils import world_to_camera_view
    out = {}
    for f in frames:
        sc.frame_set(f)
        d = dict(shot=shot_at(f)[0])
        for key, ch in (("w_head", W), ("v_head", VW)):
            v = world_to_camera_view(sc, camo, head_pt(ch)); d[key] = [v.x, v.y, v.z]
        v = world_to_camera_view(sc, camo, head_pt(W) + Vector((0, 0, 0.13))); d["w_top"] = [v.x, v.y, v.z]
        out[f] = d
    json.dump(out, open(path, "w"))

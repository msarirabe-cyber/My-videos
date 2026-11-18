# exec'd in film.py namespace after shots_rest.py. Bakes every character, prop and camera for the given frames.
def bake_root(ch, states, frames):
    r = ch["root"]
    for f, (loc, rz) in zip(frames, states):
        r.location = loc; r.rotation_euler = (0, 0, rz)
        r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_euler", frame=f)
    act = r.animation_data.action
    for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"

PERM_HIDDEN = {o.name for o in bpy.data.objects if o.hide_render}
def vis_keys(objs, frames, visf):
    objs = [o for o in objs if o.name not in PERM_HIDDEN]
    prev = None
    for f in frames:
        v = visf(f)
        if v != prev:
            for o in objs: o.hide_render = not v; o.hide_viewport = not v; o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)
            prev = v

def bake_lids(ch, frames, lidf):
    for li, piv in enumerate(ch.get("lids", [])):
        r0 = ch["lid_rest"][li]
        for f in frames:
            a = lidf(f); a = a[li] if isinstance(a, tuple) else a
            piv.rotation_euler = (r0.x + math.radians(a), r0.y, r0.z); piv.keyframe_insert("rotation_euler", index=0, frame=f)

def free_spot(pc, r, h, meshes):
    """cup-sized cylinder touching the palm with the fewest body vertices inside it"""
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for m in meshes:
        me = m.evaluated_get(dg).to_mesh(); a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a)
        M_ = np.array(m.matrix_world); pts.append(a.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3])
    pts = np.concatenate(pts); pts = pts[np.linalg.norm(pts - np.array(pc), axis=1) < 0.3]
    best, bc = None, 1e9
    for ang in range(0, 360, 30):
        for d in (0.045, 0.06, 0.075):
            for dz in (-0.09, -0.065, -0.04):
                c = Vector(pc) + Vector((math.cos(math.radians(ang)) * d, math.sin(math.radians(ang)) * d, dz))
                rad = np.hypot(pts[:, 0] - c.x, pts[:, 1] - c.y); n = int(((rad < r) & (pts[:, 2] > c.z) & (pts[:, 2] < c.z + h)).sum())
                score = n * 10 + d * 100
                if score < bc: best, bc = c, score
    return best

def bake_everything(frames):
    t0 = time.time()
    # ---- clerk ----
    lid = {}
    def cp(f):
        p, ex = clerk_pose(f); lid[f] = ex.get("lid", -35); return p, {}
    bake(CL, cp, frames); bake_lids(CL, frames, lambda f: lid[f])
    print("clerk baked", round(time.time() - t0, 1), flush=True)
    # ---- manager ----
    st = [manager_state(f) for f in frames]
    bake(MG, lambda f: (st[frames.index(f)][0], {}), frames)
    bake_root(MG, [(s[1], s[2]) for s in st], frames)
    vis_keys(char_objs(MG), frames, lambda f: st[frames.index(f)][3])
    # ---- robbers ----
    RS = {}
    for ch in (R1, R2):
        s = [rob_state(ch, f) for f in frames]; RS[ch["name"]] = s
        bake(ch, lambda f, s=s: (s[frames.index(f)][0], {}), frames)
        bake_root(ch, [(x[1], x[2]) for x in s], frames)
        vis_keys(char_objs(ch), frames, lambda f, s=s: s[frames.index(f)][3])
    # ---- clerk 2 ----
    s2 = [clerk2_state(f) for f in frames]
    bake(C2, lambda f: (s2[frames.index(f)][0], {}), frames)
    vis_keys(char_objs(C2), frames, lambda f: s2[frames.index(f)][1])
    print("characters baked", round(time.time() - t0, 1), flush=True)
    # ---- props ----
    key_lighting()
    fill = area("h1_fill", (5.0, 131.0, 2.6), 3, 0, (1.0, 0.75, 0.5), PROPS)
    fill.rotation_euler = (Vector((2.0, 137.5, 1.0)) - Vector((5.0, 131.0, 2.6))).to_track_quat("-Z", "Y").to_euler()
    for f in frames:
        fill.data.energy = 450 if shot_at(f)[0] == "H1" else 0; fill.data.keyframe_insert("energy", frame=f)
    shot = {f: shot_at(f)[0] for f in frames}
    dr = P["drawer"]
    for f in frames:
        n = shot[f]; t = T(f)
        if n in ("A1", "A2", "B1", "B2", "C", "D", "K1", "K2"): x = 0.0
        elif n == "E2": x = 0.24 * seg(t, 14.55, 14.7)
        else: x = 0.24
        dr.location = (x, 0, 0); dr.keyframe_insert("location", index=0, frame=f)
    # cash bills in the drawer: present before the robbery & in K, taken one by one during E2
    for i, b in enumerate(P["cash"]):
        def cv(f, i=i):
            n = shot[f]; t = T(f)
            if n in ("E1", "E3", "F", "G"): return False
            if n == "E2": return t < 14.75 + i * 0.3
            return True
        vis_keys([b] + list(b.children), frames, cv)
    # police cars + tape only after the second robbery (I) ; flashing lights
    pol = [o for o in bpy.data.collections["STATION2_EXTRA"].all_objects if o.name.startswith(("pcar", "tape"))]
    vis_keys(pol, frames, lambda f: shot[f] in ("I",))
    rm, bm = M["red_light"].node_tree.nodes["Principled BSDF"], M["blue_light"].node_tree.nodes["Principled BSDF"]
    lights = [x for car in P["cars"] for x in car[3:]]
    for f in frames:
        ph = (T(f) * 3.0) % 1.0; red = ph < 0.5
        rm.inputs["Emission Strength"].default_value = 60 if red else 2; bm.inputs["Emission Strength"].default_value = 2 if red else 60
        rm.inputs["Emission Strength"].keyframe_insert("default_value", frame=f); bm.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        for car in P["cars"]:
            car[3].data.energy = 900 if red else 0; car[4].data.energy = 0 if red else 1400
            car[3].data.keyframe_insert("energy", frame=f); car[4].data.keyframe_insert("energy", frame=f)
    # clock for later shots
    set_clock(F(7.45), 12, 3); set_clock(F(9.35), 12, 20); set_clock(F(12.0), 6, 5); set_clock(F(14.55), 1, 40)
    set_clock(F(15.95), 6, 6); set_clock(F(17.55), 1, 42); set_clock(F(20.35), 6, 7); set_clock(F(27.6), 2, 15)
    # ---- hand-held props: evaluate baked rigs frame by frame ----
    cup, bag, sign = P["cup"], P["duffel"], P["sign"]
    cash_hand = bill_stack("cash_in_hand", PROPS, 3)
    bag_rest = Vector((0, -205, 0))
    def hand_mat(ch, side): pb = ch["arm"].pose.bones[ch["bmap"][side + "Hand"]]; return ch["arm"].matrix_world @ pb.matrix
    def palm_center(ch, side):
        return (bone_world(ch, side + "HandMiddle1") + bone_world(ch, side + "Hand")) / 2
    for f in frames:
        n = shot[f]; t = T(f); sc.frame_set(f)
        # cup: on the counter unless he is sipping
        if n == "C" and t >= 8.82:
            pc = palm_center(CL, "Left"); a_ = char_axes(CL)
            cup.location = free_spot(pc, 0.042, 0.13, [m for m in CL["meshes"] if not m.hide_render])
            cup.rotation_euler = (0, 0, 0)
            if t > 9.05:
                tilt = seg(t, 9.05, 9.25) * 0.18; cup.rotation_euler = Euler((0, -tilt, 0))
        else:
            cup.location = CUP_HOME; cup.rotation_euler = (0, 0, 0)
        cup.keyframe_insert("location", frame=f); cup.keyframe_insert("rotation_euler", frame=f)
        # duffel: on the counter in E2 / start of F, then carried by rob2
        st2 = RS["rob2"][frames.index(f)]
        if (n == "E2" or n == "F") and not st2[4].get("bag"): bag.location = BAG_E; bag.rotation_euler = (0, 0, math.pi / 2)
        elif st2[4].get("bag"):
            pc = palm_center(R2, "Left"); ax2 = Vector((math.cos(st2[2] - math.pi / 2), math.sin(st2[2] - math.pi / 2), 0))  # facing dir
            side = -Vector((ax2.y, -ax2.x, 0))   # character's left side
            bag.location = pc - Vector((0, 0, 0.37)); bag.rotation_euler = (0, 0, lerp_ang(math.pi / 2, st2[2] + math.pi / 2, seg(t, 18.25, 18.7)))
        else: bag.location = bag_rest
        bag.keyframe_insert("location", frame=f); bag.keyframe_insert("rotation_euler", frame=f)
        # bills in rob1's hand while moving drawer -> bag
        st1 = RS["rob1"][frames.index(f)]
        if n == "E2" and st1[4].get("cash_in_hand") and T(f) > 14.75:
            m_ = hand_mat(R1, "Right"); pc = palm_center(R1, "Right")
            cash_hand.location = pc - Vector((0, 0, 0.035)); cash_hand.rotation_euler = (0, 0, st1[2])
        else: cash_hand.location = (0, -206, 0)
        cash_hand.keyframe_insert("location", frame=f); cash_hand.keyframe_insert("rotation_euler", frame=f)
        # sign in K2
        if n == "K2" and t > 31.42:
            pc = palm_center(CL, "Right"); a_ = char_axes(CL)
            sign.location = pc + Vector((0, 0, 0.215)) + a_["fwd"] * 0.05; sign.rotation_euler = (0, 0, -math.pi / 2)
        else: sign.location = (0, -207, 0)
        sign.keyframe_insert("location", frame=f); sign.keyframe_insert("rotation_euler", frame=f)
    for o in (cup, bag, cash_hand, sign):
        act = o.animation_data.action
        for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"
    print("props baked", round(time.time() - t0, 1), flush=True)

def setup_station2_props():
    reg2, dr2, cash2 = register(PROPS); reg2.location = (20.5, 190 - 2.3, TOP)
    cp2 = cup(PROPS); cp2.location = (20.72, 190 - 3.4, TOP)

def bake_cam2(frames):
    cam2 = bpy.data.objects.new("CAM_J2", bpy.data.cameras.new("CAM_J2")); sc.collection.objects.link(cam2); cam2.data.clip_start = 0.02
    for f in frames:
        if shot_at(f)[0] != "J": continue
        loc, tgt, roll, lens = cam_J2(T(f)); cam2.location = loc
        cam2.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler(); cam2.data.lens = lens
        cam2.keyframe_insert("location", frame=f); cam2.keyframe_insert("rotation_euler", frame=f); cam2.data.keyframe_insert("lens", frame=f)
    return cam2

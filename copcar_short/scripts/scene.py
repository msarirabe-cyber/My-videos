"""WRONG CAR (copcar_short) - builds the whole animated scene.
    ~/bvenv/bin/python scene.py [--save out.blend] [--upto seconds]
Times follow PLAN.txt (Whisper-timed). Frame f = round(t*30)+1. All body motion is CMU mocap
(mocap.py) + IK for hands on the door handles, finger auto-grip, faces from the MPFB face rig."""
import os, sys, math, bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import street, car, cast, mocap, grip, officer_seat, motion, pose_cast
from motion import F, ease, ramp

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EXTRA = os.path.join(HERE, "..", "mocap_extra")
END = 16.6
NF = F(END)


def arg(k, d=None):
    return ARGS[ARGS.index(k) + 1] if k in ARGS else d


# ----------------------------------------------------------------------------- set
def build_set():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = NF
    S = street.build(with_sedans=True)
    return S


# door-handle geometry (world)
def grey_handle(C, deg=0.0):
    """bottom-centre of the grey car's flap handle and its outward normal, with the door opened `deg`"""
    at = C["at"]
    hb_local = Vector((0.906 + car.FLAP_PULL, 0.027, 0.792))
    n = Vector((1, 0, 0))
    h = at + car.HINGE
    R = Matrix.Rotation(-math.radians(deg), 3, 'Z')
    p = h + R @ (at + hb_local - h)
    return p, R @ n


def sedan_handle(S_B):
    """beige sedan (heading 180) front driver-door chrome pull bar: bottom-centre + outward normal"""
    r = S_B["root"]
    p = r.matrix_world @ Vector((0.987, 0.017, 0.813))
    n = (r.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    return p, n


def grip_wrist(hb, n):
    """palm up under the handle, fingers into the door, knuckles just outside the handle front"""
    fingers = -n
    mcp = hb + n * 0.022 + Vector((0, 0, -0.012))
    return mcp - fingers * 0.095, fingers


# ----------------------------------------------------------------------------- the idiot
def idiot(S):
    C = S["car"]; SB = S["sedanB"]
    rig = cast.load("idiot")
    hs, ns = sedan_handle(SB)
    hg, ng = grey_handle(C, 0)
    # stances (hips xy): 31 cm out from the door, handle 17 cm to his right
    face_s = -ns; right_s = Vector((face_s.y, -face_s.x, 0))
    stance_s = hs - ns * -0.31 - right_s * 0.167
    stance_s = Vector((hs.x - 0.31 * -ns.x * -1, 0, 0))  # placeholder, replaced below
    stance_s = (hs + ns * 0.31) - right_s * 0.167
    face_g = -ng; right_g = Vector((face_g.y, -face_g.x, 0))
    stance_g = (hg + ng * 0.31) - right_g * 0.167
    rub_spot = stance_g + ng * 0.62 + right_g * 0.05
    back_spot = stance_g + ng * 0.62 + right_g * 0.32
    head_s = math.degrees(math.atan2(face_s.x, -face_s.y))
    print("IDIOT stances", tuple(round(x, 2) for x in stance_s), tuple(round(x, 2) for x in stance_g), "heading", round(head_s))
    seq = mocap.Sequence(fps=30)
    seq.add("idle_standing", start=0.0, end=2.0)                                  # 0.0 - 2.0 at the sedan
    seq.add("walk", start=3.0, end=4.05, speed=0.9, blend=0.4)                    # natural turn-around (to his left)
    seq.add("walk", start=4.1, end=4.6, speed=0.6, blend=0.3)                     # cautious steps across
    seq.add("two_hand_work", start=1.0, end=1.8, blend=0.3)                        # rub hands
    seq.add("walk", start=4.6, end=5.1, speed=0.6, blend=0.3)                     # last steps to the door
    seq.add("idle_standing", start=0.3, end=1.4, blend=0.3)                        # reach + pull
    seq.add(os.path.join(EXTRA, "walk_rev.bvh"), start=4.9, end=5.5, speed=0.7, blend=0.25)  # steps back with the door
    seq.add("idle_standing", start=1.6, end=6.0, blend=0.35, hold=8.0)
    res = cast.mocap_apply(rig, seq, at=(stance_s.x, stance_s.y), heading=head_s, floor_z=0.0)
    n = len(res.M)
    print("IDIOT frames", n, "segments", [(round(a / 30, 2), round(b / 30, 2)) for a, b in res.info["marks"]])
    M = res.info["marks"]
    t_turn0, t_walk0 = M[1][0] / 30, M[2][0] / 30
    t_rub0, t_rub1 = M[3][0] / 30 + 0.15, M[4][0] / 30 + 0.1
    t_reach, t_back0, t_back1 = M[5][0] / 30 + 0.15, M[6][0] / 30, M[6][1] / 30
    # facing after the turn -> straight at the grey car (-X)
    report_path(res, [t_walk0 + 0.3])
    Tm = res.T
    P = mocap.target_fk(Tm, res.M, res.hips)
    i = F(t_walk0 + 0.3) - 1
    l = P[i, Tm.map['LeftUpLeg']]; r = P[i, Tm.map['RightUpLeg']]
    fv = np.cross(l - r, [0, 0, 1]); cur = math.degrees(math.atan2(fv[0], -fv[1]))
    want = math.degrees(math.atan2(face_g.x, -face_g.y))
    d = (want - cur + 180) % 360 - 180
    motion.yaw_fix(res, F(t_turn0 + 0.2), F(t_walk0 + 0.2), d)
    print("IDIOT yaw fix", round(d, 1), "times", [round(x, 2) for x in (t_turn0, t_walk0, t_rub0, t_rub1, t_reach, t_back0, t_back1)])
    motion.warp(res, [(F(t_turn0), None), (F(t_rub0), rub_spot.xy), (F(t_rub1), rub_spot.xy),
                      (F(t_reach), stance_g.xy), (F(t_back0), stance_g.xy), (F(t_back1), back_spot.xy)])
    cast.rewrite(rig, res)
    return rig, res, dict(t=dict(turn=t_turn0, walk=t_walk0, rub0=t_rub0, rub1=t_rub1, reach=t_reach, back0=t_back0, back1=t_back1),
                          hs=hs, ns=ns, hg=hg, ng=ng, stance_s=stance_s, stance_g=stance_g, rub=rub_spot, back=back_spot)


def report_path(res, times):
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    for t in times:
        i = F(t) - 1
        l = P[i, T.map['LeftUpLeg']]; r = P[i, T.map['RightUpLeg']]
        f = np.cross(l - r, [0, 0, 1]); a = math.degrees(math.atan2(f[0], -f[1]))
        print(f"PATH t={t:.2f} hips=({res.hips[i,0]:.2f},{res.hips[i,1]:.2f}) facing={a:.0f}")


DOOR_T0, DOOR_T1, DOOR_DEG = 5.22, 5.62, 45.0


def door_deg(t):
    return DOOR_DEG * float(ease((t - DOOR_T0) / (DOOR_T1 - DOOR_T0)))


def idiot_act(rig, res, S, G):
    """grips, lean, head moves (inside the mocap arrays, so IK stays right), then face + fingers keys"""
    from officer_seat import turn_chain
    C = S["car"]; SB = S["sedanB"]
    T = res.T
    n = len(res.M)
    tt = G["t"]
    fr = np.arange(n) + 1
    P0 = mocap.target_fk(T, res.M, res.hips)
    # --- windows: sedan grip 0..1.0 (out by 1.3), grey grip 4.55..9.3
    w_s = ramp(n, F(-0.5), F(-0.4), F(0.98), F(1.28))
    w_g = ramp(n, F(tt["reach"] + 0.05), F(tt["reach"] + 0.42), F(9.25), F(9.6))
    # knee bend (hips 5 cm lower, feet stay) + lean toward the door + head looks at the hand
    res.hips = res.hips - np.outer(np.maximum(w_s, w_g) * 0.05, [0, 0, 1])
    for s_ in ("Left", "Right"):
        res.M = mocap.leg_ik(T, res.M, res.hips, s_, P0[:, T.map[s_ + 'Foot']])
    ns, ng = G["ns"], G["ng"]
    ax_s = np.cross([0, 0, 1], -np.array(ns)); ax_g = np.cross([0, 0, 1], -np.array(ng))
    LEAN = (("Spine", 0.3), ("Spine1", 0.35), ("Spine2", 0.35))
    HEADD = (("Neck", 0.4), ("Head", 0.6))
    # sedan: tug at 0.45-0.75 = lean back a little (the door is locked)
    tug = ramp(n, F(0.42), F(0.55), F(0.68), F(0.82))
    res.M = turn_chain(T, res.M, 22, LEAN, ramp=w_s * (1 - 0.35 * tug), axis=ax_s)
    res.M = turn_chain(T, res.M, 20, HEADD, ramp=w_s * ramp(n, F(-1), F(0), F(0.9), F(1.05)), axis=ax_s)
    res.M = turn_chain(T, res.M, 22, LEAN, ramp=w_g * ramp(n, F(0), F(1), F(DOOR_T0 - 0.05), F(DOOR_T0 + 0.3)), axis=ax_g)
    res.M = turn_chain(T, res.M, 18, HEADD, ramp=w_g * ramp(n, F(0), F(1), F(5.35), F(5.6)), axis=ax_g)
    # head shake (disappointed) 1.05-1.65: two slow side-to-side turns of neck+head
    tsh = (fr - F(1.05)) / (F(1.65) - F(1.05))
    shake = np.where((tsh > 0) & (tsh < 1), np.sin(tsh * 2 * np.pi * 2) * np.sin(tsh * np.pi), 0.0)
    res.M = turn_chain(T, res.M, 13, HEADD, ramp=shake)
    # eyes -> head lead the turn toward the grey car (he turns to his left): 1.64-1.9, released by 2.4
    res.M = turn_chain(T, res.M, 55, HEADD, ramp=ramp(n, F(1.64), F(1.88), F(2.05), F(2.45)))
    # --- hands to the handles
    P = mocap.target_fk(T, res.M, res.hips)
    hs, _ = sedan_handle(SB)
    tgt = np.zeros((n, 3)); fing = {}
    for i in range(n):
        t = (i) / 30.0
        if w_g[i] > 0:
            hg, ngd = grey_handle(C, door_deg(t))
            wv, fv = grip_wrist(hg, ngd)
        else:
            wv, fv = grip_wrist(hs, ns)
        tgt[i] = wv; fing[i + 1] = fv
    motion.reach(res, "Right", tgt, np.maximum(w_s, w_g))
    cast.rewrite(rig, res)
    # door animation
    for t in np.arange(DOOR_T0 - 0.04, DOOR_T1 + 0.1, 1 / 30):
        car.open_door(C, door_deg(t), frame=F(t))
    car.open_door(C, 0.0, frame=1)
    # hand orientation + fingers
    frames = [int(f) for f in fr if max(w_s[f - 1], w_g[f - 1]) > 0]
    ww = [float(max(w_s[f - 1], w_g[f - 1])) for f in frames]
    motion.hand_pose(rig, "Right", frames, lambda f: fing[f], lambda f: Vector((0, 0, 1)), ww)
    sc = bpy.context.scene
    shell = [o for o in C["door"] if o.name.startswith("Door_shell")][0]
    sc.frame_set(F(0.3))
    g_s = {k: v[0] for k, v in grip.autogrip(rig, "Right", SB["meshes"]).items()}
    sc.frame_set(F(5.0))
    g_g = {k: v[0] for k, v in grip.autogrip(rig, "Right", [shell]).items()}
    print("GRIP sedan", g_s); print("GRIP grey", g_g)
    fs = [f for f in frames if w_s[f - 1] > 0]; fg = [f for f in frames if w_g[f - 1] > 0]
    motion.finger_blend(rig, "Right", fs, g_s, [w_s[f - 1] for f in fs])
    motion.finger_blend(rig, "Right", fg, g_g, [w_g[f - 1] for f in fg])
    # face
    E = [(0.0, "sneaky"), (0.95, "sneaky"), (1.12, "disappointed"), (1.7, "disappointed"), (1.95, "neutral"),
         (3.3, "neutral"), (3.45, "grin"), (3.95, "grin"), (4.15, "sneaky"), (5.5, "sneaky"), (5.62, "shock"),
         (9.0, "shock")]
    for t, e in E:
        cast.expr(rig, e, F(t))
    for t in (0.6, 2.2, 4.4, 7.4):              # blinks (4 frames) away from the expression changes
        cast.expr(rig, "blink", F(t) + 2)
    return res


def officer(S):
    C = S["car"]
    rig = cast.load("officer")
    res = officer_seat.seat(rig, C, 1, 9.4)
    frames = list(range(F(5.3), F(9.3)))
    officer_seat.wave_hand(rig, frames, toward=(1.0, 0.35, 0.0), rock_deg=16.0, period=10)
    cast.expr(rig, "neutral", 1); cast.expr(rig, "warm_smile", F(5.2))
    # behind the dark windows he can't be seen before the door opens (the model's front-door window has no glass)
    for o in [rig] + [c for c in bpy.data.objects if c.parent == rig]:
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=F(5.15))
    return rig, res


# ----------------------------------------------------------------------------- camera
# (time, camera location, look-at target, lens mm). One continuous camera, eased between keys (Bezier),
# never still. FOCUS of each framing in the comment (PLAN.txt beats).
CAM = [
    (0.00, (0.93, -0.12, 1.43), (0.84, 0.44, 1.50), 28),   # B1 his face (sneaky eyes), close, front-right, slightly low
    (0.28, (0.92, -0.08, 1.40), (0.84, 0.44, 1.50), 28),   #    creep
    (0.70, (0.93, -0.02, 0.97), (0.88, 0.29, 0.81), 30),   #    quick smooth zoom down to his hand on the handle
    (0.95, (0.92, 0.01, 0.94), (0.88, 0.29, 0.81), 32),   #    creep on the hand while he pulls (locked)
    (1.30, (0.93, -0.10, 1.46), (0.80, 0.45, 1.52), 30),   #    back up to his face: head shake, disappointed
    (1.62, (0.92, -0.06, 1.48), (0.78, 0.45, 1.52), 31),   #    creep
    (2.05, (1.05, -0.35, 1.60), (-0.70, 0.20, 1.15), 30), # B2 follow his look across the street
    (2.60, (0.70, -1.35, 1.55), (-2.20, 0.10, 0.95), 30), #    land on the GREY CAR under the streetlight
    (3.25, (-0.90, -0.95, 1.38), (-0.45, -0.12, 1.58), 32),  # B3 his face 3/4: rubs hands, small grin
    (3.85, (0.20, -0.45, 0.85), (-0.75, -0.05, 1.25), 30),   #    swing low behind him
    (4.40, (-0.30, 0.45, 0.72), (-1.25, 0.02, 0.90), 30),    #    low push from behind his right side toward the door
    (4.80, (-0.82, 0.50, 0.93), (-1.25, 0.03, 0.80), 38),    # B4 macro: hand wraps around the grey car's handle
    (5.20, (-0.75, 0.55, 1.05), (-1.18, 0.00, 0.82), 38),    #    pull - door unlatches
    (5.65, (0.12, 0.66, 1.72), (-1.65, -0.43, 1.32), 30),    # B5 rise over his shoulder into the car: the officer
    (6.20, (-0.02, 0.56, 1.69), (-1.65, -0.43, 1.32), 33),   #    slow OTS push toward the officer's smiling face
    (9.20, (-0.55, 0.30, 1.60), (-1.65, -0.43, 1.32), 38),
]


def camera():
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
    tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt)
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    cd.sensor_width = 36; cd.clip_start = 0.02
    for t, loc, look, lens in CAM:
        f = F(t)
        cam.location = loc; cam.keyframe_insert("location", frame=f)
        tgt.location = look; tgt.keyframe_insert("location", frame=f)
        cd.lens = lens; cd.keyframe_insert("lens", frame=f)
    for o in (cam, tgt, cd):
        ad = o.animation_data
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()
    sc.camera = cam
    return cam


def glow_outline(objs, t_on, t_full, t_off0, t_off1, colour=(1.0, 0.85, 0.55)):
    """soft glowing outline around the key object (compositor: object index mask -> dilate - mask -> blur)"""
    sc = bpy.context.scene
    for o in objs:
        o.pass_index = 7
    sc.view_layers[0].use_pass_object_index = True
    sc.use_nodes = True
    nt = sc.node_tree
    rl = nt.nodes.get("Render Layers") or nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.get("Composite") or nt.nodes.new("CompositorNodeComposite")
    idm = nt.nodes.new("CompositorNodeIDMask"); idm.index = 7; idm.use_antialiasing = True
    nt.links.new(rl.outputs["IndexOB"], idm.inputs[0])
    # close holes (windows, people seen through them) so only the silhouette edge glows
    c1 = nt.nodes.new("CompositorNodeDilateErode"); c1.mode = 'DISTANCE'; c1.distance = 14
    c2 = nt.nodes.new("CompositorNodeDilateErode"); c2.mode = 'DISTANCE'; c2.distance = -14
    nt.links.new(idm.outputs[0], c1.inputs[0]); nt.links.new(c1.outputs[0], c2.inputs[0])
    dil = nt.nodes.new("CompositorNodeDilateErode"); dil.mode = 'DISTANCE'; dil.distance = 3
    nt.links.new(c2.outputs[0], dil.inputs[0])
    sub = nt.nodes.new("CompositorNodeMath"); sub.operation = 'SUBTRACT'; sub.use_clamp = True
    nt.links.new(dil.outputs[0], sub.inputs[0]); nt.links.new(c2.outputs[0], sub.inputs[1])
    blur = nt.nodes.new("CompositorNodeBlur"); blur.size_x = blur.size_y = 5; blur.filter_type = 'GAUSS'
    nt.links.new(sub.outputs[0], blur.inputs[0])
    strength = nt.nodes.new("CompositorNodeMath"); strength.operation = 'MULTIPLY'
    nt.links.new(blur.outputs[0], strength.inputs[0])
    for t, v in ((0, 0), (t_on, 0), (t_full, 0.6), (t_off0, 0.6), (t_off1, 0)):
        strength.inputs[1].default_value = v; strength.inputs[1].keyframe_insert("default_value", frame=F(t))
    mix = nt.nodes.new("CompositorNodeMixRGB"); mix.blend_type = 'ADD'
    mix.inputs[2].default_value = (*colour, 1)
    nt.links.new(strength.outputs[0], mix.inputs[0]); nt.links.new(rl.outputs["Image"], mix.inputs[1])
    nt.links.new(mix.outputs[0], comp.inputs[0])


def render_settings(w=540, h=960, spp=16):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'


if __name__ == "__main__":
    S = build_set()
    rig, res, G = idiot(S)
    report_path(res, [0, 1.9, 2.3, 2.6, 3.0, 3.4, 3.9, 4.3, 4.7, 5.2, 5.5, 5.8, 6.2])
    res = idiot_act(rig, res, S, G)
    orig, ores = officer(S)
    C = S["car"]
    car.interior_light(C, False, frame=F(5.40)); car.interior_light(C, True, frame=F(5.47))
    street.streetlight((street.ROAD + 0.85, -2.5, 0.15), 180)       # warm lamp on the sedan side too
    L = bpy.data.lights.new("DoorFill", 'POINT'); L.energy = 18; L.color = (1.0, 0.78, 0.55); L.shadow_soft_size = 0.4
    lo = bpy.data.objects.new("DoorFill", L); bpy.context.scene.collection.objects.link(lo); lo.location = (-0.35, 1.0, 1.35)
    L2 = bpy.data.lights.new("SedanFill", 'POINT'); L2.energy = 8; L2.color = (1.0, 0.78, 0.55); L2.shadow_soft_size = 0.3
    l2 = bpy.data.objects.new("SedanFill", L2); bpy.context.scene.collection.objects.link(l2); l2.location = (0.85, -0.45, 1.05)
    camera()
    render_settings()                     # Cycles first: the compositor only shows the IndexOB pass for Cycles
    glow_outline(C["meshes"], 2.25, 2.6, 3.0, 3.35)
    if arg("--save"):
        bpy.ops.wm.save_as_mainfile(filepath=arg("--save"))

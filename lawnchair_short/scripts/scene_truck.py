"""Scene "truck": shots 3, 5, 6 (frames 174-312). Timed to ../words.json (Whisper). Run through run.py (python run.py truck ...).

SHOT LIST (30 fps, absolute video frames; shot 4 is dropped - the recording has no line for it)
 3a f174-186  travel (crane-down, continues the move scene_sky ends on)  FOCUS the semi truck on the coast road      "a truck driver" 5.78 s
 3b f186-206  side tracking alongside the truck, ocean behind             FOCUS the truck                            "in California" 6.60 s
 3c f206-224  wrap-around from the side to the front of the cab           FOCUS the cab / windshield                 "named" 7.14 s
 3d f224-252  push at the windshield (through-glass)                      FOCUS Larry driving, both hands on wheel   "Larry Walters" 7.60 s
    hard cut (time jump)
 5a f253-271  crane-up from Larry on the couch to the bubble              FOCUS the dream bubble growing from his head  "had a dream" 8.40 s
 5b f271-283  dive-in: push into the bubble (soft white haze, 3 frames)   FOCUS dream-Larry inside the bubble        "to" 9.14 s
 6  f284-312  wrap-around (front -> side) flying alongside dream-Larry    FOCUS dream-Larry soaring over the clouds  "fly" 9.44 s   (still moving at f312)
Body motion is mocap only: drive (79_76) upper body on the seated pose of sit_down_get_up (143_18); typing_laptop (79_85, the calm stretch with the hands low in the lap) on the same
seated pose for the couch; balance_arms_out (49_18) tilted to horizontal for the flying dream.
LC_QUICK=truck|room|dream builds only that part (fast tests)."""
import sys, os, random; sys.path.insert(0, "."); import numpy as np
from lib import *; import chars, sets, props, mocap, anim
import scene_sky as SK
FPS = 30; FRAMES = (174, 312); ROAD = SK.ROAD; QUICK = os.environ.get('LC_QUICK', '')
CUT5, CUT6 = 253, 284                       # first frames of shots 5 and 6
RO = Vector((0, 300, -40))                  # living room: a closed box below the terrain (own lights only)
DR = Vector((3000, 0, 9000))                # the dream sky
def TX(f): return -70 + 44 * (f - 150) / 60.0          # truck position along the coast road (same law as scene_sky: 22 m/s)

# ---------------------------------------------------------------- small helpers
def canon(arm, c): return [pb for pb in arm.pose.bones if mocap.canonical(pb.name) == c][0]
def top_of(o):
    while o.parent: o = o.parent
    return o
def keep_parent(objs, parent):
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw
def body_points(arm):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in mocap.body_meshes(arm):
        e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); out.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out)
def butt_z(arm, frame):
    """lowest point of the seated body right under the hips"""
    S = bpy.context.scene; S.frame_set(frame); bpy.context.view_layer.update(); H = arm.matrix_world @ canon(arm, 'Hips').head; p = body_points(arm)
    near = p[(np.linalg.norm(p[:, :2] - np.array(H)[:2], axis=1) < .13) & (p[:, 2] > H.z - .25)]
    return float(near[:, 2].min()), H
def grip(res, start_frame, name, k=1.0):
    """finger pose for holding: curl every finger around what the hand holds (allowed on top of mocap), then rewrite the action"""
    T, M = res.T, res.M
    for side, sgn in (('Left', 1), ('Right', -1)):
        h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
        if h is None or i1 is None or p1 is None: continue
        n = sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h]); n /= np.linalg.norm(n) + 1e-9
        for fn, angs in (('Index', (50, 62, 40)), ('Middle', (54, 66, 42)), ('Ring', (58, 68, 42)), ('Pinky', (62, 68, 42)), ('Thumb', (12, 22, 18))):
            for j in (1, 2, 3):
                b = T.j(f'{side}Hand{fn}{j}'); c = T.j(f'{side}Hand{fn}{j + 1}')
                if b is None or c is None or np.linalg.norm(T.H[c] - T.H[b]) < 1e-6: continue
                ax = np.cross(n, T.H[c] - T.H[b]); B = T.R[b].T @ mocap.rot_axis(ax, math.radians(angs[j - 1] * k)) @ T.R[b]; p = T.parent[b]
                M[:, b] = M[:, p] @ (T.R[p].T @ T.R[b] @ B)
    old = res.action; res.action = mocap.write_action(T, M, res.hips, start_frame, name); bpy.data.actions.remove(old); return res
def whiteout(cam, keys, name):
    """soft white haze in front of the lens for a few frames (passing through the bubble skin)"""
    m = new_mat(name, (1, 1, 1), rough=1); b = bsdf(m); b.inputs['Emission Color'].default_value = (.9, .93, .98, 1); b.inputs['Emission Strength'].default_value = 1.1
    p = sets.plane(name, (2, 2), (0, 0, 0), m); p.parent = cam; p.location = (0, 0, -.25); p.visible_shadow = False
    for f, a in keys:
        b.inputs['Alpha'].default_value = a; b.inputs['Alpha'].keyframe_insert('default_value', frame=f)
    return p
def linear(o):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        fc.extrapolation = 'LINEAR'

# ---------------------------------------------------------------- shot 3: coast road, truck, Larry driving
def environment(S):
    sets.hdri(strength=1.1, rot=1.0)
    if QUICK:
        sets.plane('ground', (2000, 800), (0, ROAD + 380, -.03), sets.grass_mat())
    else:
        before = set(bpy.data.objects); sets.neighborhood()
        hood = bpy.data.collections.new('hood'); skip = ('ground', 'ocean', 'beach', 'pole', 'wire', 'land')
        for o in [o for o in bpy.data.objects if o not in before and not o.name.startswith(skip)]:
            S.collection.objects.unlink(o); hood.objects.link(o)
        S.collection.children.link(hood)
        for dx in (-920, -460, 460, 920):                     # only the rows this camera can see (it looks towards the ocean)
            inst = bpy.data.objects.new('hood_inst', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = hood; inst.location = (dx, 0, 0); S.collection.objects.link(inst)
        for o in bpy.data.objects:
            if o.name.startswith(('ocean', 'beach')): o.hide_render = True
            if o.name == 'ground': o.scale = (1.6, 1.1, 1); o.location = (0, 520, -.03)
    SK.land()
    sets.plane('coast_road', (4000, 9), (0, ROAD, .01), sets.asphalt())
    yel = new_mat('road_yellow', (.75, .55, .05), rough=.7); wht = new_mat('road_white', (.8, .8, .78), rough=.7); V = []; Fc = []
    for i, x in enumerate(range(-300, 420, 12)):              # centre dashes: they show the speed
        V += [(x, ROAD - .07, .016), (x + 3, ROAD - .07, .016), (x + 3, ROAD + .07, .016), (x, ROAD + .07, .016)]; Fc.append([4 * i + k for k in range(4)])
    mesh_obj('road_dashes', V, Fc, yel)
    for sy in (-4.2, 4.2): sets.plane('road_edge', (4000, .12), (0, ROAD + sy, .016), wht)
    rnd = random.Random(7)
    for i, x in enumerate(range(-150, 330, 31)):              # fan palms along the ocean side of the road
        p = props.palm(rnd.uniform(9, 13), seed=20 + i); p.location = (x + rnd.uniform(-5, 5), ROAD - 8.5 - rnd.uniform(0, 3), 0); p.rotation_euler = (0, 0, rnd.uniform(0, 6))
    for i, x in enumerate(range(-120, 330, 67)):
        p = props.palm(rnd.uniform(8, 11), seed=60 + i); p.location = (x, ROAD + 16 + rnd.uniform(0, 6), 0); p.rotation_euler = (0, 0, rnd.uniform(0, 6))

def cab_glass(truck):
    """the model's windows are opaque dark panels: turn them into tinted, reflective, see-through glass"""
    from mathutils.bvhtree import BVHTree
    o = [m for m in meshes(truck) if 'chrome' in m.name][0]; mw = o.matrix_world; me = o.data
    bv = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); hit = set(); v2p = {}
    for org in ((.45, -1.9, 1.9), (-.45, -1.9, 1.9)):
        for d in ((0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0)):
            h = bv.ray_cast(Vector(org), Vector(d))
            if h[0] is not None: hit.add(h[2])
    for p in me.polygons:
        for v in p.vertices: v2p.setdefault(v, []).append(p.index)
    seen = set(hit); st = list(hit)
    while st:
        q = st.pop()
        for v in me.polygons[q].vertices:
            for r in v2p[v]:
                if r not in seen: seen.add(r); st.append(r)
    g = bpy.data.materials.new('cab_glass'); g.use_nodes = True; nt = g.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial')     # tint + reflections, no diffuse
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.72, .84, .82, 1); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .02
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .10; nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    me.materials.append(g); gi = len(me.materials) - 1
    for i in seen: me.polygons[i].material_index = gi
    return len(seen)

def steering_wheel(R):
    """big thin truck wheel: rim, 3 spokes, hub, column (axis = local Z, column goes down -Z)"""
    blk = new_mat('wheel_black', (.02, .02, .022), rough=.45); chrome = new_mat('wheel_hub', (.6, .6, .62), rough=.25, metal=1)
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=.016, major_segments=64, minor_segments=14); rim = bpy.context.object; assign(rim, blk)
    for p in rim.data.polygons: p.use_smooth = True
    parts = [rim]
    for a in (90, 210, 330):
        a = math.radians(a); parts.append(props.cyl('spoke', .011, R, blk, loc=(math.cos(a) * R / 2, math.sin(a) * R / 2, -.012), rot=(0, math.radians(90) - .05, a), seg=12))
    parts.append(props.cyl('hub', .05, .045, blk, loc=(0, 0, -.03), bevel=.008)); parts.append(props.cyl('hubcap', .028, .01, chrome, loc=(0, 0, -.004), bevel=.003))
    parts.append(props.cyl('column', .026, .62, blk, loc=(0, 0, -.36), seg=16))
    for o in parts:
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
    return join(parts, 'steering_wheel')

def truck_shot(S):
    FL = .98                                                   # cab floor of the model (measured)
    truck = sets.truck(); bpy.context.view_layer.update(); cab_glass(truck); spin = []
    for o in meshes(truck):                                    # each wheel gets a world-aligned pivot at its centre (axle = X while the truck still faces -Y)
        if 'tire' in o.name or 'wheel_set' in o.name:
            lo, hi = wbounds([o]); outer = bpy.data.objects.new('axle_' + o.name[:14], None); inner = bpy.data.objects.new('spin_' + o.name[:14], None)
            for e in (outer, inner): S.collection.objects.link(e)
            outer.location = (lo + hi) / 2; bpy.context.view_layer.update(); keep_parent([outer], o.parent); inner.parent = outer; bpy.context.view_layer.update(); keep_parent([o], inner); spin.append(inner)
    at = (.47, -1.36, FL); r, arm, ms = chars.make_larry(at, name='LarryDrive')
    seq = mocap.Sequence(fps=30); seq.add('drive', start=1.4, end=2.95, speed=.5)
    f0 = 166; nF = 92; res = anim.seated_mix(arm, seq, nF, start_frame=f0, at=at, lean=.12, name='drive_seated')
    bz, H = butt_z(arm, 200)
    # seat (code-built small prop): cushion right under him, backrest behind, pedestal to the cab floor
    vin = new_mat('seat_vinyl', (.09, .05, .03), rough=.55); noise = props.noise_bump(vin, 60, .08); st = new_mat('seat_steel', (.08, .08, .09), rough=.4, metal=1)
    top = bz + .012; cush = props.rbox('seat_cushion', (.52, .42, .13), vin, bevel=.035, seg=4, loc=(H.x, H.y - .02, top - .065))
    back = props.rbox('seat_back', (.50, .11, .66), vin, bevel=.04, seg=4, loc=(H.x, H.y + .245, top + .30), rot=(math.radians(-7), 0, 0))
    ped = props.cyl('seat_base', .11, top - .13 - FL, st, loc=(H.x, H.y - .05, (top - .13 + FL) / 2), bevel=.01)
    dash_m = new_mat('dash', (.035, .03, .028), rough=.6)
    dash = props.rbox('dashboard', (1.92, .30, .34), dash_m, bevel=.05, seg=4, loc=(0, -2.19, 1.52))
    liner = props.rbox('cab_back_liner', (1.94, .03, 1.44), new_mat('cab_liner', (.10, .07, .05), rough=.8), bevel=.01, loc=(0, -.36, 1.72))     # padded back wall of the cab
    # steering wheel: the mocap hands are pinned to its rim at "10 and 2" with arm IK (hands on props), the wheel turns with the mocap steering
    def hands(f):
        S.frame_set(f); bpy.context.view_layer.update(); out = []
        for s in ('LeftHand', 'RightHand'):
            pb = canon(arm, s); h = arm.matrix_world @ pb.head; t = arm.matrix_world @ pb.tail; out += [h + (t - h).normalized() * .075, h.copy()]
        return out                                               # palm L, wrist L, palm R, wrist R
    fr = list(range(f0, f0 + nF)); HD = [hands(f) for f in fr]; mid = sum(((h[0] + h[2]) / 2 for h in HD), Vector()) / nF
    body = mocap.body_meshes(arm); S.frame_set(200); bpy.context.view_layer.update(); best = None; tb = sets._bvh(body); tp = sets._bvh([cush]); pa, _, pb_, _ = hands(200); PHI = math.radians(52)
    def hits(w):
        """wheel faces that cut into the body anywhere except right at the two gripping hands (+ faces cutting the seat)"""
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); e = w.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        cen = [mw @ p.center for p in me.polygons]; e.to_mesh_clear(); tw = sets._bvh([w])
        kb = len({i for i, j in tw.overlap(tb) if min((cen[i] - pa).length, (cen[i] - pb_).length) > .13}); return kb, len(tw.overlap(tp))
    for R in (.20, .185, .17):
        for a_deg in (30, 40, 50, 60, 70):
            a = math.radians(a_deg); n = Vector((0, math.sin(a), math.cos(a))); u = Vector((0, -math.cos(a), math.sin(a))); x = Vector((1, 0, 0))
            c = mid - u * (R * math.cos(PHI)); w = steering_wheel(R); w.matrix_world = Matrix.Translation(c) @ Matrix((x, n.cross(x), n)).transposed().to_4x4()
            kb, kp = hits(w); print(f'  wheel try R {R} tilt {a_deg}: body {kb} seat {kp}')
            if kb + kp == 0: best = (a_deg, R); break
            bpy.data.objects.remove(w)
        if best: break
    if not best: raise RuntimeError('steering wheel does not fit')
    piv = bpy.data.objects.new('wheel_pivot', None); S.collection.objects.link(piv); piv.matrix_world = w.matrix_world.copy(); bpy.context.view_layer.update()
    w.parent = piv; w.matrix_world = piv.matrix_world.copy()
    th = np.array([math.atan2((h[0] - h[2]).dot(-u), (h[0] - h[2]).dot(x)) for h in HD]); th = mocap.smooth(th - th.mean(), 3.0); th *= min(1.0, math.radians(14) / (abs(th).max() + 1e-6))
    tgtL = np.empty((nF, 3)); tgtR = np.empty((nF, 3))
    for i, f in enumerate(fr):
        w.rotation_euler = (0, 0, th[i]); w.keyframe_insert("rotation_euler", frame=f)
        for sgn, arr, k in ((1, tgtL, 0), (-1, tgtR, 2)):
            ang = sgn * PHI + th[i]; rim = c + x * (R * math.sin(ang)) + u * (R * math.cos(ang)); arr[i] = rim - (HD[i][k] - HD[i][k + 1])
    P = mocap.target_fk(res.T, res.M, res.hips)
    res.M = mocap.arm_ik(res.T, res.M, res.hips, 'Left', tgtL, P); P = mocap.target_fk(res.T, res.M, res.hips); res.M = mocap.arm_ik(res.T, res.M, res.hips, 'Right', tgtR, P)
    res = grip(res, f0, 'drive_seated_grip'); err = 0
    for i in range(0, nF, 6):
        h = hands(fr[i])
        for q in (h[0], h[2]): err = max(err, abs(((q - c) - n * (q - c).dot(n)).length - R), abs((q - c).dot(n)))
    print(f'WHEEL tilt {best[0]} deg, R {best[1]}, steering {math.degrees(th.max() - th.min()):.1f} deg, max palm-to-rim error after IK {err * 100:.1f} cm')
    lamp = area((.35, -2.25, 2.2), (.47, -1.4, 2.0), .5, 26, (1, .96, .9)); lamp.visible_camera = False; lamp.visible_glossy = False       # daylight coming in through the windshield
    rep = mocap.check(arm, res, obstacles=[cush, back, w, dash], verbose=False); print('CHECK drive'); mocap.print_report(rep)
    # everything rides on one rig; +90 deg so the truck drives towards +X with the ocean on its right
    rig = bpy.data.objects.new('truck_rig', None); S.collection.objects.link(rig)
    keep_parent([truck, top_of(arm), cush, back, ped, dash, liner, piv, lamp], rig)
    rig.rotation_euler = (0, 0, math.pi / 2)
    for f in (150, 330): rig.location = (TX(f), ROAD - 2, .01); rig.keyframe_insert('location', frame=f)
    linear(rig)
    # wheels turn (clearly slower than the true rate so the lugs do not strobe at 30 fps)
    for o in spin: 
        for f in (150, 330): o.rotation_euler = (math.radians(23) * (f - 150), 0, 0); o.keyframe_insert('rotation_euler', frame=f)
        linear(o)
    # camera 1 rides a carrier that moves with the truck; keys are truck-relative (world axes)
    car = bpy.data.objects.new('cam_carrier', None); S.collection.objects.link(car)
    for f in (150, 330): car.location = (TX(f), ROAD - 2, 0); car.keyframe_insert('location', frame=f)
    linear(car)
    cam = camera((0, 0, 0), (0, -1, 0), 30, name='cam_truck'); cam.rotation_euler = (0, 0, 0); tgt = bpy.data.objects.new('tgt_truck', None); S.collection.objects.link(tgt)
    cam.parent = car; tgt.parent = car
    def rel(f, p): return (p[0] - TX(f), p[1] - (ROAD - 2), p[2])
    S.frame_set(240); bpy.context.view_layer.update(); hd = arm.matrix_world @ canon(arm, 'Head').head; hx, hy, hz = hd.x - TX(240), hd.y - (ROAD - 2), hd.z + .07
    keys = [
        (138, rel(138, (40, 175, 115)), rel(138, (0, -110, 0))),          # same keys as scene_sky up to here: the move carries straight over the scene change
        (170, rel(170, (22, 60, 78)), rel(170, (0, ROAD, 0))),
        (186, (4.0, 13.0, 3.2), (.3, 0, 1.5)),                             # 3a arrive beside the truck                    FOCUS the truck
        (206, (8.0, 9.0, 2.5), (1.0, .2, 1.8)),                            # 3b side tracking, drifting ahead of it
        (224, (8.4, 1.9, 2.3), (hx, hy, hz - .1)),                         # 3c wrap-around to the front of the cab
        (252, (hx + 2.75, hy + .32, hz + .06), (hx, hy, hz - .05)),        # 3d push at the windshield                     FOCUS Larry at the wheel
        (266, (hx + 2.45, hy + .25, hz + .05), (hx, hy, hz - .05)),
    ]
    anim.key_cam(cam, tgt, keys, lens_keys=[(148, 28), (186, 35), (206, 35), (224, 40), (252, 52)])
    return cam

# ---------------------------------------------------------------- shot 6: dream-Larry flying over the clouds
def dream_shot(S):
    cl = sets.cloud_layer(z=DR.z - 520); cl.visible_shadow = False       # only exists for the dream: hidden while the truck is on screen
    cl.hide_render = True; cl.keyframe_insert('hide_render', frame=CUT5); cl.hide_render = False; cl.keyframe_insert('hide_render', frame=CUT5 + 1)
    at = (DR.x, DR.y, DR.z); r, arm, ms = chars.make_larry(at, name='LarryDream')
    seq = mocap.Sequence(fps=30); a_, b_ = map(float, os.environ.get('LC_DREAM', '0.1,1.6').split(',')); seq.add('balance_arms_out', start=a_, end=b_)        # arms stretched out ahead of him, legs trailing
    f0 = 276; res = mocap.apply(arm, seq, start_frame=f0, at=(DR.x, DR.y), heading=0, floor_z=DR.z)
    rep = mocap.check(arm, res, verbose=False); print('CHECK dream (he flies: floor items do not apply)'); mocap.print_report(rep)
    S.frame_set(292); bpy.context.view_layer.update(); hp = arm.matrix_world @ canon(arm, 'Hips').head
    rig = bpy.data.objects.new('dream_rig', None); S.collection.objects.link(rig); rig.location = hp; keep_parent([top_of(arm)], rig)
    V = 13.0                                                             # m/s, towards -Y
    def pos(f): return Vector((hp.x, hp.y - V * (f - 292) / FPS, hp.z))
    for f in range(272, 324, 4):                                         # the whole body is tilted to horizontal and banks gently
        t = (f - 276) / FPS; rig.location = pos(f) + Vector((0, 0, .25 * math.sin(t * 2.2))); rig.rotation_euler = (math.radians(77 + 3 * math.sin(t * 2.2 + 1)), math.radians(7) * math.sin(t * 1.7), 0)
        rig.keyframe_insert('location', frame=f); rig.keyframe_insert('rotation_euler', frame=f)
    car = bpy.data.objects.new('dream_carrier', None); S.collection.objects.link(car)
    for f in (272, 324): car.location = pos(f); car.keyframe_insert('location', frame=f)
    linear(car)
    cam = camera((0, 0, 0), (0, -1, 0), 30, name='cam_dream'); cam.rotation_euler = (0, 0, 0); tgt = bpy.data.objects.new('tgt_dream', None); S.collection.objects.link(tgt); cam.parent = car; tgt.parent = car
    keys = [(276, (1.3, -2.9, .40), (0, -.45, .05)),                      # 6 front three-quarter on his face and outstretched arms   FOCUS dream-Larry flying
            (296, (2.6, -1.5, .75), (0, -.25, 0)),                       #   wrap-around towards his side, clouds sliding by below
            (322, (3.3, 1.1, 1.2), (0, -.2, 0))]
    anim.key_cam(cam, tgt, keys, lens_keys=[(276, 28), (322, 33)])
    whiteout(cam, [(CUT6 - 1, 1.0), (CUT6, .55), (CUT6 + 1, .25), (CUT6 + 3, 0.0)], 'haze_dream')
    return cam, arm

def dream_still(S, cam):
    """one picture of the dream (rendered once, cached) - it is what the bubble shows before the camera goes in"""
    path = WORK + '/truck/dream_still.png'
    if not os.path.exists(path):
        os.makedirs(WORK + '/truck', exist_ok=True); S.camera = cam; S.frame_set(300); setup_render(400, 400, 40); render(path)
    return path

# ---------------------------------------------------------------- shot 5: the couch and the dream bubble
def bubble_mat(name):
    m = new_mat(name, (.86, .93, 1.0), rough=.04, spec=1.0); nt = m.node_tree; b = bsdf(m)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .3; mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = .04; mr.inputs['To Max'].default_value = .85; nt.links.new(lw.outputs['Facing'], mr.inputs['Value']); nt.links.new(mr.outputs[0], b.inputs['Alpha'])
    b.inputs['Emission Color'].default_value = (.8, .9, 1, 1); b.inputs['Emission Strength'].default_value = .18; return m

def bubble(name, r, loc, mat, f_pop):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24, location=loc); o = bpy.context.object; o.name = name; assign(o, mat); o.visible_shadow = False
    for p in o.data.polygons: p.use_smooth = True
    for f, k in ((f_pop - 1, .001), (f_pop + 5, 1.1), (f_pop + 8, .97), (f_pop + 11, 1.0), (f_pop + 60, 1.04)):          # pops out with a little overshoot, then keeps swelling slowly
        o.scale = (k, k, k); o.keyframe_insert('scale', frame=f)
    return o

def room_shot(S, dream_img):
    room = sets.living_room(); bpy.context.view_layer.update()
    couch = [o for o in meshes(room) if o.data.materials and o.data.materials[0].name in ('lambert9SG', 'lambert19SG')]
    SEAT_TOP, SX, SY = .57, 1.45, 1.60                                   # measured on the model: seat height, free spot between the two pillows
    r, arm, ms = chars.make_larry((RO.x, RO.y, RO.z), name='LarryCouch'); f0 = 244; nF = 48
    def sit(at):
        seq = mocap.Sequence(fps=30); seq.add('typing_laptop', start=3.3, end=4.9, speed=.6)       # relaxed, hands resting in his lap
        return anim.seated_mix(arm, seq, nF, start_frame=f0, at=at, lean=.5, name='couch_seated')
    res = sit((RO.x, RO.y, RO.z)); bz, H = butt_z(arm, 262); s = (bz - RO.z + .004) / SEAT_TOP; print(f'ROOM seat {SEAT_TOP} m, butt {bz - RO.z:.3f} m -> room scale {s:.3f}')
    room.scale = (s, s, s); room.location = RO; bpy.context.view_layer.update()        # the room is scaled a few % so the real couch seat meets him
    at = (RO.x + SX * s, RO.y + SY * s, RO.z); top_of(arm).location = top_of(arm).location + Vector((SX * s, SY * s, 0)); bpy.context.view_layer.update(); res = sit(at)
    M2 = mocap.fix_arms(res.T, res.M, res.hips, mocap.capsule_radii(res.T)); M2 = M2[0] if isinstance(M2, tuple) else M2     # forearms rest against the belly, not in it
    res.M = M2; old = res.action; res.action = mocap.write_action(res.T, res.M, res.hips, f0, 'couch_seated_fix'); bpy.data.actions.remove(old)
    rep = mocap.check(arm, res, obstacles=couch, verbose=False); print('CHECK couch (the "inside" lines treat the hollow couch as a solid block; exact triangle test below)'); mocap.print_report(rep)
    S.frame_set(262); print('ROOM exact body x couch triangle overlaps at f262:', sets.intersections(mocap.body_meshes(arm), couch))
    # closed shell around the model (it has only two walls and no ceiling): plain painted walls + ceiling just outside its bounds
    lo, hi = wbounds(meshes(room)); wall = new_mat('room_wall', (.66, .58, .44), rough=.9); ceil = new_mat('room_ceiling', (.8, .78, .72), rough=.95); e = .02; HZ = 2.6
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; sx, sy = hi[0] - lo[0] + 2 * e, hi[1] - lo[1] + 2 * e; yn = RO.y + 2.25 * s    # painted wall right behind the couch, full height
    for nm, loc, rot, size in (('ceil', (cx, cy, lo[2] + HZ), (0, 0, 0), (sx, sy)), ('wall_n', (cx, yn, lo[2] + HZ / 2), (math.pi / 2, 0, 0), (sx, HZ)),
                               ('wall_s', (cx, lo[1] - e, lo[2] + HZ / 2), (math.pi / 2, 0, 0), (sx, HZ)), ('wall_e', (hi[0] + e, cy, lo[2] + HZ / 2), (math.pi / 2, 0, math.pi / 2), (sy, HZ)),
                               ('wall_w', (lo[0] - e, cy, lo[2] + HZ / 2), (math.pi / 2, 0, math.pi / 2), (sy, HZ))):
        p = sets.plane('room_' + nm, size, (0, 0, 0), ceil if nm == 'ceil' else wall); p.location = loc; p.rotation_euler = rot
    area((at[0] - .3, at[1] - 1.6, lo[2] + HZ - .5), (at[0] - .3, at[1] - 1.4, 0), 1.8, 150, (1, .9, .74))    # warm room light
    area((at[0] - 1.2, at[1] - 2.6, RO.z + 1.7), (at[0], at[1], RO.z + 1.1), 1.0, 70, (1, .93, .82))        # soft fill from the TV side
    # dream bubble: three small bubbles trail up from his head to the big one (code-built), the big one shows the dream
    S.frame_set(262); bpy.context.view_layer.update(); hb = canon(arm, 'Head'); hd = arm.matrix_world @ hb.tail
    B = hd + Vector((-.50, -.22, .52)); RB = .33; bm = bubble_mat('dream_bubble'); a0 = hd + Vector((-.06, -.05, .10))
    for i, (t, rr) in enumerate(((.16, .035), (.38, .055), (.62, .08))):
        bubble(f'bubble_s{i}', rr, a0 + (B - a0) * t + Vector((0, 0, -.05 * (1 - t))), bm, CUT5 + 1 + 3 * i)
    big = bubble('bubble_big', RB, B, bm, CUT5 + 9)                       # fully out by f271 ("dream" 8.96 s)
    dm = new_mat('dream_picture', (0, 0, 0), rough=1); nt = dm.node_tree; b = bsdf(dm); tc = nt.nodes.new('ShaderNodeTexCoord')
    if dream_img:
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(dream_img, check_existing=True); nt.links.new(tc.outputs['UV'], ti.inputs[0]); nt.links.new(ti.outputs[0], b.inputs['Emission Color'])
    else: b.inputs['Emission Color'].default_value = (.3, .5, .9, 1)
    b.inputs['Emission Strength'].default_value = 1.0
    vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'DISTANCE'; vm.inputs[1].default_value = (.5, .5, 0); nt.links.new(tc.outputs['UV'], vm.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .40; mr.inputs['From Max'].default_value = .5; mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0
    nt.links.new(vm.outputs['Value'], mr.inputs['Value']); nt.links.new(mr.outputs[0], b.inputs['Alpha'])
    disc = sets.plane('dream_disc', (2 * RB * .98, 2 * RB * .98), (0, 0, 0), dm); disc.parent = big; disc.location = (0, .02, 0); disc.rotation_euler = (math.pi / 2, 0, 0); disc.visible_shadow = False
    cam = camera((0, 0, 0), (0, 1, 0), 30, name='cam_room'); cam.rotation_euler = (0, 0, 0); tgt = bpy.data.objects.new('tgt_room', None); S.collection.objects.link(tgt)
    keys = [(244, (hd.x + .62, hd.y - 2.45, hd.z - .36), (hd.x, hd.y, hd.z - .12)),
            (CUT5, (hd.x + .50, hd.y - 2.25, hd.z - .28), (hd.x - .03, hd.y, hd.z - .05)),          # 5a low on Larry leaning back on the couch
            (271, (B.x + .30, B.y - 1.75, B.z - .22), (B.x * .8 + hd.x * .2, B.y, B.z * .8 + hd.z * .2)),   #    rise to the bubble growing above him      FOCUS the dream bubble
            (CUT6 - 1, (B.x, B.y - .36, B.z), (B.x, B.y + 1.0, B.z)),                                #  5b dive into the bubble
            (CUT6 + 4, (B.x, B.y - .22, B.z), (B.x, B.y + 1.0, B.z))]
    anim.key_cam(cam, tgt, keys, lens_keys=[(244, 32), (271, 30), (CUT6 - 1, 28)])
    whiteout(cam, [(CUT6 - 5, 0.0), (CUT6 - 3, .35), (CUT6 - 1, 1.0)], 'haze_room')
    return cam

def build():
    clear(); S = bpy.context.scene; S.frame_start, S.frame_end = FRAMES; names = {}
    for h in list(bpy.app.handlers.frame_change_pre):
        if getattr(h, '__name__', '') == 'lc_truck_cam': bpy.app.handlers.frame_change_pre.remove(h)
    if QUICK in ('', 'truck'): environment(S); names['truck'] = truck_shot(S).name
    elif QUICK: sets.hdri(strength=1.1, rot=1.0)
    img = None
    if QUICK in ('', 'dream', 'room'):
        dc, da = dream_shot(S); names['dream'] = dc.name; img = dream_still(S, dc)
    if QUICK in ('', 'room'): names['room'] = room_shot(S, img).name
    def lc_truck_cam(scene, *a):                                # three cameras, switched at the two cuts
        f = scene.frame_current; n = names.get('truck') if f < CUT5 else names.get('room') if f < CUT6 else names.get('dream')
        n = n or next(iter(names.values()))
        if n in bpy.data.objects: scene.camera = bpy.data.objects[n]
    bpy.app.handlers.frame_change_pre.append(lc_truck_cam)
    S.frame_start, S.frame_end = FRAMES; S.render.fps = FPS      # importers (FBX/glTF/USD) overwrite the frame range - set it last
    return S

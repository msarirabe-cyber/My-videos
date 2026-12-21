"""Bokito video - segment B, 14.3-31.2 s (beats 3-4): the album, then the road.
Two parts, each its own scene build (different sets / worlds), joined in the editor by a 6-frame match-dissolve:
  album  frames 430-777  (14.3-25.87 s)   album opens by itself, pages flip, hearts rise, last photo fills the frame
  road   frames 772-937  (25.7-31.2 s)    top-down over the truck + crate, then turn round to Yvonne through her windshield
Dissolve album -> road over frames 772-777 (album photo 6 fills the frame, road starts top-down over the crate).

usage (Blender as a module, /root/bvenv/bin/python):
  seg_B.py -- stills [names,...]          key-moment stills (1920x1080, Cycles 64, denoise) -> stills/ + wip/
  seg_B.py -- frames <f0> <f1> <outdir>   render frames (skip existing)
  seg_B.py -- scan                        checks: Yvonne (floor/self/feet), body vs car, camera never inside a mesh,
                                          heart / page clearances; prints the table
Voice word times: /mnt/project-files/bokito_video/voice_final_words.json. Video frame = 1 + round(t * 30)."""
import bpy, sys, os, math, time, shutil
import numpy as np
from mathutils import Vector, Matrix, Quaternion

REPO = '/home/user/My-videos/'
SCR = REPO + 'bokito_video/scripts/'
sys.path[:0] = [SCR, SCR + 'sets', REPO + 'bokito_video/facecap', REPO + 'mocap']
PF = '/mnt/project-files/bokito_video/'
STILLS, WIP = PF + 'stills/', PF + 'wip/'
FPS = 30


def F(t): return 1 + int(round(t * FPS))


ALBUM_F = (442, 759)                   # takes B1-B4 at home (TAKES.md, Dec 21: Zack D takes, cut between takes)
ROAD_F = (760, 942)                    # takes B5-B6 on the road
TAKES_B = [('B1', 442, 504), ('B2', 505, 546), ('B3', 547, 672), ('B4', 673, 759), ('B5', 760, 885), ('B6', 886, 942)]
HIP_FWD, LEAN, FOOT_FWD = float(os.environ.get('HIP_FWD', 0.03)), float(os.environ.get('LEAN', 14)), float(os.environ.get('FOOT_FWD', 0.55))
BENCH_FWD, BENCH_DOWN = float(os.environ.get('BENCH_FWD', 0.14)), float(os.environ.get('BENCH_DOWN', 0.13))
PHOTO_W = 0.265
HQ = False
SPEED = 22.0                           # m/s (~80 km/h)

# ------------------------------------------------------------------ camera
def _ease(u, kind):
    if kind == 'lin': return u
    if kind == 'eo': return 1 - (1 - u) ** 3
    if kind == 'ei': return u ** 3
    return u * u * (3 - 2 * u)


def cam_sample(keys, t):
    if t <= keys[0][0]: k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t < b[0]:                        # half-open: on a cut's own frame the new take's key wins
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); kind = b[4] if len(b) > 4 else 'eio'
            if kind == 'cut':                       # a take cut: hold the previous take's last key, jump on the cut frame
                k = b if u >= 1.0 - 1e-9 else a; return Vector(k[1]), Vector(k[2]), k[3]
            e = _ease(u, kind)
            return Vector(a[1]).lerp(Vector(b[1]), e), Vector(a[2]).lerp(Vector(b[2]), e), a[3] + (b[3] - a[3]) * e
    k = keys[-1]; return Vector(k[1]), Vector(k[2]), k[3]


def cam_build(keys, f0, f1, frame_of=None, name='CamB'):
    """keys in a frame that may move: frame_of(t) -> Matrix (world from key space); identity if None"""
    cd = bpy.data.cameras.new(name); cd.sensor_width = 36.0; cd.clip_start = 0.01; cd.clip_end = 4000
    cam = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(cam)
    cam.rotation_mode = 'QUATERNION'
    for f in range(f0, f1 + 1):
        t = (f - 1) / FPS
        loc, tgt, lens = cam_sample(keys, t)
        if frame_of:
            Mw = frame_of(t); loc = Mw @ loc; tgt = Mw @ tgt
        d = tgt - loc
        w = min(1.0, max(0.0, (abs(d.normalized().z) - 0.75) / 0.2)); w = w * w * (3 - 2 * w)
        up = (Vector((0, 0, 1)) * (1 - w) + Vector((0, 1, 0)) * w).normalized()     # smooth: no roll jump on steep views
        z = -d.normalized(); x = up.cross(z).normalized(); y = z.cross(x)
        q = Matrix((x, y, z)).transposed().to_quaternion()
        if f > f0 and cam.rotation_quaternion.dot(q) < 0: q.negate()
        cam.location = loc; cam.rotation_quaternion = q; cd.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cd.keyframe_insert('lens', frame=f)
    for fc in list(cam.animation_data.action.fcurves) + list(cd.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    bpy.context.scene.camera = cam
    return cam


def _render_setup(sc, spp=64):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False; sc.render.fps = FPS
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'


def _plane_center(o, frame):
    sc = bpy.context.scene; sc.frame_set(frame); dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    c = sum((oe.matrix_world @ v.co for v in me.vertices), Vector()) / len(me.vertices)
    oe.to_mesh_clear(); return c


# ------------------------------------------------------------------ part 1: album
def build_album():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    import album, effects
    # Solo (Dec 20): photos fill much more of each page -> prints 26.5 x 17.7 cm on the 30 x 23.5 cm pages (88% of the width)
    album.PW, album.PH = PHOTO_W, PHOTO_W / 1.5
    A = album.build((0, 0, 0.75)); album.look(sc); _render_setup(sc)
    sc.frame_start, sc.frame_end = ALBUM_F
    # timing (voice): album opens by itself 14.7; "photos" 15.64 -> photo 1 (baby); leaf 1 flips -> spread 2 at
    # "videos" 17.2; "tiny baby" 19.42 -> photo 3; leaf 2 flips -> spread 3; "huge silverback" 20.7-22.0 -> photo 6;
    # "as the gorilla grew" 22.4-23.6 -> photos 5 + 6 side by side; "her love" 24.43 -> hearts rise off photo 6;
    # 24.9-25.85 dive into photo 6 until it fills the frame (match-dissolve to the road).
    album.open_cover(F(14.7), F(15.55))
    album.flip_page(1, F(16.45), F(17.25))
    album.flip_page(2, F(19.95), F(20.8))
    pl = A['page_photo_planes']
    c1 = _plane_center(pl[0], F(16.2)); c3 = _plane_center(pl[2], F(18.5)); c5 = _plane_center(pl[4], F(22.5))
    c6 = _plane_center(pl[5], F(22.5)); cc = A['album_center_closed']; co = A['album_center']
    spread = (c5 + c6) / 2
    # hearts rise off photo 6, drifting away from the camera (+Y) so none crosses the lens on the dive
    hs = effects.heart_stream(c6 + Vector((0.0, 0.0, 0.012)), c6 + Vector((0.0, 0.05, 0.30)), F(23.9), F(24.4),
                              n=4, size=0.042, gap_frames=5, stop_short=0.08, seed=5)
    for i, h in enumerate(hs):       # face the camera (front = -Y), not edge-on; a gentle in-plane sway only
        for fc in list(h.animation_data.action.fcurves):
            if fc.data_path == 'rotation_euler': h.animation_data.action.fcurves.remove(fc)
        f0 = F(23.9) + 5 * i
        for k, a in enumerate((0, 7, 0, -7, 0)):
            h.rotation_euler = (math.radians(8), math.radians(a + (i % 2) * 3), 0.0); h.keyframe_insert('rotation_euler', frame=f0 + 11 * k)
    keys = [
        (14.18, cc + Vector((0.035, -0.112, 0.61)), cc + Vector((0.0, 0.0, 0.0)), 40),                # (dissolve frames: already creeping)
        (14.30, cc + Vector((0.03, -0.11, 0.60)), cc + Vector((0.0, 0.0, 0.0)), 40, 'lin'),           # top-down over the closed album
        (15.00, cc + Vector((0.0, -0.10, 0.54)), cc + Vector((-0.04, 0.0, 0.0)), 40),                 # creep down as it starts to open
        (16.10, c1 + Vector((0.0, -0.06, 0.34)), c1, 40, 'eo'),                                       # "photos": push in on photo 1
        (16.42, c1 + Vector((0.008, -0.056, 0.325)), c1, 40),                                         # creep
        (17.40, co + Vector((0.0, -0.15, 0.62)), co + Vector((0.0, 0.0, 0.0)), 40),                   # rise: the page turns, spread 2 ("videos")
        (18.10, co + Vector((-0.03, -0.145, 0.58)), co + Vector((-0.02, 0.0, 0.0)), 40),              # creep
        (19.45, c3 + Vector((0.035, -0.09, 0.30)), c3, 40),                                           # drift down onto photo 3 ("tiny baby")
        (19.90, c3 + Vector((0.03, -0.087, 0.29)), c3, 40),                                           # creep
        (20.45, co + Vector((-0.06, -0.20, 0.52)), co + Vector((-0.02, 0.0, 0.0)), 40),               # up and over while leaf 2 turns
        (21.30, c6 + Vector((0.0, -0.10, 0.34)), c6, 40),                                             # down onto photo 6 ("huge silverback")
        (22.30, c6 + Vector((-0.012, -0.092, 0.315)), c6, 40),                                        # creep
        (23.55, spread + Vector((0.0, -0.33, 0.52)), spread + Vector((0.0, 0.03, 0.0)), 30),         # pull back low: photos 5 + 6 ("the gorilla grew")
        (24.55, c6 + Vector((-0.05, -0.34, 0.30)), c6 + Vector((0.0, 0.02, 0.05)), 34),               # slide + tilt up with the hearts ("her love")
        (25.85, c6 + Vector((0.0, -0.004, 0.185)), c6 + Vector((0.0, 0.0, 0.0)), 40),                 # dive: photo 6 fills the frame
    ]
    cam = cam_build(keys, *ALBUM_F)
    return dict(sc=sc, A=A, cam=cam, hearts=hs, photo_centers=dict(c1=c1, c3=c3, c5=c5, c6=c6))


# ------------------------------------------------------------------ part 1 (v2, Dec 21): at home - takes B1-B4
LR = REPO + 'assets/buildings/living_room/Living_Room.usdz'
TV = REPO + 'assets/props/retro_tv/Retro_TV.usdz'
TV_FRAMES = PF + 'seg_b/tv_video/'
LR_HIDE = ('Object_3', 'Object_24', 'Object_17', 'Object_26', 'Object_27', 'Object_28', 'Object_29')  # flat TV + its box, posters / wall art (text, real faces, logos)


def _bbox_w(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[k] for p in pts) for k in range(3)]), Vector([max(p[k] for p in pts) for k in range(3)])


def _import(path):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def living_room():
    """'Living Room' by Carlos Miguel Vieira Maciel (CC BY 4.0) at 1:100, turned 180 deg about the coffee table so the
    sofa is on -Y (she reads the album the right way up from there) and the TV stand on +Y. The modern flat TV, its box
    and the posters/wall art are hidden (text, real faces, logos); an old CRT ('Retro TV' by Alana G, CC BY 4.0) stands
    on the TV stand instead (1996-2005), its brand text removed, playing the home video of baby Bokito."""
    objs = _import(LR)
    piv = bpy.data.objects.new('lr_root', None); bpy.context.scene.collection.objects.link(piv)
    for o in objs:
        if o.parent is None: o.parent = piv
    piv.scale = (0.01, 0.01, 0.01); bpy.context.view_layer.update()
    by = {o.name: o for o in objs}
    for n in LR_HIDE:
        if n in by: by[n].hide_render = True; by[n].hide_viewport = True
    tmn, tmx = _bbox_w([by['Object_12']]); tc = (tmn + tmx) / 2
    piv.location = Vector((-tc.x, -tc.y, 0.0)); bpy.context.view_layer.update()        # coffee table centre at x=y=0
    piv.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ piv.matrix_world; bpy.context.view_layer.update()
    table = by['Object_12']; tmn, tmx = _bbox_w([table])
    sofa = [by['Object_7'], by['Object_30']]; smn, smx = _bbox_w(sofa)
    stand = by['Object_16']; dmn, dmx = _bbox_w([stand])
    # nothing modern on the stand's shelves (games console, speaker box): 1996-2005
    for o in objs:
        if o is stand or o.type != 'MESH' or o.hide_render: continue
        mn, mx = _bbox_w([o]); cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
        if dmn.x < cx < dmx.x and dmn.y < cy < dmx.y and mx.z < dmx.z + 0.01 and (mx - mn).length < 1.2:
            o.hide_render = True; o.hide_viewport = True; print('LR hid on the stand:', o.name, flush=True)
    # the CRT on the stand, screen toward the sofa (-Y)
    tv = _import(TV)
    for o in [o for o in tv if o.name.startswith('Text_brand')]:      # brand lettering: no text on screen
        tv.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    tr = bpy.data.objects.new('crt_root', None); bpy.context.scene.collection.objects.link(tr)
    for o in tv:
        if o.parent is None: o.parent = tr
    tr.scale = (0.0029, 0.0029, 0.0029); tr.rotation_euler = (0, 0, math.radians(90)); bpy.context.view_layer.update()
    body = [o for o in tv if o.type == 'MESH' and o.name.startswith(('Cube_tv_base', 'Cylinder_01'))]   # cabinet + its feet
    bmn, bmx = _bbox_w(body)
    tr.location = Vector(((dmn.x + dmx.x) / 2 - (bmn.x + bmx.x) / 2, (dmn.y + dmx.y) / 2 - (bmn.y + bmx.y) / 2, dmx.z - bmn.z + 0.002))
    bpy.context.view_layer.update()
    screen = next(o for o in tv if o.name.startswith('Cube_001_screen'))
    _screen_video(screen)
    smin, smax = _bbox_w([screen])
    return dict(table=table, table_top=tmx.z, table_c=(tmn + tmx) / 2, sofa=sofa, sofa_min=smn, sofa_max=smx,
                tv=tv, screen=screen, screen_c=(smin + smax) / 2, objs=objs)


def _screen_video(screen):
    """the CRT screen plays the home-video frames (image sequence) as an emissive picture, mapped flat across the
    screen from the viewer's side (object coords -> u, v), with a soft dark edge like a tube"""
    import glob
    frames = sorted(glob.glob(TV_FRAMES + '*.png'))
    m = bpy.data.materials.new('crt_video'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    me = screen.data; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    y0, y1 = min(ys), max(ys); z0, z1 = min(zs), max(zs)
    y0 = y0 + 0.02 * (y1 - y0)                                    # the glass part (controls are a separate mesh)
    def lin(src, a, b, flip=False):
        n1 = nt.nodes.new('ShaderNodeMapRange'); n1.inputs['From Min'].default_value = a if not flip else b
        n1.inputs['From Max'].default_value = b if not flip else a; nt.links.new(src, n1.inputs['Value']); return n1.outputs[0]
    u = lin(sep.outputs['Y'], y0, y1, flip=True); v = lin(sep.outputs['Z'], z0, z1)
    cmb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(u, cmb.inputs[0]); nt.links.new(v, cmb.inputs[1])
    im = nt.nodes.new('ShaderNodeTexImage')
    if frames:
        img = bpy.data.images.load(frames[0]); img.source = 'SEQUENCE'; im.image = img
        im.image_user.frame_duration = len(frames); im.image_user.frame_start = TAKES_B[1][1] - 2; im.image_user.use_auto_refresh = True
    im.extension = 'EXTEND'; nt.links.new(cmb.outputs[0], im.inputs['Vector'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; nt.links.new(im.outputs['Color'], em.inputs['Color'])
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.08
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.06            # a faint glass sheen only
    nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    me.materials.clear(); me.materials.append(m)


def _rot_sub_frames(T, M, name, axis, angs):
    """rotate bone `name` and its children by a per-frame angle (radians) about a world axis"""
    import mocap
    sub = [i for i in T.order if i == T.map[name] or T.map[name] in _anc(T, i)]
    M = M.copy()
    for f in range(len(M)):
        if abs(angs[f]) < 1e-6: continue
        R = mocap.rot_axis(np.asarray(axis, float), angs[f])
        M[f][sub] = np.einsum('ij,bjk->bik', R, M[f][sub])
    return M


def _anc(T, i):
    out = []; p = T.parent[i]
    while p >= 0: out.append(p); p = T.parent[p]
    return out


def seat_on_sofa(c, H):
    """Yvonne on the sofa, leaning a little toward the album on the coffee table, hands resting on her thighs.
    Body: seated start of the real clip get_up_from_chair (slowed, held); hips onto the cushion, feet onto the rug by
    leg IK; head down to the album, up to the TV in B2 (eyes lead: head turns over 0.3 s); breathing from the clip."""
    import mocap, bk_poses
    arm = c['arm']; sc = bpy.context.scene
    n_fr = ALBUM_F[1] - ALBUM_F[0] + 1
    seq = mocap.Sequence(); seq.add('get_up_from_chair', 0.1, 0.9, blend=0.3, speed=0.25, hold=max(0.0, n_fr / FPS - 3.2))
    res = mocap.apply(arm, seq, ALBUM_F[0], at=(0, 0), heading=0.0, floor_z=0.0, plant_feet=False, fix_arm_collisions=False)
    T, M0, hips0 = res.T, res.M.copy(), res.hips.copy()
    Rz = mocap.rot_axis(np.array([0, 0, 1.0]), math.pi)                       # face +Y (toward the table and TV)
    M0 = np.einsum('ij,fbjk->fbik', Rz, M0); hips0 = hips0 @ Rz.T
    sx = -0.35                                                                 # her place on the sofa, left of centre
    dg = bpy.context.evaluated_depsgraph_get()
    hit = sc.ray_cast(dg, Vector((sx, H['sofa_max'].y - 0.30, 1.5)), Vector((0, 0, -1)))     # near the front of the seat (leaning to the table)
    seat = hit[1]; print('SOFA seat', tuple(round(v, 3) for v in seat), hit[4].name, flush=True)
    floor = sc.ray_cast(dg, Vector((sx, seat.y + 0.55, 0.6)), Vector((0, 0, -1)))[1].z
    nF = len(M0); t = np.arange(nF) / FPS + (ALBUM_F[0] - 1) / FPS
    # head: down to the album (-18 deg) except while she watches the TV in B2 (16.8-18.2)
    w_tv = np.clip(np.minimum((t - 16.75) / 0.3, (18.3 - t) / 0.3), 0, 1); w_tv = w_tv * w_tv * (3 - 2 * w_tv)
    pitch = np.radians(-18.0) * (1 - w_tv) + np.radians(2.0) * w_tv
    hip_dz, foot_dz = 0.0, 0.0
    for attempt in range(4):
        M, hips = M0.copy(), hips0.copy(); P = mocap.target_fk(T, M, hips)
        hips = hips + (np.array([sx, seat.y, seat.z + 0.105 + hip_dz]) - P[:, T.map['Hips']].mean(0))
        M = bk_poses._rot_sub(T, M, 'Spine', np.array([1.0, 0, 0]), math.radians(-22))
        nb = 'Neck' if T.j('Neck') is not None else 'Head'
        ihd = T.map['Head']; fw = np.einsum('fij,j->fi', M[:, ihd] @ T.R[ihd].T, np.array([0, -1.0, 0]))
        yaw = float(np.clip(np.degrees(np.arctan2(fw[:, 0], fw[:, 1])).mean(), -40, 40))
        M = bk_poses._rot_sub(T, M, nb, np.array([0, 0, 1.0]), math.radians(yaw))      # face the table / TV
        M = _rot_sub_frames(T, M, nb, np.array([1.0, 0, 0]), pitch)
        P = mocap.target_fk(T, M, hips)
        for side in ('Left', 'Right'):
            x = P[:, T.map[side + 'Foot'], 0].mean()
            M = mocap.leg_ik(T, M, hips, side, np.tile(np.array([x, seat.y + 0.68, floor + 0.085 + foot_dz]), (nF, 1)), P)
            P = mocap.target_fk(T, M, hips)
        for side in ('Left', 'Right'):                                         # hands resting on her thighs
            kn = P[:, T.map[side + 'Leg']]; hp = P[:, T.map[side + 'UpLeg']]
            tgt = hp + 0.62 * (kn - hp) + np.array([0, 0, 0.085])
            M = mocap.arm_ik(T, M, hips, side, tgt, P); P = mocap.target_fk(T, M, hips)
        res.M, res.hips = M, hips
        mocap.write_action(T, M, hips, ALBUM_F[0], 'yvonne_sofa')
        clear, inside = driver_report(c, dict(car_meshes=H['sofa'] + [H['table']] + [o for o in H['objs'] if o.name in ('Object_4', 'Object_5')]), ALBUM_F[0] + 20)
        dz_h = max(inside.get('hips', 0.0), inside.get('thigh', 0.0)); dz_f = inside.get('foot', 0.0)
        if dz_h < 0.001 and dz_f < 0.001: break
        hip_dz += dz_h + 0.003 if dz_h >= 0.001 else 0.0; foot_dz += dz_f + 0.003 if dz_f >= 0.001 else 0.0
    return res


def cover_title(path=None):
    """Solo (Dec 21, round 6): the album cover reads "I LOVE BOKITO" with hearts. Printed in gold on the green cloth, red
    hearts; drawn here as an image in the cover's own UV (u along the cover's width from the spine, v along its depth)."""
    from PIL import Image, ImageDraw, ImageFont
    path = path or PF + 'seg_b/cover_title.png'
    W, H = 1540, 1225                                          # cover 0.308 x 0.245 m
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    gold = (214, 172, 84, 255); red = (196, 24, 38, 255)
    fnt = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
    x0 = int(W * 0.034 / 0.308) + 40; cx = (x0 + W) // 2         # right of the spine strip
    def heart(xc, yc, r, col):
        pts = [(xc + r * 16 * math.sin(t) ** 3 / 17, yc - r * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17)
               for t in [i * 2 * math.pi / 120 for i in range(120)]]
        d.polygon(pts, fill=col)
    def centred(txt, size, y):
        f = ImageFont.truetype(fnt, size); w = d.textlength(txt, font=f); d.text((cx - w / 2, y), txt, font=f, fill=gold)
    centred('I LOVE', 150, 250)
    centred('BOKITO', 205, 455)
    heart(cx, 860, 120, red)
    for i, xx in enumerate(range(x0 + 70, W - 40, 150)):           # a row of small hearts along the top and bottom
        heart(xx, 120, 34, red if i % 2 == 0 else gold); heart(xx, H - 120, 34, gold if i % 2 == 0 else red)
    im.save(path); return path


def apply_cover_title():
    m = bpy.data.materials.get('album_cover_cloth')
    if not m: return
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(cover_title(), check_existing=True)
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; nt.links.new(uv.outputs[0], tx.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = b.inputs['Base Color'].default_value[:]
    nt.links.new(tx.outputs['Alpha'], mx.inputs['Factor']); nt.links.new(tx.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    rf = nt.nodes.new('ShaderNodeMapRange'); rf.inputs['To Min'].default_value = 0.78; rf.inputs['To Max'].default_value = 0.45
    nt.links.new(tx.outputs['Alpha'], rf.inputs['Value']); nt.links.new(rf.outputs['Result'], b.inputs['Roughness'])


def build_home():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    import album, effects, bk_cast, apply_face
    _render_setup(sc); sc.frame_start, sc.frame_end = ALBUM_F
    H = living_room()
    album.PW, album.PH = PHOTO_W, PHOTO_W / 1.5
    A = album.build((0.0, -0.30, H['table_top'] + 0.0005))                    # on the near side of the table, toward her
    apply_cover_title()                                                       # "I LOVE BOKITO" + hearts (Solo, round 6)
    A['table'].hide_render = True; A['table'].hide_viewport = True            # the album lies on the room's coffee table
    for n in ('album_lamp', 'album_fill'):
        o = bpy.data.objects.get(n)
        if o: o.data.energy *= 0.6
    # semi-matte prints: the 0.22-rough glossy coat mirrored the ceiling light over the whole print from above
    # (milky haze in the top-down takes); a satin print keeps the pictures' blacks
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree.nodes.get('photo') and m.node_tree.nodes.get('Principled BSDF'):
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Roughness'].default_value = 0.55; b.inputs['Coat Weight'].default_value = 0.0
            b.inputs['Specular IOR Level'].default_value = 0.25
    # daylight through the balcony + soft room light (warm lamp)
    w = bpy.data.worlds.new('home_world'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.8, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.45
    sc.world = w
    for nm, loc, e, size in (('home_ceiling', (0.0, -1.0, 2.7), 140, 2.5), ('home_window', (-3.0, -1.5, 1.6), 200, 2.0)):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = e; L.size = size; L.color = (1.0, 0.95, 0.88)
        o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, -1.5, 0.4)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    # album timing (Zack D takes): opens by itself in B1 (14.9-15.6, "photos" 15.64 = baby photo); B3: leaf 1 turns
    # 19.95-20.5, leaf 2 20.55-21.1 -> photo 6 ("huge silverback" 21.26)
    album.open_cover(F(14.9), F(15.6))
    album.flip_page(1, F(19.95), F(20.5))
    album.flip_page(2, F(20.55), F(21.1))
    pl = A['page_photo_planes']
    c1 = _plane_center(pl[0], F(16.0)); c6 = _plane_center(pl[5], F(22.0)); cc = A['album_center_closed']; co = A['album_center']
    # Yvonne
    c = bk_cast.yvonne(); sc.render.fps = FPS
    res = seat_on_sofa(c, H)
    _scipy_shim()
    try:
        apply_face.apply(c, PF + 'facecap_json/20261220_163040.json', ALBUM_F[0], src_t0=0.0, src_t1=(F(23.3) - ALBUM_F[0]) / FPS, neutral=(0, 0.4))
    except Exception as e:
        print('face capture not applied:', e)
    try:                                                   # B4 "so did her love": a warm smile grows over 0.6 s and holds
        c['face'](c['ms'], bk_cast.EXPR['neutral'], frame=F(23.4))
        c['face'](c['ms'], bk_cast.EXPR['small_smile'], frame=F(23.8))
        c['face'](c['ms'], bk_cast.EXPR['warm_smile'], frame=F(24.3))
        c['face'](c['ms'], bk_cast.EXPR['warm_smile'], frame=ALBUM_F[1])
    except Exception as e:
        print('face capture not applied:', e)
    import mocap
    Pq = mocap.target_fk(res.T, res.M, res.hips)
    def head_at(t): return Vector(Pq[min(len(Pq) - 1, F(t) - ALBUM_F[0]), res.T.map['Head']]) + Vector((0, 0.03, 0.07))
    sh = Vector(Pq[F(17.5) - ALBUM_F[0], res.T.map['RightArm']])
    # B4 hearts: lift off the silverback print and float up toward her face (stop 22 cm short of it)
    cam_h = c6 + Vector((0.40, 0.05, 0.40))                                    # B4 camera mid-rise (see keys)
    hs = effects.heart_stream(c6 + Vector((0.0, 0.0, 0.012)), head_at(23.6) + Vector((0, 0, -0.10)), F(22.5), F(23.6),
                              n=5, size=0.06, gap_frames=4, stop_short=0.22, seed=5)
    for i, h in enumerate(hs):
        for fc in list(h.animation_data.action.fcurves):
            if fc.data_path == 'rotation_euler': h.animation_data.action.fcurves.remove(fc)
        h.rotation_euler = (cam_h - (c6 + Vector((0, -0.15, 0.25)))).to_track_quat('-Y', 'Z').to_euler()   # face the camera
    scr = H['screen_c']
    keys = [
        # B1 14.7-16.8 top-down creep over the album: it opens by itself, the baby photo ("photos")
        (14.70, cc + Vector((0.02, -0.06, 0.66)), cc + Vector((0.0, 0.0, 0.0)), 40, 'cut'),
        (16.80, c1 + Vector((0.03, -0.03, 0.44)), c1, 40, 'eio'),
        # B2 16.8-18.2 over her right shoulder at the TV playing the home video ("videos"), push
        (16.80, sh + Vector((0.14, -0.40, 0.12)), scr, 26, 'cut'),     # just behind her right shoulder: shoulder + hair
        (18.20, sh + Vector((0.13, -0.36, 0.12)), scr, 31, 'eio'),     # lower left of frame, the TV ahead; slow push
        # B3 18.2-22.4 top-down glide over the pages: baby photo -> pages turn -> silverback ("huge silverback" 21.26)
        (18.20, c1 + Vector((-0.02, -0.03, 0.46)), c1, 40, 'cut'),
        (21.40, c6 + Vector((0.0, -0.03, 0.42)), c6, 40, 'eio'),
        (22.40, c6 + Vector((0.0, -0.025, 0.36)), c6, 40, 'lin'),
        # B4 22.4-25.3 hearts rise off the silverback photo, rise from the page to her smiling face ("her love" 24.4)
        # (B4 rise keys follow the hearts: added below)
        (24.60, head_at(24.6) + Vector((0.08, 0.95, -0.02)), head_at(24.6) + Vector((0, 0, -0.08)), 40, 'eio'),
        (25.30, head_at(25.3) + Vector((0.07, 0.88, -0.02)), head_at(25.3) + Vector((0, 0, -0.08)), 42, 'lin'),
    ]
    # B4: a crane on her left (-X): low at the silverback print (upright for her, seen 3/4), rising beside the
    # hearts as they float from the print up to her face, ending on her smiling face in 3/4 profile
    hf = lambda t: head_at(t) + Vector((0, 0, -0.06))
    u = (c6 - hf(23.6)); u.z = 0; u.normalize()                 # her face -> the print, flat
    sd = Vector((-u.y, u.x, 0)) if Vector((-u.y, u.x, 0)).x < 0 else Vector((u.y, -u.x, 0))   # her side toward -X (the room)
    M = c6.lerp(hf(23.3), 0.62)
    b4 = [(22.40, c6 + sd * 0.28 - u * 0.15 + Vector((0, 0, 0.14)), c6 + Vector((0.0, 0.0, 0.02)), 34, 'cut'),
          (23.30, M + sd * 1.05 + u * 0.30, M, 28, 'eio')]
    for h in hs: h.rotation_euler = (sd * 1.05 + u * 0.30).to_track_quat('-Y', 'Z').to_euler()   # face the rising camera
    i4 = next(i for i, k in enumerate(keys) if k[0] == 24.60)
    keys[i4:i4 + 2] = b4 + [(24.60, hf(24.6) + u * 0.75 + sd * 0.40, hf(24.6), 40, 'eio'),     # 3/4 front: her smile
                           (25.30, hf(25.3) + u * 0.68 + sd * 0.36, hf(25.3), 42, 'lin')]
    cam = cam_build(keys, *ALBUM_F)
    return dict(sc=sc, A=A, H=H, c=c, res=res, cam=cam, hearts=hs)


# ------------------------------------------------------------------ part 2: road + Yvonne driving
def _desc(T, ib):
    d = {ib}
    for i in T.order:
        if T.parent[i] in d: d.add(i)
    return d


def _grip(T, M, hips, side, curl=(78, 88, 58), thumb=(22, 34, 28)):
    import mocap
    M = M.copy(); sgn = 1 if side == 'Left' else -1      # n = back of the hand; a + rotation about n x d curls toward the palm
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
    if h is None or i1 is None or p1 is None: return M
    for k in (1, 2, 3):
        P = mocap.target_fk(T, M, hips)
        n = sgn * np.cross(P[:, i1] - P[:, h], P[:, p1] - P[:, h]); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        for f in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
            b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None or c is None: continue
            ax = np.cross(n, P[:, c] - P[:, b])
            R = mocap.rot_axis(ax, np.radians((thumb if f == 'Thumb' else curl)[k - 1]))
            for i in _desc(T, b): M[:, i] = R @ M[:, i]
    return M


def _frame_rot(a0, n0, a1, n1):
    """rotation taking orthonormal frame (a0, n0) to (a1, n1) (vectors per frame [F,3])"""
    def basis(a, n):
        a = a / np.linalg.norm(a, axis=-1, keepdims=True)
        n = n - a * (n * a).sum(-1, keepdims=True); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return np.stack([a, n, np.cross(a, n)], axis=-1)
    B0, B1 = basis(a0, n0), basis(a1, n1)
    return B1 @ np.transpose(B0, (0, 2, 1))


def adjust_bench(S, fwd, down):
    """slide the front bench seat forward and down (bench seats adjust) so a 1.68 m driver reaches the wheel with her
    arms and her head clears the roof. Moves only the bench's own loose parts of the Interior mesh (not the wheel/dash).
    Returns the new driver seat point (world)."""
    import road_truck as RT
    car = S['car']; Ci = car.matrix_world.inverted(); Cw = car.matrix_world
    n = 0
    for o in S['car_meshes']:
        if o.type != 'MESH' or not any(m and m.name.startswith('Interior') for m in o.data.materials): continue
        me = o.data; L = Ci @ o.matrix_world; Li = L.inverted()
        for part in RT._loose_parts(me):
            cs = [L @ me.vertices[i].co for i in part]
            mn = Vector([min(v[k] for v in cs) for k in range(3)]); mx = Vector([max(v[k] for v in cs) for k in range(3)])
            if mn.x > -0.8 and mx.x < 0.8 and mn.y > -0.35 and mx.y < 0.58 and mn.z > 0.28 and mx.z < 1.1 and mn.y < 0.42:
                for i, v in zip(part, cs): me.vertices[i].co = Li @ (v + Vector((0, fwd, -down)))
                n += 1
        me.update()
    print('BENCH moved parts:', n, 'fwd', fwd, 'down', down)
    seat = S['driver_seat'] + Cw.to_3x3() @ Vector((0, fwd, -down))
    S['driver_seat'] = seat
    return seat


def fit_wheel(S):
    """the set's steering-wheel centre is biased (it took only the upper rim pieces): refit the rim circle from all rim
    pieces of the Interior mesh (car-local). Returns (centre, normal toward the driver, radius) in car-local space."""
    import road_truck as RT
    car = S['car']; Ci = car.matrix_world.inverted()
    pts = []
    for o in S['car_meshes']:
        if o.type != 'MESH' or not any(m and m.name.startswith('Interior') for m in o.data.materials): continue
        me = o.data
        for part in RT._loose_parts(me):
            cs = [Ci @ (o.matrix_world @ me.vertices[i].co) for i in part]
            c = sum(cs, Vector()) / len(cs)
            ext = Vector([max(v[k] for v in cs) - min(v[k] for v in cs) for k in range(3)])
            if -0.66 < c.x < -0.16 and 0.42 < c.y < 0.72 and 0.6 < c.z < 1.08 and ext.x > 0.3 and len(part) in (32, 36):
                pts += [list(v) for v in cs]
    P = np.array(pts); c = P.mean(0)
    w, v = np.linalg.eigh((P - c).T @ (P - c)); n = v[:, 0]
    if n[1] > 0: n = -n                                  # toward the driver (-Y)
    d = (P - c) - np.outer((P - c) @ n, n); r = np.linalg.norm(d, axis=1).mean()
    print('WHEEL refit: centre', np.round(c, 3), 'normal', np.round(n, 3), 'radius %.3f (set said centre %s r %.3f)' % (
        r, tuple(round(x, 3) for x in Ci @ S['steering_wheel']['center']), S['steering_wheel']['radius']))
    return Vector(c), Vector(n), float(r)


def seat_driver(c, S):
    """Yvonne sitting in the driver's seat, both hands ON the wheel rim at 10 and 2.
    Body: the seated part of the real mocap clip get_up_from_chair (0-1.2 s, slowed: calm breathing-size motion), held;
    torso placed on the cushion against the backrest, feet on the floor by leg IK, wrists by arm IK onto the rim,
    hands turned to wrap the rim and fingers curled round it. Parented to the car root (drives with it)."""
    import mocap
    arm = c['arm']; car = S['car']; sc = bpy.context.scene
    n_fr = ROAD_F[1] - ROAD_F[0] + 1
    seq = mocap.Sequence(); seq.add('get_up_from_chair', 0.1, 0.9, blend=0.3, speed=0.25, hold=max(0.0, n_fr / FPS - 3.2))
    res = mocap.apply(arm, seq, ROAD_F[0], at=(0, 0), heading=0.0, floor_z=0.0, plant_feet=False, fix_arm_collisions=False)
    T, M, hips = res.T, res.M.copy(), res.hips.copy()
    F_ = len(M)
    P = mocap.target_fk(T, M, hips)
    # world frame of the car (static at build time; she is parented afterwards)
    Cw = car.matrix_world.copy(); Ci = Cw.inverted()
    seat_w = S['driver_seat']; seat_l = Ci @ seat_w
    swc, swn, swr = fit_wheel(S)
    # the character was built at the origin facing -Y; the car drives toward +Y. Work in car-local space with her
    # facing +Y: rotate 180 deg about Z.
    Rz = mocap.rot_axis(np.array([0, 0, 1.0]), math.pi)
    M = np.einsum('ij,fbjk->fbik', Rz, M); hips = hips @ Rz.T
    P = mocap.target_fk(T, M, hips)
    M0, hips0 = M.copy(), hips.copy(); hip_dz, foot_dz = 0.0, 0.0; FLOOR_CACHE = {}
    for attempt in range(5):
        M, hips = M0.copy(), hips0.copy(); P = mocap.target_fk(T, M, hips)
        ih = T.map['Hips']
        # put the hips joint over the seat point: buttock surface ~ 9 cm under the hip joint for her size
        off = np.array([seat_l.x, seat_l.y + HIP_FWD, seat_l.z + 0.105 + hip_dz]) - P[:, ih].mean(0)
        hips = hips + off
        # the bench seat is far from the wheel: she sits a little forward on it and leans ~6 deg toward the wheel
        # (an attentive driver following a truck); arms then reach the rim with the elbows slightly bent
        import bk_poses
        side_axis = np.array([1.0, 0, 0])
        M = bk_poses._rot_sub(T, M, 'Spine', side_axis, math.radians(-LEAN))
        # eyes on the road ahead (the truck): the seated clip turns her head to her left; turn the neck back so the face
        # points straight ahead (+Y), per frame (eyes lead -> calm, no snap: the clip is held, so this is a fixed offset)
        ihd = T.map['Head']; fw = np.einsum('fij,j->fi', M[:, ihd] @ T.R[ihd].T, np.array([0, -1.0, 0]))   # M = absolute world rotation
        yaw = float(np.clip(np.degrees(np.arctan2(fw[:, 0], fw[:, 1])).mean(), -40, 40))
        nb = 'Neck' if T.j('Neck') is not None else 'Head'
        M = bk_poses._rot_sub(T, M, nb, np.array([0, 0, 1.0]), math.radians(yaw))
        print('DRIVER head turned back by %.1f deg' % yaw, flush=True)
        P = mocap.target_fk(T, M, hips)
        # feet on the floor in the footwell: ray down in front of the seat
        def ray_l(o, d):
            dg = bpy.context.evaluated_depsgraph_get()
            ok, loc, n, i, ob, mx = sc.ray_cast(dg, Cw @ Vector(o), (Cw.to_3x3() @ Vector(d)).normalized())
            return (Ci @ loc, ob) if ok else (None, None)
        for side in ('Left', 'Right'):
            ia = T.map[side + 'Foot']
            x = P[:, ia, 0].mean()
            y = seat_l.y + FOOT_FWD
            if side not in FLOOR_CACHE:      # cast once, before her body sits in the car (it would hit her own legs)
                hit, ob = ray_l((x, y, seat_l.z + 0.1), (0, 0, -1))
                FLOOR_CACHE[side] = (hit.z if hit is not None else seat_l.z - 0.32); print('FOOTWELL floor', side, FLOOR_CACHE[side], ob.name if ob else None)
            fz = FLOOR_CACHE[side]
            tgt = np.tile(np.array([x, y, fz + 0.085 + foot_dz]), (F_, 1))
            M = mocap.leg_ik(T, M, hips, side, tgt, P)
            P = mocap.target_fk(T, M, hips)
        # wheel frame: up (in-plane) = world-up projected, side = up x normal
        nn = np.array(swn); up = np.array([0, 0, 1.0]) - nn * nn[2]; up /= np.linalg.norm(up)
        lat = np.cross(up, nn)                         # in-plane, toward +X when facing the wheel? sign fixed below
        if lat[0] < 0: lat = -lat
        ctr = np.array(swc)
        # small steering corrections (+-3 deg, slow)
        t = np.arange(F_) / FPS
        steer = np.radians(2.5) * np.sin(2 * math.pi * t / 4.3) + np.radians(1.2) * np.sin(2 * math.pi * t / 1.9 + 1.0)
        for side, sgn in (('Left', -1), ('Right', 1)):
            ang = np.radians(60.0) * sgn + steer       # 10 o'clock (left) / 2 o'clock (right) from the top
            r_hat = (np.cos(ang)[:, None] * up[None] + np.sin(ang)[:, None] * lat[None])
            g = ctr[None] + swr * r_hat                # grip point on the rim centre line
            tan = np.cross(nn[None], r_hat); tan /= np.linalg.norm(tan, axis=-1, keepdims=True)
            palm_n = -(0.75 * r_hat + 0.66 * nn[None]); palm_n /= np.linalg.norm(palm_n, axis=-1, keepdims=True)   # palm faces the rim
            a_dir = np.cross(tan, palm_n); a_dir /= np.linalg.norm(a_dir, axis=-1, keepdims=True)
            if (a_dir @ -nn).mean() < 0: a_dir = -a_dir                                                          # knuckles point away from her
            h = T.map[side + 'Hand']; i1 = T.map[side + 'HandIndex1']; m1 = T.map[side + 'HandMiddle1']; p1 = T.map[side + 'HandPinky1']
            for it in range(3):
                P = mocap.target_fk(T, M, hips)
                a0 = P[:, m1] - P[:, h]
                n0 = -(1 if side == 'Left' else -1) * np.cross(P[:, i1] - P[:, h], P[:, p1] - P[:, h])     # palm side on this rig (checked in renders)
                R = _frame_rot(a0, n0, a_dir, palm_n)
                for i in _desc(T, h): M[:, i] = R @ M[:, i]
                P = mocap.target_fk(T, M, hips)
                palm_c = P[:, h] + 0.55 * (P[:, m1] - P[:, h])
                wrist_t = P[:, h] + (g - palm_n * 0.024 - palm_c)
                M = mocap.arm_ik(T, M, hips, side, wrist_t, P)
            P = mocap.target_fk(T, M, hips); pc = P[:, h] + 0.55 * (P[:, m1] - P[:, h])
            ia_, ie_ = T.map[side + 'Arm'], T.map[side + 'ForeArm']
            L_ = np.linalg.norm(P[0, ie_] - P[0, ia_]) + np.linalg.norm(P[0, h] - P[0, ie_])
            print('REACH', side, 'arm %.3f' % L_, 'shoulder->wrist target max %.3f' % np.linalg.norm(wrist_t - P[:, ia_], axis=-1).max(),
                  'shoulder', np.round(P[0, ia_], 3), 'grip', np.round(g[0], 3))
            print('GRIP', side, 'palm-centre error mm: max %.1f' % (1000 * np.linalg.norm(pc - (g - palm_n * 0.028), axis=-1).max()),
                  'fingers', [T.j(f'{side}Hand{f}1') is not None for f in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')])
            M = _grip(T, M, hips, side)
        # back to the world: car-local -> world (car is static during build; she gets parented to it)
        Rw = np.array(Cw.to_3x3()); tw = np.array(Cw.translation)
        M = np.einsum('ij,fbjk->fbik', Rw, M); hips = hips @ Rw.T + tw
        res.M, res.hips = M, hips
        mocap.write_action(T, M, hips, ROAD_F[0], 'yvonne_driving')
        clear, inside = driver_report(c, S, ROAD_F[0] + 30)
        dz_h = max(inside.get('hips', 0.0), inside.get('thigh', 0.0)); dz_f = inside.get('foot', 0.0)
        if dz_h < 0.001 and dz_f < 0.001: break
        hip_dz += dz_h + 0.003 if dz_h >= 0.001 else 0.0; foot_dz += dz_f + 0.003 if dz_f >= 0.001 else 0.0
        print('DRIVER refit: hips +%.3f, feet +%.3f' % (hip_dz, foot_dz), flush=True)
    top = arm
    while top.parent is not None: top = top.parent
    mw = top.matrix_world.copy(); top.parent = car; top.matrix_parent_inverse = car.matrix_world.inverted(); top.matrix_world = mw
    return res


def driver_report(c, S, frame):
    """head clearance under the roof, and how deep her seat (hips/thighs) and feet sink below the car's surfaces:
    for each body point a ray goes UP (her own body hidden); a car surface hit within 6 cm above it = she is under that
    surface by that much (inside the cushion / under the floor)."""
    import mocap
    sc = bpy.context.scene; sc.frame_set(frame)
    bms = mocap.body_meshes(c['arm']); dg = bpy.context.evaluated_depsgraph_get()
    pts = mocap._eval_points(bms, dg, step=4); labels = [mocap._part_group(l) for l in mocap.vertex_parts(bms, step=4)]
    allm = [o for o in c['ms'] if o.type == 'MESH' and o.visible_get()]   # hair and every other mesh of hers (evaluated BEFORE hiding)
    pts_all = mocap._eval_points(allm, dg, step=1)
    print('DRIVER meshes', [o.name for o in allm], flush=True)
    for o in bms: o.hide_viewport = True
    for o in allm: o.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    hb = pts[np.argmax(pts[:, 2])]                                  # top of her skinned body = her head
    near = pts_all[np.linalg.norm(pts_all[:, :2] - np.array(hb[:2]), axis=1) < 0.35]
    near = near[near[:, 2] > near[:, 2].max() - 0.12]               # the top of her head and hair
    clear = 9.0
    for p in near[::3]:
        ok, loc, n, i, ob, mx = sc.ray_cast(dg, Vector(p), Vector((0, 0, 1)), distance=1.0)
        clear = min(clear, (loc.z - p[2]) if (ok and n.z < 0) else -1.0)   # nothing / a roof top face above = through the roof
    depth = {}
    for p, g in zip(pts, labels):
        if g not in ('hips', 'thigh', 'foot', 'shin'): continue
        hit, l, nn, _, ob, _ = sc.ray_cast(dg, Vector(p), Vector((0, 0, 1)), distance=0.06)
        if hit and nn.z > 0.2 and ob.name in [o.name for o in S['car_meshes']]:     # hit the BACK of an upward face = inside
            depth[g] = max(depth.get(g, 0.0), l.z - p[2])
    for o in bms + allm: o.hide_viewport = False
    bpy.context.evaluated_depsgraph_get().update()
    print('DRIVER head-roof clearance %.3f m; sunk below car surfaces (m): %s' % (clear, {k: round(v, 3) for k, v in depth.items()}), flush=True)
    return clear, depth


def _drive(S, f0, f1):
    """truck + car drive toward +Y at SPEED; wheels roll. Positions chosen so the run stays inside the grass zone."""
    truck, car = S['truck'], S['car']
    y_t0 = truck.location.y - 70.0; y_c0 = car.location.y - 70.0
    for f in (f0 - 2, f1 + 2):
        dt = (f - f0) / FPS
        truck.location.y = y_t0 + SPEED * dt; car.location.y = y_c0 + SPEED * dt
        for o in (truck, car):
            o.keyframe_insert('location', index=1, frame=f)
            for kp in o.animation_data.action.fcurves[0].keyframe_points: kp.interpolation = 'LINEAR'
        for ws, r in ((S['truck_wheels'], S['truck_wheel_radius']), (S['trailer_wheels'], S['trailer_wheel_radius']),
                      (S['car_wheels'], S['car_wheel_radius'])):
            for w in ws:
                w.rotation_euler[0] = -SPEED * dt / r; w.keyframe_insert('rotation_euler', index=0, frame=f)
                for fc in w.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def _scipy_shim():
    """apply_face smooths with scipy.ndimage.gaussian_filter1d; scipy isn't in this venv (nothing extra may be installed),
    so give it the same filter in numpy (mode 'nearest')"""
    try:
        import scipy.ndimage  # noqa
        return
    except ImportError:
        pass
    import types
    def gaussian_filter1d(x, sigma, axis=0, mode='nearest'):
        x = np.asarray(x, float); r = int(4 * sigma + 0.5)
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
        x = np.moveaxis(x, axis, 0); pad = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)], 0)
        out = np.stack([np.tensordot(k, pad[i:i + 2 * r + 1], axes=(0, 0)) for i in range(len(x))], 0)
        return np.moveaxis(out, 0, axis)
    sp = types.ModuleType('scipy'); nd = types.ModuleType('scipy.ndimage'); nd.gaussian_filter1d = gaussian_filter1d; sp.ndimage = nd
    sys.modules['scipy'] = sp; sys.modules['scipy.ndimage'] = nd


def build_road():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    import road_truck as RT, bk_cast, apply_face
    S = RT.build((0, 0, 0)); RT.look(sc); _render_setup(sc)
    sc.frame_start, sc.frame_end = ROAD_F
    adjust_bench(S, BENCH_FWD, BENCH_DOWN)
    c = bk_cast.yvonne(); sc.render.fps = FPS
    bpy.context.view_layer.update()
    res = seat_driver(c, S)
    # face: calm, eyes ahead on the truck; Solo's neutral capture with its natural blinks (clip 163040)
    _scipy_shim()
    try:
        apply_face.apply(c, PF + 'facecap_json/20261220_163040.json', ROAD_F[0], src_t0=0.0, src_t1=None, neutral=(0, 0.4))
    except Exception as e:
        print('face capture not applied:', e)
    # camera keys in the CAR's moving frame (car root; car faces +Y). Truck + crate are ahead (+Y).
    crate_l = S['car'].matrix_world.inverted() @ S['crate'].matrix_world.translation
    seat_l = S['car'].matrix_world.inverted() @ S['driver_seat']
    import mocap
    Pq = mocap.target_fk(res.T, res.M, res.hips)
    head_l = S['car'].matrix_world.inverted() @ Vector(Pq[F(30.5) - ROAD_F[0], res.T.map['Head']]) + Vector((0, 0.02, 0.06))   # eyes
    ws_l = S['car'].matrix_world.inverted() @ S['steering_wheel']['center']
    ci = S['car'].matrix_world.inverted()
    rear_l = min((ci @ (o.matrix_world @ Vector(cn))).y for o in S['truck_meshes'] if o.type == 'MESH' for cn in o.bound_box)
    print('ROAD crate_l', tuple(round(v, 2) for v in crate_l), 'truck rear y', round(rear_l, 2), 'head_l', tuple(round(v, 2) for v in head_l), flush=True)
    # B6 (Solo, round 6): a soft fill inside the car on her face so it reads through the windshield (light hidden from
    # the camera and from reflections)
    Lf = bpy.data.lights.new('car_face_fill', 'AREA'); Lf.energy = 14; Lf.size = 0.30; Lf.color = (1.0, 0.96, 0.92)
    lf = bpy.data.objects.new('car_face_fill', Lf); sc.collection.objects.link(lf)
    lf.parent = S['car']; lf.matrix_parent_inverse.identity()
    lf.location = head_l + Vector((0.05, 0.50, 0.02))
    lf.rotation_euler = (head_l - lf.location).to_track_quat('-Z', 'Y').to_euler()
    lf.visible_camera = False; lf.visible_glossy = False
    keys = [
        # B5 25.3-29.5 top-down aerial over the road: the truck with Bokito's crate drives on ("moved" 27.2), drop toward it
        # (Solo, round 6: from behind the truck, a little above, looking down slightly - not top-down)
        (25.30, Vector((crate_l.x + 0.9, rear_l - 7.5, crate_l.z + 2.4)), crate_l + Vector((0.0, 2.0, 0.0)), 35, 'cut'),
        (29.47, Vector((crate_l.x + 0.4, rear_l - 5.5, crate_l.z + 2.0)), crate_l + Vector((0.0, 2.0, 0.2)), 35, 'eio'),
        # B6 29.5-31.4 through her windshield: Yvonne driving behind the truck, push in ("Yvonne followed" 29.9)
        (29.50, head_l + Vector((0.16, 3.3, 0.30)), head_l + Vector((0.0, 0.0, -0.08)), 40, 'cut'),
        (31.40, head_l + Vector((0.08, 2.0, 0.10)), head_l, 50, 'eo'),
    ]
    _drive(S, *ROAD_F)
    car = S['car']
    cam = cam_build(keys, *ROAD_F, frame_of=lambda t: _car_mat(car, t))
    return dict(sc=sc, S=S, c=c, res=res, cam=cam)


def _car_mat(car, t):
    sc = bpy.context.scene
    fc = car.animation_data.action.fcurves[0]
    y = fc.evaluate(t * FPS + 1)
    m = car.matrix_world.copy(); m.translation.y = y; return m


# ------------------------------------------------------------------ stills / frames / scan
STILLS_ALBUM = [(14.8, 'B1_cover_i_love_bokito'), (15.9, 'B1_album_opens_baby_photo'), (17.3, 'B2_home_video_on_tv'), (21.5, 'B3_pages_to_silverback'),
                (24.4, 'B4_hearts_her_smile')]
STILLS_ROAD = [(27.4, 'B5_truck_from_behind'), (30.9, 'B6_windshield_face_lit')]


def render_stills(which=None):
    os.makedirs(STILLS, exist_ok=True); os.makedirs(WIP, exist_ok=True)
    from PIL import Image
    for part, lst, build in (('album', STILLS_ALBUM, build_home), ('road', STILLS_ROAD, build_road)):
        todo = [(t, w) for t, w in lst if not which or w in which or part in which]
        if os.environ.get('SEGB_TIMES'):      # quick checks: SEGB_TIMES=part:t1,t2
            pt, ts = os.environ['SEGB_TIMES'].split(':')
            todo = [(float(x), 'check') for x in ts.split(',')] if pt == part else []
        if not todo: continue
        B = build(); sc = B['sc']
        draft = os.environ.get('SEGB_DRAFT')
        if draft: sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.cycles.samples = 8
        elif not HQ:      # Solo: stills and scans at low quality; high quality only for the final after all scans pass
            sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.cycles.samples = 16
        for t, what in todo:
            sc.frame_set(F(t)); sc.render.filepath = (draft + '/' if draft else STILLS) + f'segB_{t:05.2f}s_{what}.png'
            if draft:
                bpy.ops.render.render(write_still=True); print('DRAFT', what, flush=True); continue
            t0 = time.time(); bpy.ops.render.render(write_still=True)
            Image.open(sc.render.filepath).convert('RGB').save(WIP + f'segB_{t:05.2f}s_{what}.jpg', quality=90)
            print('STILL', sc.render.filepath, round(time.time() - t0, 1), 's', flush=True)


def render_frames(f0, f1, out=None):
    """final frames (BEATS: B = 427-940) -> frames/B/NNNNN.png. Album and road are two scene builds; their overlap
    772-777 is cross-dissolved here (photo 6 filling the frame -> top-down over the crate). Skips existing frames."""
    from PIL import Image
    out = out or PF + 'frames/B'
    tmp = out + '/_parts'; os.makedirs(tmp, exist_ok=True)
    for part, (a, b), build in (('album', ALBUM_F, build_home), ('road', ROAD_F, build_road)):
        lo, hi = max(f0, a), min(f1, b)
        if lo > hi: continue
        todo = [f for f in range(lo, hi + 1) if not os.path.exists(f'{out}/{f:05d}.png')]
        if not todo: continue
        B = build(); sc = B['sc']
        if os.environ.get('RES'):                  # preview (RENDER.md PREVIEW): RES=960x540 SAMPLES=12
            sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ['RES'].split('x'))
        if os.environ.get('SAMPLES'): sc.cycles.samples = int(os.environ['SAMPLES'])
        for f in todo:
            p = f'{tmp}/{part}_{f:05d}.png'
            if not os.path.exists(p):
                sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    d0, d1 = ROAD_F[0], ALBUM_F[1]
    for f in range(f0, f1 + 1):
        dst = f'{out}/{f:05d}.png'
        if os.path.exists(dst): continue
        pa, pr = f'{tmp}/album_{f:05d}.png', f'{tmp}/road_{f:05d}.png'
        if d0 <= f <= d1:
            if not (os.path.exists(pa) and os.path.exists(pr)): continue
            w = (f - d0 + 1) / (d1 - d0 + 2)
            Image.blend(Image.open(pa).convert('RGB'), Image.open(pr).convert('RGB'), w).save(dst)
        elif os.path.exists(pa): shutil.copy(pa, dst)
        elif os.path.exists(pr): shutil.copy(pr, dst)


def scan():
    import mocap
    from mathutils.bvhtree import BVHTree
    rows = []
    # album: camera never inside a mesh / closer than 1 cm to a page; hearts never through a page or the camera
    B = build_home(); sc = B['sc']; cam = B['cam']
    meshes = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('fx_heart') and not o.hide_render and len(o.data.polygons)]
    worst_cam, worst_heart = 9.0, 9.0
    for f in range(ALBUM_F[0], ALBUM_F[1] + 1, 2):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cp = cam.matrix_world.translation
        for o in meshes:
            if (o.matrix_world.translation - cp).length > 2.5 and 'table' not in o.name: continue
            try: tr = BVHTree.FromObject(o, dg)
            except SystemError: continue
            mi = o.matrix_world.inverted()
            loc, n, i, d = tr.find_nearest(mi @ cp)
            if loc is not None: worst_cam = min(worst_cam, (o.matrix_world @ loc - cp).length)
        for h in B['hearts']:
            if h.matrix_world.to_scale().x < 1e-3: continue
            worst_heart = min(worst_heart, (h.matrix_world.translation - cp).length)
    rows.append(('album camera: nearest mesh (m)', round(worst_cam, 4), 'OK' if worst_cam > 0.01 else 'FAIL'))
    import bk_motion_scan
    probs = bk_motion_scan.scan(*ALBUM_F)
    rows.append(('motion scan B1-B4 (POP/SHAKE/FREEZE)', len(probs), 'OK' if not probs else 'CHECK'))
    rows.append(('album camera: nearest heart (m)', round(worst_heart, 4), 'OK' if worst_heart > 0.05 else 'FAIL'))
    H = B['H']
    obst = [o for o in H['sofa'] + [H['table']] + [o for o in H['objs'] if o.name in ('Object_4', 'Object_5')] if o.type == 'MESH']
    rep = mocap.check(B['c']['arm'], B['res'], obstacles=obst, every=3, verbose=False)
    for k, v in (rep.items() if isinstance(rep, dict) else []):
        rows.append(('yvonne (sofa) ' + str(k), str(v)[:80], ''))
    # road: Yvonne checks + body vs car + camera vs meshes
    B = build_road(); sc = B['sc']; c = B['c']; res = B['res']; cam = B['cam']; S = B['S']
    rep = mocap.check(c['arm'], res, obstacles=[o for o in S['car_meshes'] if o.type == 'MESH'], every=3, verbose=False)
    for k, v in (rep.items() if isinstance(rep, dict) else []):
        rows.append(('yvonne ' + str(k), str(v)[:80], ''))
    worst = 9.0
    cms = [o for o in S['car_meshes'] + S['truck_meshes'] if o.type == 'MESH']
    for f in range(ROAD_F[0], ROAD_F[1] + 1, 2):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cp = cam.matrix_world.translation
        for o in cms:
            tr = BVHTree.FromObject(o, dg); mi = o.matrix_world.inverted()
            loc, n, i, d = tr.find_nearest(mi @ cp)
            if loc is not None: worst = min(worst, (o.matrix_world @ loc - cp).length)
    rows.append(('road camera: nearest vehicle mesh (m)', round(worst, 3), 'OK' if worst > 0.05 else 'FAIL'))
    import bk_motion_scan
    probs = bk_motion_scan.scan(*ROAD_F)
    rows.append(('motion scan B5-B6 (POP/SHAKE/FREEZE)', len(probs), 'OK' if not probs else 'CHECK'))
    print('\nSCAN segB'); [print(f'  {a:42s} {b!s:>12s} {c_}') for a, b, c_ in rows]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    mode = args[0] if args else 'stills'
    HQ = 'hq' in args
    if mode == 'stills': render_stills(args[1].split(',') if len(args) > 1 and args[1] != 'hq' else None)
    elif mode == 'frames': render_frames(int(args[1]), int(args[2]), args[3] if len(args) > 3 else None)
    elif mode == 'scan': scan()
    elif mode == 'scan_home':
        import mocap; B = build_home(); H = B['H']
        obst = [o for o in H['sofa'] + [H['table']] + [o for o in H['objs'] if o.name in ('Object_4', 'Object_5')] if o.type == 'MESH']
        print('HOMECHECK', mocap.check(B['c']['arm'], B['res'], obstacles=obst, every=3, verbose=False)['self'], flush=True)
    sys.stdout.flush(); os._exit(0)

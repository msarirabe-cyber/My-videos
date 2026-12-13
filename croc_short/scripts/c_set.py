"""croc_short: shared loaders + set (river bank, daylight)."""
import bpy, os, sys, math, numpy as np
from mathutils import Vector, Euler, Matrix

REPO = "/home/user/My-videos/"
A = REPO + "assets/"
sys.path.insert(0, REPO + "mocap")
sys.path.insert(0, A + "characters/cast/woman/scripts")
import mocap


def reset(res=(540, 960), samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.fps = 30
    sc.frame_start = 1
    return sc


def _new_objs(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _relink(objs, folder, ext_map=None):
    files = {os.path.splitext(f)[0].lower(): os.path.join(folder, f) for f in os.listdir(folder)}
    for o in objs:
        if o.type != 'MESH':
            continue
        for m in o.data.materials:
            if not m or not m.use_nodes:
                continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    stem = os.path.splitext(os.path.basename(n.image.filepath))[0].lower()
                    cand = [p for k, p in files.items() if k == stem] or [p for k, p in files.items() if k.endswith(stem) or stem.endswith(k)]
                    if cand:
                        cs = n.image.colorspace_settings.name
                        n.image = bpy.data.images.load(cand[0], check_existing=True)   # packed images ignore filepath
                        n.image.colorspace_settings.name = cs


def bounds(meshes):
    return mocap_bounds(meshes)


def mocap_bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def _rest(arm):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)


def _scale_to(arm, meshes, size, axis=2, at=(0, 0, 0)):
    bpy.context.view_layer.update()
    lo, hi = mocap_bounds(meshes)
    s = size / (hi[axis] - lo[axis])
    arm.scale = [v * s for v in arm.scale]
    bpy.context.view_layer.update()
    lo, hi = mocap_bounds(meshes)
    c = (lo + hi) / 2
    arm.location = arm.location + Vector((at[0] - c[0], at[1] - c[1], at[2] - lo[2]))
    bpy.context.view_layer.update()


def load_toddler(height=0.82, at=(0, 0, 0), name="Kid"):
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=A + "characters/toddler/source/Meshy_AI_A_1_5_year_old_toddle_biped_Animation_Angry_To_Tantrum_Sit_withSkin.fbx"))
    for o in list(objs):
        if o.type in ('CAMERA', 'LIGHT') or o.name.startswith('Cube'):
            objs.remove(o); bpy.data.objects.remove(o)
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    meshes = [o for o in objs if o.type == 'MESH']
    arm.name = name
    arm.animation_data.action = None
    _rest(arm)
    _relink(meshes, A + "characters/toddler/source")
    for o in meshes:   # the FBX imports as full metal = shiny plastic; owner: "too shiny"
        for mat in o.data.materials:
            b = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            for i, v in (('Metallic', 0.0), ('Roughness', 0.62), ('Specular IOR Level', 0.35)):
                for l in list(b.inputs[i].links): mat.node_tree.links.remove(l)
                b.inputs[i].default_value = v
    for m in meshes:
        bpy.context.view_layer.objects.active = m
        bpy.ops.object.shade_smooth()
    _scale_to(arm, meshes, height, at=at)
    return arm, meshes


def load_gator(length=5.0, at=(0, 0, 0), name="Croc"):
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=A + "animals/alligator/source/AlligatorALL-BigMouth.fbx"))
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    meshes = [o for o in objs if o.type == 'MESH']
    arm.name = name
    act = [a for a in bpy.data.actions if 'BigMouth' in a.name][0]
    arm.animation_data_create(); arm.animation_data.action = None
    _rest(arm)
    _relink(meshes, REPO + "croc_short/tex")   # red flesh caps painted out (fix_croc_tex.py)
    # length along the longer horizontal axis
    bpy.context.view_layer.update()
    lo, hi = mocap_bounds(meshes)
    ax = 0 if (hi[0] - lo[0]) > (hi[1] - lo[1]) else 1
    _scale_to(arm, meshes, length, axis=ax, at=at)
    return arm, meshes, act


def load_mom(outfit="casual", name="Mom"):
    d = A + "characters/cast/woman/woman.blend/Collection/"
    objs = _new_objs(lambda: bpy.ops.wm.append(directory=d, filename="Collection"))
    rig = bpy.data.objects["Woman.rig"]
    try:
        import outfits
        outfits.set_outfit(rig, outfit)
    except Exception as e:
        print("outfit", e)
    return rig, objs


# ---------------------------------------------------------------- set
def _mat(name, color, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    return m


def mud_material():
    m = bpy.data.materials.new("Mud"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8
    nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 40.0; nz2.inputs['Detail'].default_value = 4
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (0.03, 0.019, 0.010, 1)      # dark riverbank mud
    cr.color_ramp.elements[1].color = (0.085, 0.058, 0.032, 1)
    L.new(tc.outputs['Object'], nz.inputs['Vector']); L.new(tc.outputs['Object'], nz2.inputs['Vector'])
    L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    # wet band towards the water (object Y < ~0): darker and glossier
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 1.5; mr.inputs['From Max'].default_value = -1.0
    L.new(sp.outputs['Y'], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    L.new(mr.outputs['Result'], mx.inputs['Factor']); L.new(cr.outputs['Color'], mx.inputs[6])
    mx.inputs[7].default_value = (0.55, 0.55, 0.55, 1)
    L.new(mx.outputs[2], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.62; rr.inputs['To Max'].default_value = 0.28
    L.new(mr.outputs['Result'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
    L.new(nz2.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def water_material():
    m = bpy.data.materials.new("River"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.028, 0.03, 0.016, 1)    # murky brown-green
    b.inputs['Roughness'].default_value = 0.22
    b.inputs['IOR'].default_value = 1.33
    b.inputs['Transmission Weight'].default_value = 0.0
    tc = N.new('ShaderNodeTexCoord')
    w = N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 6.0; w.inputs['Detail'].default_value = 8
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.2; bump.inputs['Distance'].default_value = 0.05
    L.new(tc.outputs['Object'], w.inputs['Vector']); L.new(w.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def build_set():
    sc = bpy.context.scene
    col = bpy.data.collections.new("Set"); sc.collection.children.link(col)
    # bank: a big grid sloping down into the river along -Y
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=60, location=(0, 0, 0))
    g = bpy.context.object; g.name = "Bank"
    me = g.data
    rng = np.random.default_rng(3)
    for v in me.vertices:
        x, y = v.co.x, v.co.y
        # dry bank at y>2, slopes into water below y<0
        h = 0.0 if y > -0.4 else (y + 0.4) * 0.14      # flat where people stand (feet on z=0), slopes into the river
        v.co.z = max(h, -1.2)
    g.data.materials.append(mud_material())
    bpy.ops.object.shade_smooth()
    for c in g.users_collection: c.objects.unlink(g)
    col.objects.link(g)
    # river surface
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, -38, -0.12))
    w = bpy.context.object; w.name = "River"; w.data.materials.append(water_material())
    for c in w.users_collection: c.objects.unlink(w)
    col.objects.link(w)
    # jungle trees behind the bank (the usdz is a whole diorama ~650 units wide; trees 150-220 tall)
    try:
        objs = _new_objs(lambda: bpy.ops.wm.usd_import(filepath=A + "nature/jungle_trees/Jungle_Trees.usdz"))
        bpy.context.view_layer.update()
        SC, OFF = 0.07, Vector((0, 12.0, -0.02))
        keep = []
        names = [o.name for o in objs]
        for o in list(objs):
            if o.type != 'MESH':
                continue
            lo, hi = mocap_bounds([o])
            if o.name.startswith(('Grass', 'Ground')) or (lo[1] + hi[1]) / 2 < -70:
                objs.remove(o); bpy.data.objects.remove(o)
                continue
            keep.append(o)
        roots = [o for o in objs if o.parent is None]
        for r in roots:
            r.matrix_world = __import__('mathutils').Matrix.Translation(OFF) @ __import__('mathutils').Matrix.Scale(SC, 4) @ r.matrix_world
        for o in objs:
            for c in o.users_collection: c.objects.unlink(o)
            col.objects.link(o)
    except Exception as e:
        print("TREES FAILED", e)
    # sky + sun
    wd = bpy.data.worlds.new("Sky"); sc.world = wd; wd.use_nodes = True
    N = wd.node_tree.nodes; L = wd.node_tree.links
    sky = N.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    # owner: 'lighting no good - the main objects must be clear': the sun was BEHIND the subjects (backlit, flat faces).
    # Key from the camera side (front-left), back lights stay as rims, sky a little dimmer so the subjects stand out
    sky.sun_elevation = math.radians(40); sky.sun_rotation = math.radians(330)
    sky.sun_intensity = 0.5
    L.new(sky.outputs['Color'], N['Background'].inputs['Color'])
    N['Background'].inputs['Strength'].default_value = 0.25
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(330)))
    sun = bpy.context.object; sun.data.energy = 5.0; sun.data.angle = math.radians(2)
    return col


def rim_light(target, from_dir=(0, 1, 0.6), power=600, dist=4):
    d = Vector(from_dir).normalized() * dist
    bpy.ops.object.light_add(type='AREA', location=Vector(target) + d)
    l = bpy.context.object; l.data.energy = power * 1.6; l.data.size = 2.0
    l.data.color = (1.0, 0.92, 0.8)
    l.rotation_euler = (Vector(target) - l.location).to_track_quat('-Z', 'Y').to_euler()
    return l


def camera(loc, target, lens=35):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object; c.data.lens = lens
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c
    return c


def aim(cam, loc, target, lens=None):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if lens: cam.data.lens = lens


def load_carkeys(ring_d=0.03, name="CarKeys"):
    """'Lost Car Keys (TLOU inspired)' by DC_knights (CC BY 4.0). Joined into one object:
    origin = centre of the ring, the longest key points along local -Y, ring plane = local YZ... (see below).
    The upload's normal/occlusion maps were damaged and the ring colour map missing: those use plain metal."""
    objs = _new_objs(lambda: bpy.ops.wm.usd_import(filepath=A + "props/car_keys/source/scene.usdc"))
    meshes = [o for o in objs if o.type == 'MESH']
    bpy.context.view_layer.update()
    ring = [o for o in meshes if o.data.materials and o.data.materials[0].name.startswith('Ring')][0]
    keym = [o for o in meshes if o is not ring][0]
    # materials: drop broken maps
    for m in {mt for o in meshes for mt in o.data.materials}:
        nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        for n in list(nt.nodes):
            if n.type == 'TEX_IMAGE' and (n.image is None or 'normal' in (n.image.name.lower()) or 'emissive' in n.image.name.lower()):
                nt.nodes.remove(n)
        for n in list(nt.nodes):
            if n.type == 'NORMAL_MAP': nt.nodes.remove(n)
        b.inputs['Emission Strength'].default_value = 0.0
        if m.name.startswith('Ring'):
            for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
            b.inputs['Base Color'].default_value = (0.75, 0.74, 0.72, 1); b.inputs['Metallic'].default_value = 1.0
            for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
            b.inputs['Roughness'].default_value = 0.28
    rv = [ring.matrix_world @ v.co for v in ring.data.vertices]
    rc = sum(rv, Vector()) / len(rv)
    rdiam = max((v - rc).length for v in rv) * 2
    kv = [keym.matrix_world @ v.co for v in keym.data.vertices]
    far = max(kv, key=lambda p: (p - rc).length)
    s = ring_d / rdiam
    # ring axis = smallest-extent direction of the ring
    ext = [max(v[i] for v in rv) - min(v[i] for v in rv) for i in range(3)]
    ax = Vector([1 if i == ext.index(min(ext)) else 0 for i in range(3)])
    d = (far - rc).normalized()
    ax = (ax - d * ax.dot(d)).normalized()
    # build a frame: -Y = d (towards the key tip), X = ring axis
    X = ax; Y = -d; Z = X.cross(Y)
    print('KEYS frame', X, Y, Z, 'ext', ext, 's', s, flush=True)
    Rm = Matrix((X, Y, Z)).transposed().to_4x4()        # local->world
    T = Matrix.Scale(s, 4) @ Rm.inverted() @ Matrix.Translation(-rc)
    extra = [o.name for o in objs if o.type != 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = keym
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    keym.data.transform(T); keym.data.update()
    k = keym
    for nm in extra:
        if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
    bpy.context.view_layer.objects.active = k
    k = keym; k.name = name
    print('KEYS loaded: length (m)', round((far - rc).length * s, 3), 'ring', ring_d, flush=True)
    return k


# ---------------------------------------------------------------- Rocketbox woman (MIT, Microsoft Rocketbox Avatar Library)
RB_NAMES = {'Pelvis': 'Hips', 'Spine': 'Spine', 'Spine1': 'Spine1', 'Spine2': 'Spine2', 'Neck': 'Neck', 'Head': 'Head',
            'LEye': 'eye.L', 'REye': 'eye.R'}
for _s, _S in (('L', 'Left'), ('R', 'Right')):
    RB_NAMES.update({f'{_s} Clavicle': f'{_S}Shoulder', f'{_s} UpperArm': f'{_S}Arm', f'{_s} Forearm': f'{_S}ForeArm',
                     f'{_s} Hand': f'{_S}Hand', f'{_s} Thigh': f'{_S}UpLeg', f'{_s} Calf': f'{_S}Leg', f'{_s} Foot': f'{_S}Foot',
                     f'{_s} Toe0': f'{_S}ToeBase'})
    for _n, _f in enumerate(('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')):
        RB_NAMES[f'{_s} Finger{_n}'] = f'{_S}Hand{_f}1'
        RB_NAMES[f'{_s} Finger{_n}1'] = f'{_S}Hand{_f}2'
        RB_NAMES[f'{_s} Finger{_n}2'] = f'{_S}Hand{_f}3'


def load_rb_mom(height=1.70, name="Mom"):
    """Rocketbox Female_Adult_01: bones renamed to Mixamo names (vertex groups follow), scale applied,
    turned to face -Y (like the cast woman), standing on z=0. Returns (rig, [mesh])."""
    objs = _new_objs(lambda: bpy.ops.import_scene.fbx(filepath=A + "characters/rocketbox_woman/source/Female_Adult_01_facial.fbx"))
    rig = [o for o in objs if o.type == 'ARMATURE'][0]; body = [o for o in objs if o.type == 'MESH'][0]
    if rig.animation_data:                  # the FBX's own take (wrong units) would override the pose at render
        rig.animation_data_clear()
    for pb in rig.pose.bones: pb.matrix_basis.identity()
    for b in rig.data.bones:
        k = b.name.replace('Bip01 ', '')
        if k in RB_NAMES: b.name = RB_NAMES[k]
    bpy.context.view_layer.update()
    # face direction: nose bone relative to the head
    hd = rig.matrix_world @ rig.data.bones['Head'].head_local
    ns = rig.matrix_world @ rig.data.bones['Bip01 MNose'].head_local
    fw = ns - hd; fw.z = 0; fw.normalize()
    yaw = math.atan2(fw.x, -fw.y)          # rotation that brings fw onto -Y
    lo, hi = mocap_bounds([body])
    s = height / (hi[2] - lo[2])
    rig.rotation_mode = 'XYZ'
    rig.matrix_world = Matrix.Rotation(-yaw, 4, 'Z') @ Matrix.Scale(s, 4) @ rig.matrix_world
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in (rig, body): o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()
    lo, hi = mocap_bounds([body])
    rig.location -= Vector((0, 0, lo[2])) + Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    rig.name = name
    for m in body.data.materials:           # skin / cloth not shiny
        if not m.use_nodes: continue
        b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
        if b:
            b[0].inputs['Metallic'].default_value = 0.0
            if not b[0].inputs['Roughness'].links: b[0].inputs['Roughness'].default_value = 0.6
    bpy.context.view_layer.update()
    print('RB MOM height', round(mocap_bounds([body])[1][2] - mocap_bounds([body])[0][2], 3), 'yaw fix deg', round(math.degrees(yaw), 1), flush=True)
    return rig, [body]


def rb_lean(T, M, deg=8.0):
    """Rocketbox rest pose has the pelvis pushed forward and the trunk ~8 deg back (vs the CMU actor),
    so every retargeted clip leans back. Calibration: tilt the upper body (Spine and everything above it,
    not the legs) forward about the pelvis's left-right axis, same amount on every frame."""
    ih = T.map['Hips']; isp = T.map['Spine']
    legs = set()
    for s in ('LeftUpLeg', 'RightUpLeg'):
        r = T.map[s]
        for i in T.order:
            j = i
            while j >= 0 and j != r: j = T.parent[j]
            if j == r: legs.add(i)
    up = []
    for i in T.order:
        j = i
        while j >= 0 and j != isp: j = T.parent[j]
        if j == isp and i not in legs: up.append(i)
    side_rest = T.R[ih].T @ np.array([1.0, 0, 0])            # body left-right axis in the pelvis frame
    M = M.copy()
    a = math.radians(deg)
    for f in range(len(M)):
        ax = M[f, ih] @ side_rest; ax /= np.linalg.norm(ax)
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Rf = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
        for i in up: M[f, i] = Rf @ M[f, i]
    return M


def rb_knees(T, M, hips):
    """Rocketbox rest legs are slightly hyper-extended, so retargeted knees bend backwards a few degrees.
    Re-solve each leg (two-bone IK) to the SAME ankle position with the knee pole pointing forward
    (towards the toes): feet stay exactly where they were, knees bend the human way."""
    P = mocap.target_fk(T, M, hips)
    M = M.copy()
    for s in ('Left', 'Right'):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        toe = P[:, T.map[s + 'ToeBase']] if s + 'ToeBase' in T.map else an + np.array([0, -0.1, 0])
        fwd = toe - an; fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
        pole = kn + fwd * 0.5
        new_k, new_a = mocap.two_bone_ik(hp, kn, an, an, pole)
        R1 = mocap.swing(kn - hp, new_k - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, new_a - kn1)
        M[:, iu] = R1 @ M[:, iu]
        M[:, il] = R2 @ R1 @ M[:, il]
        P = mocap.target_fk(T, M, hips)
    return M

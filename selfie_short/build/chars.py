"""Donald + cop: Cool Man copies, restyled. Face shape keys built from the head mesh.
Mesh-local coords: metres, face looks -Y, z up (rest pose)."""
import bpy, os, sys, math, numpy as np
from mathutils import Vector
from PIL import Image

REPO = '/home/user/My-videos'
CM = REPO + '/assets/characters/cool_man/'
TEX = REPO + '/selfie_short/build/tex/'
sys.path.insert(0, REPO + '/mocap'); sys.path.insert(0, REPO + '/mocap/examples')
os.makedirs(TEX, exist_ok=True)


# ---------------------------------------------------------------- textures
def _rgb(p): return np.array(Image.open(p).convert('RGB')).astype(float) / 255


def _save(a, name):
    p = TEX + name
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p, quality=95)
    return p


def make_textures():
    top = _rgb(CM + 'textures/Wolf3D_Outfit_Top.003_baseColor.jpeg')
    L = top.mean(2, keepdims=True)
    hsv_sat = top.max(2) - top.min(2)
    coat = (L[..., 0] > 0.33) & (hsv_sat > 0.06)            # beige coat panels
    # Donald: everything a soft heather grey (coat -> grey zip jacket, tee grey)
    # one smooth mapping for the whole texture (no blotches): light-grey jacket, darker grey tee
    d = np.clip(L * 0.62 + 0.03, 0, 1) * np.array([0.86, 0.88, 0.93])
    d = np.repeat(d, 1, 2) if d.shape[2] == 3 else d
    _save(d, 'donald_top.jpg')
    # cop: navy uniform jacket, darker navy under
    c = np.clip(L * 0.62 + 0.01, 0, 1) * np.array([0.30, 0.38, 0.80])
    _save(c, 'cop_top.jpg')
    # trousers: Donald jeans, cop navy; remove the gold chain (bright, saturated)
    bot = _rgb(CM + 'textures/Wolf3D_Outfit_Bottom.003_baseColor.jpeg')
    Lb = bot.mean(2, keepdims=True)
    chain = (bot.max(2) - bot.min(2) > 0.08) | (Lb[..., 0] > 0.45)
    base = Lb.copy(); med = np.median(Lb)
    base[chain] = med
    jeans = np.clip(base * 2.2 + 0.05, 0, 1) * np.array([0.42, 0.55, 0.80])
    _save(jeans, 'donald_jeans.jpg')
    _save(np.clip(base * 2.0 + 0.06, 0, 1) * np.array([0.22, 0.28, 0.55]), 'cop_pants.jpg')
    # skin: Donald gets a small goatee + stubble on the chin
    sk = _rgb(CM + 'textures/Wolf3D_Skin.003_baseColor.jpeg')
    H, W, _ = sk.shape
    yy, xx = np.mgrid[0:H, 0:W] / H
    rng = np.random.default_rng(3)
    noise = rng.random((H, W))
    # chin patch (texture coords from the face layout: mouth at v=0.515 -> row 0.485)
    cx, cy = 0.5, 0.575
    gd = ((xx - cx) / 0.045) ** 2 + ((yy - cy) / 0.04) ** 2
    mous = ((xx - cx) / 0.06) ** 2 + ((yy - 0.465) / 0.012) ** 2
    m = np.clip(1.2 - gd, 0, 1) * 0.8 + np.clip(1.0 - mous, 0, 1) * 0.55
    m = m * (0.6 + 0.4 * noise)
    hair = np.array([0.10, 0.07, 0.05])
    dsk = sk * (1 - m[..., None]) + hair * m[..., None]
    _save(dsk, 'donald_skin.jpg')
    # hair colours
    hr = np.array(Image.open(CM + 'textures/Wolf3D_Hair.003_baseColor.png').convert('RGBA')).astype(float) / 255
    Lh = hr[..., :3].mean(2, keepdims=True)
    cop_h = hr.copy(); cop_h[..., :3] = np.clip(Lh * 3.0 + 0.18, 0, 1) * np.array([0.62, 0.46, 0.28])
    Image.fromarray((cop_h * 255).astype(np.uint8)).save(TEX + 'cop_hair.png')


# ---------------------------------------------------------------- import
def _set_tex(obj, path):
    for m in obj.data.materials:
        nt = m.node_tree
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE' and n.outputs[0].links and \
               any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links):
                n.image = bpy.data.images.load(path, check_existing=True)


def _dup_mats(obj, tag):
    obj.data.materials[0] = obj.data.materials[0].copy()
    obj.data.materials[0].name = obj.data.materials[0].name + '_' + tag


def _part(meshes, matname):
    for o in meshes:
        if o.data.materials and o.data.materials[0].name.startswith(matname):
            return o


def load_char(role, height=1.78, at=(0, 0, 0)):
    """role 'donald' or 'cop'. returns dict root, arm, meshes, parts"""
    import scene_utils as su
    if not os.path.exists(TEX + 'donald_top.jpg'):
        make_textures()
    root, arm, meshes = su.import_character(CM + 'scene.gltf', height=height, at=at, name=role)
    arm.name = role + '_rig'
    parts = {}
    for key, mat in [('skin', 'Wolf3D_Skin'), ('body', 'Wolf3D_Body'), ('bottom', 'Wolf3D_Outfit_Bottom'),
                     ('shoes', 'Wolf3D_Outfit_Footwear'), ('top', 'Wolf3D_Outfit_Top'), ('hair', 'Wolf3D_Hair'),
                     ('glasses', 'Wolf3D_Glasses'), ('teeth', 'Wolf3D_Teeth')]:
        p = _part(meshes, mat)
        p.name = f'{role}_{key}'
        parts[key] = p
        _dup_mats(p, role)
    eyes = [o for o in meshes if o.data.materials and o.data.materials[0].name.startswith('Wolf3D_Eye')]
    parts['eyes'] = eyes
    shorten_coat(parts['top'])
    if role == 'donald':
        _set_tex(parts['top'], TEX + 'donald_top.jpg')
        _set_tex(parts['bottom'], TEX + 'donald_jeans.jpg')
        _set_tex(parts['skin'], TEX + 'donald_skin.jpg')
    else:
        _set_tex(parts['top'], TEX + 'cop_top.jpg')
        _set_tex(parts['bottom'], TEX + 'cop_pants.jpg')
        _set_tex(parts['hair'], TEX + 'cop_hair.png')
        parts['glasses'].hide_render = True; parts['glasses'].hide_viewport = True
    for o in meshes:   # no shiny plastic look
        for m in o.data.materials:
            b = m.node_tree.nodes.get('Principled BSDF')
            if b and o is not parts['glasses']:
                b.inputs['Roughness'].default_value = max(0.55, b.inputs['Roughness'].default_value)
    face_keys(parts)
    messy_hair(parts)
    return dict(root=root, arm=arm, meshes=meshes, parts=parts, role=role)


def shorten_coat(top, cut=0.88):
    """cut the long coat to a hip-length jacket (rest-pose z in mesh-local metres).
    Keeps sitting clean: nothing hangs over the seat."""
    me = top.data
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [v for v in bm.verts if v.co.z < cut]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()


# ---------------------------------------------------------------- face shape keys
def _vuv(me):
    uv = me.uv_layers.active.data
    a = np.zeros((len(me.vertices), 2))
    for l in me.loops:
        a[l.vertex_index] = uv[l.index].uv
    return a


def face_keys(parts):
    """Shape keys on the head skin (and teeth/eyes where needed):
    smile, mouth_open, squint, brows_up, brows_frown, sad."""
    sk = parts['skin']; me = sk.data
    co = np.array([v.co for v in me.vertices])
    uv = _vuv(me)
    front = co[:, 1] < -0.04
    mouth_z = 1.657; mouth_y = co[front & (abs(co[:, 2] - mouth_z) < 0.01)][:, 1].min()
    if not me.shape_keys:
        sk.shape_key_add(name='Basis')
    x, y, z = co[:, 0], co[:, 1], co[:, 2]

    def add(name, delta, objs=()):
        k = sk.shape_key_add(name=name, from_mix=False)
        d = co + delta
        k.data.foreach_set('co', d.astype(np.float32).ravel())
        return k

    def fall(dist, r):
        return np.clip(1 - (dist / r) ** 2, 0, 1) ** 2

    # --- smile: mouth corners up + out, cheeks up
    dlt = np.zeros_like(co)
    for s in (-1, 1):
        cx = s * 0.024
        w = fall(np.sqrt((x - cx) ** 2 + ((z - mouth_z) * 1.3) ** 2), 0.03) * front
        dlt[:, 2] += 0.009 * w; dlt[:, 0] += s * 0.005 * w; dlt[:, 1] += 0.002 * w
        wc = fall(np.sqrt((x - s * 0.035) ** 2 + (z - 1.68) ** 2), 0.025) * front
        dlt[:, 2] += 0.003 * wc; dlt[:, 1] -= 0.002 * wc
    add('smile', dlt)
    # --- mouth open: rotate the jaw region down around a pivot near the ears
    piv = np.array([0.0, -0.01, 1.675])
    jaw = (z < mouth_z + 0.001) & (y < 0.0) & (z > 1.56)
    wj = jaw * np.clip((mouth_z + 0.001 - z) / 0.006, 0, 1) * np.clip((0.0 - y) / 0.04, 0, 1)
    wj *= np.clip((0.075 - abs(x)) / 0.03, 0, 1)
    ang = math.radians(17)
    rel = co - piv
    ry = rel[:, 1] * math.cos(ang) - rel[:, 2] * math.sin(ang)
    rz = rel[:, 1] * math.sin(ang) + rel[:, 2] * math.cos(ang)
    rot = np.stack([rel[:, 0], ry, rz], 1) + piv
    add('mouth_open', (rot - co) * wj[:, None])
    # --- squint: lids/eye area pulled to the eye line, cheeks up
    dlt = np.zeros_like(co)
    for s in (-1, 1):
        ex, ez = s * 0.032, 1.726
        r = np.sqrt((x - ex) ** 2 + (z - ez) ** 2)
        w = fall(r, 0.022) * front
        dlt[:, 2] += (ez - z) * 0.85 * w
        dlt[:, 1] -= 0.002 * w
    add('squint', dlt)
    # --- brows up / frown / sad
    for name, dz, inner in [('brows_up', 0.007, 0.0), ('brows_frown', -0.005, -0.004), ('sad', 0.0, 0.006)]:
        dlt = np.zeros_like(co)
        for s in (-1, 1):
            r = np.sqrt((x - s * 0.033) ** 2 + ((z - 1.752) * 1.6) ** 2)
            w = fall(r, 0.03) * front
            inn = np.clip(1 - abs(x) / 0.04, 0, 1)
            dlt[:, 2] += (dz + inner * inn) * w
        if name == 'sad':   # corners of the mouth down
            for s in (-1, 1):
                w = fall(np.sqrt((x - s * 0.024) ** 2 + (z - mouth_z) ** 2), 0.025) * front
                dlt[:, 2] -= 0.004 * w
        add(name, dlt)
    # teeth follow the jaw roughly: lower teeth down with mouth_open
    t = parts['teeth']; tm = t.data
    tco = np.array([v.co for v in tm.vertices])
    if not tm.shape_keys:
        t.shape_key_add(name='Basis')
    lower = tco[:, 2] < 1.659
    rel = tco - piv
    ry = rel[:, 1] * math.cos(ang) - rel[:, 2] * math.sin(ang)
    rz = rel[:, 1] * math.sin(ang) + rel[:, 2] * math.cos(ang)
    rot = np.stack([rel[:, 0], ry, rz], 1) + piv
    k = t.shape_key_add(name='mouth_open', from_mix=False)
    k.data.foreach_set('co', (tco + (rot - tco) * lower[:, None]).astype(np.float32).ravel())


def messy_hair(parts, amt=0.012, seed=5):
    h = parts['hair']; me = h.data
    co = np.array([v.co for v in me.vertices])
    if not me.shape_keys: h.shape_key_add(name='Basis')
    rng = np.random.default_rng(seed)
    # smooth random field: sum of a few sines over position
    d = np.zeros_like(co)
    for k in range(6):
        f = rng.normal(0, 60, 3); ph = rng.random() * 6.28; dirv = rng.normal(0, 1, 3)
        d += np.sin(co @ f + ph)[:, None] * dirv[None, :]
    top = np.clip((co[:, 2] - 1.70) / 0.08, 0, 1)[:, None]
    d = d / np.abs(d).max() * amt * top
    d[:, 2] = np.abs(d[:, 2])
    k = h.shape_key_add(name='messy', from_mix=False)
    k.data.foreach_set('co', (co + d).astype(np.float32).ravel())


def face(ch, frame=None, **vals):
    """set face shape keys (0..1); keyframe if frame given"""
    for o in (ch['parts']['skin'], ch['parts']['teeth'], ch['parts']['hair']):
        ks = o.data.shape_keys
        if not ks: continue
        for n, v in vals.items():
            kb = ks.key_blocks.get(n)
            if kb:
                kb.value = v
                if frame is not None:
                    kb.keyframe_insert('value', frame=frame)


def _bone_parent(obj, arm, bone):
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def dress_cop(ch):
    """police cap on the head + plain star badge on the left chest (no text/logos). Call in rest pose
    (right after load_char, before mocap)."""
    import props as P
    arm = ch['arm']
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    hair = ch['parts']['hair']
    e = hair.evaluated_get(dg); me = e.to_mesh()
    co = np.array([hair.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
    top = co[:, 2].max(); cx, cy = (co[:, 0].max() + co[:, 0].min()) / 2, (co[:, 1].max() + co[:, 1].min()) / 2
    rx, ry = (co[:, 0].max() - co[:, 0].min()) / 2, (co[:, 1].max() - co[:, 1].min()) / 2
    cap = P.police_cap(ch['role'] + '_cap', head_r=0.1)
    cap.scale = (rx / 0.1 * 1.0, ry / 0.1 * 0.98, 1.0)
    cap.location = (cx, cy + 0.008, top - 0.085)
    cap.rotation_euler = (math.radians(-6), 0, 0)
    bpy.context.view_layer.update()
    _bone_parent(cap, arm, [b.name for b in arm.data.bones if 'Head_' in b.name and 'Top' not in b.name][0])
    # hair under the cap: hide the hair that would poke through the crown (keep sideburns/back)
    badge = P.chest_badge(ch['role'] + '_badge')
    top_mesh = ch['parts']['top']
    e = top_mesh.evaluated_get(dg); me = e.to_mesh()
    tco = np.array([top_mesh.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
    # left chest (character's left = +X when facing -Y), at ~1.38 m on a 1.78 m man
    hz = 1.38 * (top + 0.0) / 1.86
    sel = tco[(abs(tco[:, 2] - hz) < 0.03) & (tco[:, 0] - cx > 0.08) & (tco[:, 0] - cx < 0.13)]
    fy = sel[:, 1].min() if len(sel) else -0.12
    badge.location = (cx + 0.105, fy - 0.004, hz)
    bpy.context.view_layer.update()
    _bone_parent(badge, arm, [b.name for b in arm.data.bones if 'Spine2' in b.name][0])
    ch['cap'] = cap; ch['badge'] = badge
    return cap, badge

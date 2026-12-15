"""One in a million - the crowds (row of 5, then 10, then 600 in the square).
Near people (the 5 and the 10) are real rigs with standing mocap idles (CMU idle takes, each started at a different
moment so nobody moves in step). The big crowd (600) is made of posed copies: each cast member is posed with a CMU idle
at a few moments and frozen into a static copy ("prototype"); the 600 are instances of those prototypes, each turned a
little differently, and each instance's clothes get their own colour (Object Info random -> hue).
Cast (repo models): Teen boy (adult-sized, plain shirts), Dancer girl, Rocketbox woman (her own blonde hair; the
red-haired one is "the one"). Jake is not in the crowd (he is "the one" in shots 1-4 and 9)."""
import bpy, math, random, sys, os
import numpy as np
from mathutils import Vector, Matrix
sys.path[:0] = ['/home/user/My-videos/one_in_a_million_short/scripts', '/home/user/My-videos/walmart_short/scripts',
                '/home/user/My-videos/mocap']
import om_common as C, chars, mocap

IDLES = ['idle_still', 'idle_standing', 'idle', 'look_around']


def _hue_random(mat, base_rgb, sat=0.75, val=1.0):
    """plain fabric whose hue is picked per instance (Object Info Random)"""
    m = chars._fabric(mat, base_rgb, 0.82)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    src = b.inputs['Base Color'].links[0].from_socket
    oi = N.new('ShaderNodeObjectInfo'); hs = N.new('ShaderNodeHueSaturation')
    hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
    L.new(oi.outputs['Random'], hs.inputs['Hue']); L.new(src, hs.inputs['Color']); L.new(hs.outputs['Color'], b.inputs['Base Color'])
    return m


def load_teen(height=1.78):
    root, arm, meshes, new = chars._import(chars.TEEN)
    chars._relink_textures(meshes, C.REPO + 'assets/characters/teen_boy/textures')
    for o in meshes:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        if mn == 'outfit_top': o.data.materials[0] = _hue_random('crowd_top', (0.55, 0.12, 0.10), sat=0.9)     # plain: no print
        elif mn == 'outfit_bottom': o.data.materials[0] = _hue_random('crowd_pants', (0.08, 0.09, 0.14), sat=0.35, val=0.85)
    chars._normalize(root, arm, meshes, height)
    chars._finish(root, arm, meshes)
    return root, arm, meshes


def load_girl(height=1.68, v=0):
    """Dancer girl: her texture set is incomplete in the repo (she renders white), so she is dressed by body part like
    walmart_short/chars.make_cop_girl: skin, top (colour per instance), hair, trousers, shoes, eyes"""
    root, arm, meshes, new = chars._import(chars.GIRL)
    if arm.animation_data and arm.animation_data.action:
        a = arm.animation_data.action; arm.animation_data.action = None; bpy.data.actions.remove(a)
    body = meshes[0]
    chars._normalize(root, arm, [body], height)
    dom = chars._dominant_group(body)
    def cls(g):
        g = g.replace('mixamorig:', '')
        if g in ('Head', 'HeadTop_End', 'Neck'): return 'head'
        if 'Hand' in g: return 'hand'
        if g.endswith(('UpLeg', 'Leg')) or g == 'Hips': return 'leg'
        if 'Foot' in g or 'Toe' in g: return 'foot'
        return 'torso'
    head_v = [i for i, g in enumerate(dom) if cls(g) == 'head']
    hair_of = chars._girl_hair(body, head_v)
    geo = chars._split_head(body, head_v, arm, 'mixamorig:Head')
    for i in head_v:
        if hair_of.get(i) is False and geo[i]: hair_of[i] = True
    cats = []
    for p in body.data.polygons:
        cnt = {}
        for i in p.vertices:
            c = cls(dom[i]); cnt[c] = cnt.get(c, 0) + 1
        c = max(cnt, key=cnt.get)
        if c == 'head':
            hv = [hair_of.get(i, False) for i in p.vertices]
            cats.append(5 if 'eye' in hv else (2 if sum(h is True for h in hv) * 2 > len(hv) else 0))
        else: cats.append({'hand': 0, 'leg': 3, 'foot': 4}.get(c, 1))
    _girl_hair_fix(body, arm, cats, hair_of)
    m_skin = chars._skin(f'CrowdSkinG{v}', chars.SKINS[(v * 3 + 4) % len(chars.SKINS)])
    m_top = _hue_random(f'crowd_top_g{v}', (0.12, 0.30, 0.55))
    m_hair = chars._hair(f'CrowdHairG{v}', [(0.012, 0.010, 0.009), (0.20, 0.11, 0.045), (0.05, 0.028, 0.015)][v % 3])
    m_pants = _hue_random(f'crowd_pants_g{v}', (0.06, 0.07, 0.12), sat=0.35, val=0.9)
    m_shoe, _ = chars._bsdf(f'CrowdShoesG{v}', (0.02, 0.02, 0.022), 0.4, spec=0.5)
    m_eye, _ = chars._bsdf(f'CrowdEyeG{v}', (0.03, 0.02, 0.012), 0.15)
    chars._assign_by_category(body, cats, [m_skin, m_top, m_hair, m_pants, m_shoe, m_eye])
    chars._finish(root, arm, [body])
    return root, arm, [body]


def _girl_hair_fix(body, arm, cats, hair_of):
    """her back hair and ponytail are one shell with the head, so they came out skin coloured: head faces that sit
    behind the ears or high on the crown are hair"""
    mw = body.matrix_world
    hb = arm.data.bones.get('mixamorig:Head')
    if hb is None: return
    h = arm.matrix_world @ hb.head_local
    ev = [mw @ body.data.vertices[i].co for i, x in hair_of.items() if x == 'eye']
    if not ev: return
    e = sum(ev, Vector()) / len(ev)
    f = Vector((e.x - h.x, e.y - h.y, 0)).normalized()
    top = max((mw @ body.data.vertices[i].co).z for i in hair_of)
    n = 0
    for p, c in zip(body.data.polygons, list(cats)):
        if c != 0 or not all(i in hair_of for i in p.vertices): continue
        q = mw @ p.center; d = q - h; fwd = d.dot(f)
        if fwd < -0.03 or q.z > e.z + 0.045 or q.z > top - 0.035:
            cats[p.index] = 2; n += 1
    print('GIRL hair faces fixed', n, flush=True)


def load_blonde(height=1.68):
    import om_cast
    rig, body = om_cast.load_woman(height=height, name='Blonde', red=False)
    return rig, rig, body


LOADERS = {'teen': load_teen, 'girl': load_girl, 'blonde': load_blonde}


def idle(arm, clip, offset, frames, at=(0, 0), heading=0.0, fps=24):
    seq = mocap.Sequence(fps=fps)
    _b = mocap.load_clip(clip); L = (len(_b.local) - 1) * _b.frame_time
    need = frames / fps + 0.2; piece = min(6.0, L - 0.6); t = 0.0; i = 0
    while t < need:                                   # pieces, so a short clip never runs out and freezes
        st = (offset + 2.7 * i) % max(0.1, L - piece - 0.1)
        seq.add(clip, start=st, end=st + piece, blend=0.0 if i == 0 else 0.5)
        t += piece - (0 if i == 0 else 0.5); i += 1
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading)
    mocap.fix_floor(arm, res, tol=0.008)
    return res


def _snapshot(meshes, coll, name):
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        e = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=False, depsgraph=dg)
        ob = bpy.data.objects.new(f'{name}_{o.name}', me); ob.matrix_world = e.matrix_world.copy()
        coll.objects.link(ob)


def prototypes(kinds=('teen', 'girl', 'blonde'), poses=3, seed=3):
    """posed static copies, one collection each (not linked to the scene; used as instances)"""
    rnd = random.Random(seed); out = []
    for k in kinds:
        root, arm, meshes = LOADERS[k]()
        for p in range(poses):
            clip = IDLES[(p + len(out)) % len(IDLES)]
            idle(arm, clip, rnd.uniform(0.5, 4.0), 4)
            bpy.context.scene.frame_set(2)
            coll = bpy.data.collections.new(f'proto_{k}_{p}')
            _snapshot(meshes, coll, coll.name)
            out.append(coll)
        objs = set(meshes) | {arm, root} | set(root.children_recursive)
        for o in objs:
            if o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    return out


def spots(n, x0, x1, y0, y1, spacing=0.78, keep_out=(), seed=7):
    """n jittered spots in the box, at least `spacing` apart, away from keep_out discs [(x, y, r)]"""
    rnd = random.Random(seed); pts = []
    nx = int((x1 - x0) / spacing); ny = int((y1 - y0) / spacing)
    cells = [(x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny) for i in range(nx) for j in range(ny)]
    rnd.shuffle(cells)
    for cx, cy in cells:
        x = cx + rnd.uniform(-0.2, 0.2) * spacing; y = cy + rnd.uniform(-0.2, 0.2) * spacing
        if any((x - kx) ** 2 + (y - ky) ** 2 < kr * kr for kx, ky, kr in keep_out): continue
        ex = (x - (x0 + x1) / 2) / ((x1 - x0) / 2); ey = (y - (y0 + y1) / 2) / ((y1 - y0) / 2)
        if ex * ex + ey * ey > rnd.uniform(1.0, 1.35) ** 2: continue        # rounded, ragged edge (not a rectangle)
        pts.append((x, y))
        if len(pts) >= n: break
    return pts


def big_crowd(protos, pts, seed=11, face=(0.0, -1.0), spread=40.0):
    """instances of the prototypes at the spots; they mostly face `face` (default south, toward the camera side)"""
    rnd = random.Random(seed)
    root = C.link(bpy.data.objects.new('crowd600', None))
    base = math.atan2(face[0], -face[1])
    obs = []
    for i, (x, y) in enumerate(pts):
        o = bpy.data.objects.new(f'crowd_{i:03d}', None)
        o.instance_type = 'COLLECTION'; o.instance_collection = protos[rnd.randrange(len(protos))]
        o.location = (x, y, 0); o.rotation_euler = (0, 0, base + math.radians(rnd.uniform(-spread, spread)))
        s = rnd.uniform(0.95, 1.05); o.scale = (s, s, s)
        o.parent = root; bpy.context.scene.collection.objects.link(o); obs.append(o)
    return root, obs


CALM = ['idle_still', 'idle_standing']     # the near people stand still (no bending over or looking about)


def near_people(kinds_spots, frames, seed=5):
    """real rigs with idles. kinds_spots: [(kind, (x, y), heading_deg)] -> [(arm, meshes)]"""
    rnd = random.Random(seed); out = []
    for i, (k, (x, y), hd) in enumerate(kinds_spots):
        root, arm, meshes = LOADERS[k]()
        clip = CALM[i % len(CALM)]
        idle(arm, clip, rnd.uniform(0.3, 3.0), frames, at=(x, y), heading=hd)
        for o in meshes: o['oim_rnd'] = rnd.random()
        out.append((arm, meshes))
    return out


# ------------------------------------------------------------------ lively crowd (owner: "people are too idle")
# Every person now moves the whole time: chatting with their hands (teaching / point), laughing, looking around, checking
# or answering a phone, shrugging, waving hello, a cheer now and then. Each one runs its own playlist of real CMU clips
# (random order, random part of each clip, cross-faded), so nobody moves in step. Root travel is damped so people stay on
# their spot (no wandering into a neighbour).
LIVELY = ['point', 'laugh', 'look_around', 'laugh_2', 'look_at_device', 'phone_answer', 'shrug_2', 'wave_hello',
          'cheer', 'point', 'laugh', 'idle_standing']
MEDIUM = ['look_at_device', 'shrug_2', 'idle_standing', 'phone_answer', 'idle_still']   # near Jake: upright, hands close


class PinSeq:
    """a mocap.Sequence whose root (hips) travel across the floor is scaled down to `keep` (people stay on their spot)"""
    def __init__(self, seq, keep=0.3):
        self.seq, self.keep = seq, keep; self.fps = seq.fps; self.items = seq.items

    def build(self):
        ref, loc, root, marks = self.seq.build()
        root = root.copy(); r0 = root[0, :2].copy()
        root[:, :2] = r0 + (root[:, :2] - r0) * self.keep
        return ref, loc, root, marks


_CLIP_LEN = {}


def _clip_len(c):
    if c not in _CLIP_LEN:
        b = mocap.load_clip(c); _CLIP_LEN[c] = (len(b.local) - 1) * b.frame_time
    return _CLIP_LEN[c]


def lively(arm, seed, frames, at=(0, 0), heading=0.0, pool=LIVELY, fps=24):
    rnd = random.Random(seed); seq = mocap.Sequence(fps=fps)
    need = frames / fps + 0.3; t = 0.0; last = None; first = True; names = []
    while t < need:
        c = rnd.choice([p for p in pool if p != last]); L = _clip_len(c)
        piece = min(L - 0.2, rnd.uniform(2.6, 5.0)); st = rnd.uniform(0.0, max(0.0, L - piece - 0.1))
        seq.add(c, start=st, end=st + piece, blend=0.0 if first else 0.6)
        t += piece - (0.0 if first else 0.6); first = False; last = c; names.append(c)
    res = mocap.apply(arm, PinSeq(seq), start_frame=1, at=at, heading=heading)
    import om_fix
    om_fix.ground(arm, res, tol=0.004)          # feet on the floor every frame (the clip blends float or sink)
    return res, names


def _pb(arm, n):
    return arm.pose.bones.get(n) or arm.pose.bones.get('mixamorig:' + n)


REACH = ['LeftHand', 'RightHand', 'LeftForeArm', 'RightForeArm']
BODY = ['Hips', 'Spine1', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot'] + REACH


def tracks(arm, frames, names=BODY, step=2):
    """world positions of a few bones (frames, bones, 3) every `step` frames"""
    sc = bpy.context.scene; out = []
    for f in range(1, frames + 1, step):
        sc.frame_set(f)
        out.append([tuple(arm.matrix_world @ _pb(arm, n).head) if _pb(arm, n) else (0, 0, -9) for n in names])
    return np.array(out)


def res_tracks(res, frames, names=BODY, step=2):
    """the same bone tracks straight from the retarget result (no scene evaluation: fast)"""
    P = mocap.target_fk(res.T, res.M, res.hips)
    idx = [res.T.map.get(n, res.T.map['Hips']) for n in names]
    P = P[:, idx]
    if len(P) < frames: P = np.concatenate([P, np.repeat(P[-1:], frames - len(P), 0)])
    return P[:frames:step]


def animated_prototypes(frames, variants=6, kinds=('teen', 'girl', 'blonde'), seed=21):
    """moving prototypes: each is a whole rig + meshes in its own collection (not in the scene), used as instances.
    Returns [(collection, local bone tracks (F, B, 3) relative to the rig at the origin facing -Y)]"""
    rnd = random.Random(seed); out = []
    for k in kinds:
        for v in range(variants):
            r = LOADERS[k](v=v) if k == 'girl' else LOADERS[k]()
            root, arm, meshes = r
            meshes = meshes if isinstance(meshes, list) else [meshes]
            res, names = lively(arm, rnd.randrange(10 ** 6), frames)
            tr = res_tracks(res, frames)
            coll = bpy.data.collections.new(f'proto_{k}_{v}')
            objs = {arm, root} | set(meshes) | set(root.children_recursive)
            for o in objs:
                for c in list(o.users_collection): c.objects.unlink(o)
                coll.objects.link(o)
            print('PROTO', coll.name, names[:6], flush=True)
            out.append((coll, tr))
    return out


def _world(tr, x, y, yaw, s):
    c, si = math.cos(yaw), math.sin(yaw)
    X = tr[..., 0] * s; Y = tr[..., 1] * s
    return np.stack([X * c - Y * si + x, X * si + Y * c + y, tr[..., 2] * s], -1)


def lively_crowd(protos, pts, seed=11, face=(0.0, -1.0), spread=40.0, fixed=(), gap=0.20, n=600):
    """instances at the spots, each given a moving prototype and a turn such that no two people (nor a `fixed` person:
    world tracks of a real rig, same frame sampling) come closer than `gap` between any bones at any frame.
    A spot that can't be made clear with any prototype/turn is left empty."""
    rnd = random.Random(seed); base = math.atan2(face[0], -face[1])
    nb = len(BODY); ri = [BODY.index(n) for n in REACH]
    placed = []                                       # (x, y, world tracks)
    from collections import defaultdict
    grid = defaultdict(list)
    def near(x, y):
        gx, gy = int(math.floor(x / 2.0)), int(math.floor(y / 2.0))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1): yield from grid[(gx + i, gy + j)]
    def clear(W, x, y):
        for P in list(near(x, y)) + list(fixed):
            A = W[:, ri][:, :, None, :] - P[:, None, :, :]          # my hands vs all their bones
            B = P[:, ri][:, :, None, :] - W[:, None, :, :]          # their hands vs all my bones
            if np.sqrt((A ** 2).sum(-1)).min() < gap or np.sqrt((B ** 2).sum(-1)).min() < gap: return False
            C_ = W[:, :, None, :2] - P[:, None, :, :2]                # bodies (hips/spine/head) too close
            if np.sqrt((C_[:, :3, :3] ** 2).sum(-1)).min() < 0.40: return False
        return True
    root = C.link(bpy.data.objects.new('crowd600', None)); obs = []; skipped = 0
    fixed = [np.asarray(f) for f in fixed]
    for i, (x, y) in enumerate(pts):
        if len(obs) >= n: break
        order = list(range(len(protos))); rnd.shuffle(order); ok = None
        yaw0 = base + math.radians(rnd.uniform(-spread, spread)); s = rnd.uniform(0.95, 1.05)
        for pi in order:
            for dy in (0, 35, -35, 70, -70):
                yaw = yaw0 + math.radians(dy)
                W = _world(protos[pi][1], x, y, yaw, s)
                if clear(W, x, y): ok = (pi, yaw, W); break
            if ok: break
        if ok is None: skipped += 1; continue
        pi, yaw, W = ok
        o = bpy.data.objects.new(f'crowd_{i:03d}', None)
        o.instance_type = 'COLLECTION'; o.instance_collection = protos[pi][0]
        o.location = (x, y, 0); o.rotation_euler = (0, 0, yaw); o.scale = (s, s, s)
        o.parent = root; bpy.context.scene.collection.objects.link(o); obs.append(o)
        grid[(int(math.floor(x / 2.0)), int(math.floor(y / 2.0)))].append(W)
    print(f'CROWD placed {len(obs)} skipped {skipped}', flush=True)
    return root, obs


CC_MAP = {'Hips': 'CC_Base_Hip', 'Spine1': 'CC_Base_Spine01', 'Head': 'CC_Base_Head', 'LeftArm': 'CC_Base_L_Upperarm',
          'RightArm': 'CC_Base_R_Upperarm', 'LeftLeg': 'CC_Base_L_Calf', 'RightLeg': 'CC_Base_R_Calf',
          'LeftFoot': 'CC_Base_L_Foot', 'RightFoot': 'CC_Base_R_Foot', 'LeftHand': 'CC_Base_L_Hand',
          'RightHand': 'CC_Base_R_Hand', 'LeftForeArm': 'CC_Base_L_Forearm', 'RightForeArm': 'CC_Base_R_Forearm'}


def cc_tracks(arm, frames):
    return tracks(arm, frames, names=[CC_MAP[n] for n in BODY])


def _pair_min(W, P):
    """closest distance between my hands/forearms and any of their bones, or theirs and mine: (metres, frame index)"""
    ri = [BODY.index(n) for n in REACH]
    A = np.sqrt(((W[:, ri][:, :, None, :] - P[:, None, :, :]) ** 2).sum(-1)).min(axis=(1, 2))
    B = np.sqrt(((P[:, ri][:, :, None, :] - W[:, None, :, :]) ** 2).sum(-1)).min(axis=(1, 2))
    m = np.minimum(A, B); return float(m.min()), int(m.argmin())


def _clear_pair(W, P, gap):
    return _pair_min(W, P)[0] >= gap


def lively_near(kinds_spots, frames, fixed=(), seed=5, gap=0.26):
    """the row of 5 / the 5 behind: real rigs, each with its own lively (but not wild) playlist; a playlist whose hands
    would come within `gap` of a neighbour or of a `fixed` person (Jake) is replaced by another one."""
    rnd = random.Random(seed); out = []; placed = [np.asarray(f) for f in fixed]
    for i, (k, (x, y), hd) in enumerate(kinds_spots):
        root, arm, meshes = LOADERS[k](v=i) if k == 'girl' else LOADERS[k]()
        meshes = meshes if isinstance(meshes, list) else [meshes]
        for attempt in range(12):
            res, names = lively(arm, rnd.randrange(10 ** 6), frames, at=(x, y), heading=hd, pool=MEDIUM)
            W = res_tracks(res, frames)
            mins = [_pair_min(W, P) for P in placed]
            if all(m >= gap for m, _ in mins): break
            j = int(np.argmin([m for m, _ in mins]))
            print('NEAR', i, 'closest to', j, 'min %.3f at frame %d' % (mins[j][0], 1 + 2 * mins[j][1]), names[:4], flush=True)
        placed.append(W)
        for o in meshes: o['oim_rnd'] = rnd.random()
        out.append((arm, meshes))
    return out, placed

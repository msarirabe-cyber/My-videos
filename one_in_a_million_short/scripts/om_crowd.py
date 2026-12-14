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
    m_skin = chars._skin(f'CrowdSkinG{v}', chars.SKINS[(v * 3 + 4) % len(chars.SKINS)])
    m_top = _hue_random(f'crowd_top_g{v}', (0.12, 0.30, 0.55))
    m_hair = chars._hair(f'CrowdHairG{v}', [(0.012, 0.010, 0.009), (0.20, 0.11, 0.045), (0.05, 0.028, 0.015)][v % 3])
    m_pants = _hue_random(f'crowd_pants_g{v}', (0.06, 0.07, 0.12), sat=0.35, val=0.9)
    m_shoe, _ = chars._bsdf(f'CrowdShoesG{v}', (0.02, 0.02, 0.022), 0.4, spec=0.5)
    m_eye, _ = chars._bsdf(f'CrowdEyeG{v}', (0.03, 0.02, 0.012), 0.15)
    chars._assign_by_category(body, cats, [m_skin, m_top, m_hair, m_pants, m_shoe, m_eye])
    chars._finish(root, arm, [body])
    return root, arm, [body]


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
        if ex * ex + ey * ey > rnd.uniform(0.85, 1.25) ** 2: continue        # rounded, ragged edge (not a rectangle)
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

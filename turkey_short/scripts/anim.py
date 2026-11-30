"""turkey_short character loading + 100% mocap animation (see ../ACTIONS.md).

Frames: video time t -> frame round(t*30)+1. Scene A = beat 1 (frames 1-75), scene B = beats 2-8 (71-609).
"""
import os, sys, math
import numpy as np
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(REPO, 'mocap'), os.path.join(REPO, 'swing_short', 'scripts')):
    if p not in sys.path:
        sys.path.insert(0, p)
import mocap
import handpose as HP

FPS = 30
CAST = os.environ.get('CAST_DIR', os.path.join(REPO, 'assets', 'characters', 'cast'))
ROLE = {'idiot': 'lead_man', 'wife': 'woman', 'kid': 'kid', 'grandma': 'old_woman'}
HEIGHT = {'idiot': 1.75, 'wife': 1.66, 'kid': 1.28, 'grandma': 1.58}


def F(t):
    return int(round(t * FPS)) + 1


# ------------------------------------------------------------------ loading
def _blend_for(role):
    d = os.path.join(CAST, ROLE[role])
    name = ROLE[role]
    for c in (f'{name}.blend', f'{name}_turkey.blend'):
        p = os.path.join(d, c)
        if os.path.exists(p):
            return p, d
    if os.environ.get('TURKEY_DEV') and role == 'idiot':   # layout tests only, never for a render
        return os.path.join(REPO, 'assets/characters/mh_cast/idiot.blend'), os.path.join(REPO, 'assets/characters/mh_cast')
    raise FileNotFoundError(f'cast/{name} is not finished yet ({d})')


def load(role, outfit=None):
    """append the character from its cast .blend WITH its collections (outfit collections keep working);
    relative texture paths are made absolute. returns dict(rig, meshes, objs, dir, scripts, role)"""
    path, d = _blend_for(role)
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = list(src.collections)
        dst.objects = list(src.objects)
    cols = [c for c in dst.collections if c is not None]
    child = set()
    for c in cols:
        for k in c.children:
            child.add(k.name)
    holder = bpy.data.collections.new(role); bpy.context.scene.collection.children.link(holder)
    for c in cols:
        if c.name not in child:
            holder.children.link(c)
    incol = set()
    for c in cols:
        incol |= set(c.all_objects)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o not in incol and not o.users_collection:
            holder.objects.link(o)
    for im in bpy.data.images:                      # repoint textures that don't exist here
        if im.source != 'FILE' or not im.filepath or im.packed_file is not None:
            continue
        if os.path.exists(bpy.path.abspath(im.filepath)):
            continue
        base = os.path.basename(im.filepath.replace('\\', '/'))
        for cand in (os.path.join(d, 'textures', base), os.path.join(d, base)):
            if os.path.exists(cand):
                im.filepath = cand; im.reload(); break
        else:
            print('missing texture', role, im.filepath)
    rig = [o for o in objs if o.type == 'ARMATURE'][0]
    def under_rig(o):
        while o is not None:
            if o == rig:
                return True
            o = o.parent
        return False
    for o in list(objs):                             # library test props (chairs, steps ...) are not the character
        if o.type == 'MESH' and not under_rig(o):
            objs.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in objs if o.type == 'MESH']
    if rig.animation_data:
        rig.animation_data.action = None
    sd = os.path.join(d, 'scripts')
    ch = dict(rig=rig, meshes=meshes, objs=objs, dir=d, scripts=sd, role=role)
    if outfit:
        set_outfit(ch, outfit)
    return ch


def char_module(ch, names):
    """import the first of `names` found in the character's scripts/ (their own API)"""
    import importlib.util
    if ch['scripts'] not in sys.path:
        sys.path.insert(0, ch['scripts'])
    for n in names:
        p = os.path.join(ch['scripts'], n + '.py')
        if os.path.exists(p):
            spec = importlib.util.spec_from_file_location(n + '_' + ch['role'], p)
            m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            return m
    return None


def set_outfit(ch, key):
    """the character's own outfit switch (lead.py / outfits.py / look_*.py)"""
    import inspect, glob
    names = ['lead', 'outfits'] + [os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ch['scripts'], 'look_*.py'))]
    for n in names:
        m = char_module(ch, [n])
        if m is None or not hasattr(m, 'set_outfit'):
            continue
        first = list(inspect.signature(m.set_outfit).parameters)[0]
        if first in ('r', 'rig'):
            m.set_outfit(ch['rig'], key)
        else:
            m.set_outfit(key, ch['rig'])
        return True
    return False


def face_module(ch):
    """the character's own face.py (cast/<name>/scripts/face.py)"""
    import importlib.util
    p = os.path.join(ch['scripts'], 'face.py')
    spec = importlib.util.spec_from_file_location('face_' + ch['role'], p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ motion post-processing
def orthonormal(M):
    u, _, vt = np.linalg.svd(M)
    R = u @ vt
    bad = np.linalg.det(R) < 0
    if bad.any():
        u[bad, :, -1] *= -1; R = u @ vt
    return R


def smooth(res, sigma=1.5):
    """Gaussian smoothing of every bone rotation + hips (jitter scan)"""
    sh = res.M.shape
    res.M = orthonormal(mocap.smooth(res.M.reshape(sh[0], -1), sigma).reshape(sh))
    res.hips = mocap.smooth(res.hips, sigma)


def upright(res):
    res.M = HP.upright(res.T, res.M, res.hips)


def head_turn(res, f0, f1, yaw=0.0, pitch=0.0, shake=0.0):
    """small eased head/neck turn on top of mocap (allowed): yaw/pitch ramp in over f0..f1 and hold;
    shake = one slow left-right head shake of +-shake degrees inside f0..f1 (then back to centre)."""
    T, M = res.T, res.M
    t = np.arange(len(M))
    ramp = np.clip((t - f0) / max(f1 - f0, 1), 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)
    P = mocap.target_fk(T, M, res.hips)
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    side[:, 2] = 0; side /= np.linalg.norm(side, axis=1, keepdims=True)
    inside = (t >= f0) & (t <= f1)
    u = np.clip((t - f0) / max(f1 - f0, 1), 0, 1)
    sh = np.where(inside, np.sin(u * 2 * math.pi) * np.sin(u * math.pi), 0.0)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None:
            continue
        ay = np.radians(yaw * share) * ramp + np.radians(shake * share) * sh
        ap = np.radians(pitch * share) * ramp
        sub = HP._subtree(T, ib)
        for f in range(len(M)):
            if ay[f] == 0 and ap[f] == 0:
                continue
            R = mocap.rot_axis([0, 0, 1.0], ay[f]) @ mocap.rot_axis(side[f], -ap[f])
            for i in sub:
                M[f, i] = R @ M[f, i]
    res.M = M


def finish(res, start, extra=None):
    smooth(res, 1.6)
    upright(res)
    if extra:
        extra(res)
    smooth(res, 0.8)
    return HP.write_exact(res, start)


# ------------------------------------------------------------------ sequences (ACTIONS.md)
def seq_idiot_A():
    """beat 1 (0-2.5 s): standing on the driveway facing the burning garage - scared (calm section -> recoil)"""
    s = mocap.Sequence(FPS)
    s.add('scared', start=1.15, end=3.8)
    return s


def seq_idiot_B():
    """beats 2-8 from t=2.34 (frame 71)"""
    s = mocap.Sequence(FPS)
    s.add('pick_up_box', start=2.64, end=3.96)                         # carry the turkey into the garage
    s.add('pick_up_box', start=3.96, end=4.95, blend=0.2)              # set it down on the stand
    s.add('idle_still', start=1.0, end=5.35, blend=0.4)                # waits (turkey macro beat)
    s.add('pick_up_box', start=1.9, end=2.64, blend=0.4)               # picks up rack+turkey by the rod
    s.add('pick_up_box', start=3.3, end=4.08, blend=0.25)              # steps to the pot, lowers
    s.add('pick_up_box', start=4.04, end=4.12, speed=0.15, blend=0.1)  # holds it in the oil, watching
    s.add('surprised', start=3.3, end=4.1, blend=0.15)                 # fireball: startled jump back
    s.add('scared', start=2.0, end=3.4, blend=0.3)
    s.add('run_short', blend=0.4, turn=240)                            # bolts out of the garage
    s.add('run_to_stop', blend=0.1)
    s.add('walk_sad', start=0.9, end=2.6, blend=0.4, turn=7)           # walks up to his family
    s.add('sad', start=0.0, end=1.95, speed=0.365, blend=0.5)           # stands, shoulders down
    return s


IDIOT_B_AT = (0.45, -1.40)
IDIOT_B_HEADING = 285
FAMILY_C = np.array([-3.4, -8.3])           # wife; idiot ends ~(-1.5, -6.7)


class rigs_only:
    """speed: hide every mesh/volume/curve in the viewport while scripts step through frames
    (only armatures get evaluated); restores the visibility after"""
    def __enter__(self):
        self.h = [o for o in bpy.data.objects if o.type in ('MESH', 'VOLUME', 'CURVE', 'CURVES') and not o.hide_viewport]
        for o in self.h:
            o.hide_viewport = True
        return self

    def __exit__(self, *a):
        for o in self.h:
            o.hide_viewport = False

"""impossible_long: screen positions (pixels of the 1280x720 render) of the points the red lines and arrows hang on,
for every frame of each overlay window.  python il_points.py -- SCENE.blend OUT.json"""
import bpy, sys, os, json, math
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as w2c
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'impossible_long/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'blue_eyes_short/scripts']
import il_scene as S
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene; cam = sc.camera; W, H = sc.render.resolution_x, sc.render.resolution_y
CAST = json.loads(sc['cast']); AN = S.AN; T = S.T; Z = V((0, 0, 1))


def arm(k): return bpy.data.objects[CAST[k]['arm']]


def bname(k, part, side=None):
    s, S1 = (side or 'L')[0], {'L': 'Left', 'R': 'Right'}[(side or 'L')[0]]
    c = dict(shoulder=[f'{S1}Arm', f'mixamorig:{S1}Arm', f'CC_Base_{s}_Upperarm'],
             elbow=[f'{S1}ForeArm', f'mixamorig:{S1}ForeArm', f'CC_Base_{s}_Forearm'],
             hand=[f'{S1}Hand', f'mixamorig:{S1}Hand', f'CC_Base_{s}_Hand'],
             middle1=[f'{S1}HandMiddle1', f'mixamorig:{S1}HandMiddle1', f'CC_Base_{s}_Mid1'],
             ring1=[f'{S1}HandRing1', f'mixamorig:{S1}HandRing1', f'CC_Base_{s}_Ring1'],
             ring2=[f'{S1}HandRing2', f'mixamorig:{S1}HandRing2', f'CC_Base_{s}_Ring2'],
             middle2=[f'{S1}HandMiddle2', f'mixamorig:{S1}HandMiddle2', f'CC_Base_{s}_Mid2'],
             neck=['Neck', 'mixamorig:Neck', 'CC_Base_NeckTwist01'], hips=['Hips', 'mixamorig:Hips', 'CC_Base_Hip'],
             spine2=['Spine2', 'mixamorig:Spine2', 'CC_Base_Spine02'], head=[CAST[k]['head']])[part]
    pb = arm(k).pose.bones
    n = next((x for x in c if x in pb), None)
    if n is None: raise KeyError((k, part, side, [b.name for b in pb][:60]))
    return n


def J(k, part, side=None, tail=False):
    o = arm(k); pb = o.pose.bones[bname(k, part, side)]; return o.matrix_world @ (pb.tail if tail else pb.head)


def FWD(k): h = S.SPOT[k][2]; return V((math.sin(math.radians(h)), -math.cos(math.radians(h)), 0))


def odd_head(k):
    a_, b_ = J(k, 'head'), J(k, 'head', tail=True); return (b_ - a_).z < 0.06 or (b_ - a_).length > 0.3


def HEADC(k):
    """middle of the head (as il_render's HEAD): for rigs whose bone tails point anywhere, 9 cm above the head joint"""
    a_, b_ = J(k, 'head'), J(k, 'head', tail=True)
    return a_ + Z * 0.09 if odd_head(k) else (a_ + b_) / 2


def px(p):
    q = w2c(sc, cam, p); return [round(q.x * W, 1), round((1 - q.y) * H, 1), round(q.z, 3)]


def eyes(k, up=None, fw=0.085, half=0.032):
    pb = arm(k).pose.bones
    for l_, r_ in (('CC_Base_L_Eye', 'CC_Base_R_Eye'), ('eye.L', 'eye.R')):
        if l_ in pb and r_ in pb:
            f = FWD(k)
            return arm(k).matrix_world @ pb[l_].head + f * 0.012, arm(k).matrix_world @ pb[r_].head + f * 0.012
    return eyes_guess(k, up, fw, half)


def eyes_guess(k, up=None, fw=0.085, half=0.032):
    c = HEADC(k); f = FWD(k); L = Z.cross(f).normalized()
    if up is None: up = 0.0 if odd_head(k) else 0.035
    return c + f * fw + Z * up + L * half, c + f * fw + Z * up - L * half


def mirror_plane():
    c, n = CAST['mir']['plane']; return V(c), V(n)


def clip_centre():
    """the nose clip: middle of its two pads (bounding boxes, in the world)"""
    ps = []
    for n in ('clip_pad_L', 'clip_pad_R'):
        o = bpy.data.objects[n]; bb = [o.matrix_world @ V(c) for c in o.bound_box]; ps.append(sum(bb, V()) / 8)
    return (ps[0] + ps[1]) / 2


# windows: name -> (t0, t1, function(t) -> dict of named world points)
def win():
    w = {}
    w['palm'] = (AN['shoulder'][0] - 0.1, AN['you1'][1] + 0.15,
                 lambda: dict(a=(J('palm', 'hand', 'L') + J('palm', 'middle1', 'L')) / 2, b=J('palm', 'shoulder', 'L') + Z * 0.03))
    w['pinch'] = (AN['nose1'][0] - 0.1, AN['cant1'][1] + 0.2,
                  lambda: dict(a=clip_centre()))
    ph = lambda: bpy.data.objects[CAST['sub']['phone']].matrix_world.translation.copy()
    w['sub'] = (AN['button'][0] - 0.1, S.TAP + 0.5, lambda: dict(a=ph()))
    w['ring'] = (AN['tendon'][0] - 0.1, AN['middle2'][1] + 0.3,
                 lambda: dict(a=J('ring', 'ring1', 'R'), b=J('ring', 'middle1', 'R'), c=J('ring', 'ring2', 'R'), d=J('ring', 'middle2', 'R')))
    w['back'] = (AN['straight'][0] - 0.1, AN['flat'][1] if False else AN['straight'][1] + 0.9,
                 lambda: dict(a=J('coat', 'hips') + Z * 0.05, b=J('coat', 'neck')))
    w['balance'] = (AN['balance'][0] - 0.1, AN['chair2'][1] + 0.3,
                    lambda: dict(a=J('coat', 'spine2'), b=J('coat', 'hips') - Z * 0.20))
    w['throat'] = (AN['flap'][0] - 0.1, AN['swallow2'][1] + 0.25,
                   lambda: dict(a=(J('swal', 'neck') + J('swal', 'head')) / 2 + FWD('swal') * 0.055))
    w['eyes'] = (AN['eyes1'][0] - 0.1, AN['open_'][1] + 0.3, lambda: dict(zip(('a', 'b'), eyes('snz'))))
    w['elbows'] = (AN['elbows'][0] - 0.1, AN['far'][1] + 0.35, lambda: dict(a=J('elb', 'elbow', 'L'), b=J('elb', 'elbow', 'R')))
    w['mirror'] = (AN['left3'][0] - 0.15, AN['never'][1] + 0.1, lambda: dict(zip(('a', 'b'), eyes('mir'))))
    w['kiss'] = (AN['elbow2'][0] - 0.1, AN['nobody'][1] + 0.4, lambda: kiss_pts())
    return w


def kiss_pts():
    m = HEADC('host') + FWD('host') * 0.10 - Z * 0.035
    e = min((J('host', 'elbow', s) for s in 'LR'), key=lambda p: (p - m).length)
    return dict(a=e, b=m)


MP = None
try: MP = mirror_plane()
except Exception as e: print('MIRROR plane not found', e, flush=True)
out = {}
for name, (t0, t1, fn) in win().items():
    fr = {}
    for f in range(T(t0), T(t1) + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        pts = fn()
        if name == 'mirror' and MP:
            c0, n = MP
            pts = {k: p - 2 * (p - c0).dot(n) * n for k, p in pts.items()}   # the reflected eyes, seen in the glass
        fr[f] = {k: px(p) for k, p in pts.items()}
    out[name] = dict(t0=t0, t1=t1, f0=T(t0), f1=T(t1), frames=fr)
    print('PTS', name, T(t0), T(t1), fr.get(T(t0)), flush=True)
MS = [(T(AN['left3'][0] - 0.1), T(AN['left3'][1] + 0.2), 'L'), (T(AN['right'][0] - 0.05), T(AN['right'][1] + 0.45), 'R')]
json.dump(dict(W=W, H=H, win=out, mirror_sides=MS), open(a[1], 'w'))
os._exit(0)

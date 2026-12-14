"""
phone_mocap.py - turn a phone video of a real person into a mocap clip that
mocap.py can use exactly like the CMU clips (same joint names, Y-up, frame 0 =
T-pose, 30 fps, same units). Foot planting, floor fixes, the arm/body fix and
every check in mocap.py then work on it, on any rig mocap.py supports (Mixamo
rigs such as the teen boy, Biped rigs such as the Rocketbox mom ...).

    # 1. film it (see "Filming" below), then in the repo:
    python3 mocap/phone_mocap.py my_dance.mp4 --name my_dance \
        --category dance --notes "owner dancing, 11 s"
    # -> mocap/clips/my_dance.bvh and a new row in mocap/clips.csv
    # 2. use it like any other clip
    seq = mocap.Sequence(30); seq.add("my_dance", start=0.5, end=8.0)

The body tracking is done by vid2anim (MIT licence; MediaPipe; runs on CPU, no GPU),
in the same Python 3.11 venv as bpy:
    git clone https://github.com/mehulcode12/vid2anim
    pip install -e vid2anim
    apt-get install -y libgles2 libegl1     # MediaPipe fails silently without these
Instead of a video you can pass a motion.npz made by `vid2anim extract`.
Needs only numpy (+ mocap.py next to it); Blender is not needed for the conversion.

How the conversion works
  * joint positions are resampled to 30 fps and smoothed (Gaussian, a few frames)
  * every frame, each bone's rotation is solved from the tracked positions:
    hips/chest from the hip and shoulder lines, knees/elbows with their bend
    plane (so the knee always points the right way), hands from the wrist,
    middle finger, index and pinky (half of the hand twist goes to the forearm
    so the wrist doesn't twist like a candy wrapper); a knee or elbow that the
    tracking bends backwards is straightened
  * the motion is written on the skeleton of a CMU clip (default `walk`): same
    joints, offsets, units and T-pose frame 0, so phone and CMU clips can be
    chained and cross-faded in one mocap.Sequence
  * the phone gives no toe or ear data: feet are kept flat in the hips' heading
    (mocap.foot_plant fixes the contacts) and the head follows the neck->nose line
  * hips height = lowest foot on the floor every frame (a jump stays on the
    floor - film jumps with a CMU clip instead); sideways/forward travel comes
    from vid2anim's camera-space root, smoothed

Filming (the phone is the mocap suit)
  * whole body in frame the whole time, head to feet, phone still (tripod or
    leaning on something), at hip height, 3-4 m away
  * plain background, good light, fitted clothes, no long coat/dress
  * face the phone or 3/4 to it; turning fully away makes the arms guess
  * one person in frame; 25-60 fps is fine; keep a clip under ~30 s
  * start and end standing still for a second (easy blending)
"""
import os, sys, csv, argparse, subprocess, tempfile, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
UNIT = 0.056444          # metres per cgspeed CMU BVH unit (so clips mix with CMU clips)
FPS = 30

# vid2anim joint names we read
NEED = ['hips', 'spine', 'spine1', 'chest', 'neck', 'head',
        'left_arm', 'left_forearm', 'left_hand', 'left_middle', 'left_fingers', 'left_pinky',
        'right_arm', 'right_forearm', 'right_hand', 'right_middle', 'right_fingers', 'right_pinky',
        'left_upleg', 'left_leg', 'left_foot', 'right_upleg', 'right_leg', 'right_foot']

# ---------------------------------------------------------------- maths
def nrm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def frame_from(a, b, a0, b0):
    """rotation [F,3,3] taking rest vectors (a0 exact, b0 as close as possible)
    onto observed (a exact, b as close as possible)"""
    def basis(x, y):
        x = nrm(x); z = nrm(np.cross(x, y)); y = np.cross(z, x)
        return np.stack([x, y, z], -1)
    A = basis(a, b)
    B = basis(np.broadcast_to(a0, a.shape), np.broadcast_to(b0, b.shape))
    return A @ np.swapaxes(B, -1, -2)


def swing(a, b):
    """minimal rotation [F,3,3] taking unit vectors a onto b"""
    a, b = nrm(a), nrm(b)
    v = np.cross(a, b); c = (a * b).sum(-1)
    K = np.zeros(a.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2] = -v[..., 2], v[..., 1]
    K[..., 1, 0], K[..., 1, 2] = v[..., 2], -v[..., 0]
    K[..., 2, 0], K[..., 2, 1] = -v[..., 1], v[..., 0]
    f = (1.0 / (1.0 + np.maximum(c, -0.999)))[..., None, None]
    return np.eye(3) + K + K @ K * f


def axis_rot(k, ang):
    k = nrm(k); s = np.sin(ang)[..., None, None]; c = np.cos(ang)[..., None, None]
    K = np.zeros(k.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2] = -k[..., 2], k[..., 1]
    K[..., 1, 0], K[..., 1, 2] = k[..., 2], -k[..., 0]
    K[..., 2, 0], K[..., 2, 1] = -k[..., 1], k[..., 0]
    return np.eye(3) + s * K + (1 - c) * (K @ K)


def gauss(x, sigma):
    if sigma <= 0:
        return x
    r = int(3 * sigma + 0.5); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)])
    out = np.empty_like(x)
    for i in range(len(x)):
        out[i] = np.tensordot(k, pad[i:i + 2 * r + 1], axes=(0, 0))
    return out


def euler_zyx(R):
    """R = Rz(z) Ry(y) Rx(x) -> degrees (z, y, x), matching mocap.py's reader"""
    y = np.arcsin(np.clip(-R[..., 2, 0], -1, 1))
    z = np.arctan2(R[..., 1, 0], R[..., 0, 0])
    x = np.arctan2(R[..., 2, 1], R[..., 2, 2])
    return np.degrees(np.unwrap(np.stack([z, y, x], -1), axis=0))


# ---------------------------------------------------------------- loading
def run_vid2anim(video, workdir):
    out = os.path.join(workdir, 'motion.npz')
    exe = shutil.which('vid2anim') or os.path.join(os.path.dirname(sys.executable), 'vid2anim')
    if not os.path.exists(exe) and not shutil.which('vid2anim'):
        sys.exit('vid2anim is not installed - see the top of phone_mocap.py')
    cmd = [exe, 'extract', '--input', video, '--engine', 'mediapipe', '--output', out]
    print('running:', ' '.join(cmd))
    subprocess.run(cmd, check=True)
    return out


def load_motion(path):
    d = np.load(path, allow_pickle=True)
    missing = [j for j in NEED if 'joint_' + j not in d.files]
    if missing:
        sys.exit(f'{path} has no {missing} - is it a vid2anim motion.npz?')
    J = {j: d['joint_' + j].astype(float) for j in NEED}
    fps = float(np.ravel(d['fps'])[0])
    root = d['root_translation'].astype(float) if 'root_translation' in d.files else np.zeros((len(J['hips']), 3))
    # MediaPipe silently gives zeros/identical poses when it can't run (missing libGLES)
    spread = np.ptp(J['left_hand'], 0).max() + np.ptp(J['right_foot'], 0).max()
    if spread < 1e-4:
        sys.exit('the tracked joints never move - MediaPipe probably failed (apt-get install libgles2 libegl1)')
    return J, root, fps


def resample(x, fps_in, fps_out=FPS):
    n = len(x); t_in = np.arange(n) / fps_in
    t_out = np.arange(0, t_in[-1] + 1e-9, 1.0 / fps_out)
    i0 = np.clip(np.floor(t_out * fps_in).astype(int), 0, n - 1); i1 = np.minimum(i0 + 1, n - 1)
    w = (t_out * fps_in - i0)[:, None]
    return x[i0] * (1 - w) + x[i1] * w


# ---------------------------------------------------------------- solve
def solve(J, root, fps, sigma=1.5, root_sigma=4.0):
    """positions (metres, vid2anim axes: x = person's left when facing the
    camera, y up, z towards the camera = person's forward) -> per-bone world
    rotations relative to a T-pose (rest frame of every bone = x left, y up,
    z forward) and the smoothed travel of the body (metres)"""
    P = {k: gauss(resample(v, fps), sigma) for k, v in J.items()}
    root = gauss(resample(root, fps), root_sigma)
    F = len(P['hips'])
    L, R = 'left_', 'right_'
    X, Y, Z = np.eye(3)
    med = lambda v: float(np.median(np.linalg.norm(v, axis=-1)))

    # ---- world rotations (rest = identity frame: x left, y up, z forward)
    W = {}
    hip_line = nrm(P[L + 'upleg'] - P[R + 'upleg'])
    sh_line = nrm(P[L + 'arm'] - P[R + 'arm'])
    W['Hips'] = frame_from(P['spine'] - P['hips'], hip_line, Y, X)
    W['LHipJoint'] = W['RHipJoint'] = W['Hips']
    for name, a, b, wt in (('LowerBack', 'hips', 'spine', 0.33), ('Spine', 'spine', 'spine1', 0.66),
                           ('Spine1', 'spine1', 'chest', 1.0)):
        side = nrm(hip_line * (1 - wt) + sh_line * wt)
        W[name] = frame_from(P[b] - P[a], side, Y, X)
    # rest directions measured in the parent's frame (median pose = rest pose)
    def local_med(parent, v):
        return np.median(np.einsum('fji,fj->fi', W[parent], v), 0)
    W['Neck'] = W['Spine1'] @ swing(np.einsum('fji,fj->fi', W['Spine1'], nrm(P['neck'] - P['chest'])),
                                    np.broadcast_to(Y, (F, 3))).swapaxes(-1, -2)
    head_rest = nrm(local_med('Neck', P['head'] - P['neck']))
    W['Neck1'] = W['Neck'] @ swing(np.broadcast_to(head_rest, (F, 3)),
                                   np.einsum('fji,fj->fi', W['Neck'], nrm(P['head'] - P['neck'])))
    W['Head'] = W['Neck1']
    # clavicle rest direction: left/right averaged, no forward component
    cl = 0.5 * (local_med('Spine1', P[L + 'arm'] - P['neck']) * [1, 1, 0]
                + local_med('Spine1', P[R + 'arm'] - P['neck']) * [-1, 1, 0])

    for side, s, sg in (('Left', L, 1.0), ('Right', R, -1.0)):
        # clavicle: from the neck base (Spine1 + Neck + Neck1 offsets) to the shoulder joint
        W[side + 'Shoulder'] = W['Spine1'] @ swing(
            np.broadcast_to(nrm(cl * [sg, 1, 1]), (F, 3)), np.einsum('fji,fj->fi', W['Spine1'], nrm(P[s + 'arm'] - P['neck'])))
        # arm with elbow bend plane (bend axis -y for left, +y for right in T-pose)
        ua = P[s + 'forearm'] - P[s + 'arm']; fa = P[s + 'hand'] - P[s + 'forearm']
        W[side + 'Arm'] = bend_frame(W[side + 'Shoulder'], ua, fa, sg * X, -sg * Y)
        Wf = W[side + 'Arm'] @ swing(np.broadcast_to(sg * X, (F, 3)),
                                     no_hyper(np.einsum('fji,fj->fi', W[side + 'Arm'], nrm(fa)), Z))
        # hand: direction wrist->middle, side index - pinky (index is forward in T-pose)
        hd = P[s + 'middle'] - P[s + 'hand']; hs = P[s + 'fingers'] - P[s + 'pinky']
        Wh = frame_from(hd, hs, sg * X, Z)
        # give half of the hand's twist about the forearm to the forearm
        rel = np.swapaxes(Wf, -1, -2) @ Wh
        tw = np.unwrap(np.arctan2(rel[..., 2, 1] - rel[..., 1, 2], rel[..., 1, 1] + rel[..., 2, 2]))
        W[side + 'ForeArm'] = Wf @ axis_rot(np.broadcast_to(X, (F, 3)), 0.5 * tw)
        W[side + 'Hand'] = Wh
        W[side + 'HandIndex1'] = W[side + 'FingerBase'] = W[side[0] + 'Thumb'] = Wh
        # legs with knee bend plane (bend axis +x for both legs)
        th = P[s + 'leg'] - P[s + 'upleg']; sh = P[s + 'foot'] - P[s + 'leg']
        W[side + 'UpLeg'] = bend_frame(W['Hips'], th, sh, -Y, X)
        W[side + 'Leg'] = W[side + 'UpLeg'] @ swing(np.broadcast_to(-Y, (F, 3)),
                                                    no_hyper(np.einsum('fji,fj->fi', W[side + 'UpLeg'], nrm(sh)), -Z))
        # feet: flat, facing the hips' heading (no toe tracking from a phone)
        fwd = np.einsum('fij,j->fi', W['Hips'], Z); fwd[:, 1] = 0
        W[side + 'Foot'] = frame_from(nrm(fwd), np.broadcast_to(Y, (F, 3)), Z, Y)
        W[side + 'ToeBase'] = W[side + 'Foot']

    travel = np.zeros((F, 3))
    travel[:, 0] = root[:, 0] - root[0, 0]
    travel[:, 2] = root[:, 2] - root[0, 2]
    return W, travel


def no_hyper(v, bend):
    """child bone direction in the parent's frame: remove any component that
    bends the joint backwards (knee/elbow hyper-extension from tracking noise)"""
    c = (v * bend).sum(-1, keepdims=True)
    return nrm(v - np.minimum(c, 0.0) * bend)


def bend_frame(Wp, d, child, d0, h0):
    """bone frame from its direction d and the hinge axis of the joint below
    (cross(d, child)); falls back to the minimal swing when nearly straight"""
    F = len(d)
    Ws = Wp @ swing(np.broadcast_to(d0, (F, 3)), np.einsum('fji,fj->fi', Wp, nrm(d)))
    h_sw = np.einsum('fij,j->fi', Ws, h0)
    cr = np.cross(nrm(d), nrm(child))
    s = np.linalg.norm(cr, axis=-1)
    w = np.clip((s - 0.17) / 0.25, 0, 1)[:, None]          # ~10 deg .. ~25 deg bend
    w = w * ((cr * h_sw).sum(-1) > 0)[:, None]              # bent the wrong way = noise: treat as straight
    h = nrm(cr) * w + h_sw * (1 - w)
    h = h - (h * nrm(d)).sum(-1, keepdims=True) * nrm(d)
    return frame_from(d, h, d0, h0)


def to_cmu(W, travel, ref_path):
    """Put the solved motion on the CMU skeleton of a reference clip, so the
    result mixes with the CMU clips (same joints, offsets, T-pose frame 0).
    mocap.retarget only uses each joint's rotation relative to the clip's own
    frame 0, so world rotation = (our T-pose-relative rotation) @ (CMU T-pose)."""
    sys.path.insert(0, HERE)
    import mocap
    ref = mocap.BVH(ref_path)
    C = mocap.C_YUP_TO_ZUP
    L0 = C.T @ ref.local[0] @ C                      # reference T-pose, Y-up
    names, par, off = ref.names, ref.parents, ref.offsets
    J = len(names); F = len(travel)
    W0 = [None] * J
    for j in range(J):
        W0[j] = L0[j] if par[j] < 0 else W0[par[j]] @ L0[j]
    missing = [n for n in names if n not in W]
    if missing:
        sys.exit(f'reference skeleton has joints the converter does not solve: {missing}')
    Wc = [W[n] @ W0[j] for j, n in enumerate(names)]
    loc = [Wc[j] if par[j] < 0 else np.swapaxes(Wc[par[j]], -1, -2) @ Wc[j] for j in range(J)]
    # forward kinematics (root at 0) -> hips height from the lowest ankle
    pos = [None] * J
    pos0 = [None] * J
    for j in range(J):
        if par[j] < 0:
            pos[j] = np.zeros((F, 3)); pos0[j] = np.zeros(3)
        else:
            pos[j] = pos[par[j]] + np.einsum('fij,j->fi', Wc[par[j]], off[j])
            pos0[j] = pos0[par[j]] + W0[par[j]] @ off[j]
    li, ri = names.index('LeftFoot'), names.index('RightFoot')
    root0 = ref.root_pos[0] @ C                      # back to Y-up
    ankle0 = root0[1] + min(pos0[li][1], pos0[ri][1])  # ankle height in the T-pose
    low = np.minimum(pos[li][:, 1], pos[ri][:, 1])
    rootp = travel / UNIT
    rootp[:, 1] = gauss((ankle0 - low)[:, None], 1.0)[:, 0]
    rest_root = np.array([0.0, root0[1], 0.0])
    eul0 = [euler_zyx(L0[j][None])[0] for j in range(J)]
    return names, ref.channels, loc, rootp, rest_root, eul0


def write_bvh(path, ref_path, names, channels, loc, rootp, rest_root, eul0):
    hier = open(ref_path).read().split('MOTION')[0]
    for j, ch in enumerate(channels):
        rot = [c for c in ch if c.endswith('rotation')]
        if rot != ['Zrotation', 'Yrotation', 'Xrotation']:
            sys.exit(f'reference joint {names[j]} has channels {ch}; only Z Y X rotation order is supported')
    F = len(rootp)
    eul = [euler_zyx(l) for l in loc]
    out = [hier.rstrip('\n'), 'MOTION', f'Frames: {F + 1}', f'Frame Time: {1.0 / FPS:.7f}']
    row0 = list(rest_root / 1.0)                 # rest_root is already in CMU units
    for j in range(len(names)):
        row0 += list(eul0[j])
    out.append(' '.join(f'{v:.4f}' for v in row0))      # frame 0 = the reference T-pose
    for f in range(F):
        row = list(rootp[f])
        for j in range(len(names)):
            row += list(eul[j][f])
        out.append(' '.join(f'{v:.4f}' for v in row))
    open(path, 'w').write('\n'.join(out) + '\n')


def add_to_index(name, category, notes, csv_path):
    rows = list(csv.DictReader(open(csv_path)))
    rows = [r for r in rows if r['name'] != name]
    fields = list(rows[0].keys()) if rows else ['name', 'cmu_id', 'category', 'cmu_description', 'notes']
    rows.append({'name': name, 'cmu_id': 'phone', 'category': category,
                 'cmu_description': 'owner phone video (phone_mocap.py)', 'notes': notes})
    with open(csv_path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src', help='phone video (mp4/mov) or a vid2anim motion.npz')
    ap.add_argument('--name', required=True, help='clip name, e.g. my_dance (becomes clips/<name>.bvh)')
    ap.add_argument('--category', default='phone')
    ap.add_argument('--notes', default='')
    ap.add_argument('--out', help='write the BVH here instead of clips/ (and skip clips.csv)')
    ap.add_argument('--ref', default='walk', help='CMU clip whose skeleton the result uses (default walk)')
    ap.add_argument('--smooth', type=float, default=1.5, help='Gaussian sigma in frames (30 fps)')
    a = ap.parse_args()
    src = a.src
    if not src.endswith('.npz'):
        src = run_vid2anim(src, tempfile.mkdtemp(prefix='phone_mocap_'))
    J, root, fps = load_motion(src)
    W, travel = solve(J, root, fps, sigma=a.smooth)
    ref = os.path.join(HERE, 'clips', a.ref + '.bvh') if not a.ref.endswith('.bvh') else a.ref
    names, channels, loc, rootp, rest_root, eul0 = to_cmu(W, travel, ref)
    path = a.out or os.path.join(HERE, 'clips', a.name + '.bvh')
    write_bvh(path, ref, names, channels, loc, rootp, rest_root, eul0)
    if not a.out:
        add_to_index(a.name, a.category, a.notes, os.path.join(HERE, 'clips.csv'))
    print(f'wrote {path}: {len(rootp) / FPS:.1f} s at {FPS} fps')


if __name__ == '__main__':
    main()

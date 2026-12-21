"""Mixamo FBX (Without Skin or with) -> BVH that mocap.py reads like a CMU clip.
usage: python mixamo_to_bvh.py -- <in.fbx> <out.bvh>
- joint names are renamed to the CMU/cgspeed names mocap.SRC_FOR expects (Spine->LowerBack, Spine1->Spine,
  Spine2->Spine1, Neck->Neck1; limbs keep their names), 'mixamorig:' prefix dropped
- frame 0 is the rest pose (Mixamo rest = T-pose; mocap skips frame 0 and swings limbs from it)
- Y-up, ZXY channels, same frame rate as the FBX (30 fps when exported at 30)"""
import bpy, sys, os, math, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

LOOPS = 1
REN = {'Spine': 'LowerBack', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Neck1'}
CB = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])      # blender (x,y,z) -> bvh (x, z, -y)


def zxy(R):
    b = math.asin(max(-1.0, min(1.0, R[2, 1])))
    a = math.atan2(-R[0, 1], R[1, 1]); c = math.atan2(-R[2, 0], R[2, 2])
    return math.degrees(a), math.degrees(b), math.degrees(c)


def nrm(m):
    u, _, vt = np.linalg.svd(m); return u @ vt


def convert(fbx, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx, automatic_bone_orientation=False)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    sc = bpy.context.scene
    act = arm.animation_data.action if arm.animation_data else None
    f0, f1 = (int(act.frame_range[0]), int(act.frame_range[1])) if act else (sc.frame_start, sc.frame_end)
    fps = sc.render.fps / sc.render.fps_base
    mw = np.array(arm.matrix_world)
    bones = [b for b in arm.data.bones]
    name = lambda b: REN.get(re.sub(r'^.*?:', '', b.name), re.sub(r'^.*?:', '', b.name))
    idx = {b.name: i for i, b in enumerate(bones)}
    rest_R = [nrm(mw[:3, :3] @ np.array(b.matrix_local)[:3, :3]) for b in bones]
    rest_H = [(mw @ np.array([*b.head_local, 1.0]))[:3] for b in bones]
    rest_T = [(mw @ np.array([*b.tail_local, 1.0]))[:3] for b in bones]
    root = next(b for b in bones if b.parent is None)
    # motion
    frames = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        D = {}; pos = None
        for b in bones:
            pb = arm.pose.bones[b.name]
            Rp = nrm(mw[:3, :3] @ np.array(pb.matrix)[:3, :3])
            D[b.name] = Rp @ rest_R[idx[b.name]].T
            if b is root: pos = (mw @ np.array([*pb.head, 1.0]))[:3]
        frames.append((pos, D))
    # write on the CMU skeleton (same 31 joints, order and channels as the repo's CMU clips, hierarchy copied from
    # idle_still.bvh) so Mixamo clips chain and cross-fade with CMU clips in mocap.Sequence
    from mathutils import Matrix
    ref = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clips', 'idle_still.bvh')).read().split('MOTION')[0]
    import mocap
    cb = mocap.load_clip('idle_still')
    mx = {re.sub(r'^.*?:', '', b.name): b.name for b in bones}
    def src(j):
        n = {'LHipJoint': 'Hips', 'RHipJoint': 'Hips', 'LowerBack': 'Spine', 'Spine': 'Spine1', 'Spine1': 'Spine2',
             'Neck': 'Spine2', 'Neck1': 'Neck', 'LeftFingerBase': 'LeftHandMiddle1', 'RightFingerBase': 'RightHandMiddle1',
             'LThumb': 'LeftHandThumb1', 'RThumb': 'RightHandThumb1'}.get(j, j)
        return mx.get(n)
    cmu_leg = np.linalg.norm(cb.offsets[cb.idx['LeftLeg']]) + np.linalg.norm(cb.offsets[cb.idx['LeftFoot']])
    hl = lambda n: rest_H[idx[mx[n]]]
    mx_leg = np.linalg.norm(hl('LeftLeg') - hl('LeftUpLeg')) + np.linalg.norm(hl('LeftFoot') - hl('LeftLeg'))
    k = cmu_leg / mx_leg
    def row(pos, D):
        vals = list(CB @ pos * k)
        for jn, par, ch in zip(cb.names, cb.parents, cb.channels):
            Dj = D[src(jn)] if src(jn) else np.eye(3)
            pn = cb.names[par] if par >= 0 else None
            Dp = (D[src(pn)] if src(pn) else np.eye(3)) if pn else np.eye(3)
            L = CB @ (Dp.T @ Dj) @ CB.T
            rot = [c[0] for c in ch if c.endswith('rotation')]
            e = Matrix(L.tolist()).to_euler(''.join(reversed(rot)))
            ang = {'X': e.x, 'Y': e.y, 'Z': e.z}
            vals += [math.degrees(ang[a]) for a in rot]
        return ' '.join('%.5f' % v for v in vals)
    lines = [ref.rstrip(), 'MOTION', 'Frames: %d' % (len(frames) + 1), 'Frame Time: %.6f' % (1.0 / fps)]
    lines.append(row(rest_H[idx[root.name]], {b.name: np.eye(3) for b in bones}))
    if LOOPS > 1:      # a cycle clip (its last frame = its first): repeat it, the root carrying on from cycle to cycle
        cyc = frames[:-1]; step = frames[-1][0] - frames[0][0]; step[2] = 0.0
        frames = [(p + step * k_, D) for k_ in range(LOOPS) for (p, D) in cyc] + [(frames[-1][0] + step * (LOOPS - 1), frames[-1][1])]
        lines[2] = 'Frames: %d' % (len(frames) + 1)
    for pos, D in frames: lines.append(row(pos, D))
    open(out, 'w').write('\n'.join(lines) + '\n')
    print('BVH', out, 'frames', len(frames), 'fps', fps, 'scale %.3f' % k, 'root travel %.2f' % np.linalg.norm(frames[-1][0][:2] - frames[0][0][:2]), flush=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    LOOPS = int(a[2]) if len(a) > 2 else 1
    convert(a[0], a[1])
    sys.stdout.flush(); os._exit(0)

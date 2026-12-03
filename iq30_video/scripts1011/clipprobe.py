"""print a role's hand/head positions for mocap clips (metres, facing frame: fwd, left, up from the floor) - for staging.
usage: clipprobe.py -- ROLE CLIP [CLIP...]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import cast1011
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mocap')); import mocap
args = sys.argv[sys.argv.index('--') + 1:]; role = args[0]
for clip in args[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm, ms, ex = cast1011.load_role(role)
    seq = mocap.Sequence(fps=24); seq.add(clip)
    res = mocap.apply(arm, seq, 1, at=(0, 0), heading=0)
    P = mocap.target_fk(res.T, res.M, res.hips); T = res.T
    print('CLIP', clip, 'frames', len(P), 'dur %.2f' % (len(P) / 24))
    for f in range(0, len(P), 3):
        r, l, h, hp = P[f, T.map['RightHand']], P[f, T.map['LeftHand']], P[f, T.map['Head']], res.hips[f]
        q = lambda v: '(%5.2f %5.2f %4.2f)' % (-v[1], -v[0], v[2])
        print(' %5.2f hips%s R%s L%s head%s' % (f / 24, q(hp), q(r), q(l), q(h)))
os._exit(0)

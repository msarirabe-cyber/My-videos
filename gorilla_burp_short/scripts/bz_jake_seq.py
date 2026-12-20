"""Jake's body motion for the gorilla burp Short (how-to). All CMU mocap; timings in video seconds (see bz_layout)."""
import sys
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/gorilla_short/scripts']
import mocap
FPS = 24
def seqs(P=None):
    P = P or {}
    A = mocap.Sequence(fps=FPS); B = mocap.Sequence(fps=FPS)
    def both(*a, **k): A.add(*a, **k); B.add(*a, **k)
    # 0.00-0.70 falling back-first (rug-pull fall, already tipping back, arms flying up) -> lands on his back
    both('fall_banana_slip', start=P.get('f0', 3.25), end=3.75, speed=P.get('fs', 1.0))
    # lies on his back, legs/arms settle (same take)
    both('fall_banana_slip', start=3.75, end=4.6, blend=0.15, speed=1.0)
    # 1.1-2.4 sits straight up, crouches, stands (CMU 140_09), fast panicked scramble
    both('getup_back', start=P.get('g0', 1.35), end=4.65, blend=0.25, speed=P.get('gs', 2.4))
    # 2.1-3.0 "don't run": spins round and bolts toward +Y (run_start's first strides); 2.75-3.75 skids to a stop (run_to_stop)
    both('run_start', start=P.get('r0', 1.1), end=2.0, blend=0.3, speed=1.0, turn=P.get('rt', 180.0))
    both('run_to_stop', start=P.get('s0', 0.4), end=1.4, blend=0.25, speed=1.0, turn=P.get('st', 0.0))
    # 3.4-7.45 pulls the phone out of his pocket (hand comes up ~3.9-4.5) and watches it (CMU 79_80)
    both('look_at_device', start=0.9, end=4.95, blend=0.35, speed=1.0, turn=P.get('lt', 0.0))
    # 7.1-7.75 crouches down low (duck 139_09: real low crouch on flat feet); arms keep the phone at the chest
    A.add('duck', start=5.0, end=5.55, blend=0.35, speed=0.85)
    B.add('pick_up_floor', start=0.45, end=0.72, blend=0.35, speed=0.27 / (0.55 / 0.85))
    # 7.55-12.15 stays low (the clip's real low hold, slowed)
    hs = P.get('hold', 0.109)
    A.add('duck', start=5.55, end=6.05, blend=0.2, speed=hs)
    B.add('pick_up_floor', start=0.72, end=0.92, blend=0.2, speed=0.2 * hs / 0.5)
    # 11.65-12.65 stands up (duck rise)
    A.add('duck', start=6.75, end=7.65, blend=0.25, speed=0.9)
    B.add('pick_up_floor', start=0.92, end=1.5, blend=0.25, speed=0.58 / (0.9 / 0.9))
    # 12.25- strolls calmly toward the open keepers' door
    both('walk_casual', start=P.get('w0', 0.3), end=P.get('w1', 2.3), blend=0.4, speed=1.0, turn=P.get('wt', -76.0))
    # ~14.0- turns right into the open doorway and walks through it
    both('walk_casual', start=1.0, end=3.0, blend=0.5, speed=1.0, turn=P.get('wt2', -65.0))
    C = mocap.Sequence(fps=FPS)
    for it in A.items:
        it = dict(it)
        if it['clip'] == 'look_at_device':
            dur = (it['end'] - it['start']) / it['speed']
            it.update(clip='idle_still', start=0.5, end=0.5 + dur, speed=1.0)
        C.items.append(it)
    # v2: the phone is held in his RIGHT hand only - the left arm hangs relaxed (idle_still) while he watches it
    # and while he is crouched (phone in his right hand on the ground) the left arm keeps the duck clip's own arms
    #   so his left hand stays clear of the phone
    D = mocap.Sequence(fps=FPS)
    for i, it in enumerate(B.items):
        it = dict(it)
        if it['clip'] == 'pick_up_floor' and A.items[i]['clip'] == 'duck':
            if P.get('larm', 'idle') == 'duck': it = dict(A.items[i])
            else:
                dur = (it['end'] - it['start']) / it['speed']; it.update(clip='idle_still', start=0.5, end=0.5 + dur, speed=1.0)
        if it['clip'] == 'look_at_device':
            dur = (it['end'] - it['start']) / it['speed']
            it.update(clip='idle_still', start=0.5, end=0.5 + dur, speed=1.0)
        D.items.append(it)
    return A, B, C, D

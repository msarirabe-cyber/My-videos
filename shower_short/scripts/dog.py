"""German shepherd animation: procedural gait built from real dog locomotion numbers.

walk  = 4-beat lateral sequence (LH, LF, RH, RF), duty factor ~0.62
trot  = diagonal pairs (LH+RF, RH+LF), duty factor ~0.48
Paws are planted in world space (a planted paw never moves), legs solved with
analytic IK: front leg folds with the paw going back, hind leg bends at the hock.
Also: sit, sniff (head down), pant (jaw + chest), ears, tail.

usage:
    d = dog.Dog(arm)
    tr = dog.Track(n_frames, fps=30)
    tr.path([(0, x, y), (60, x, y), ...])   # chest (shoulder) point over time, frames
    tr.sit[...] = 0..1 ; tr.sniff[...] ; tr.pant[...] ; tr.wag[...] ; tr.look = (N,3) world points or None
    d.animate(tr, start_frame=1)
"""
import math
import numpy as np

UP = np.array([0, 0, 1.0])


def rot_axis(ax, a):
    ax = np.asarray(ax, float); ax = ax / (np.linalg.norm(ax) + 1e-12)
    x, y, z = ax; c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def rz(a):
    return rot_axis(UP, a)


def swing(a, b):
    """minimal rotation taking direction a onto direction b"""
    a = a / (np.linalg.norm(a) + 1e-12); b = b / (np.linalg.norm(b) + 1e-12)
    v = np.cross(a, b); s = np.linalg.norm(v); c = float(a @ b)
    if s < 1e-9:
        return np.eye(3) if c > 0 else rot_axis(np.cross(a, [1, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1, 0]), math.pi)
    return rot_axis(v / s, math.atan2(s, c))


def mat_to_quat(m):
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2; q = [0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; q = [(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s]
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; q = [(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s]
    else:
        s = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; q = [(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s]
    return np.array(q)


def smooth(x, sigma):
    if sigma <= 0: return x
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = [(r, r)] + [(0, 0)] * (x.ndim - 1)
    xp = np.pad(x, pad, mode='edge')
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode='valid'), 0, xp)


def ease(u):
    u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def two_bone(A, T, l1, l2, pole):
    """middle joint position; pole = direction the joint should point"""
    d = T - A; L = np.linalg.norm(d)
    L = min(max(L, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-5)
    u = d / (np.linalg.norm(d) + 1e-12)
    a = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - a * a, 0))
    p = pole - (pole @ u) * u
    p = p / (np.linalg.norm(p) + 1e-12)
    return A + u * a + p * h, A + u * L


class Track:
    def __init__(self, n, fps=30):
        self.n, self.fps = n, fps
        self.xy = np.zeros((n, 2)); self.sit = np.zeros(n); self.sniff = np.zeros(n); self.pant = np.zeros(n)
        self.wag = np.zeros(n); self.alert = np.ones(n) * 0.6; self.look = None; self.head_yaw = np.zeros(n)
        self.head_pitch = np.zeros(n); self.yaw0 = 0.0; self.yaw_override = None

    def path(self, keys, sigma=3.0):
        """keys: [(frame, x, y), ...] for the chest point (0-based frames); eased between keys"""
        keys = sorted(keys); f = np.arange(self.n)
        fr = np.array([k[0] for k in keys], float); P = np.array([k[1:3] for k in keys], float)
        for j in range(2):
            self.xy[:, j] = np.interp(f, fr, P[:, j])
        self.xy = smooth(self.xy, sigma)
        return self

    def key(self, name, keys):
        """piecewise-eased scalar channel"""
        keys = sorted(keys); f = np.arange(self.n); arr = getattr(self, name)
        fr = [k[0] for k in keys]; v = [k[1] for k in keys]
        arr[:] = v[0]
        for i in range(len(keys) - 1):
            m = (f >= fr[i]) & (f <= fr[i + 1])
            arr[m] = v[i] + (v[i + 1] - v[i]) * ease((f[m] - fr[i]) / max(fr[i + 1] - fr[i], 1))
        arr[f > fr[-1]] = v[-1]
        return self


LEGS = ['hind.L', 'front.L', 'hind.R', 'front.R']
WALK_OFF = {'hind.L': 0.0, 'front.L': 0.25, 'hind.R': 0.5, 'front.R': 0.75}
TROT_OFF = {'hind.L': 0.0, 'front.R': 0.0, 'hind.R': 0.5, 'front.L': 0.5}


class Dog:
    def __init__(self, arm, seed=0):
        self.arm = arm
        self.rng = np.random.RandomState(seed)
        bones = list(arm.data.bones)
        self.names = [b.name for b in bones]
        self.bi = {n: i for i, n in enumerate(self.names)}
        self.par = [self.bi[b.parent.name] if b.parent else -1 for b in bones]
        self.R0 = np.array([np.array(b.matrix_local)[:3, :3] for b in bones])
        self.H0 = np.array([np.array(b.head_local) for b in bones])
        self.T0 = np.array([np.array(b.tail_local) for b in bones])
        H = lambda n: self.H0[self.bi[n]]
        self.hipc = (H('thigh.L') + H('thigh.R')) / 2
        self.shc = (H('humerus.L') + H('humerus.R')) / 2
        self.Lb = float(self.hipc[1] - self.shc[1])                 # hips are +Y of the shoulders at rest
        self.dz = float(self.shc[2] - self.hipc[2])
        self.leg = {}
        for s in ('L', 'R'):
            self.leg['front.' + s] = dict(
                root=H('humerus.' + s), l1=np.linalg.norm(H('forearm.' + s) - H('humerus.' + s)),
                l2=np.linalg.norm(H('pastern.' + s) - H('forearm.' + s)), m=H('paw_f.' + s) - H('pastern.' + s),
                paw=H('paw_f.' + s), toe=self.T0[self.bi['paw_f.' + s]] - H('paw_f.' + s), names=['humerus.' + s, 'forearm.' + s, 'pastern.' + s, 'paw_f.' + s])
            self.leg['hind.' + s] = dict(
                root=H('thigh.' + s), l1=np.linalg.norm(H('shin.' + s) - H('thigh.' + s)),
                l2=np.linalg.norm(H('hock.' + s) - H('shin.' + s)), m=H('paw_h.' + s) - H('hock.' + s),
                paw=H('paw_h.' + s), toe=self.T0[self.bi['paw_h.' + s]] - H('paw_h.' + s), names=['thigh.' + s, 'shin.' + s, 'hock.' + s, 'paw_h.' + s])

    # ---------------------------------------------------------------- body
    def body(self, c_xy, yaw, pitch, hs, roll=0.0, bend=0.0):
        """pelvis delta rotation + pelvis head position so the shoulder centre is at c_xy, height hs.
        pitch > 0 = rear end down (sitting)."""
        Dp = rz(yaw) @ rot_axis([1, 0, 0], -pitch) @ rot_axis([0, 1, 0], roll)
        # where the shoulder centre lands relative to the pelvis head with this rigid body rotation
        off = Dp @ (self.shc - self.H0[self.bi['pelvis']])
        ph = np.array([c_xy[0], c_xy[1], hs]) - off
        return Dp, ph

    def fk_point(self, Dp, ph, p0):
        return ph + Dp @ (p0 - self.H0[self.bi['pelvis']])

    # ---------------------------------------------------------------- simulate
    def animate(self, tr, start_frame=1, name='dog', gait=None):
        import bpy
        n, fps = tr.n, tr.fps; dt = 1.0 / fps
        c = tr.xy.copy()
        # trailer model: the hips follow the shoulders
        sit = tr.sit
        pitch_sit = np.radians(40) * ease(sit)
        yaw = np.zeros(n)
        f0 = np.array([math.sin(tr.yaw0), -math.cos(tr.yaw0)])
        hp = c[0] - f0 * self.Lb
        hips = np.zeros((n, 2))
        for i in range(n):
            Lb = self.Lb * math.cos(pitch_sit[i])
            d = hp - c[i]; dn = np.linalg.norm(d)
            d = d / dn if dn > 1e-6 else -f0
            hp = c[i] + d * Lb; hips[i] = hp
            f = -d; yaw[i] = math.atan2(f[0], -f[1])
        yaw = np.unwrap(yaw)
        if tr.yaw_override is not None:
            yaw = tr.yaw_override
        vel = np.gradient(c, dt, axis=0); speed = smooth(np.linalg.norm(vel, axis=1), 2)
        fwd = np.stack([np.sin(yaw), -np.cos(yaw)], 1)
        vfwd = (vel * fwd).sum(1)
        # chest steers into the turn
        vyaw = np.where(speed > 0.15, np.arctan2(vel[:, 0], -vel[:, 1]), yaw)
        bend = smooth(np.clip((np.unwrap(vyaw) - yaw + np.pi) % (2 * np.pi) - np.pi, -0.5, 0.5) * (speed > 0.15), 3)
        hs_nom = self.shc[2] - 0.012
        # nominal body per frame (heights refined later)
        def body_at(i, hs=None, extra_pitch=0.0):
            return self.body(c[i], yaw[i], pitch_sit[i] + extra_pitch, hs_nom if hs is None else hs)
        # neutral paw positions on the ground under the joints
        def neutral(i, leg):
            Dp, ph = body_at(i)
            L = self.leg[leg]
            side = 1 if leg.endswith('L') else -1
            root = self.fk_point(Dp, ph, L['root'])
            if leg.startswith('hind') and sit[i] > 0.5:
                # sitting: hind paws flat beside the body, in front of the hips
                return root[:2] + fwd[i] * 0.17 + side * np.array([-fwd[i][1], fwd[i][0]]) * (-0.045)
            off = rz(yaw[i]) @ (L['paw'] - L['root'])
            p = root[:2] + off[:2]
            if leg.startswith('hind'):
                p = p + fwd[i] * 0.03     # hind paws a little further under the body
            return p
        lat = lambda i: np.array([fwd[i][1], -fwd[i][0]])   # left of the dog  (+X when facing -Y)
        # ---- gait clock
        trot = smooth((speed > 1.75).astype(float), 4) if gait is None else np.full(n, 1.0 if gait == 'trot' else 0.0)
        tfreq = np.clip(1.6 + 0.3 * speed, 1.7, 2.4)                      # trot: 1.7-2.4 strides per second
        tstride = np.maximum(speed / tfreq, 0.6)
        stride = np.where(trot > 0.5, tstride, np.clip(0.40 + 0.25 * speed, 0.40, 0.70))
        duty = np.where(trot > 0.5, np.clip(0.40 / tstride, 0.30, 0.50), 0.60)
        phase = np.zeros(n); ph_ = self.rng.rand()
        for i in range(n):
            ph_ += abs(vfwd[i]) * dt / stride[i] if speed[i] > 0.08 else 0.0
            phase[i] = ph_
        # ---- leg state machines
        paw = {l: np.zeros((n, 3)) for l in LEGS}; pawyaw = {l: np.zeros(n) for l in LEGS}
        swingu = {l: np.zeros(n) for l in LEGS}       # 0 = planted, (0,1) = in swing
        st = {}
        for l in LEGS:
            p = neutral(0, l); st[l] = dict(mode='stance', P=np.array([p[0], p[1]]), yaw=yaw[0])
            # start in a natural spread for the phase
        last_settle = -100
        for i in range(n):
            moving = speed[i] > 0.08
            any_swing = [l for l in LEGS if st[l]['mode'] == 'swing']
            for l in LEGS:
                s = st[l]; L = self.leg[l]
                off = (TROT_OFF if trot[i] > 0.5 else WALK_OFF)[l]
                psi = (phase[i] + off) % 1.0
                nb = neutral(i, l)
                if s['mode'] == 'stance':
                    err = s['P'] - nb
                    back = -(err @ fwd[i]) * np.sign(vfwd[i] if abs(vfwd[i]) > 0.05 else 1)
                    go = False
                    if moving and psi >= duty[i] and back > 0.02:
                        go = True; T = (1 - duty[i]) * stride[i] / max(speed[i], 0.3)
                        T = float(np.clip(T, 0.20, 0.42))
                    elif np.linalg.norm(err) > (0.34 if l.startswith('front') else 0.30):
                        go = True; T = 0.24                                  # over-stretched (turning on the spot)
                    elif (not moving) and np.linalg.norm(err) > (0.05 if sit[i] > 0.5 else 0.075) and not any_swing and i - last_settle > 5:
                        go = True; T = 0.28; last_settle = i; any_swing = [l]  # settle one paw at a time
                    if go:
                        s.update(mode='swing', t0=i, T=T, P0=s['P'].copy(), yaw0=s['yaw'])
                if s['mode'] == 'swing':
                    u = (i - s['t0']) * dt / s['T']
                    j = min(n - 1, int(round(s['t0'] + s['T'] * fps)))
                    lead = duty[j] * stride[j] * 0.5 * np.clip(abs(vfwd[j]) / 0.9, 0, 1) * np.sign(vfwd[j] if abs(vfwd[j]) > 0.05 else 1) if speed[j] > 0.08 else 0.0
                    tgt = neutral(j, l) + fwd[j] * lead
                    if u >= 1.0:
                        s.update(mode='stance', P=tgt.copy(), yaw=yaw[j]); u = 0.0
                        paw[l][i] = [tgt[0], tgt[1], 0]; pawyaw[l][i] = yaw[j]; swingu[l][i] = 0
                        continue
                    e = ease(u)
                    p = s['P0'] + (tgt - s['P0']) * e
                    paw[l][i] = [p[0], p[1], 0]; pawyaw[l][i] = s['yaw0'] + (yaw[j] - s['yaw0']) * e; swingu[l][i] = max(u, 1e-3)
                else:
                    paw[l][i] = [s['P'][0], s['P'][1], 0]; pawyaw[l][i] = s['yaw']; swingu[l][i] = 0
        self.contact = {l: swingu[l] == 0 for l in LEGS}
        # ---- lift height in swing
        for l in LEGS:
            u = swingu[l]; front = l.startswith('front')
            dist = np.zeros(n)
            hmax = np.where(trot > 0.5, 0.085 if front else 0.07, 0.055 if front else 0.045)
            paw[l][:, 2] = self.leg[l]['paw'][2] + hmax * np.sin(np.pi * u) ** 1.3 * (u > 0)
        self.paw = paw
        # ---- body heights: bob + reach constraints
        cyc = phase * 2 * np.pi
        act = np.clip(speed / 0.6, 0, 1) * (1 - ease(sit))
        hs = hs_nom + act * (0.008 * np.cos(2 * cyc + 0.6)) + 0.04 * ease(sit)
        hip_extra = act * 0.008 * np.cos(2 * cyc - 0.9)
        roll = act * 0.035 * np.sin(cyc + 0.4)
        extra_pitch = np.zeros(n)
        hip_drop_nom = 0.028       # GSD: sloping croup, angulated hind legs
        need_f = np.zeros(n); need_h = np.zeros(n)
        for i in range(n):
            Dp, ph = self.body(c[i], yaw[i], pitch_sit[i], hs[i], roll[i])
            for l in LEGS:
                if swingu[l][i] > 0: continue
                L = self.leg[l]; A = self.fk_point(Dp, ph, L['root'])
                d = np.linalg.norm(A[:2] - paw[l][i][:2])
                if l.startswith('front'):
                    Lmax = (L['l1'] + L['l2']) * 0.992 + abs(L['m'][2]) * 0.98
                    zmax = paw[l][i][2] + math.sqrt(max(Lmax ** 2 - d ** 2, 0.01))
                    need_f[i] = max(need_f[i], A[2] - zmax)
                else:
                    Lmax = (L['l1'] + L['l2']) * 0.985 + np.linalg.norm(L['m']) * 0.97
                    zmax = paw[l][i][2] + math.sqrt(max(Lmax ** 2 - d ** 2, 0.01))
                    need_h[i] = max(need_h[i], A[2] - zmax)
        def env(x):
            from numpy.lib.stride_tricks import sliding_window_view
            xp = np.pad(x, (3, 3), mode='edge'); m = sliding_window_view(xp, 7).max(1)
            return np.maximum(smooth(m, 2.0), x)
        drop_f = env(np.maximum(need_f, 0)); drop_h = env(np.maximum(need_h + 0.0, 0))
        hs = hs - drop_f
        hip_drop = (hip_drop_nom * (1 - ease(sit)) + np.maximum(drop_h - drop_f, 0) - hip_extra)
        extra_pitch = np.arcsin(np.clip(hip_drop / self.Lb, -0.3, 0.3))
        # ---- final pose per frame
        for _it in range(5):
            B = len(self.names)
            Q = np.zeros((n, B, 4)); Q[:, :, 0] = 1; LOC = np.zeros((n, 3))
            look = tr.look
            bi = self.bi
            tail_ph = self.rng.rand() * 6
            errf = np.zeros(n); errh = np.zeros(n)
            for i in range(n):
                t = i * dt
                D = [None] * B; Hd = [None] * B
                Dp, ph = self.body(c[i], yaw[i], pitch_sit[i] + extra_pitch[i], hs[i], roll[i])
                ip = bi['pelvis']; D[ip] = Dp; Hd[ip] = ph
                custom = {}
                latv = rz(yaw[i]) @ np.array([1.0, 0, 0])
                # spine: bend into turns, counter-roll, slight arch when sitting; breathing / panting
                pant = tr.pant[i]; breath = 0.006 * math.sin(2 * math.pi * t / 3.2) + pant * 0.012 * math.sin(2 * math.pi * t * 5.0)
                sb = bend[i] / 4
                for nme in ('spine1', 'spine2', 'spine3', 'chest'):
                    custom[nme] = rot_axis(UP, sb) @ rot_axis(latv, 0.05 * ease(sit[i]) + (0.0)) @ rot_axis(rz(yaw[i]) @ np.array([0, 1.0, 0]), -roll[i] * 0.35)
                # tail: carried low in a sabre curve; sways with the gait; wags
                wag = tr.wag[i]
                tsw = act[i] * 0.10 * math.sin(cyc[i] + 1.0) + wag * 0.45 * math.sin(2 * math.pi * t * 2.6 + tail_ph)
                down = 0.95 - 0.35 * wag - 0.25 * act[i] * (trot[i] > 0.5) - 0.30 * ease(sit[i])
                custom['tail1'] = rot_axis(UP, tsw) @ rot_axis(latv, -down) @ rot_axis(latv, pitch_sit[i] + extra_pitch[i])
                custom['tail2'] = rot_axis(UP, tsw * 0.9) @ rot_axis(latv, 0.10 + 0.28 * ease(sit[i]))
                custom['tail3'] = rot_axis(UP, tsw * 0.9) @ rot_axis(latv, 0.16 + 0.20 * ease(sit[i]))
                custom['tail4'] = rot_axis(UP, tsw * 0.8) @ rot_axis(latv, 0.18)
                custom['belly.L'] = custom['belly.R'] = rot_axis(latv, 0.9 * pitch_sit[i])
                # head: world-space aim (level head), sniffing lowers it, walking bobs it
                sn = tr.sniff[i]
                hy = bend[i] * 1.2 + tr.head_yaw[i] + sn * 0.25 * math.sin(2 * math.pi * t * 0.9)
                hpitch = tr.head_pitch[i] + sn * 0.95 + act[i] * 0.03 * math.sin(2 * cyc[i] + 1.2) + sn * 0.06 * math.sin(2 * math.pi * t * 3.1) + pant * 0.02 * math.sin(2 * math.pi * t * 5.0)
                head_world = rz(yaw[i] + hy) @ rot_axis([1, 0, 0], hpitch)      # +pitch = nose down
                # ears
                al = tr.alert[i]
                tw = 0.10 * max(0.0, math.sin(2 * math.pi * t * 0.37 + 1.3 + tail_ph)) ** 8
                for s_, sg in (('L', 1), ('R', -1)):
                    custom['ear1.' + s_] = rot_axis(rz(yaw[i]) @ np.array([0, 1.0, 0]), sg * (0.35 * (1 - al) + (tw if s_ == 'L' else 0))) @ rot_axis(latv, -0.25 * (1 - al))
                jaw_open = pant * (0.30 + 0.07 * math.sin(2 * math.pi * t * 5.0)) + 0.02
                # ---- FK pass with custom deltas
                order = sorted(range(B), key=lambda k: self._depth(k))
                neck_chain = ['neck1', 'neck2', 'head']
                for k in order:
                    if k == ip: continue
                    p = self.par[k]; nme = self.names[k]
                    Hd[k] = Hd[p] + D[p] @ (self.H0[k] - self.H0[p])
                    if nme in neck_chain:
                        continue_ = False
                        Dc = D[bi['chest']]
                        Dh = head_world
                        if look is not None and nme == 'head':
                            pass
                        w = {'neck1': 0.30, 'neck2': 0.62, 'head': 1.0}[nme]
                        # slerp between chest delta and head target
                        Rrel = Dh @ Dc.T
                        ang = math.acos(np.clip((np.trace(Rrel) - 1) / 2, -1, 1))
                        if ang < 1e-6: D[k] = Dc.copy()
                        else:
                            ax = np.array([Rrel[2, 1] - Rrel[1, 2], Rrel[0, 2] - Rrel[2, 0], Rrel[1, 0] - Rrel[0, 1]]) / (2 * math.sin(ang))
                            D[k] = rot_axis(ax, ang * w) @ Dc
                        # sniffing: the neck reaches down & forward
                        if sn > 0 and nme != 'head':
                            D[k] = rot_axis(latv, sn * 0.55) @ D[k]
                    elif nme == 'jaw':
                        D[k] = rot_axis(D[p] @ np.array([1.0, 0, 0]), jaw_open) @ D[p]
                    elif nme in custom:
                        D[k] = custom[nme] @ D[p]
                    else:
                        D[k] = D[p]
                # ---- legs
                for l in LEGS:
                    L = self.leg[l]; front = l.startswith('front'); s_ = l[-1]
                    u = swingu[l][i]; py = pawyaw[l][i]; Ry = rz(py); lat_p = Ry @ np.array([1.0, 0, 0]); f_p = Ry @ np.array([0, -1.0, 0])
                    P = paw[l][i].copy()
                    k1, k2, k3, k4 = [bi[x] for x in L['names']]
                    if front:
                        sc = bi['scapula.' + s_]
                        A0 = Hd[sc] + D[bi['chest']] @ (L['root'] - self.H0[sc])
                        rel = (P - A0) @ f_p
                        D[sc] = rot_axis(latv, float(np.clip(-rel * 1.1, -0.30, 0.30))) @ D[bi['chest']]
                        A = Hd[sc] + D[sc] @ (L['root'] - self.H0[sc])
                        flex = math.sin(math.pi * u) ** 1.0 * (1.15 if trot[i] > 0.5 else 0.9) if u > 0 else 0.0
                        lean = float(np.clip(((A - P) @ f_p) * 0.5, -0.25, 0.25))
                        m = rot_axis(lat_p, flex * (1 - 0.5 * u) - lean) @ (Ry @ L['m'])       # paw trails behind the wrist in swing
                        toe = rot_axis(lat_p, flex * 1.0 * (1 - u)) @ (Ry @ L['toe'])
                        # sitting / standing: toes flat
                        W = P - m
                        pole = -f_p * 1.0 + UP * 0.15                                        # elbow points back
                        E, W2 = two_bone(A, W, L['l1'], L['l2'], pole)
                        errf[i] = max(errf[i], np.linalg.norm(W2 - W) if u == 0 else 0)
                        dirs = [E - A, W2 - E, m, toe]
                    else:
                        A = Hd[k1]
                        flex = math.sin(math.pi * u) * (0.75 if trot[i] > 0.5 else 0.6) if u > 0 else 0.0
                        m0 = Ry @ L['m']
                        if sit[i] > 0.02:
                            # sitting: the metatarsus lies flat on the floor behind the paw
                            flat = (-f_p) * np.linalg.norm(L['m']) * -1.0     # hock -> paw points forward
                            flat = f_p * np.linalg.norm(L['m']) * 0.985 + np.array([0, 0, L['paw'][2] - 0.045]) * 0
                            w_ = ease(sit[i])
                            mm = m0 * (1 - w_) + (flat + np.array([0, 0, -0.012])) * w_
                            m0 = mm / np.linalg.norm(mm) * np.linalg.norm(L['m'])
                        m = rot_axis(lat_p, flex) @ m0
                        # tilt the metatarsus toward the hip only as much as needed to reach
                        Lmax = (L['l1'] + L['l2']) * 0.985
                        tohip = (A - P); tohip = tohip / np.linalg.norm(tohip) * np.linalg.norm(m)
                        for w_ in np.linspace(0, 1, 21):
                            mm = -( (-m) * (1 - w_) + tohip * w_ ); mm = mm / np.linalg.norm(mm) * np.linalg.norm(L['m'])
                            K = P - mm
                            if np.linalg.norm(K - A) <= Lmax: break
                        m = mm
                        K = P - m
                        side = 1 if s_ == 'L' else -1
                        pole = f_p * 1.0 + UP * 0.2 + lat_p * side * (0.9 * ease(sit[i]))        # stifle points forward (and out when sitting)
                        S, K2 = two_bone(A, K, L['l1'], L['l2'], pole)
                        toe = rot_axis(lat_p, flex * 1.2 * (1 - u)) @ (Ry @ L['toe'])
                        errh[i] = max(errh[i], np.linalg.norm(K2 - K) if u == 0 else 0)
                        dirs = [S - A, K2 - S, m, toe]
                    prev = D[self.par[k1]] if not front else D[bi['scapula.' + s_]]
                    for kk, dvec in zip((k1, k2, k3, k4), dirs):
                        rest_dir = self.T0[kk] - self.H0[kk]
                        if kk == k4:
                            # paw: flat on the floor with the yaw it landed with (never twists while planted)
                            base = Ry
                            D[kk] = swing(base @ rest_dir, dvec) @ base
                        else:
                            D[kk] = swing(prev @ rest_dir, dvec) @ prev
                        prev = D[kk]
                # ---- to bone-local quaternions
                for k in range(B):
                    p = self.par[k]
                    Dpar = D[p] if p >= 0 else np.eye(3)
                    Bm = self.R0[k].T @ Dpar.T @ D[k] @ self.R0[k]
                    Q[i, k] = mat_to_quat(Bm)
                LOC[i] = self.R0[ip].T @ (Hd[ip] - self.H0[ip])

            if errf.max() < 0.001 and errh.max() < 0.001: break
            drop_f = drop_f + env(errf * 1.5); drop_h = drop_h + env(errh * 1.5)
            hs = hs - env(errf * 1.5)
            hip_drop = (hip_drop_nom * (1 - ease(sit)) + np.maximum(drop_h - drop_f, 0) - hip_extra)
            extra_pitch = np.arcsin(np.clip(hip_drop / self.Lb, -0.3, 0.3))
        self.err = (errf.max(), errh.max())
        for t_ in range(1, n):
            flip = (Q[t_] * Q[t_ - 1]).sum(-1) < 0
            Q[t_, flip] *= -1
        # ---- write action
        arm = self.arm
        if arm.animation_data is None: arm.animation_data_create()
        act_ = bpy.data.actions.new(name); arm.animation_data.action = act_
        frames = np.arange(n, dtype=float) + start_frame
        def put(path, idx, vals, group):
            fc = act_.fcurves.new(path, index=idx, action_group=group)
            fc.keyframe_points.add(n)
            fc.keyframe_points.foreach_set('co', np.stack([frames, vals], 1).ravel())
            fc.keyframe_points.foreach_set('interpolation', [1] * n); fc.update()
        for k, nme in enumerate(self.names):
            pb = arm.pose.bones[nme]; pb.rotation_mode = 'QUATERNION'
            for a in range(4): put(f'pose.bones["{nme}"].rotation_quaternion', a, Q[:, k, a], nme)
        for a in range(3): put('pose.bones["pelvis"].location', a, LOC[:, a], 'pelvis')
        self.info = dict(speed=speed, trot=trot, phase=phase, yaw=yaw, hips=hips, drop_f=drop_f, drop_h=drop_h)
        return act_

    def _depth(self, k):
        d = 0
        while self.par[k] >= 0: k = self.par[k]; d += 1
        return d


def check(dog_arm, meshes, f0, f1, floor=0.0, contact=None):
    """paws: never below the floor, planted paws don't move"""
    import bpy
    scn = bpy.context.scene; out = {'below_cm': 0.0, 'slide_cm': 0.0, 'float_cm': 0.0}
    prev = {}
    names = {'hind.L': 'paw_h.L', 'front.L': 'paw_f.L', 'hind.R': 'paw_h.R', 'front.R': 'paw_f.R'}
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        zmin = 9
        for o in meshes:
            e = o.evaluated_get(dg); me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
            mw = np.array(e.matrix_world); z = (co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])[:, 2]
            zmin = min(zmin, z.min()); e.to_mesh_clear()
        out['below_cm'] = max(out['below_cm'], (floor - zmin) * 100)
        out['float_cm'] = max(out['float_cm'], (zmin - floor) * 100)
        for l, bn in names.items():
            p = np.array(dog_arm.matrix_world @ dog_arm.pose.bones[bn].head)
            if contact is not None and contact[l][f - f0] and l in prev and contact[l][f - f0 - 1]:
                out['slide_cm'] = max(out['slide_cm'], float(np.linalg.norm(p - prev[l])) * 100)
            prev[l] = p
    return out

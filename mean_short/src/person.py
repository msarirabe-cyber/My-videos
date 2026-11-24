"""2D cut-out character rig. A Person is drawn from a pose dict.

Angles: degrees, 0 = pointing straight down, +angle = rotates toward the side the
character faces (screen +x for views R/R3). Elbows only bend forward
(forearm - upperarm in [0,145]); knees only bend backward (thigh - shin in [0,140]).
Views: 'F' front, 'B' back, 'R3'/'L3' three-quarter, 'R'/'L' profile.
"""
import math
import skia
from gfx import *

LIGHT = (-0.6, -0.8)   # light comes from upper left (unit-ish vector toward light)


def cel(c, path, color, outline=OUTLINE, ow=2.4, k=0.22, off=None, extra=None, a=255):
    """cel-shaded fill: dark rim on the side away from the light. Outline is a darker
    tone of the fill (painterly, not pure black)."""
    off = off if off is not None else 6
    if outline is OUTLINE:
        outline = mix(dark(color, 0.55), OUTLINE, 0.45)
    fill(c, path, color, outline=None, a=a)
    c.save()
    c.clipPath(path, skia.ClipOp.kIntersect, True)
    sh = skia.Path(path)
    sh.offset(LIGHT[0] * off, LIGHT[1] * off)  # path shifted toward the light
    shadow = skia.Op(path, sh, skia.PathOp.kDifference_PathOp)
    c.drawPath(shadow, paint(dark(color, k), a))
    if extra:
        extra(c)
    c.restore()
    if outline is not None and ow > 0:
        c.drawPath(path, stroke_paint(outline, ow, a))


def ik2(a, t, l1, l2, bend_forward):
    """2-bone IK in the screen plane. Returns (angle1, angle2) using down() angles.
    bend_forward=True -> second bone rotated forward relative to first (elbow);
    False -> second bone rotated backward (knee)."""
    d = dist(a, t)
    # an elbow/knee may never close past 140 deg: keep the target at least that far away
    dmin = math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * math.cos(math.radians(40)))
    d = clamp(d, dmin, (l1 + l2) * 0.9995)
    alpha = ang_of((t[0] - a[0], t[1] - a[1]))
    cphi = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    phi = math.degrees(math.acos(cphi))
    cpsi = clamp((l2 * l2 + d * d - l1 * l1) / (2 * l2 * d), -1, 1)
    psi = math.degrees(math.acos(cpsi))
    if bend_forward:
        return alpha - phi, alpha + psi
    return alpha + phi, alpha - psi


SKINS = {'light': (240, 205, 178), 'fair': (248, 218, 196), 'tan': (214, 165, 125),
         'brown': (150, 98, 68), 'dark': (110, 70, 48)}


class Person:
    def __init__(self, h=600, **kw):
        self.h = h
        self.skin = kw.get('skin', SKINS['light'])
        self.hair = kw.get('hair', (25, 22, 28))
        self.hair_style = kw.get('hair_style', 'short')
        self.head_r = kw.get('head_r', 0.128)           # head height / body height
        self.build = kw.get('build', 1.0)               # width factor
        self.belly = kw.get('belly', 0.0)               # 0..1
        self.shirt = kw.get('shirt', (245, 245, 240))
        self.tie = kw.get('tie', None)
        self.bowtie = kw.get('bowtie', None)
        self.coat = kw.get('coat', None)                # color or None
        self.coat_len = kw.get('coat_len', 0.0)          # 0 = no coat, hem height fraction below pelvis
        self.coat_open = kw.get('coat_open', True)
        self.coat_gap = kw.get('coat_gap', 0.022)
        self.cuff_flare = kw.get('cuff_flare', 1.6)
        self.face = kw.get('face', 'round')
        self.shirt_tails = kw.get('shirt_tails', False)
        self.jacket = kw.get('jacket', None)             # suit jacket color (hip length)
        self.top = kw.get('top', None)                  # sweater/tee color (no shirt)
        self.sleeve = kw.get('sleeve', 'long')
        self.pants = kw.get('pants', (40, 40, 48))
        self.shorts = kw.get('shorts', False)
        self.shoes = kw.get('shoes', (35, 30, 30))
        self.socks = kw.get('socks', None)
        self.scarf = kw.get('scarf', None)
        self.suspenders = kw.get('suspenders', None)
        self.glasses = kw.get('glasses', None)           # 'round','sun'
        self.hat = kw.get('hat', None)                  # ('fedora', color) / ('cap', color)
        self.dress = kw.get('dress', None)
        self.lips = kw.get('lips', None)
        self.child = kw.get('child', False)
        self.mustache = kw.get('mustache', False)
        self.wet = 0.0
        self.legw = kw.get('legw', 1.0)
        L = 1.0
        if self.child:
            self.prop = dict(torso=0.27, neck=0.02, ua=0.15, fa=0.13, hand=0.075, th=0.215, sh=0.2,
                             ank=0.035, foot=0.12, sw=0.24, hw=0.16)
        else:
            self.prop = dict(torso=0.30, neck=0.035, ua=0.175, fa=0.15, hand=0.08, th=0.245, sh=0.245,
                             ank=0.035, foot=0.125, sw=0.2, hw=0.13)

    # ------------------------------------------------------------ geometry
    def L(self, k):
        return self.prop[k] * self.h

    def stand_root_y(self, ground):
        return ground - (self.L('th') + self.L('sh') + self.L('ank')) * 0.985

    def skeleton(self, pose):
        """compute joint positions from pose. returns dict."""
        v = pose.get('view', 'R3')
        mirror = v in ('L', 'L3')
        x0, y0 = pose['root']
        if mirror:
            x0 = -x0
        yaw = {'F': 0, 'B': 0, 'R3': 55, 'L3': 55, 'R': 85, 'L': 85}[v]
        spread = math.cos(math.radians(yaw))
        sk = {'view': v, 'mirror': mirror, 'yaw': yaw, 'spread': spread, 'root': (x0, y0)}
        lean = pose.get('lean', 0.0)
        tl = self.L('torso')
        neck = add((x0, y0), (math.sin(math.radians(lean)) * tl, -math.cos(math.radians(lean)) * tl))
        sk['neck'] = neck
        sk['lean'] = lean
        swh = self.L('sw') * self.build / 2
        hwh = self.L('hw') * max(1.0, self.build * 0.9) / 2
        # lateral axis (person's right->left on screen): F: right is screen-left.
        if v == 'B':
            lat = 1
        else:
            lat = -1
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        def tor(px, py):  # torso local (lateral px, up py from pelvis) -> screen
            return (x0 + px * c + py * s, y0 + px * s - py * c)
        sk['tor'] = tor
        sk['shoulder_r'] = tor(lat * swh * spread - (0.012 * self.h if v in ('R3', 'R') else 0), tl * 0.96)
        sk['shoulder_l'] = tor(-lat * swh * spread + (0.0 if v not in ('R3', 'R') else 0.01 * self.h), tl * 0.96)
        sk['hip_r'] = (x0 + lat * hwh * spread * 0.9, y0 + 0.01 * self.h)
        sk['hip_l'] = (x0 - lat * hwh * spread * 0.9, y0 + 0.01 * self.h)
        # head
        hl = self.L('neck')
        ht = pose.get('head_tilt', 0.0) + lean
        hb = add(neck, (math.sin(math.radians(ht)) * hl, -math.cos(math.radians(ht)) * hl))
        sk['head_base'] = hb
        sk['head_tilt'] = ht
        hh = self.head_r * self.h
        sk['head_c'] = add(hb, (math.sin(math.radians(ht)) * hh * 0.5, -math.cos(math.radians(ht)) * hh * 0.5))
        sk['hh'] = hh
        # limbs
        for side in ('r', 'l'):
            arm = pose.get('arm_' + side, {})
            sp = sk['shoulder_' + side]
            l1, l2 = self.L('ua'), self.L('fa')
            if 'target' in arm:
                t = arm['target']
                if mirror:
                    t = (-t[0], t[1])
                if v in ('F', 'B'):
                    a1, a2 = ik2(sp, t, l1, l2, sp[0] < x0)
                else:
                    a1, a2 = ik2(sp, t, l1, l2, True)
            else:
                a1 = arm.get('sh', -6 if side == 'r' else 6)
                a2 = a1 + clamp(arm.get('el', 12), 0, 145)
            if v in ('F', 'B'):
                pass
            el = add(sp, down(a1, l1))
            wr = add(el, down(a2, l2))
            sk['arm_' + side] = (sp, el, wr, a1, a2, a2 + arm.get('wr', 0))
            leg = pose.get('leg_' + side, {})
            hp = sk['hip_' + side]
            l1, l2 = self.L('th'), self.L('sh')
            if 'target' in leg:
                t = leg['target']
                if mirror:
                    t = (-t[0], t[1])
                if v in ('F', 'B'):
                    a1 = ang_of((t[0] - hp[0], t[1] - hp[1]))
                    d = dist(hp, t)
                    # knee comes toward the camera: foreshortened straight-ish leg
                    k = clamp(d / (l1 + l2), 0.5, 1.0)
                    kn = add(hp, ((t[0] - hp[0]) * 0.5, (t[1] - hp[1]) * 0.5))
                    sk['leg_' + side] = (hp, kn, t, a1, a1, k)
                    continue
                a1, a2 = ik2(hp, t, l1, l2, False)
            else:
                a1 = leg.get('hip', 0)
                a2 = a1 - clamp(leg.get('kn', 3), 0, 140)
            kn = add(hp, down(a1, l1))
            an = add(kn, down(a2, l2))
            sk['leg_' + side] = (hp, kn, an, a1, a2, leg.get('foot', 0))
        return sk

    # ------------------------------------------------------------ drawing
    def draw(self, cv, pose):
        c = cv
        sk = self.skeleton(pose)
        c.save()
        self._mirror = sk['mirror']
        if sk['mirror']:
            c.scale(-1, 1)
        v = sk['view']
        near_arm, far_arm = ('arm_r', 'arm_l')
        near_leg, far_leg = ('leg_r', 'leg_l')
        if v in ('L', 'L3'):
            near_arm, far_arm = 'arm_l', 'arm_r'
            near_leg, far_leg = 'leg_l', 'leg_r'
        ow = max(1.6, self.h * 0.0042)
        self.ow = ow
        props = pose.get('props', {})
        if v in ('R3', 'L3', 'R', 'L'):
            self._coat_back(c, sk, pose)
            self._arm(c, sk, far_arm, pose, far=True)
            self._leg(c, sk, far_leg, pose, far=True)
            self._leg(c, sk, near_leg, pose)
            self._torso(c, sk, pose)
            self._head(c, sk, pose)
            self._arm(c, sk, near_arm, pose)
        elif v == 'F':
            self._coat_back(c, sk, pose)
            self._leg(c, sk, 'leg_r', pose)
            self._leg(c, sk, 'leg_l', pose)
            behind = pose.get('arms_behind', ())
            for a in behind:
                self._arm(c, sk, a, pose, far=True)
            self._torso(c, sk, pose)
            self._head(c, sk, pose)
            for a in ('arm_r', 'arm_l'):
                if a not in behind:
                    self._arm(c, sk, a, pose)
        else:  # back view
            front = pose.get('arms_front', ())   # arms hidden in front of the body
            for a in front:
                self._arm(c, sk, a, pose, far=True)
            self._leg(c, sk, 'leg_r', pose)
            self._leg(c, sk, 'leg_l', pose)
            self._torso(c, sk, pose)
            self._head(c, sk, pose)
            for a in ('arm_r', 'arm_l'):
                if a not in front:
                    self._arm(c, sk, a, pose)
            self._coat_back(c, sk, pose)   # in back view the coat covers the back
            self._head(c, sk, pose, hair_only=True)
        c.restore()
        self.sk = sk
        return sk

    # ---- pieces
    def _hand_xform(self, sk, arm):
        sp, el, wr, a1, a2, a3 = sk[arm]
        return wr, a3

    def _arm(self, c, sk, arm, pose, far=False):
        sp, el, wr, a1, a2, a3 = sk[arm]
        side = arm[-1]
        spec = pose.get(arm, {})
        h = self.h
        sleeve = self.coat or self.jacket or self.top or self.shirt
        if self.dress and not (self.coat or self.jacket or self.top):
            sleeve = self.dress
        if far:
            sleeve = dark(sleeve, 0.18)
        skin = self.skin if not far else dark(self.skin, 0.15)
        bw = self.build ** 0.6
        r1 = h * 0.024 * bw * (1.08 if self.coat else 1.0)
        r2 = h * 0.021 * bw * (1.15 if self.coat else 1.0)
        prop = spec.get('prop')
        grip = spec.get('grip', 'relax')
        # prop behind the hand
        if prop and spec.get('prop_behind', True):
            prop(c, wr, a3, self, far)
        if self.sleeve == 'short' and not (self.coat or self.jacket):
            cel(c, capsule(el, wr, h * 0.018, h * 0.016), skin, ow=self.ow)
            cel(c, capsule(sp, el, h * 0.02 * bw, h * 0.018), skin, ow=self.ow)
            sl = add(sp, down(a1, self.L('ua') * 0.45))
            cel(c, capsule(sp, sl, r1, r1 * 0.95), sleeve, ow=self.ow)
        elif self.sleeve == 'none' and not (self.coat or self.jacket):
            cel(c, capsule(el, wr, h * 0.018, h * 0.016), skin, ow=self.ow)
            cel(c, capsule(sp, el, h * 0.021 * bw, h * 0.018), skin, ow=self.ow)
        else:
            cuff = add(el, down(a2, self.L('fa') * 0.93))
            cel(c, capsule(el, cuff, r2, r2 * (self.cuff_flare if self.coat else 1.05)), sleeve, ow=self.ow)
            cel(c, capsule(sp, el, r1, r2), sleeve, ow=self.ow)
            if self.coat or self.jacket:  # white shirt cuff peeking out
                cf = add(el, down(a2, self.L('fa') * 0.99))
                fill(c, capsule(cuff, cf, r2 * 0.62, r2 * 0.6), self.shirt, ow=self.ow * 0.7)
        if 'cup' in spec:
            self._cup_hand(c, wr, a3, spec['cup'], skin)
        elif spec.get('phone'):
            self._phone_hand(c, wr, skin)
        else:
            self._hand(c, wr, a3, grip, skin, far, spec)
        if prop and not spec.get('prop_behind', True):
            prop(c, wr, a3, self, far)

    def _cup_hand(self, c, wr, ang, tilt, skin):
        """to-go cup held upright: fingers wrapped round its middle, thumb on the near side"""
        from props import cup
        h = self.h
        hl = self.L('hand')
        o = self.ow * 0.8
        cc = add(wr, down(ang, hl * 0.55))
        cup(c, h, cc, tilt, ow=self.ow)
        c.save(); c.translate(*cc); c.rotate(tilt)
        cw = 0.026 * h
        # back of the hand / fingers wrapping the cup body
        p = path_smooth([(-cw * 1.15, -hl * 0.28), (cw * 1.1, -hl * 0.3), (cw * 1.22, hl * 0.0), (cw * 1.1, hl * 0.3),
                         (-cw * 1.1, hl * 0.32), (-cw * 1.25, 0)], tension=0.35)
        cel(c, p, skin, ow=o, off=3)
        for k in (-0.12, 0.05, 0.2):
            line(c, [(-cw * 0.2, hl * k), (cw * 1.05, hl * k)], dark(skin, 0.4), w=o * 0.7)
        # thumb resting on the upper side
        fill(c, capsule((-cw * 1.0, -hl * 0.22), (-cw * 0.1, -hl * 0.34), hl * 0.08, hl * 0.07), skin, ow=o)
        c.restore()

    def _phone_hand(self, c, wr, skin):
        """phone held up in front of her face/chest, screen toward HER: the camera sees the
        back of the phone (case + lens), her fingers curled round from behind"""
        h = self.h
        hl = self.L('hand')
        o = self.ow * 0.8
        pw, ph = h * 0.034, h * 0.068
        cx, cy = wr[0], wr[1] - hl * 0.55
        # palm/heel of the hand under the phone
        cel(c, path_smooth([(cx - pw * 0.6, cy + ph * 0.58), (cx + pw * 0.6, cy + ph * 0.58), (cx + pw * 0.55, cy + ph * 0.2), (cx - pw * 0.55, cy + ph * 0.2)]), skin, ow=o, off=3)
        # back of the phone: case, camera lens, faint glow of the screen round the edges
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(cx - pw * 0.56, cy - ph * 0.53, cx + pw * 0.56, cy + ph * 0.53), pw * 0.22, pw * 0.22), paint((170, 205, 235), 120))
        fill(c, rect(cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2, pw * 0.2), (70, 74, 86), outline=(20, 20, 26), ow=o)
        fill(c, rect(cx - pw * 0.36, cy - ph * 0.42, cx - pw * 0.02, cy - ph * 0.22, pw * 0.08), (40, 42, 50), outline=None)
        fill(c, oval(cx - pw * 0.2, cy - ph * 0.36, pw * 0.08, pw * 0.08), (18, 18, 22), outline=(120, 120, 130), ow=o * 0.5)
        # fingers wrapping round the right edge onto the back
        for k in range(4):
            fy = cy - ph * 0.05 + ph * 0.13 * k
            fill(c, capsule((cx + pw * 0.62, fy), (cx + pw * 0.22, fy + ph * 0.02), pw * 0.12, pw * 0.11), skin, ow=o * 0.8)
        # thumb edge on the left side
        fill(c, oval(cx - pw * 0.55, cy + ph * 0.12, pw * 0.11, ph * 0.12), skin, ow=o * 0.8)

    def _hand(self, c, wr, ang, grip, skin, far, spec):
        h = self.h
        hl = self.L('hand')
        c.save()
        c.translate(*wr)
        c.rotate(-ang)   # local: +y along the hand (down() convention)
        hw = hl * 0.42
        o = self.ow * 0.8
        flip = spec.get('flip', 1)
        if flip < 0:
            c.scale(-1, 1)
        if grip in ('fist', 'hold'):
            # fist wrapped around something at local (0, 0.62*hl)
            p = path_smooth([(-hw * 0.55, 0), (hw * 0.6, 0.02 * hl), (hw * 0.75, hl * 0.45), (hw * 0.55, hl * 0.8),
                             (0, hl * 0.9), (-hw * 0.6, hl * 0.78), (-hw * 0.7, hl * 0.35)])
            cel(c, p, skin, ow=o, off=3)
            for i in range(3):
                yy = hl * (0.42 + i * 0.15)
                line(c, [(hw * 0.25, yy), (hw * 0.7, yy + hl * 0.03)], dark(skin, 0.45), w=o * 0.8)
            # thumb across
            line(c, [(-hw * 0.5, hl * 0.25), (hw * 0.1, hl * 0.5)], dark(skin, 0.4), w=o * 0.9)
        elif grip == 'cup':
            p = path_smooth([(-hw * 0.5, 0), (hw * 0.55, 0), (hw * 0.75, hl * 0.4), (hw * 0.6, hl * 0.75),
                             (-hw * 0.4, hl * 0.8), (-hw * 0.65, hl * 0.35)])
            cel(c, p, skin, ow=o, off=3)
        elif grip == 'point':
            p = path_smooth([(-hw * 0.55, 0), (hw * 0.55, 0), (hw * 0.65, hl * 0.45), (hw * 0.4, hl * 0.62),
                             (-hw * 0.5, hl * 0.62), (-hw * 0.65, hl * 0.3)])
            cel(c, p, skin, ow=o, off=3)
            fill(c, capsule((hw * 0.3, hl * 0.5), (hw * 0.35, hl * 1.15), hw * 0.17, hw * 0.13), skin, ow=o)
        elif grip == 'open':
            p = path_smooth([(-hw * 0.55, 0), (hw * 0.55, 0), (hw * 0.75, hl * 0.55), (hw * 0.5, hl * 1.0),
                             (-hw * 0.4, hl * 1.02), (-hw * 0.7, hl * 0.5)])
            cel(c, p, skin, ow=o, off=3)
            for i in (-0.25, 0.05, 0.32):
                line(c, [(hw * i, hl * 0.62), (hw * i * 1.05, hl * 0.95)], dark(skin, 0.4), w=o * 0.7)
            fill(c, capsule((-hw * 0.55, hl * 0.2), (-hw * 1.05, hl * 0.6), hw * 0.19, hw * 0.15), skin, ow=o)
        else:  # relaxed, fingers gently curled
            p = path_smooth([(-hw * 0.5, 0), (hw * 0.5, 0), (hw * 0.68, hl * 0.5), (hw * 0.45, hl * 0.86),
                             (-hw * 0.1, hl * 0.95), (-hw * 0.6, hl * 0.62)])
            cel(c, p, skin, ow=o, off=3)
            line(c, [(hw * 0.0, hl * 0.55), (hw * 0.35, hl * 0.82)], dark(skin, 0.4), w=o * 0.7)
            fill(c, capsule((-hw * 0.5, hl * 0.18), (-hw * 0.62, hl * 0.6), hw * 0.17, hw * 0.14), skin, ow=o)
        c.restore()

    def _leg(self, c, sk, leg, pose, far=False):
        hp, kn, an, a1, a2, foot = sk[leg]
        h = self.h
        v = sk['view']
        pants = self.pants if not far else dark(self.pants, 0.2)
        shoe = self.shoes if not far else dark(self.shoes, 0.2)
        bw = self.legw * (self.build ** 0.5)
        r_th, r_kn, r_an = h * 0.034 * bw, h * 0.025 * bw, h * 0.018 * bw
        if v in ('F', 'B'):
            r_th, r_kn, r_an = h * 0.032 * bw, h * 0.024 * bw, h * 0.018 * bw
        skin = self.skin if not far else dark(self.skin, 0.15)
        if self.shorts:
            sh_end = add(hp, ((kn[0] - hp[0]) * 0.8, (kn[1] - hp[1]) * 0.8))
            cel(c, capsule(kn, an, r_kn * 0.7, r_an * 0.85), skin, ow=self.ow)
            cel(c, capsule(hp, kn, r_th * 0.75, r_kn * 0.72), skin, ow=self.ow)
            cel(c, capsule(hp, sh_end, r_th * 1.05, r_kn * 1.25), pants, ow=self.ow)
        elif self.dress:
            cel(c, capsule(kn, an, r_kn * 0.62, r_an * 0.75), self.socks or dark(skin, 0.05), ow=self.ow)
            cel(c, capsule(hp, kn, r_th * 0.7, r_kn * 0.65), self.socks or skin, ow=self.ow)
        else:
            cel(c, capsule(kn, an, r_kn, r_an * 1.05), pants, ow=self.ow)
            cel(c, capsule(hp, kn, r_th, r_kn), pants, ow=self.ow)
        if self.socks and not self.dress and not self.shorts:
            d = (an[0] - kn[0], an[1] - kn[1])
            ln = math.hypot(*d) or 1
            top = (an[0] - d[0] / ln * h * 0.025, an[1] - d[1] / ln * h * 0.025)
            fill(c, capsule(top, an, r_an * 0.95, r_an * 0.95), self.socks if not far else dark(self.socks, 0.15), ow=self.ow * 0.7)
        self._shoe(c, an, a2, foot, shoe, v, sk, leg, pose)

    def _shoe(self, c, an, shin_ang, pitch, color, v, sk, leg, pose):
        h = self.h
        fl = self.L('foot')
        o = self.ow
        c.save()
        c.translate(*an)
        if v in ('F', 'B'):
            # front/back: small oval shoe below the ankle, turned out slightly
            spec = pose.get(leg, {})
            lift = spec.get('lift', 0)
            sx = -1 if leg == 'leg_r' else 1
            if v == 'B':
                sx = -sx
            c.rotate(sx * 8)
            if v == 'F':
                p = path_smooth([(-fl * 0.22, -fl * 0.08), (fl * 0.22, -fl * 0.08), (fl * 0.27, fl * 0.12),
                                 (fl * 0.18, fl * 0.24 + fl * 0.1 * (1 - lift)), (-fl * 0.18, fl * 0.24 + fl * 0.1 * (1 - lift)),
                                 (-fl * 0.27, fl * 0.12)])
            else:
                # back view: heel and, when lifted, the sole
                p = path_smooth([(-fl * 0.2, -fl * 0.1), (fl * 0.2, -fl * 0.1), (fl * 0.22, fl * 0.12),
                                 (fl * 0.16, fl * 0.2 + lift * fl * 0.25), (-fl * 0.16, fl * 0.2 + lift * fl * 0.25),
                                 (-fl * 0.22, fl * 0.12)])
            cel(c, p, color, ow=o, off=3)
            if v == 'B' and lift > 0.2:
                fill(c, rect(-fl * 0.15, fl * 0.12, fl * 0.15, fl * 0.2 + lift * fl * 0.24, fl * 0.05),
                     mix(color, (120, 110, 100), 0.5), ow=o * 0.6)
        else:
            ang = 90 + pitch   # 90 = pointing forward (+x)
            c.rotate(pitch)
            # local: +x forward along the foot, +y down
            toe, heel = fl * 0.78, -fl * 0.24
            p = path_smooth([(heel, -fl * 0.12), (fl * 0.1, -fl * 0.16), (toe * 0.85, -fl * 0.06),
                             (toe, fl * 0.05), (toe * 0.9, fl * 0.13), (heel * 0.9, fl * 0.13), (heel * 1.05, fl * 0.02)])
            cel(c, p, color, ow=o, off=3)
            line(c, [(heel * 0.9, fl * 0.1), (toe * 0.9, fl * 0.1)], light(color, 0.25), w=o * 0.8)
        c.restore()

    def _coat_pts(self, sk, pose, side):
        """outline of one coat panel. side -1 = screen-left panel, +1 = screen-right."""
        h = self.h
        tor = sk['tor']
        x0, y0 = sk['root']
        tl = self.L('torso')
        swh = self.L('sw') * self.build / 2
        sp = sk['spread']
        yawr = math.radians(sk['yaw'])
        fx = math.sin(yawr) * 0.035 * h * self.build
        hem = self.coat_len * h
        swing = pose.get('coat_swing', 0.0) * h * 0.025
        flare = pose.get('coat_flare', 0.0) * h * 0.05
        gap = h * self.coat_gap if self.coat_open else 0.0
        back = math.sin(yawr) * 0.035 * h * self.build
        if side < 0:
            outer_sh = -swh * sp - back * 0.6
            outer_mid = -swh * sp * 1.02 - back
            outer_hem = -swh * sp * 1.25 - back * 1.2 - flare
            inner = fx - gap
            hem_in = fx * 0.6 - gap * 1.4 - 0.004 * h
        else:
            outer_sh = swh * sp + fx * 0.5
            outer_mid = swh * sp * 1.02 + fx * 0.7
            outer_hem = swh * sp * 1.3 + fx * 0.9 + flare
            inner = fx + gap
            hem_in = fx * 0.6 + gap * 1.4 + 0.004 * h
        return [tor(outer_sh, tl * 0.985), tor(outer_mid, tl * 0.55), tor(outer_mid * 1.02, tl * 0.05),
                (x0 + outer_hem + swing, y0 + hem), (x0 + (outer_hem + hem_in) / 2 + swing, y0 + hem + h * 0.006),
                (x0 + hem_in + swing * 0.8, y0 + hem),
                tor(inner * 0.8 + (hem_in - inner) * 0.1, tl * 0.25), tor(inner, tl * 0.6), tor(inner * 0.6 + side * h * 0.004, tl * 0.98)]

    def _coat_back(self, c, sk, pose):
        if not self.coat:
            return
        v = sk['view']
        h = self.h
        tor = sk['tor']
        x0, y0 = sk['root']
        hem = self.coat_len * h
        tl = self.L('torso')
        swh = self.L('sw') * self.build / 2
        swing = pose.get('coat_swing', 0.0) * h * 0.025
        flare = pose.get('coat_flare', 0.0) * h * 0.05
        lin_c = dark(self.coat, 0.45)
        if v != 'B':
            # lining seen inside the open coat, behind the legs
            l = self._coat_pts(sk, pose, -1)
            r = self._coat_pts(sk, pose, 1)
            pts = [l[0], r[0], r[2], r[3], (x0 + swing, y0 + hem * 0.97), l[3], l[2]]
            fill(c, path_smooth(pts, tension=0.3), lin_c, ow=self.ow)
        else:
            sr, sl = sk['shoulder_r'], sk['shoulder_l']
            sp = 1.0
            pts = [(sl[0] - h * 0.006, sl[1] - h * 0.004), tor(0, tl * 1.0), (sr[0] + h * 0.006, sr[1] - h * 0.004),
                   tor(swh * 1.06, tl * 0.55), tor(swh * 1.08, tl * 0.05),
                   (x0 + swh * 1.3 + flare + swing, y0 + hem),
                   (x0 + swing, y0 + hem + h * 0.008),
                   (x0 - swh * 1.3 - flare + swing, y0 + hem),
                   tor(-swh * 1.08, tl * 0.05), tor(-swh * 1.06, tl * 0.55)]
            cel(c, path_smooth(pts, tension=0.3), self.coat, ow=self.ow, off=h * 0.02, k=0.35)
            line(c, [tor(0, tl * 0.15), (x0 + swing * 0.9, y0 + hem)], light(self.coat, 0.12), w=self.ow * 0.8)
            line(c, [tor(-swh * 0.5, tl * 0.32), tor(swh * 0.5, tl * 0.32)], light(self.coat, 0.08), w=self.ow * 0.7)
            col_p = path_smooth([(sl[0] + h * 0.012, sl[1] - h * 0.006), tor(0, tl * 1.04), (sr[0] - h * 0.012, sr[1] - h * 0.006),
                                 tor(0, tl * 0.92)])
            cel(c, col_p, light(self.coat, 0.06), ow=self.ow)

    def _torso(self, c, sk, pose):
        v = sk['view']
        h = self.h
        tor = sk['tor']
        x0, y0 = sk['root']
        tl = self.L('torso')
        sw = self.L('sw') * self.build / 2
        hw = self.L('hw') * max(1, self.build * 0.9) / 2
        o = self.ow
        sp = sk['spread']
        yawr = math.radians(sk['yaw'])
        belly = self.belly
        fx = math.sin(yawr) * 0.035 * h * self.build
        back = math.sin(yawr) * 0.035 * h * self.build
        if v == 'B':
            if not self.coat:
                top = self.jacket or self.top or self.dress or self.shirt
                pts = [tor(-sw, tl * 0.95), tor(sw, tl * 0.95), tor(sw * 1.02, tl * 0.5), tor(hw * 1.1, 0.0),
                       (x0 + hw * 1.05, y0 + h * 0.06), (x0 - hw * 1.05, y0 + h * 0.06), tor(-hw * 1.1, 0), tor(-sw * 1.02, tl * 0.5)]
                cel(c, path_smooth(pts, tension=0.3), top, ow=o, off=h * 0.015)
                if self.dress:
                    hem = h * 0.2
                    p = path_poly([tor(-hw * 1.1, tl * 0.1), tor(hw * 1.1, tl * 0.1), (x0 + hw * 1.6, y0 + hem), (x0 - hw * 1.6, y0 + hem)])
                    cel(c, p, self.dress, ow=o)
            if self.scarf:
                self._scarf(c, sk, back=True)
            return
        # trousers seat / pelvis
        pel = path_smooth([tor(-hw * (0.8 + 0.2 * sp) - back * 0.5, h * 0.04), tor(hw * (0.8 + 0.2 * sp) + fx * 0.5, h * 0.04),
                           (x0 + hw * (0.85 + 0.2 * sp) + fx * 0.4, y0 + h * 0.06), (x0 + fx * 0.3, y0 + h * 0.075),
                           (x0 - hw * (0.85 + 0.2 * sp) - back * 0.4, y0 + h * 0.06)])
        if not self.dress:
            cel(c, pel, self.pants, ow=o)
        bl = belly * h * 0.07
        top = self.top or self.shirt
        if self.dress and not self.top:
            top = self.dress
        L_ = -sw * sp - back * 0.7
        R_ = sw * sp + fx * 0.6
        body = [tor(L_ * 0.92, tl * 0.985), tor(R_ * 0.9, tl * 0.985),
                tor(R_ * 1.02 + bl * 0.4, tl * 0.6), tor(hw * (0.75 + 0.25 * sp) + fx * 0.8 + bl, tl * 0.22),
                tor(hw * (0.8 + 0.25 * sp) + fx * 0.5 + bl * 0.6, h * 0.02), tor(-hw * (0.8 + 0.25 * sp) - back * 0.5, h * 0.02),
                tor(-hw * (0.75 + 0.25 * sp) - back * 0.7 - bl * 0.2, tl * 0.22), tor(L_ * 1.0, tl * 0.6)]
        cel(c, path_smooth(body, tension=0.35), top, ow=o, off=h * 0.012)
        cx = fx
        if self.coat and self.shirt_tails:
            tail = [tor(L_ * 0.75, tl * 0.2), tor(R_ * 0.75, tl * 0.2), (x0 + R_ * 0.8 + fx * 0.2, y0 + h * 0.075),
                    (x0 + fx * 0.6, y0 + h * 0.085), (x0 + L_ * 0.8, y0 + h * 0.075)]
            cel(c, path_smooth(tail, tension=0.3), top, ow=o, off=h * 0.01)
        if self.top is None and not self.dress:
            # shirt collar
            for sd in (-1, 1):
                line(c, [tor(cx + sd * h * 0.004, tl * 0.985), tor(cx + sd * h * 0.022, tl * 0.93), tor(cx + sd * h * 0.006, tl * 0.92)],
                     dark(top, 0.25), w=o * 0.8)
        if self.suspenders:
            for sx in (-0.55, 0.55):
                line(c, [tor(sw * sx * sp + cx, tl * 0.97), tor(hw * sx * 1.1 * sp + cx, h * 0.03)], self.suspenders, w=h * 0.011)
        if self.tie:
            tp = [tor(cx - h * 0.006, tl * 0.95), tor(cx + h * 0.006, tl * 0.95), tor(cx + h * 0.009, tl * 0.4),
                  tor(cx, tl * 0.34), tor(cx - h * 0.009, tl * 0.4)]
            fill(c, path_poly(tp), self.tie, ow=o * 0.6)
            fill(c, path_poly([tor(cx - h * 0.008, tl * 0.96), tor(cx + h * 0.008, tl * 0.96), tor(cx + h * 0.005, tl * 0.92), tor(cx - h * 0.005, tl * 0.92)]),
                 dark(self.tie, 0.2), ow=o * 0.5)
        if self.bowtie:
            b = tor(cx, tl * 0.93)
            fill(c, path_poly([(b[0], b[1]), (b[0] - h * 0.022, b[1] - h * 0.011), (b[0] - h * 0.022, b[1] + h * 0.011)]), self.bowtie, ow=o * 0.6)
            fill(c, path_poly([(b[0], b[1]), (b[0] + h * 0.022, b[1] - h * 0.011), (b[0] + h * 0.022, b[1] + h * 0.011)]), self.bowtie, ow=o * 0.6)
        if self.dress:
            hem = h * 0.22
            p = path_smooth([tor(-hw * 1.0 - back * 0.5, h * 0.06), tor(hw * 1.0 + bl + fx * 0.5, h * 0.06),
                             (x0 + hw * 1.6 + fx * 0.5, y0 + hem), (x0 + fx * 0.3, y0 + hem * 1.03), (x0 - hw * 1.6 - back * 0.5, y0 + hem)], tension=0.3)
            cel(c, p, self.dress, ow=o)
        if self.jacket:
            jl = h * 0.07
            for side in (-1, 1):
                outer_sh = (L_ if side < 0 else R_) * 0.98
                outer_hp = (-hw * (0.9 + 0.25 * sp) - back * 0.6 - bl * 0.2) if side < 0 else (hw * (0.9 + 0.25 * sp) + fx * 0.7 + bl)
                jp = [tor(outer_sh, tl * 0.99), tor(outer_sh * 1.05 + (bl * 0.4 if side > 0 else 0), tl * 0.55),
                      tor(outer_hp, tl * 0.1), (x0 + outer_hp, y0 + jl),
                      (x0 + cx + side * h * 0.006 + (bl * 0.5 if side > 0 else 0), y0 + jl * 1.1),
                      tor(cx + side * h * 0.012 + (bl * 0.9 if side > 0 else 0) * 0.5, tl * 0.42),
                      tor(cx + side * h * 0.028, tl * 0.93)]
                cel(c, path_smooth(jp, tension=0.3), self.jacket, ow=o, off=h * 0.012)
                line(c, [tor(cx + side * h * 0.026, tl * 0.95), tor(cx + side * h * 0.036, tl * 0.66), tor(cx + side * h * 0.012, tl * 0.44)],
                     dark(self.jacket, 0.4), w=o * 0.8)
            for i in range(2):
                b = tor(cx + h * 0.012 + bl * 0.45, tl * (0.3 - i * 0.12))
                fill(c, oval(b[0], b[1], h * 0.004, h * 0.004), dark(self.jacket, 0.5), outline=None)
        if self.coat:
            for side in (-1, 1):
                pts = self._coat_pts(sk, pose, side)
                cel(c, path_smooth(pts, tension=0.28), self.coat, ow=o, off=h * 0.02, k=0.32)
                lp = [pts[-1], add(pts[-2], (side * h * 0.022, -h * 0.01)), pts[-3]]
                line(c, lp, light(self.coat, 0.14), w=o * 0.8)
        if self.scarf:
            self._scarf(c, sk)
        if self.wet > 0:
            for i in range(6):
                px = tor((i - 2.5) * sw * 0.32 * sp + fx, tl * (0.15 + 0.17 * (i % 4)))
                fill(c, oval(px[0], px[1], h * 0.0035, h * 0.006), (200, 230, 250), outline=None, a=int(220 * self.wet))

    def _scarf(self, c, sk, back=False):
        h = self.h
        tor = sk['tor']
        tl = self.L('torso')
        sw = self.L('sw') * self.build / 2
        o = self.ow
        fx = (1 - sk['spread']) * h * 0.02
        p = path_smooth([tor(-sw * 0.62, tl * 1.0), tor(sw * 0.62 + fx, tl * 1.0), tor(sw * 0.55 + fx, tl * 0.88),
                         tor(fx, tl * 0.84), tor(-sw * 0.55, tl * 0.88)])
        cel(c, p, self.scarf, ow=o)
        if not back:
            tail = path_smooth([tor(fx - h * 0.025, tl * 0.92), tor(fx + h * 0.02, tl * 0.92), tor(fx + h * 0.025, tl * 0.45),
                                tor(fx - h * 0.02, tl * 0.42)], tension=0.3)
            cel(c, tail, self.scarf, ow=o)

    def _head(self, c, sk, pose, hair_only=False):
        h = self.h
        v = sk['view']
        hb, hc, hh = sk['head_base'], sk['head_c'], sk['hh']
        tilt = sk['head_tilt']
        o = self.ow
        hw = hh * (0.74 if not self.child else 0.9)
        face_yaw = pose.get('face_yaw', sk['yaw'] if v != 'B' else 180)
        if sk['mirror'] and 'face_yaw' in pose:
            pass
        if not hair_only:
            # neck
            nb = sk['neck']
            cel(c, capsule(nb, hb, hw * 0.24 * (self.build ** 0.5), hw * 0.22 * (self.build ** 0.5)), self.skin, ow=o)
            if self.scarf:
                pass
        c.save()
        c.translate(*hc)
        c.rotate(-tilt)
        fy = math.sin(math.radians(face_yaw)) if face_yaw < 170 else 0
        # head outline: oval, jaw tapering to chin shifted toward facing side
        chin = (fy * hw * 0.25, hh * 0.5)
        if not hair_only:
            if self.hair_style == 'mummy':
                pass
            if self.face == 'long':
                chin = (fy * hw * 0.32, hh * 0.56)
                hp = path_smooth([(-hw * 0.46, -hh * 0.22), (0, -hh * 0.5), (hw * 0.46, -hh * 0.22), (hw * (0.42 + fy * 0.06), hh * 0.12),
                                  (chin[0] + hw * 0.12, hh * 0.48), chin, (chin[0] - hw * 0.14, hh * 0.47),
                                  (-hw * (0.42 - fy * 0.08), hh * 0.1)], tension=0.4)
            elif self.face == 'wide':
                hp = path_smooth([(-hw * 0.55, -hh * 0.2), (0, -hh * 0.5), (hw * 0.55, -hh * 0.2), (hw * (0.58 + fy * 0.04), hh * 0.18),
                                  (chin[0] + hw * 0.3, hh * 0.46), chin, (chin[0] - hw * 0.32, hh * 0.45),
                                  (-hw * (0.58 - fy * 0.06), hh * 0.16)], tension=0.45)
            else:
                hp = path_smooth([(-hw * 0.5, -hh * 0.2), (0, -hh * 0.5), (hw * 0.5, -hh * 0.2), (hw * (0.46 + fy * 0.06), hh * 0.15),
                                  (chin[0] + hw * 0.18, hh * 0.44), chin, (chin[0] - hw * 0.2, hh * 0.42),
                                  (-hw * (0.46 - fy * 0.08), hh * 0.12)], tension=0.45)
            cel(c, hp, self.skin, ow=o, off=hh * 0.06)
            # ear on the far side for 3/4
            if 0.3 < fy < 0.95:
                fill(c, oval(-hw * 0.47, hh * 0.04, hw * 0.08, hh * 0.1), dark(self.skin, 0.1), ow=o * 0.8)
            if face_yaw < 170:
                self._face(c, hw, hh, fy, pose)
        self._hair(c, hw, hh, fy, face_yaw >= 170, pose)
        if self.hat and not hair_only:
            self._hat(c, hw, hh, fy)
        c.restore()

    def _face(self, c, hw, hh, fy, pose):
        o = self.ow
        expr = pose.get('expr', 'smile')
        cx = fy * hw * 0.22
        ey = -hh * 0.02
        es = hw * 0.2 * (1 - abs(fy) * 0.35)   # eye spacing
        ink = (30, 24, 30)
        blink = pose.get('blink', 0)
        eye_open = {'shock': 1.6, 'wide': 1.4}.get(expr, 1.0) * (1 - blink)
        for side in (-1, 1):
            ex = cx + side * es
            sz = hw * 0.07 * (1 - (0.3 * fy if side < 0 else 0))
            if self.glasses == 'sun':
                continue
            if eye_open < 0.15:
                line(c, [(ex - sz, ey), (ex + sz, ey)], ink, w=o * 0.9)
            elif expr in ('shock', 'wide'):
                fill(c, oval(ex, ey, sz * 1.1, sz * 1.3 * eye_open / 1.6), (255, 255, 255), ow=o * 0.6)
                fill(c, oval(ex + fy * sz * 0.3, ey, sz * 0.45, sz * 0.55), ink, outline=None)
            elif expr == 'sly':
                fill(c, oval(ex, ey + sz * 0.1, sz * 0.9, sz * 0.45), ink, outline=None)
            else:
                fill(c, oval(ex, ey, sz * 0.62, sz * 0.85 * eye_open), ink, outline=None)
            # brows
            by = ey - hh * 0.09 - (hh * 0.05 if expr in ('shock', 'wide') else 0)
            tilt = {'angry': 0.5, 'sly': -0.25, 'sad': -0.5}.get(expr, 0)
            line(c, [(ex - sz * 1.3, by + side * tilt * sz * -1), (ex + sz * 1.3, by - side * tilt * sz * -1)], self.hair if self.hair != (230, 230, 230) else ink, w=o * 1.2)
        if self.glasses == 'sun':
            for side in (-1, 1):
                ex = cx + side * es
                fill(c, rect(ex - hw * 0.15, ey - hh * 0.06, ex + hw * 0.15, ey + hh * 0.05, hh * 0.02), (15, 15, 20), ow=o * 0.6)
            line(c, [(cx - es + hw * 0.15, ey - hh * 0.03), (cx + es - hw * 0.15, ey - hh * 0.03)], (15, 15, 20), w=o)
        elif self.glasses == 'round':
            for side in (-1, 1):
                ex = cx + side * es
                c.drawCircle(ex, ey, hw * 0.13, stroke_paint((40, 30, 30), o * 0.8))
        # nose
        nx = cx + fy * hw * 0.12
        line(c, [(nx, hh * 0.04), (nx + fy * hw * 0.07 + hw * 0.02, hh * 0.13), (nx - hw * 0.01, hh * 0.15)], dark(self.skin, 0.45), w=o * 0.8)
        # mouth
        my = hh * 0.27
        mx = cx + fy * hw * 0.05
        if self.mustache:
            fill(c, path_smooth([(mx - hw * 0.16, my - hh * 0.03), (mx + hw * 0.16, my - hh * 0.03), (mx + hw * 0.12, my + hh * 0.0),
                                 (mx - hw * 0.12, my + hh * 0.0)]), self.hair, outline=None)
        if expr in ('shock', 'open', 'yell'):
            r = hw * (0.1 if expr == 'open' else 0.13)
            fill(c, oval(mx, my + hh * 0.02, r * 0.8, r * 1.1), (90, 30, 35), ow=o * 0.7)
        elif expr in ('smile', 'sly'):
            line(c, [(mx - hw * 0.12, my - hh * 0.01), (mx, my + hh * 0.025), (mx + hw * 0.14, my - hh * 0.03)], (90, 40, 40), w=o * 0.9, smooth=True)
        elif expr == 'grin':
            p = path_smooth([(mx - hw * 0.16, my - hh * 0.02), (mx + hw * 0.17, my - hh * 0.03), (mx + hw * 0.08, my + hh * 0.06), (mx - hw * 0.08, my + hh * 0.06)])
            fill(c, p, (255, 255, 255), ow=o * 0.7)
        elif expr == 'sad':
            line(c, [(mx - hw * 0.1, my + hh * 0.02), (mx, my - hh * 0.005), (mx + hw * 0.1, my + hh * 0.02)], (90, 40, 40), w=o * 0.9, smooth=True)
        else:
            line(c, [(mx - hw * 0.09, my), (mx + hw * 0.1, my)], (90, 40, 40), w=o * 0.9)
        if self.lips:
            fill(c, oval(mx, my + hh * 0.005, hw * 0.07, hh * 0.018), self.lips, outline=None, a=200)

    def _hair(self, c, hw, hh, fy, back, pose):
        st = self.hair_style
        hc = self.hair
        o = self.ow
        if st == 'none':
            return
        if st == 'spiky':
            # the hero: big messy black hair, spikes flicking out to the sides and up
            sx = -fy * hw * 0.15
            pts = [(-hw * 0.5, hh * 0.18), (-hw * 0.78, hh * 0.1), (-hw * 0.6, -hh * 0.02), (-hw * 1.18, -hh * 0.12),
                   (-hw * 0.7, -hh * 0.25), (-hw * 1.0, -hh * 0.5), (-hw * 0.5, -hh * 0.45), (-hw * 0.55, -hh * 0.78),
                   (-hw * 0.18, -hh * 0.55), (hw * 0.1, -hh * 0.9), (hw * 0.25, -hh * 0.56), (hw * 0.78, -hh * 0.78),
                   (hw * 0.58, -hh * 0.42), (hw * 1.15, -hh * 0.36), (hw * 0.62, -hh * 0.18), (hw * 0.95, -hh * 0.02)]
            if not back:
                pts += [(hw * (0.5 + fy * 0.1), -hh * 0.02), (hw * 0.38 + fy * hw * 0.15, -hh * 0.2), (hw * 0.25, -hh * 0.02),
                        (hw * 0.12, -hh * 0.22), (-hw * 0.08, -hh * 0.08), (-hw * 0.22, -hh * 0.25), (-hw * 0.45, -hh * 0.05)]
            else:
                pts += [(hw * 0.6, hh * 0.2), (hw * 0.35, hh * 0.38), (hw * 0.12, hh * 0.25), (-hw * 0.15, hh * 0.4), (-hw * 0.38, hh * 0.28)]
            pts = [(x + sx, y) for x, y in pts]
            fill(c, path_smooth(pts, tension=0.12), hc, outline=OUTLINE, ow=o * 0.8)
            line(c, [(-hw * 0.35 + sx, -hh * 0.4), (hw * 0.0 + sx, -hh * 0.5), (hw * 0.3 + sx, -hh * 0.45)], light(hc, 0.22), w=o, smooth=True)
            return
        if st == 'bald':
            fill(c, path_smooth([(-hw * 0.5, -hh * 0.05), (-hw * 0.52, hh * 0.12), (-hw * 0.42, hh * 0.1), (-hw * 0.4, -hh * 0.06)]), hc, ow=o * 0.6)
            fill(c, path_smooth([(hw * 0.5, -hh * 0.05), (hw * 0.52, hh * 0.12), (hw * 0.42, hh * 0.1), (hw * 0.4, -hh * 0.06)]), hc, ow=o * 0.6)
            return
        if st == 'pigtails':
            for side in (-1, 1):
                fill(c, oval(side * hw * 0.68, -hh * 0.12, hw * 0.2, hh * 0.13), hc, ow=o)
                fill(c, oval(side * hw * 0.5, -hh * 0.15, hw * 0.06, hh * 0.05), (230, 70, 90), ow=o * 0.6)
        if st == 'bun':
            fill(c, oval(-fy * hw * 0.3, -hh * 0.5, hw * 0.25, hh * 0.15), hc, ow=o)
        base = [(-hw * 0.53, hh * 0.08), (-hw * 0.56, -hh * 0.2), (-hw * 0.3, -hh * 0.5), (hw * 0.1, -hh * 0.56),
                (hw * 0.45, -hh * 0.4), (hw * 0.56, -hh * 0.1), (hw * 0.52, hh * 0.05)]
        if not back:
            if st in ('bob', 'long', 'curly'):
                ln = {'bob': 0.35, 'long': 0.75, 'curly': 0.45}[st]
                base = [(-hw * 0.62, hh * ln), (-hw * 0.64, -hh * 0.2), (-hw * 0.3, -hh * 0.55), (hw * 0.15, -hh * 0.58),
                        (hw * 0.55, -hh * 0.35), (hw * 0.64, hh * 0.0), (hw * 0.62, hh * ln), (hw * 0.42, hh * ln * 0.9),
                        (hw * 0.45, -hh * 0.1), (fy * hw * 0.2, -hh * 0.3), (-hw * 0.42, -hh * 0.12), (-hw * 0.42, hh * ln * 0.9)]
            else:
                # short hair with a parting fringe line
                base += [(hw * 0.48, -hh * 0.18), (hw * 0.2 + fy * hw * 0.1, -hh * 0.3), (-hw * 0.15, -hh * 0.27),
                         (-hw * 0.48, -hh * 0.12)]
                if st == 'quiff':
                    base = [(-hw * 0.53, hh * 0.05), (-hw * 0.56, -hh * 0.22), (-hw * 0.2, -hh * 0.62), (hw * 0.3, -hh * 0.66),
                            (hw * 0.6, -hh * 0.4), (hw * 0.55, -hh * 0.15), (hw * 0.2, -hh * 0.3), (-hw * 0.2, -hh * 0.28),
                            (-hw * 0.48, -hh * 0.1)]
        else:
            ln = {'bob': 0.35, 'long': 0.75, 'curly': 0.45}.get(st, 0.1)
            base = [(-hw * 0.58, hh * ln), (-hw * 0.6, -hh * 0.2), (-hw * 0.3, -hh * 0.53), (hw * 0.3, -hh * 0.53),
                    (hw * 0.6, -hh * 0.2), (hw * 0.58, hh * ln), (0, hh * (ln + 0.04))]
        cel(c, path_smooth(base, tension=0.4), hc, ow=o * 0.9, off=hh * 0.05)
        line(c, [(-hw * 0.25, -hh * 0.42), (hw * 0.1, -hh * 0.47)], light(hc, 0.3), w=o * 0.9)

    def _hat(self, c, hw, hh, fy):
        kind, color = self.hat
        o = self.ow
        if kind == 'fedora':
            fill(c, path_smooth([(-hw * 0.85, -hh * 0.28), (hw * 0.85, -hh * 0.3), (hw * 0.75, -hh * 0.36), (-hw * 0.8, -hh * 0.34)]), color, ow=o)
            p = path_smooth([(-hw * 0.5, -hh * 0.32), (-hw * 0.45, -hh * 0.62), (0, -hh * 0.56), (hw * 0.45, -hh * 0.64), (hw * 0.5, -hh * 0.32)])
            cel(c, p, color, ow=o)
            fill(c, rect(-hw * 0.5, -hh * 0.4, hw * 0.5, -hh * 0.33), dark(color, 0.5), outline=None)
        elif kind == 'cap':
            p = path_smooth([(-hw * 0.56, -hh * 0.2), (-hw * 0.4, -hh * 0.55), (hw * 0.3, -hh * 0.57), (hw * 0.58, -hh * 0.2)])
            cel(c, p, color, ow=o)
            fill(c, path_smooth([(hw * 0.2, -hh * 0.24), (hw * 0.95 * (0.4 + fy * 0.6), -hh * 0.2), (hw * 0.5, -hh * 0.12)]), dark(color, 0.2), ow=o)


# ---------------------------------------------------------------- walk cycles
def walk_side(p, t, x0, ground, speed=2.0, step=0.34, direction=1, t0=0.0, arm_swing=18):
    """Side-view walk (views R/R3 or L/L3). Feet are planted (fixed x) while on the ground.
    Returns pose fragment: root, leg targets with foot pitch, arm angles, coat swing."""
    h = p.h
    S = step * h
    T = 2.0 / speed
    v = S * speed
    tt = t - t0
    ph = (tt / T) % 1.0
    k = math.floor(tt / T)
    fl = p.L('foot')
    ank_h = p.L('ank')
    root_x = x0 + direction * v * tt
    base = ground - (p.L('th') + p.L('sh') + ank_h) * 0.955
    root_y = base + 0.012 * h * math.cos(4 * math.pi * ph)
    out = {'root': (root_x, root_y)}
    for side, off in (('r', 0.0), ('l', 0.5)):
        lp = (ph - off) % 1.0
        kk = k + (1 if ph - off < 0 and off > 0 else 0) * 0
        # time of the last heel strike for this leg
        cyc = math.floor((tt - off * T) / T)
        ts = cyc * T + off * T
        plant = x0 + direction * (v * ts + S * 0.5)
        nxt = plant + direction * 2 * S
        if lp < 0.62:
            # stance: heel strike -> flat -> heel off (pivot at toe)
            if lp < 0.1:
                pitch = -15 * (1 - lp / 0.1)
                heel = plant
                ax = heel + direction * 0.0
                ay = ground - ank_h - math.sin(math.radians(-pitch)) * fl * 0.24 * 0
            elif lp < 0.38:
                pitch = 0
                ax, ay = plant, ground - ank_h
            else:
                u = (lp - 0.38) / 0.24
                pitch = 45 * ease(u)
                toe_x = plant + direction * fl * 0.72
                r = fl * 0.72
                ax = toe_x - direction * r * math.cos(math.radians(pitch))
                ay = ground - ank_h - r * math.sin(math.radians(pitch)) * 0.75
            out['leg_' + side] = {'target': (ax, ay), 'foot': pitch if direction > 0 else pitch}
            out['_plant_' + side] = (plant, True)
        else:
            u = (lp - 0.62) / 0.38
            r = fl * 0.72
            sx = plant + direction * fl * 0.72 - direction * r * math.cos(math.radians(45))
            sy = ground - ank_h - r * math.sin(math.radians(45)) * 0.75
            ex, ey = nxt, ground - ank_h
            e = ease(u)
            ax = sx + (ex - sx) * e
            ay = sy + (ey - sy) * e - math.sin(math.pi * u) * 0.055 * h
            pitch = 45 * (1 - ease(u * 1.4)) - 15 * ease((u - 0.6) / 0.4)
            out['leg_' + side] = {'target': (ax, ay), 'foot': pitch}
            out['_plant_' + side] = (None, False)
    sw = math.cos(2 * math.pi * ph)
    out['arm_r'] = {'sh': -arm_swing * sw, 'el': 14 + 10 * max(0, -sw)}
    out['arm_l'] = {'sh': arm_swing * sw, 'el': 14 + 10 * max(0, sw)}
    out['coat_swing'] = 0.4 * math.sin(2 * math.pi * ph * 2)
    out['phase'] = ph
    return out


def walk_depth(p, t, proj, X, Z0, speed=2.0, step=0.34, dirz=1, t0=0.0, dx=0.0):
    """Walk toward (dirz=-1) or away (dirz=+1) from camera, views F/B.
    proj(X, Z) -> (sx, sy, scale). Returns pose fragment with root + leg targets and a
    'scale' factor to apply to p.h by the caller (per frame)."""
    T = 2.0 / speed
    tt = t - t0
    ph = (tt / T) % 1.0
    Sz = step * 1.75     # world units (person height ~1.75 m)
    v = Sz * speed
    Zp = Z0 + dirz * v * tt
    sx, sy, sc = proj(X + dx * (Zp - Z0), Zp)
    out = {'Z': Zp, 'scale': sc}
    for side, off, lat in (('r', 0.0, -0.09), ('l', 0.5, 0.09)):
        lp = (ph - off) % 1.0
        cyc = math.floor((tt - off * T) / T)
        ts = cyc * T + off * T
        plantZ = Z0 + dirz * (v * ts + Sz * 0.5)
        if lp < 0.62:
            fz = plantZ
            lift = 0.0 if lp < 0.38 else ease((lp - 0.38) / 0.24) * 0.6
        else:
            u = (lp - 0.62) / 0.38
            fz = plantZ + dirz * 2 * Sz * ease(u)
            lift = 0.6 * (1 - u) + math.sin(math.pi * u) * 0.6
        fx, fy, fsc = proj(X + lat + dx * (fz - Z0), fz)
        out['foot_' + side] = (fx, fy, fsc, lift)
    out['phase'] = ph
    sw = math.cos(2 * math.pi * ph)
    out['swing'] = sw
    out['bob'] = 0.012 * math.cos(4 * math.pi * ph)
    out['coat_swing'] = 0.5 * math.sin(2 * math.pi * ph)
    return out

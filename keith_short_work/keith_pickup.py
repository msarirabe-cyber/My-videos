"""Father kneels and lifts Keith (from the approved checkpoint-1 rig test), placed anywhere on flat ground.
Allen faces -Y; Keith lies face down (yaw pi/2) on Allen's -Y side. One forearm under the bottom, other hand on back/head."""
import bpy, math
from mathutils import Vector, Matrix
from chars import Poser, reach, finger_curl, stand_pose, remap, nz, ss, Rx, Ry, Rz
from keith_chars import BABY_MAP, snap
import keith_poses as KP


def father_kneel(PA, k):
    """kneel pose (k in 0..1 = lift progress; rises toward standing from k=0.55). canonical facing -Y."""
    p = stand_pose()
    p['dirs'].update({'thigh.L': nz((0.1, -0.55, -1)), 'shin.L': nz((0.02, 1, -0.02)), 'foot.L': nz((0, 0.9, -0.45)),
                      'thigh.R': nz((-0.1, -0.55, -1)), 'shin.R': nz((-0.02, 1, -0.02)), 'foot.R': nz((0, 0.9, -0.45))})
    st = ss(0.55, 1.0, k)
    if st > 0:
        sp = stand_pose()['dirs']
        for kk in ('thigh.L', 'shin.L', 'thigh.R', 'shin.R'):
            p['dirs'][kk] = (p['dirs'][kk] * (1 - st) + sp[kk] * st).normalized()
        for kk in ('foot.L', 'foot.R'):
            flat = (PA.Rarm @ PA.d0[kk]).normalized()
            p['dirs'][kk] = (Vector(p['dirs'][kk]) * (1 - st) + flat * st).normalized()
    p['rots'] = {'hips': Rx(0.55 * (1 - k)), 'spine': Rx(0.6 * (1 - k) + 0.1), 'chest': Rx(0.55 * (1 - k)), 'neck': Rx(-0.35 * (1 - k) - 0.1), 'head': Rx(-0.1 - 0.15 * k)}
    return p


class Pickup:
    def __init__(self, PA, Aleg, PK, Kobjs, keith_hip_xy, ground_z=0.0):
        self.PA, self.Aleg, self.PK, self.Kobjs, self.gz = PA, Aleg, PK, Kobjs, ground_z
        # where must Allen kneel so that his reach lands on Keith's hips?
        self.AL = Vector((0, 0, 0))
        p0 = father_kneel(PA, 0.0); p0['loc'] = Vector((0, 0, 0)); snap(PA, p0, Aleg, ground_z)
        Sh = (PA.bone_world_head('upper_arm.L') + PA.bone_world_head('upper_arm.R')) / 2
        Larm = PA.world_len('upper_arm.L') + PA.world_len('forearm.L')
        dz = Sh.z - ground_z - 0.12; dh = math.sqrt(max(0.01, (0.92 * Larm) ** 2 - dz ** 2))
        reach0 = Vector((Sh.x, Sh.y - dh, 0.0))
        self.AL = Vector((keith_hip_xy[0] - reach0.x, keith_hip_xy[1] - reach0.y, 0))     # pose-loc offset for Allen
        self.REACH = Vector((keith_hip_xy[0], keith_hip_xy[1], ground_z))
        self.kneel_spot = Sh.to_2d() + self.AL.to_2d()

    def allen_pose(self, k, relief=0.0):
        p = father_kneel(self.PA, k); p['loc'] = self.AL.copy()
        if relief > 0:                                                    # big relief: exhale, shoulders drop, head bows over him
            p['rots']['chest'] = p['rots'].get('chest', Matrix.Identity(3)) @ Rx(0.08 * relief)
            p['rots']['neck'] = p['rots'].get('neck', Matrix.Identity(3)) @ Rx(0.22 * relief)
            p['rots']['head'] = p['rots'].get('head', Matrix.Identity(3)) @ Rx(0.12 * relief)
        return p

    def frame(self, f, k, t, relief=0.0, face_turn=1.0, shiver=1.0, down=1.0, from_pose=None, shift=None):
        """pose both for frame f. k = lift progress (0 = Keith on the snow, father kneeling with hands on him).
        down < 1: still going down onto his knees from from_pose (generic standing pose placed at the same spot)"""
        PA, PK = self.PA, self.PK
        pa = self.allen_pose(k, relief)
        if down < 1.0 and from_pose is not None:
            from keith_crowd import blend
            loc = pa['loc']; pa = blend(from_pose, pa, down); pa['loc'] = loc
        if shift is not None: pa['loc'] = Vector(pa['loc']) + shift
        snap(PA, pa, self.Aleg, self.gz)
        if down < 1.0:
            hang = {sd: PA.bone_world_head(f'hand.{sd}') for sd in 'LR'}
            mw3 = PA.arm.matrix_world.to_3x3().normalized()
            natz = {sd: (mw3 @ PA.arm.pose.bones[f'hand.{sd}'].matrix.to_3x3() @ Vector((0, 0, 1))).normalized() for sd in 'LR'}
        chest = PA.bone_world_head('chest')
        pb = remap(KP.baby_facedown(t, 0.0, shiver=shiver * (1 - k), yaw=math.pi / 2), BABY_MAP)
        if k > 0:
            lying = (Matrix.Rotation(math.pi / 2, 3, 'Z') @ Matrix.Rotation(math.pi / 2, 3, 'X')).to_quaternion()
            held = (Matrix.Rotation(math.pi, 3, 'Z') @ Matrix.Rotation(-0.3, 3, 'X')).to_quaternion()
            q = lying.slerp(held, k)
            pb['rots'][BABY_MAP['hips']] = q.to_matrix()
            for kk in list(pb['dirs']):
                if 'Thigh' in kk:
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.9 if '_L_' in kk else -0.9, -0.38, -0.3)).normalized(), k)).normalized()
                elif 'Calf' in kk:
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.2 if '_L_' in kk else -0.2, -0.3, -1)).normalized(), k)).normalized()
                elif 'Foot' in kk:                                      # dangling feet relaxed (slightly pointed), not stretched flat
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.15 if '_L_' in kk else -0.15, -1.0, -0.75)).normalized(), k)).normalized()
                if 'Upperarm' in kk:
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.62 if '_L_' in kk else -0.62, -0.72, 0.3)).normalized(), k)).normalized()
                elif 'Forearm' in kk or 'Hand' in kk:
                    pb['dirs'][kk] = (Vector(pb['dirs'][kk]).lerp(q.to_matrix() @ Vector((0.1 if '_L_' in kk else -0.1, -0.55, 0.85)).normalized(), k)).normalized()
            # once held, his cheek rests on his father's chest with the face turned out (so we see his eyes open)
            pb['rots'][BABY_MAP['neck']] = Rz(math.radians(70) * (1 - k)) @ Rz(-0.75 * face_turn * k) @ Rx(-0.15 * k)
        ground = self.REACH + Vector((0, 0, 0.07)); held_at = chest + Vector((0, -0.41, -0.45))
        target_hip = ground.lerp(held_at, k)
        PK.apply(pb); bpy.context.view_layer.update()
        cur = PK.bone_world_head(BABY_MAP['hips'])
        if k <= 0.001:
            pb['loc'] = Vector(pb.get('loc', (0, 0, 0))) + Vector((target_hip.x - cur.x, target_hip.y - cur.y, 0))
            snap(PK, pb, self.Kobjs, self.gz); PK.apply(pb, frame=f)
        else:
            pb['loc'] = Vector(pb.get('loc', (0, 0, 0))) + (target_hip - cur); PK.apply(pb, frame=f)
        bH = PK.bone_world_head(BABY_MAP['hips']); bC = PK.bone_world_head(BABY_MAP['chest'])
        back = (bC - (chest + Vector((0, -0.05, 0)))).normalized() if k > 0 else Vector((0, 0.5, 1)).normalized()
        up_k = 1 - k; side = Vector((1, 0, 0))
        bN = PK.bone_world_head(BABY_MAP['neck'])
        upper_back = bC.lerp(bN, 0.55)
        tL = (bC + Vector((-0.02, 0.07, 0.105))) * up_k + (upper_back + back * 0.085 + side * 0.035) * k     # palm on his upper back, fingertips toward the head
        tL = tL + (back + side * 0.6).normalized() * 0.1 * math.sin(math.pi * k)          # arcs round him while lifting
        dL = (Vector((-0.3, -0.85, -0.2)) * up_k + ((bN - bC).normalized() * 0.8 - side * 0.35) * k).normalized()
        poleL = Vector((1.0, 0.3, 0.4)) * up_k + Vector((1.0, 0.2, -0.6)) * k
        tR = (bH + Vector((-0.09, 0.03, 0.13))) * up_k + (bH + Vector((-0.09, 0.03, -0.155))) * k
        dR = (Vector((1, -0.2, -0.15)) * up_k + Vector((1, -0.1, 0.05)) * k).normalized()
        if down < 1.0:                                                   # hands travel from his sides onto Keith as he kneels
            w = ss(0.35, 1.0, down)
            tR = hang['R'].lerp(tR, w); tL = hang['L'].lerp(tL, w)
        reach(PA, pa, 'R', tR, Vector((-1, -0.3, -0.6)), dR)
        reach(PA, pa, 'L', tL, poleL, dL)
        from keith_crowd import _hand_wup
        palmL = (Vector((0, 0, -1)) * up_k + (-back) * k).normalized()                  # palm on his back the whole time: down while he lies, toward the father once held
        pa.setdefault('wup', {})['hand.L'] = _hand_wup(PA, 'hand.L', pa['wdirs']['hand.L'], palmL)
        if 'hand.L' in pa.get('wdirs', {}) and 'forearm.L' in pa.get('wdirs', {}):
            if True:
                # real forearms pronate/supinate: share the roll between forearm and wrist instead of twisting the wrist alone
                PA.apply(pa); bpy.context.view_layer.update()
                mw3 = PA.arm.matrix_world.to_3x3().normalized()
                fz = (mw3 @ PA.arm.pose.bones['forearm.L'].matrix.to_3x3() @ Vector((0, 0, 1))).normalized()
                fd = pa['wdirs']['forearm.L'].normalized(); hz = pa['wup']['hand.L']
                hz_p = (hz - fd * hz.dot(fd)).normalized(); fz_p = (fz - fd * fz.dot(fd)).normalized()
                ang = math.atan2(fd.dot(fz_p.cross(hz_p)), fz_p.dot(hz_p))
                pa['wup']['forearm.L'] = Matrix.Rotation(ang * 0.5, 3, fd) @ fz_p
        pa['wup']['hand.R'] = (Vector((0, 0, -1)) * k + Vector((0, 0, 1)) * up_k).normalized()
        if down < 1.0:                                                   # hand roll eases from natural to the hold
            w = ss(0.35, 1.0, down)
            for sd in 'LR': pa['wup'][f'hand.{sd}'] = (natz[sd] * (1 - w) + pa['wup'][f'hand.{sd}'] * w).normalized()
        pa['local'] = {}
        pa['local'].update(finger_curl('L', 0.15 + 0.45 * k, 0.25)); pa['local'].update(finger_curl('R', 0.15 + 0.5 * k, 0.3))
        # resolve contact with the QC's own limb model: the father's arms rest ON Keith, Keith's arms rest on his father
        import qc as _qc
        from qc import _bvh
        Ameshes = [o for o in PA.arm.children if o.type == 'MESH']
        cA = _qc.CHARS.get(self.qc_names[0]) if hasattr(self, 'qc_names') else None
        cK = _qc.CHARS.get(self.qc_names[1]) if hasattr(self, 'qc_names') else None
        targets = {'L': [tL, poleL, dL], 'R': [tR, Vector((-1, -0.3, -0.6)), dR]}
        for it in range(10):
            PA.apply(pa); PK.apply(pb); bpy.context.view_layer.update()
            tK = _bvh(self.Kobjs)[0]; tA = _bvh(Ameshes)[0]; moved = False
            if cA:
                for sd in 'LR':
                    worst, push = 0.0, None
                    for p_, r_, role in _qc._limb_samples(cA):
                        if not role.endswith('.' + sd) or role.split('.')[0] not in ('forearm', 'hand', 'upper_arm', 'index1', 'middle1', 'ring1', 'pinky1', 'index2', 'middle2', 'thumb1', 'thumb2'): continue
                        loc, nrm, _, d = tK.find_nearest(p_)
                        if loc is None: continue
                        if r_ - d > worst: worst, push = r_ - d, ((p_ - loc).normalized() if d > 1e-4 else nrm)
                    if worst > 0.009 and push is not None:
                        targets[sd][0] = targets[sd][0] + push * (worst - 0.005); moved = True
                        reach(PA, pa, sd, targets[sd][0], targets[sd][1], targets[sd][2])
            if cK and k > 0:
                for sd in 'LR':
                    ua = BABY_MAP[f'upper_arm.{sd}']
                    worst, push, near_sh = 0.0, None, False
                    pbu = PK.arm.pose.bones[ua]; S_ = PK.arm.matrix_world @ pbu.head; E_ = PK.arm.matrix_world @ pbu.tail
                    for p_, r_, role in _qc._limb_samples(cK):
                        if role not in (f'upper_arm.{sd}', f'forearm.{sd}', f'hand.{sd}'): continue
                        loc, nrm, _, d = tA.find_nearest(p_)
                        if loc is None: continue
                        if r_ - d > worst:
                            worst, push = r_ - d, ((p_ - loc).normalized() if d > 1e-4 else nrm)
                            near_sh = role.startswith('upper_arm') and (p_ - S_).length < 0.4 * (E_ - S_).length
                    if worst > 0.009 and push is not None:
                        if near_sh:                                      # pressing at the shoulder: ease his whole body off his father's chest
                            pb['loc'] = Vector(pb['loc']) + push * (worst - 0.004)
                        else:
                            newE = E_ + push * (worst - 0.004) * 2.0
                            pb['wdirs'] = pb.get('wdirs', {}); pb['wdirs'][ua] = (newE - S_).normalized(); pb['dirs'].pop(ua, None)
                        moved = True
            if not moved: break
        PK.apply(pb, frame=f)
        PA.apply(pa, frame=f)
        return pa, pb

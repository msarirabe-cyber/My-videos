from lib import *
scn, cam = setup((360, 640))
idiot = dress(character('idiot'))
r = animate(idiot, [('idle', 0.5, 1.0), ('place_object', 2.2, 8.8, 0.3, 1.5), ('idle', 1.0, 4.0, 0.4)], (0, 0), 90)
T = r.T; P = mocap.target_fk(T, r.M, r.hips); R = np.array(r.Mx)[:3, :3]; t = np.array(r.Mx)[:3, 3]
lh = P[:, T.map['LeftHand']] @ R.T + t; rh = P[:, T.map['RightHand']] @ R.T + t
print('n', len(lh))
for f in range(0, len(lh), 4): print(f + 1, 'L', lh[f].round(2), 'R', rh[f].round(2), 'hips', r.world_hips[f].round(2))
for f in range(0, 60, 4): print(f + 1, 'L', lh[f].round(2), 'R', rh[f].round(2), 'hips', r.world_hips[f].round(2))
for f in (33, 117):
    fw = np.cross(P[f, T.map['LeftUpLeg']] - P[f, T.map['RightUpLeg']], [0, 0, 1.0]) @ R.T
    print('facing at', f + 1, fw.round(2))

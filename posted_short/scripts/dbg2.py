from lib import *
scn, cam = setup((360, 640))
ch = character('idiot'); dress(ch)
r = animate(ch, [('walk', 0.0, 2.0)], at=(-1.7, -0.15), heading=90, floor_z=0.5)
for f in (1, 30, 60):
    scn.frame_set(f); p = mesh_pts(ch['meshes'])
    print(f, 'mesh centre', ((p.min(0) + p.max(0)) / 2).round(2), 'minz', p[:,2].min().round(3), 'hips', r.world_hips[f-1].round(2))

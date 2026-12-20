import bpy, sys, os, time
sys.path.insert(0, '/tmp/work/burp/scripts')
import bz_scene, bz_layout as L
OUT = os.environ.get('OUT', '/mnt/project-files/gorilla_burp_short/stills')
TIMES = [float(x) for x in os.environ.get('TIMES', '0,0.6,1.1,2.1,2.75,4.3,6.2,8.2,9.8,11.35,13.8').split(',')]
os.makedirs(OUT, exist_ok=True)
t0 = time.time(); S = bz_scene.build(samples=int(os.environ.get('SAMP', 32))); print('BUILD', round(time.time() - t0, 1))
bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/scene.blend')
sc = bpy.context.scene
# camera clearance check: distance from the lens to Jake's and every gorilla's skinned points (sampled)
import numpy as np
cam = S['cam']; bodies = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and o.parent.type == 'ARMATURE' and not o.hide_render]
dmin = []
for f in range(1, L.LAST + 1, 3):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); c = cam.matrix_world.translation
    best = (9e9, '')
    for o in bodies:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::7]
        Mw = np.array(o.matrix_world); P = co @ Mw[:3, :3].T + Mw[:3, 3]
        d = float(np.min(np.linalg.norm(P - np.array(c), axis=1))) if len(P) else 9e9
        if d < best[0]: best = (d, o.name)
        e.to_mesh_clear()
    if best[0] < 0.12: print('CAMCLOSE', round((f - 1) / 24, 2), round(best[0], 3), best[1], flush=True)
for t in TIMES:
    sc.frame_set(L.fr(t)); sc.render.filepath = f'{OUT}/t{t:05.2f}.png'
    t1 = time.time(); bpy.ops.render.render(write_still=True); print('STILL', t, round(time.time() - t1, 1), flush=True)

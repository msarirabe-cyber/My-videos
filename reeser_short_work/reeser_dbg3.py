import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from reeser_set import *
import reeser_qc as Q, numpy as np
S = build_set(); dg = bpy.context.evaluated_depsgraph_get()
fig = S['fig']; V, F = Q.world_mesh(fig, dg); V = np.array(V)
c = S['chair_c']; f = S['fwd']
rel = (V[:, :2] - np.array(c[:2])) @ np.array(f[:2])
lo = V[np.argmin(V[:, 2])]
print('DBG3 lowest', np.round(lo, 3), 'fwd-offset', round(float((lo[:2] - np.array(c[:2])) @ np.array(f[:2])), 3), 'seat', round(S['seat_z'], 3))
for band in ((-0.6, -0.2), (-0.2, 0.1), (0.1, 0.3), (0.3, 0.6)):
    m = (rel > band[0]) & (rel < band[1])
    if m.any(): print('DBG3 band', band, 'zmin', round(float(V[m, 2].min()), 3), 'n', int(m.sum()))
print('DBG3 overlap chair', Q.overlap(fig, S['O']['Object_13'], dg))

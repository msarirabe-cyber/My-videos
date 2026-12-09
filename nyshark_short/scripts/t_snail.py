import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
sc = new_scene(1, 10); world((0.6, 0.65, 0.72), 1.0); sun((40, 0, 30), 3.0)
root, ms = load_snail('SNAIL', 0.04); o = ms[0]
kb = o.data.shape_keys.key_blocks
import numpy as np
base = np.array([v.co[:] for v in kb[0].data])
for k in kb[1:]:
    d = np.array([v.co[:] for v in k.data]) - base; n = np.linalg.norm(d, axis=1)
    print(k.name, 'moved verts', int((n > 1e-6).sum()), 'max', float(n.max()), 'centroid', d[n > 1e-6].mean(0) if (n > 1e-6).any() else None, base[n > 1e-6].mean(0) if (n > 1e-6).any() else None)
print('base bbox', base.min(0), base.max(0))

import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import sued_chars as C
from chars import import_usd_char
arm, meshes = import_usd_char(os.path.join(C.KA, 'Man_Player.usdz'), 1.80, 'R')
sh = next(o for o in meshes if 'Shorts' in o.name)
def stats():
    V = np.array([v.co[:] for v in sh.data.vertices]); 
    for z in (0.62, 0.7, 0.8):
        s = V[(np.abs(V[:,2]-z)<0.015)&(V[:,0]>0)]; print('Z', z, 'xrange', s[:,0].min().round(3), s[:,0].max().round(3), 'yrange', s[:,1].min().round(3), s[:,1].max().round(3))
stats(); C.slim_shorts(meshes); stats()

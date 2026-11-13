import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from reeser_env import building
objs, wins = building(1.0)
for lo, hi in sorted(wins, key=lambda w: (round(w[0].y,1), w[0].z, w[0].x)):
    print('WIN', tuple(round(c,3) for c in lo), tuple(round(c,3) for c in hi), 'size', tuple(round(c,3) for c in (hi-lo)))

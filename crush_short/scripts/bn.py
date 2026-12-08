import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cs import *
bpy.ops.wm.read_factory_settings(use_empty=True)
arm, m, o = B.load_char('you')
print('BN', [(b.name, mocap.canonical(b.name)) for b in arm.pose.bones])
os._exit(0)

"""The Fool, ready to act: loaded, natural skin, finger bones."""
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fool, fingers


def make(height=1.78, at=(0, 0, 0)):
    arm, _, meshes = fool.load(height, at)
    fool.humanize(meshes, arm)
    lp = [o for o in meshes if o.name.startswith('LP')][0]
    fingers.add(arm, lp)
    for o in meshes:
        for p in o.data.polygons: p.use_smooth = True
    return arm, meshes, lp

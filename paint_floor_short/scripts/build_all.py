"""build the complete animated scene: python build_all.py -- out.blend [nomasks]"""
import os, sys, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene, anim
o = scene.build()
res = anim.animate(o)
scene.stage(o, res, write='nomasks' not in sys.argv)
scene.make_camera(o, res)
import pickle, numpy as np
pickle.dump(dict(lay=res.lay, seat=o['seat'], M=res.M, hips=res.hips), open(scene.OUT + '/anim.pkl', 'wb'))
bpy.context.scene.frame_set(1)
out = [a for a in sys.argv if a.endswith('.blend')][-1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('BUILD OK')

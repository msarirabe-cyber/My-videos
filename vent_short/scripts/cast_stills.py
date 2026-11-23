"""Checkpoint 1: the whole cast, front and back (idle mocap pose, no T-pose)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import roles, mocap, world as W
OUT = REPO + '/vent_short/stills'
clear(); setup_render((1600, 900), 24)
W.morning(0.8)
fl = bpy.data.objects.new('x', None)
import props as P
ground = P.rbox('ground', (30, 30, 0.1), 0.0, W.pbr('pave', 'concrete_pavement', 0.25, obj_coords=True), 0); ground.location = (0, 0, -0.05)
cast = [roles.idiot('idiot'), roles.worker_m('worker_m'), roles.worker_f('worker_f'), roles.firefighter('ff1', 0), roles.firefighter('ff2', 1), roles.police('officer')]
for i, (root, arm, M) in enumerate(cast):
    seq = mocap.Sequence(30); seq.add('idle_still', 1.0, 3.0)
    mocap.apply(arm, seq, start_frame=1, at=((i - 2.5) * 1.05, 0), heading=0)
bpy.context.scene.frame_set(20)
cam = camera(lens=42); look(cam, (0, -8.6, 1.35), (0, 0, 0.98)); render_still(OUT + '/00_cast_front.jpg')
look(cam, (0, 8.6, 1.35), (0, 0, 0.98)); render_still(OUT + '/00_cast_back.jpg')
cam.data.lens = 60; look(cam, (-2.6, -1.6, 1.62), (-2.62, 0, 1.55)); bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 540, 960
render_still(OUT + '/00_idiot_closeup.jpg')
look(cam, (-1.9, 1.3, 1.55), (-2.62, 0, 1.25)); render_still(OUT + '/00_idiot_back.jpg')

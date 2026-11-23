"""camera moves for every shot (FOCUS noted per shot). Called on an opened scene blend."""
import sys; sys.path.insert(0, '/home/user/My-videos/selfie_short/scripts')
import bpy, math, json, numpy as np
from mathutils import Vector
from timeline import *
from bpy_extras.object_utils import world_to_camera_view


def get_cam():
    s = bpy.context.scene
    c = bpy.data.objects.get('ShotCam')
    if c is None:
        c = bpy.data.objects.new('ShotCam', bpy.data.cameras.new('ShotCam')); s.collection.objects.link(c)
    c.data.clip_start = 0.01; c.data.sensor_fit = 'AUTO'
    s.camera = c
    return c


def station(cam):
    s = bpy.context.scene
    mug = np.array(s['mug'])
    T = CamTrack()
    # SHOT 1  0.00-1.45 "Police want idiot,"  FOCUS: the ugly mugshot on the station monitor.
    # Opening 13.2b: behind the officer's right shoulder, already pushing toward the monitor.
    T.add(1, fr(1.62), [(-0.36, 0.38, 1.78), (-0.23, -0.12, 1.56)],
          [mug + [0.0, 0, -0.02], mug], lens=(32, 40), roll=(-2, -1), ease=lambda x: 1 - (1 - x) ** 1.6)
    T.key(cam, 1, fr(1.62))
    # projection of the mugshot (for the IDIOT arrow)
    proj = {}
    for f in range(1, fr(1.62) + 1):
        s.frame_set(f)
        p = world_to_camera_view(s, cam, Vector(mug))
        proj[f] = [p.x, 1 - p.y]
    json.dump(proj, open('/home/user/My-videos/selfie_short/gen/mug_proj.json', 'w'))


def _eyes(s):
    eo = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) == 804 and o.visible_get()][0]
    dg = bpy.context.evaluated_depsgraph_get(); e = eo.evaluated_get(dg); me = e.to_mesh()
    co = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
    return co.mean(0)


def clearance(cam, f0, f1, objs, warn=0.12):
    """min distance from the camera to any vertex of objs (characters) per frame; prints problems"""
    s = bpy.context.scene; bad = []
    dg = bpy.context.evaluated_depsgraph_get()
    for f in range(f0, f1 + 1, 2):
        s.frame_set(f); c = np.array(cam.matrix_world.translation); m = 9
        for o in objs:
            e = o.evaluated_get(dg); me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::7]
            mw = np.array(e.matrix_world); e.to_mesh_clear()
            m = min(m, np.linalg.norm(co @ mw[:3, :3].T + mw[:3, 3] - c, axis=1).min())
        if m < warn: bad.append((f, round(m, 3)))
    print('CLEARANCE problems:', bad[:20])
    return bad


def home(cam):
    s = bpy.context.scene
    HX = np.array(list(s['HX']) + [0.0])
    ph = bpy.data.objects['Phone']
    def at(t):
        s.frame_set(fr(t))
        P = np.array(ph.matrix_world.translation); n = np.array(ph.matrix_world.to_3x3() @ Vector((0, 0, 1)))
        up = np.array(ph.matrix_world.to_3x3() @ Vector((0, 1, 0)))
        return P, n, up, _eyes(s)
    T = CamTrack()
    eo = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 1.6       # gentle: lands soft, keeps creeping
    # SHOT 2  1.45-3.75 "so idiot help police find idiot"  FOCUS: Donald with his phone (his selfie in the chat)
    # slow pull-back from the phone screen to Donald on the couch holding it
    P, n, up, E = at(1.6)
    end2 = HX + [-0.42, -1.15, 1.02]
    T.add(fr(1.42), fr(3.75), [P + [-0.13, -0.15, 0.17], end2],
          [P, P * 0.45 + E * 0.55], lens=(34, 34), ease=eo)
    # SHOT 3  3.75-6.20 "In 2016, idiot named Donald"  FOCUS: Donald on the couch, scrolling
    # gentle slide to the right, ending lower on his face lit by the phone
    P2, n2, up2, E2 = at(6.1)
    end3 = E2 + [0.22, -0.62, -0.16]
    T.add(fr(3.75), fr(6.2), [end2, HX + [0.05, -1.05, 1.0], end3],
          [P * 0.45 + E * 0.55, E2 * 0.6 + P2 * 0.4, E2 * 0.65 + P2 * 0.35], lens=(34, 40), ease=ease_io)
    # SHOT 4  6.20-7.85 "not subscribed to my channel"  FOCUS: finger scrolling past the plain red button
    # 0.8 s glide down onto the screen, then a slow macro push-in
    P3, n3, up3, E3 = at(7.0)
    side3 = np.cross(up3, n3)
    mac = P3 + n3 * 0.19 - up3 * 0.06                # above the screen, from its bottom edge: feed upright, level horizon
    T.add(fr(6.2), fr(7.0), [end3, P3 + n3 * 0.36 - up3 * 0.05, mac],
          [E2 * 0.65 + P2 * 0.35, P3 * 0.8 + E2 * 0.2, P3 + up3 * 0.01], lens=(40, 40), ease=ease_io)
    P4, n4, up4, E4 = at(7.85)
    T.add(fr(7.0), fr(7.85), [mac, P4 + n4 * 0.165 - up4 * 0.05], [P3 + up3 * 0.01, P4 + up4 * 0.015], lens=(40, 41), ease=ease_io)
    T.key(cam, fr(1.42), fr(7.85))
    don = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and any(m.type == 'ARMATURE' for m in o.modifiers)]
    clearance(cam, fr(1.42), fr(7.85), don)

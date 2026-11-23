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
    T.add(1, fr(1.62), [(-0.46, 0.58, 1.86), (-0.34, 0.2, 1.74), (-0.24, -0.1, 1.6)],
          [mug + [0.0, 0, -0.06], mug + [0, 0, -0.01], mug], lens=(30, 38), roll=(-6, -2))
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
    eo = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 1.7          # softer landing: keeps moving
    # SHOT 2  1.42-3.55 "so idiot help police find idiot."  FOCUS: Donald holding up his phone (his selfie in the chat).
    # Pull-back from the phone screen, arcing out to his right-front to show him grinning with it.
    P, n, up, E = at(1.6)
    end2 = HX + [-0.6, -1.0, 1.0]
    T.add(fr(1.42), fr(3.55), [P + n * 0.16 + up * 0.03 + [0.05, -0.02, 0], P + [-0.2, -0.45, 0.2], end2 + [0.0, -0.25, 0.08]],
          [P, P * 0.6 + E * 0.4, P * 0.45 + E * 0.55], lens=(30, 32), ease=lambda x: x * 0.25 + 0.75 * eo(x),
          ups=[up, [0, 0, 1], [0, 0, 1]])
    end2 = end2 + [0.0, -0.25, 0.08]
    # travel 3.55-4.00: swing round his right side and up over the sofa back (orbit, fast, eased)
    P, n, up, E = at(4.0)
    beh = np.array([HX[0] - 0.28, 0.0, 1.5])
    T.add(fr(3.55), fr(4.0), [end2, HX + [-0.95, -0.35, 1.3], beh], [P * 0.45 + E * 0.55, P * 0.6 + E * 0.4, P], lens=(33, 30))
    # SHOT 3  4.00-6.20 "In 2016, idiot named Donald,"  FOCUS: Donald on his couch, scrolling.
    # Wrap-around: from over his shoulder (phone screen) round his left side to his face lit by the phone.
    P2, n2, up2, E2 = at(6.1)
    end3 = E2 + [0.3, -0.5, -0.14]
    T.add(fr(4.0), fr(6.2), [beh, np.array([HX[0] + 0.45, -0.05, 1.42]), HX + [0.8, -0.6, 1.2], end3],
          [P, P * 0.6 + E * 0.4, E2 * 0.6 + P2 * 0.4, E2 * 0.62 + P2 * 0.38], lens=(30, 36), ease=eo)
    # SHOT 4  6.20-7.75 "not subscribed to my channel,"  FOCUS: his finger scrolling past the plain red button.
    # Dive from his face down onto the screen (0.45 s), then a slow macro creep.
    P3, n3, up3, E3 = at(6.7)
    side3 = np.cross(up3, n3)                          # phone's +x (away from the scrolling right hand)
    mac = P3 + n3 * 0.17 + side3 * 0.05 + up3 * 0.02
    T.add(fr(6.2), fr(6.65), [end3, end3 + side3 * 0.15 + [0, -0.1, -0.12], P3 + n3 * 0.32 + side3 * 0.12, mac],
          [E2 * 0.62 + P2 * 0.38, E2 * 0.3 + P3 * 0.7, P3, P3], lens=(36, 40), ups=[[0, 0, 1], [0, 0, 1], up3, up3])
    P4, n4, up4, E4 = at(7.75)
    s4 = np.cross(up4, n4)
    T.add(fr(6.65), fr(7.75), [mac, P4 + n4 * 0.135 + s4 * 0.04 + up4 * 0.02], [P3, P4 + up4 * 0.01], lens=(40, 42), ease=ease_io, ups=[up3, up4])
    T.key(cam, fr(1.42), fr(7.75))
    don = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and any(m.type == 'ARMATURE' for m in o.modifiers)]
    clearance(cam, fr(1.42), fr(7.75), don)

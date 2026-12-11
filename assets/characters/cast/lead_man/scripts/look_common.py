"""studio stage + standard cameras for lead_man stills (uses mhlook.stage: cyclorama, key/fill/two rims, CC0 HDRI)"""
import os, bpy
import mhlook
HERE = os.path.dirname(os.path.abspath(__file__))
mhlook.TEX = os.path.join(HERE, "..", "textures")


def studio(sc, spp=32, w=720, h=1280):
    mhlook.stage(); mhlook.render_settings(w, h, spp)


def cams(height=1.75):
    mid = height * 0.5
    eye = height * 0.935
    return {"full": ((0, -4.6, mid + 0.15), (0, 0, mid), 40),
            "head": ((0, -0.95, eye + 0.02), (0, 0, eye - 0.03), 85)}


def eyes(rig):
    import bpy
    bpy.context.view_layer.update()
    m = rig.matrix_world
    return (m @ rig.pose.bones["eye.L"].head + m @ rig.pose.bones["eye.R"].head) / 2


def head_cam(rig, dist=0.95, lens=85, yaw_deg=0.0, up=0.02):
    """close-up on the face (camera placed by the real eye position)"""
    import math
    from mathutils import Vector
    e = eyes(rig)
    a = math.radians(yaw_deg)
    loc = e + Vector((math.sin(a) * -dist * -1, -math.cos(a) * dist, up))
    return loc, e - Vector((0, 0, 0.035)), lens


def cam(sc, loc, tgt, lens):
    return mhlook.camera(loc, tgt, lens)

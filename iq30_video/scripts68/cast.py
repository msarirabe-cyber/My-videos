"""Scenes 6-8 extras: recoloured / re-clothed copies of the allowed PSX bodies (each clearly different).
Bodies: psx_man, psx_high_school, psx_male_02 (re-clothed). The main guy's body (psx_walk_cycle_man) is never used for extras."""
import bpy, math
from common import *

REG = {  # atlas regions per body (x0, y0, x1, y1 in 0..1, y down)
    'm02': {'jacket': [(0.58, 0.36, 1.0, 1.0)], 'trousers': [(0.0, 0.35, 0.36, 1.0)],
            'tee': [(0.36, 0.55, 0.56, 1.0)], 'shoes': [(0.40, 0.0, 0.70, 0.21)]},
    'hs': {'jacket': [(0.0, 0.0, 0.34, 0.5)], 'sleeves': [(0.34, 0.0, 0.44, 0.42)], 'trousers': [(0.70, 0.0, 1.0, 0.52)],
           'tee': [(0.5, 0.5, 0.75, 1.0)], 'shoes': [(0.5, 0.0, 0.75, 0.5)]},
    'man': {'trousers': 'blue'},
    'walk': {'jacket': [(0.58, 0.0, 1.0, 0.8)], 'trousers': [(0.0, 0.55, 0.45, 0.8)], 'shoes': [(0.45, 0.55, 0.62, 0.9)]},
}


def outfit(name, body, **parts):
    """Chain region tints on a body's atlas (skin, hair and face never touched)."""
    src = CHARS[body][1]
    for part, col in parts.items():
        reg = REG[body][part]
        if reg == 'blue':  # scattered atlas: pick the denim by colour
            src = recolor(src, '%s_%s' % (name, part), tint=col, keep_skin=False, huesel=(0.55, 0.75))
        else:
            src = recolor(src, '%s_%s' % (name, part), tint=col, keep_skin=False, region=reg)
    return src


# key, body, texture recipe, scale tweaks, role
CAST = [
    ('leader', 'hs', dict(jacket=(0.15, 0.45, 0.18), sleeves=(0.85, 0.85, 0.8), trousers=(0.25, 0.22, 0.18)), None, 'protest leader (6)'),
    ('prot2', 'man', dict(trousers=(0.42, 0.42, 0.44)), None, 'protester (6)'),
    ('prot3', 'm02', dict(jacket=(0.35, 0.42, 0.18), trousers=(0.18, 0.16, 0.14)), None, 'protester (6)'),
    ('prot4', 'hs', dict(jacket=(0.15, 0.22, 0.55), sleeves=(0.9, 0.85, 0.6), trousers=(0.15, 0.15, 0.17)), None, 'protester (6)'),
    ('prot5', 'm02', dict(jacket=(0.70, 0.30, 0.12), trousers=(0.30, 0.28, 0.22), tee=(0.95, 0.85, 0.3)), None, 'protester (6)'),
    ('passerby', 'm02', dict(jacket=(0.62, 0.48, 0.30), trousers=(0.20, 0.22, 0.30), tee=(0.55, 0.65, 0.80)), None, 'passerby w/ bags (6)'),
    ('deskman', 'man', dict(trousers=(0.62, 0.54, 0.38)), None, 'man at the desk (7)'),
    ('waiter', 'm02', dict(jacket=(0.05, 0.05, 0.06), trousers=(0.05, 0.05, 0.06), shoes=(0.04, 0.04, 0.04)), None, 'waiter (7)'),
    ('influencer', 'hs', dict(jacket=(0.85, 0.85, 0.85), sleeves=(0.12, 0.12, 0.14), trousers=(0.12, 0.12, 0.14), tee=(0.9, 0.2, 0.25)), 'muscle', 'gym influencer (7)'),
    ('vendor', 'm02', dict(jacket=(0.45, 0.12, 0.12), trousers=(0.35, 0.35, 0.36), tee=(0.9, 0.9, 0.9)), None, 'market vendor (8)'),
    ('worker', 'm02', dict(jacket=(0.95, 0.45, 0.08), trousers=(0.90, 0.42, 0.08), tee=(0.9, 0.9, 0.85)), None, 'launch worker (8)'),
    ('floater', 'hs', dict(jacket=(0.75, 0.65, 0.15), sleeves=(0.3, 0.3, 0.32), trousers=(0.35, 0.28, 0.20)), None, 'floating guy (8)'),
]


def make(entry, loc=(0, 0, 0), rot_z=0.0, height=1.78):
    key, body, rec, tweak, role = entry
    tex = outfit(key, body, **rec)
    arm, mesh = load_char(body, key, loc=loc, rot_z=rot_z, height=height, tex=tex)
    if tweak == 'muscle':
        # broader chest/shoulders and thicker arms (bone scale, no stretching of bone lengths along the limb)
        for bn, s in (('mixamorig:Spine2', (1.18, 1.0, 1.15)), ('mixamorig:LeftArm', (1.25, 1.0, 1.25)),
                      ('mixamorig:RightArm', (1.25, 1.0, 1.25)), ('mixamorig:LeftForeArm', (0.85, 1.0, 0.85)),
                      ('mixamorig:RightForeArm', (0.85, 1.0, 0.85)), ('mixamorig:Neck', (0.85, 1.0, 0.87))):
            pb = arm.pose.bones.get(bn)
            if pb:
                pb.scale = s
    return arm, mesh

"""Gorilla short - the set: the SAME moonlit night jungle as the panther short (owner: "same setting as panther short,
same lighting"), but no zoo: no fence, path, lamps or visitors.
Reuses panther_short/scripts/pt_set.py (Poly Haven CC0 plants/rocks + mossy_forest HDRI + Jungle Trees CC BY).
Layout: Jake stands at (0,0) facing -Y; the gorilla charges in from -Y (from about y=-10) and stops ~2.2 m from him."""
import bpy, math, random, sys
from mathutils import Vector
sys.path[:0] = ['/home/user/My-videos/seagull_short/scripts', '/home/user/My-videos/panther_short/scripts']
import sg_set as SG, pt_set as P

def clear_lane(xw=1.8, y0=-11.5, y1=-1.0):
    """the gorilla's charge lane (x in -xw..xw, y in y0..y1) has no plants or rocks standing in it"""
    kill = [o for o in bpy.data.objects if o.type == 'EMPTY' and ('_inst' in o.name)
            and -xw < o.location.x < xw and y0 < o.location.y < y1]
    gone = len(kill)
    for o in kill:
        for c in list(o.children): bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(o, do_unlink=True)
    return gone

def build_set(sun, light=False):
    """moonlit jungle clearing + panther-short lighting (cool moon key, strong cool rim, soft cool fill)
    + one warm practical glow from deep in the trees behind Jake (CLAUDE.md 7: blue moonlight + warm lights)"""
    P.night_world(0.05); P.ground()
    if not light:
        P.jungle(seed=5)
        n = clear_lane(); print('LANE cleared', n)
        P.far_trees()
    rim, key = P.lights(sun)
    # the panther short's rim sat behind the panthers (+Y). Here the gorilla comes from -Y, so add a second cool rim
    # behind the gorilla's side too, so its black fur reads against the dark trees
    rim2 = SG.link(bpy.data.objects.new('rim2', bpy.data.lights.new('rim2', 'AREA')))
    rim2.data.energy = 900; rim2.data.size = 6; rim2.data.color = (0.6, 0.75, 1.0)
    rim2.location = (1.5, -12, 5); rim2.rotation_euler = (Vector((0, -3, 0.8)) - rim2.location).to_track_quat('-Z', 'Y').to_euler()
    warm = SG.link(bpy.data.objects.new('warm_rim', bpy.data.lights.new('warm_rim', 'AREA')))
    warm.data.energy = 380; warm.data.size = 5; warm.data.color = (1.0, 0.7, 0.4)
    warm.location = (0, 7.5, 3.0); warm.rotation_euler = (Vector((0, 1.0, 0.8)) - warm.location).to_track_quat('-Z', 'Y').to_euler()
    return dict(rim=rim, key=key, rim2=rim2, warm=warm)

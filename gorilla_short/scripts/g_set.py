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


def char_lights(out):
    """owner, Dec 13: "fix lighting so that the character and the gorilla are very clearly visible".
    The night set stays dark and moonlit, but Jake and the gorilla each get their own soft front key and a rim that
    follow them (light-linked: they light only that character, so the jungle leaves
    stay dark and nothing bright and green smears across the top of the frame). The panther-short key light also
    lights only the characters and the ground now."""
    sc = bpy.context.scene
    ground = [o for o in bpy.data.objects if o.name.startswith('ground')]
    jake = [o for o in out['ms']]
    gor = [o for o in bpy.data.objects if o.name.startswith('Gorilla') and o.type == 'MESH']
    def recv(name, objs):
        c = bpy.data.collections.new(name)
        for o in objs: c.objects.link(o)
        return c
    both = recv('LL_chars_and_ground', jake + gor + ground)
    out['key'].light_linking.receiver_collection = both
    chars = recv('LL_chars', jake + gor)
    for k in ('rim', 'rim2', 'warm'):          # the rims were lighting the tree tops behind the characters bright green
        out[k].light_linking.receiver_collection = chars
    out['sun'].data.energy = 0.5; out['sun'].data.angle = 0.02          # a little more moon: crisp contact shadows under feet
    # owner Dec 14: 'lighting is too dark' -> sky 0.11->0.38, pool 520->1300, moon 0.32->0.5, character keys/fills ~1.7x
    bg = sc.world.node_tree.nodes['Background']; bg.inputs['Strength'].default_value = 0.38   # even moonlit sky: the jungle reads, with no hot spots
    pool = SG.link(bpy.data.objects.new('clearing_pool', bpy.data.lights.new('clearing_pool', 'AREA')))
    pool.data.energy = 1300; pool.data.size = 9; pool.data.color = (0.6, 0.72, 1.0)   # cool moonlight pooled on the clearing floor
    pool.location = (0.3, -2.0, 7.5); pool.rotation_euler = (0, 0, 0)
    pool.light_linking.receiver_collection = recv('LL_pool', ground)
    made = {}
    def follow(name, arm, bone, offset, energy, size, color, objs):
        L = SG.link(bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')))
        L.data.energy = energy; L.data.size = size; L.data.color = color
        L.location = offset
        c = L.constraints.new('COPY_LOCATION'); c.target = arm; c.subtarget = bone; c.use_offset = True
        t = L.constraints.new('TRACK_TO'); t.target = arm; t.subtarget = bone; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'
        L.light_linking.receiver_collection = recv('LL_' + name, objs)
        made[name] = L
    # Jake faces -Y (toward the gorilla); key from his front-left, high, plus a cool rim behind him
    follow('jake_key', out['arm'], 'CC_Base_Hip', (-1.6, -2.6, 1.6), 210, 2.5, (0.9, 0.93, 1.0), jake)
    follow('jake_rim', out['arm'], 'CC_Base_Hip', (1.2, 2.4, 1.4), 300, 2.0, (0.65, 0.8, 1.0), jake)
    ga = out.get('gorilla_arm')
    if ga:   # the gorilla faces +Y (toward Jake); black fur needs more light to show its shape
        follow('gorilla_key', ga, 'mixamorig:Hips', (1.8, 2.8, 1.8), 230, 3.0, (0.9, 0.93, 1.0), gor)
        follow('gorilla_fill', ga, 'mixamorig:Hips', (-2.4, 1.0, 0.6), 130, 3.0, (0.8, 0.85, 1.0), gor)
        follow('gorilla_rim', ga, 'mixamorig:Hips', (-1.2, -2.6, 1.8), 320, 2.5, (0.65, 0.8, 1.0), gor)
    return made

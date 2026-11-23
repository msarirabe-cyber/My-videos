"""shared helpers for the scene scripts: args, timing, visibility keys, bone positions, render loop"""
import sys, os, json, time, math
import bpy, numpy as np
from mathutils import Vector
from common import REPO
import mocap
FPS = 30
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FLIST = [int(x) for x in args[0].split(',')] if args and ',' in args[0] else None
F0, F1 = (int(args[0].split(',')[0]), int(args[1])) if len(args) >= 2 else (1, 1)
OUTDIR = args[2] if len(args) >= 3 else '/tmp/claude-0/frames'
RW, RH, SPP = (int(args[3]), int(args[4]), int(args[5])) if len(args) >= 6 else (540, 960, 12)
WORDS = json.load(open(REPO + '/vent_short/words.json'))
def fr(t): return int(round(t * FPS)) + 1
def tw(word, nth=0):
    """start time of the nth occurrence of a word"""
    hits = [w for w in WORDS if w['w'].lower().strip('.,!?') == word.lower()]
    return hits[nth]['s']

def char_objs(root): return [root] + list(root.children_recursive)

def vis(objs, ranges):
    for o in objs:
        if o.hide_render and not (o.animation_data and o.animation_data.action): continue
        o.hide_render = True; o.keyframe_insert('hide_render', frame=-100)
        for a, b in ranges:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=a)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=b + 1)
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == 'hide_render':
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def bone_pos(arm, key, f, tail=False):
    bpy.context.scene.frame_set(f)
    b = [p for p in arm.pose.bones if p.name.split(':')[-1].split('_')[0] == key][0]
    return arm.matrix_world @ (b.tail if tail else b.head)

def body_points(arm, f, step=3):
    scn = bpy.context.scene; scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in mocap.body_meshes(arm):
        e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); pts.append(co.reshape(-1, 3)[::step] @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(pts)

def render_loop(scn, t0, before_frame=None):
    os.makedirs(OUTDIR, exist_ok=True)
    scn.render.image_settings.file_format = 'JPEG'; scn.render.image_settings.quality = 92
    for f in (FLIST or range(F0, F1 + 1)):
        scn.frame_set(f)
        if before_frame: before_frame(f)
        scn.render.filepath = f'{OUTDIR}/f{f:04d}.jpg'
        if os.path.exists(scn.render.filepath) and '--force' not in args: continue
        bpy.ops.render.render(write_still=True)
        print('frame', f, round(time.time() - t0), flush=True)

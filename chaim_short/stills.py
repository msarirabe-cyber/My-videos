"""Stage-1 approval stills: Chaim, the counselor, the synagogue, the dorm room."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *
import sets, shots

OUT = os.path.join(REPO, 'outputs', 'stills')
os.makedirs(OUT, exist_ok=True)

def render(name, res=(540, 960), samples=24):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)

def still_chaim():
    reset_scene()
    room = sets.build_dorm('day')
    shots.bedding(room)
    sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
    world_color((0.03, 0.03, 0.035), 1)
    light('key', 'AREA', (1.2, 0.9, 2.3), 120, (1.0, 0.93, 0.85), size=1.2); aim_obj(bpy.data.objects['key'], (1.7, 2.0, 1.1))
    light('fill', 'POINT', (1.5, 1.7, 2.5), 40, (1.0, 0.9, 0.8), size=0.8)
    light('win', 'AREA', (1.3, 3.25, 1.6), 40, (0.8, 0.85, 1.0), size=1.0, rot=(math.radians(-90), 0, 0))
    a = make_boy('chaim')
    shots.stand(a, (1.65, 1.95, 0), math.radians(-17), stance=0.1)
    shots.arms_hang(a, math.radians(-17), curl=0.4)
    a.look(fwd2(math.radians(-17)) + Vector((0, 0, -0.05)))
    a.commit(1); a.finalize(); bpy.context.scene.frame_set(1)
    cam = camera('Cam', 30)
    cam.location = (1.15, 0.35, 1.25); cam.rotation_euler = look_rot(cam.location, (1.65, 1.95, 0.88))
    render('1_chaim_pajamas')
    cam.location = (1.4, 1.05, 1.5); cam.rotation_euler = look_rot(cam.location, (1.65, 1.95, 1.45)); cam.data.lens = 50
    render('1b_chaim_closeup')

def fwd2(yaw): return Vector((math.sin(yaw), -math.cos(yaw), 0))

def still_counselor():
    reset_scene()
    room = sets.build_dorm('day')
    world_color((0.03, 0.03, 0.035), 1)
    for k, x in enumerate((-3.5, 0.8, 3.2)):
        light(f'hallL{k}', 'AREA', (x, -1.0, 2.6), 90, (1.0, 0.95, 0.85), size=0.8)
    light('key', 'AREA', (1.0, -1.6, 2.0), 80, (1.0, 0.93, 0.85), size=1.0); aim_obj(bpy.data.objects['key'], (0.0, -0.9, 1.4))
    a = make_dave('counselor', 'counselor')
    shots.stand(a, (0.0, -0.9, 0), math.radians(-25), stance=0.11)
    shots.arms_hang(a, math.radians(-25), curl=0.4)
    a.look(fwd2(math.radians(-25)) + Vector((0, 0, -0.25)))
    a.commit(1); a.finalize(); bpy.context.scene.frame_set(1)
    kippah(a)
    cam = camera('Cam', 30)
    cam.location = (0.75, -1.8, 1.15); cam.rotation_euler = look_rot(cam.location, (0.0, -0.9, 0.98)); cam.data.lens = 22
    render('2_counselor')
    a.shape(None, eyeWideLeft=1.0, eyeWideRight=1.0, browInnerUp=1.0, browOuterUpLeft=0.9, browOuterUpRight=0.9, jawOpen=0.5, mouthOpen=0.35, mouthFunnel=0.2)
    cam.location = (0.25, -1.62, 1.7); cam.rotation_euler = look_rot(cam.location, (0.0, -0.9, 1.68)); cam.data.lens = 45
    render('2b_counselor_shocked')

def still_shul():
    s = shots.build('s1')
    s.frame_set(10); render('3_synagogue_rows')
    s.frame_set(58); render('3b_synagogue_empty_place')

def still_room():
    reset_scene()
    room = sets.build_dorm('day')
    shots.bedding(room)
    sets.gemara('gemara', (sets.TABLE['cx'], sets.TABLE['cy'], room['table_top']), rotz=math.pi)
    world_color((0.03, 0.03, 0.035), 1)
    light('fill', 'POINT', (1.5, 1.7, 2.45), 90, (1.0, 0.9, 0.78), size=0.8)
    light('win', 'AREA', (1.3, 3.25, 1.6), 60, (0.8, 0.85, 1.0), size=1.0, rot=(math.radians(-90), 0, 0))
    hl = light('hall_spill', 'SPOT', (0.8, -1.3, 2.3), 200, (1.0, 0.9, 0.75), spot=math.radians(70), blend=0.6, size=0.3)
    aim_obj(hl, (1.6, 2.2, 0.0))
    room['door'].rotation_euler.z = math.radians(80)
    cam = camera('Cam', 14)
    cam.location = (0.85, 0.2, 1.75); cam.rotation_euler = look_rot(cam.location, (1.6, 2.6, 0.75))
    render('4_dorm_room')
    cam.location = (2.6, 3.0, 1.9); cam.rotation_euler = look_rot(cam.location, (0.9, 0.6, 0.9))
    render('4b_dorm_room_reverse')

if __name__ == '__main__':
    which = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    for w in which:
        globals()['still_' + w]()

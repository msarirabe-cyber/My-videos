"""Oil FX tests. MODE=boil|overflow|steam|calm  STILL=frame (renders one 720x1280 still) else 2 s mp4 360x640.
Test timeline: turkey touches oil f20, overflow f50, contact f65."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, math
from mathutils import Vector, Matrix
import common as C, props as P, oil as O
T = os.path.dirname(os.path.abspath(__file__))
mode = os.environ.get('MODE', 'boil')
still = os.environ.get('STILL')
C.reset_scene(); C.setup_render((720, 1280) if still and not os.environ.get('LOW') else (360, 640), samples=int(os.environ.get('SAMPLES', 48)))
sc = bpy.context.scene
C.world_hdri('abandoned_garage', 0.7, rot_z=1.0)
C.floor_plane(6)
S = P.fryer_setup((0, 0, 0))
pot, st = S['pot'], S['stand']
START, OVER, CONTACT = 20, 50, 65
fx = O.oil_boil(pot, START, OVER, CONTACT, fall_h=st['pot_seat_z'])
print('CONTACT', fx['contact_frame'], tuple(round(c, 3) for c in fx['contact_pos']))
# turkey on the rack, lowered on the hook
rack = P.fryer_rack(); hook = P.lift_hook()
tk = P.turkey(frost=os.environ.get('FROST', '1') == '1')
if 'ColdMist' in bpy.data.objects:
    bpy.data.objects['ColdMist'].hide_render = True     # mist is for the macro shot only
tk.rotation_euler = (0, math.radians(-90), 0)
if os.environ.get('NOTK'):
    for o in [tk, rack, hook] + list(tk.children) + list(rack.children_recursive): o.hide_render = True
bpy.context.view_layer.update()
cav = tk.matrix_world @ Vector(tk['cavity_local'])
zmin = min((tk.matrix_world @ v.co).z for v in tk.data.vertices)
tk.location = (-cav.x, -cav.y, 0.012 - zmin)
tk.parent = rack
hook.parent = rack; hook.location = (0, 0, rack['hook_loop_z'])
base = pot.location.z + pot['bottom_inner_z'] + 0.01
oil_top = pot.location.z + 0.24
# rack bottom height so the turkey's lowest point touches the oil at START
touch = oil_top - 0.012 + 0.002
rack.location = (0, 0, touch + 0.09); rack.keyframe_insert('location', frame=1)
rack.location.z = touch; rack.keyframe_insert('location', frame=START)
rack.location.z = base + 0.06; rack.keyframe_insert('location', frame=START + 45)
for fc in rack.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'
C.area_light('key', (1.2, -1.4, 2.2), (0, 0, 0.6), 220, 1.2, (1.0, 0.95, 0.88))
C.area_light('rim', (-1.0, 1.3, 1.6), (0, 0, 0.6), 400, 0.8, (0.85, 0.92, 1.0))
pz = pot.location.z
if mode in ('boil', 'calm'):
    cam = C.add_camera((0.42, -0.5, pz + 0.85), (0, 0, pz + 0.3), lens=45, dof_dist=0.8, fstop=4)
    a, b = ((0.42, -0.5, pz + 0.85), (0.33, -0.4, pz + 0.75))
    C.key_cam(cam, 1, a, (0, 0, pz + 0.3), 0.85); C.key_cam(cam, 100, b, (0, 0, pz + 0.3), 0.68)
    f0, f1 = (1, 60) if mode == 'calm' else (11, 70)
elif mode == 'overflow':
    cam = C.add_camera((-0.4, -0.95, pz + 0.2), (0, -0.05, pz + 0.12), lens=40)
    C.key_cam(cam, 40, (-0.45, -1.0, pz + 0.24), (0, -0.05, pz + 0.13))
    C.key_cam(cam, 110, (-0.3, -0.8, pz + 0.1), (0, -0.08, pz + 0.06))
    f0, f1 = 41, 100
else:
    cam = C.add_camera((0.6, -1.4, pz + 0.75), (0, 0, pz + 0.55), lens=35)
    C.key_cam(cam, 1, (0.6, -1.4, pz + 0.75), (0, 0, pz + 0.55))
    C.key_cam(cam, 100, (0.45, -1.15, pz + 0.85), (0, 0, pz + 0.6))
    f0, f1 = 15, 74
    t0 = time.time()
    O.steam(fx['steam_pos'], START)
    print('BAKE_SECONDS', round(time.time() - t0, 1))
for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = 'SINE'; k.easing = 'EASE_IN_OUT'
t = time.time()
if still:
    for fr in still.split(','):
        sc.frame_set(int(fr))
        C.render_still(os.path.join(T, f'oil_{mode}_f{fr}.png'))
else:
    C.render_mp4(os.path.join(T, f'oil_{mode}_2s.mp4'), f0, f1, tmpdir=f'/tmp/oil_{mode}_frames')
    C.contact_sheet(f'/tmp/oil_{mode}_frames', os.path.join(T, f'oil_{mode}_2s_sheet.jpg'), cols=10)
print('RENDER_SECONDS', round(time.time() - t, 1))

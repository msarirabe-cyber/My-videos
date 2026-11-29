"""Frost macro test: still 720x1280 + 2 s clip 360x640 (slow push-in, shallow DOF)."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, math
import common as C, props as P
T = os.path.dirname(os.path.abspath(__file__))
mode = os.environ.get('MODE', 'still')
C.reset_scene(); C.setup_render((720, 1280) if mode == 'still' else (360, 640),
                               samples=int(os.environ.get('SAMPLES', 64)))
C.world_hdri('abandoned_garage', 0.35, rot_z=1.0)
C.floor_plane(4)
# a plain workbench-like board under the bird (wooden cutting board)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.75))
bd = bpy.context.active_object; bd.location.y = 0.12; bd.scale = (0.6, 0.42, 0.03); C.bevel(bd, 0.004, 3)
bd.data.materials.append(P.mat_paint('Board', (0.45, 0.3, 0.17), rough=0.55, wear=0.2))
tk = P.turkey(frost=True)
if os.environ.get('NOMIST'): bpy.data.objects['ColdMist'].hide_render = True
if os.environ.get('NOCRY'): tk.modifiers['FrostCrystals'].show_render = False
if os.environ.get('RES'): bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 360, 640
tk.location = (0, 0, 0.765); tk.rotation_euler.z = math.radians(205)
f0, f1 = 1, 60
cam = C.add_camera((0.5, -0.42, 1.12), (0.0, 0.0, 0.85), lens=35, dof_dist=0.66, fstop=4.0)
C.key_cam(cam, f0, (0.5, -0.42, 1.12), (-0.02, 0.0, 0.85), 0.68)
C.key_cam(cam, f1, (0.41, -0.345, 1.075), (-0.03, 0.0, 0.85), 0.56)
for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = 'SINE'; k.easing = 'EASE_OUT'
for fc in cam.data.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = 'SINE'; k.easing = 'EASE_OUT'
C.area_light('key', (0.9, -0.6, 1.5), (0, 0, 0.85), 60, 0.6, (1.0, 0.95, 0.88))
C.area_light('rim', (-0.7, 0.8, 1.3), (0, 0, 0.85), 160, 0.5, (0.85, 0.92, 1.0))
C.area_light('fill', (1.0, 0.4, 1.0), (0, 0, 0.85), 15, 1.5)
bpy.context.scene.frame_set(30); bpy.context.scene.cycles.volume_step_rate = 2.0
t = time.time()
if mode == 'still':
    C.render_still(os.path.join(T, os.environ.get('OUT','frost_macro.png')))
else:
    C.render_mp4(os.path.join(T, 'frost_macro_2s.mp4'), f0, f1, tmpdir='/tmp/frost_frames')
    C.contact_sheet('/tmp/frost_frames', os.path.join(T, 'frost_macro_2s_sheet.jpg'), cols=10)
print('RENDER_SECONDS', round(time.time() - t, 1))

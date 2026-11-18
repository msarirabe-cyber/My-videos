"""Robert's face portrait (RGBA) for the thought bubble"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
OUT = sys.argv[-1]
render_setup((512, 552), 32); sc = bpy.context.scene; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
world_color((0.5, 0.52, 0.55), 0.5)
area('Key', (-0.8, -2, 2.2), (0, 0, 1.6), 300, 1.5); area('Fill', (1.5, -1.5, 1.8), (0, 0, 1.6), 120, 2)
arm, meshes, P, F = load_robert('prison'); P.apply(stand_pose()); set_face(meshes, smile=1.0, brows=0.8, jaw=0.25)
cam = cam_obj(85); aim(cam, (0.05, -1.05, 1.66), (0, 0, 1.63))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)

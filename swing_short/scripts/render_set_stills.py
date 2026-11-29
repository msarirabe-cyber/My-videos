"""stills: park in each light + ambulance + props sheet
usage: python render_set_stills.py -- SAMPLES OUTPREFIX"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import park, props
from mathutils import Vector
SAMPLES, OUT = int(sys.argv[-2]), sys.argv[-1]


def cam(loc, tgt, lens):
    scn = bpy.context.scene
    c = scn.camera or bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    if c.name not in scn.collection.objects:
        scn.collection.objects.link(c)
    scn.camera = c; c.data.lens = lens; c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def render(path):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
    scn.render.resolution_x = 1080; scn.render.resolution_y = 1920; scn.render.resolution_percentage = 50
    scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)


for light in ('evening', 'night', 'morning'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info = park.build(light=light)
    cam((4.5, -9.5, 2.4), (0, 0, 1.0), 22)
    render(f'{OUT}_set_{light}.png')
    if light == 'morning':
        amb = info['ambulance']
        p = amb.location
        cam(p + Vector((-6.5, 5.5, 2.0)), p + Vector((0, 0, 1.3)), 28)     # front 3/4 (heading -X?) from the park side
        render(f'{OUT}_ambulance_a.png')
        cam(p + Vector((7.5, 3.0, 1.8)), p + Vector((0, 0, 1.3)), 28)
        render(f'{OUT}_ambulance_b.png')

# props sheet (neutral daylight on the mulch)
bpy.ops.wm.read_factory_settings(use_empty=True)
info = park.build(light='morning', ambulance=False, climber=False)
seat = info['swing']['seat']
j, _ = props.detergent(); j.location = (1.0, -1.2, 0.0); j.rotation_euler.z = math.radians(-30)
b = props.bill(); b.location = (1.35, -1.25, 0.012); b.rotation_euler.z = math.radians(20)
c, _ = props.bolt_cutter(); c.location = (1.75, -1.2, 0.02); c.rotation_euler = (math.radians(90), 0, math.radians(80))
s, _ = props.step_stool(); s.location = (2.5, -1.0, 0); 
g, _ = props.gurney(); g.location = (3.8, 0.2, 0); g.rotation_euler.z = math.radians(90)
cam((2.0, -4.6, 1.5), (1.9, -0.6, 0.45), 26)
render(f'{OUT}_props.png')
cam((1.0, -1.9, 0.55), (1.3, -1.2, 0.08), 45)
render(f'{OUT}_props_close.png')
t = seat.matrix_world.translation + Vector((0, 0, 0.25))
cam(t + Vector((0.8, -1.3, 0.45)), t, 40)
render(f'{OUT}_bucket.png')

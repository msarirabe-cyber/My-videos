"""render probe views of a prepared blend: probe.py -- file.blend out_prefix 'x,y,z>tx,ty,tz;lens' ..."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
args = sys.argv[sys.argv.index('--') + 1:]
reset(); import_any(args[0])
sc = bpy.context.scene
def sky():
    w = bpy.data.worlds.new('w'); w.use_nodes = True; nt = w.node_tree
    t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(TEX + '/hdri/kloofendal_48d_partly_cloudy_puresky.hdr')
    nt.links.new(t.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = 1.0
    sc.world = w
sky()
if os.environ.get('LIGHTS'):
    x0, y0, x1, y1, z = map(float, os.environ['LIGHTS'].split(','))
    import numpy as np
    for x in np.linspace(x0, x1, 4):
        for y in np.linspace(y0, y1, 3):
            l = bpy.data.objects.new('L', bpy.data.lights.new('L', 'AREA')); l.data.energy = 250; l.data.size = 1.5
            l.location = (x, y, z); sc.collection.objects.link(l)
render_settings((480, 854), 16)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
for i, spec in enumerate(args[2:]):
    pos, rest = spec.split('>'); tgt, lens = rest.split(';')
    p = Vector(map(float, pos.split(','))); t = Vector(map(float, tgt.split(',')))
    cam.location = p; cam.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = float(lens)
    if len(args) > 2 and os.environ.get('LAND'): sc.render.resolution_x, sc.render.resolution_y = 854, 480
    sc.render.filepath = '%s_%d.png' % (args[1], i)
    bpy.ops.render.render(write_still=True)

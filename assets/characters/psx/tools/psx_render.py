"""Head close-up camera + light setup shared by the face scripts."""
import bpy, mathutils

def head_box(arm, meshes):
    """World-space bbox of vertices weighted to the Head bone (fallback: top 13% of the body)."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    allp = []
    for m in meshes:
        if m.name.startswith('cs_') or m.hide_render: continue
        e = m.evaluated_get(dg); me = e.to_mesh()
        gi = {g.index for g in m.vertex_groups if g.name.endswith('Head') or g.name.lower() in ('head', 'spine.006', 'def-spine.006')}
        for v in me.vertices:
            w = e.matrix_world @ v.co; allp.append(w)
            if any(g.group in gi and g.weight > 0.5 for g in m.data.vertices[v.index].groups) if v.index < len(m.data.vertices) else False:
                pts.append(w)
        e.to_mesh_clear()
    if len(pts) < 20:
        zmax = max(p.z for p in allp); zmin = min(p.z for p in allp); h = zmax - zmin
        pts = [p for p in allp if p.z > zmax - 0.13 * h]
    lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)])
    hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi

def setup(lo, hi, front=(0, -1, 0), res=(512, 512), samples=16, zoom=1.0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.32, 0.34, 0.38, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    c = (lo + hi) / 2; size = max(hi - lo) * 1.15 / zoom
    f = mathutils.Vector(front).normalized()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = size; cam.data.clip_end = size * 100
    cam.location = c + f * size * 4
    cam.rotation_euler = (-f).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
    for d, e in [((0.5, 0, 0.6), 3.0), ((-0.7, 0, 0.3), 1.2)]:
        L = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); sc.collection.objects.link(L)
        L.data.energy = e
        dirv = (f + mathutils.Vector((d[0] * -f.y + 0, d[0] * f.x, d[2]))).normalized()
        L.rotation_euler = (-dirv).to_track_quat('-Z', 'Y').to_euler()
    return cam

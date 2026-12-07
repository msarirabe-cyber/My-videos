"""PS1 / PSX look pass for iq30_video (owner override 2 in PROMPT.md).
In Blender:  ps1.textures(objs, max_px)   nearest-neighbour shrink of every texture, no filtering
             ps1.decimate(objs, ratio)     fewer polygons on dense set meshes
             ps1.wobble(objs, grid)        vertex snapping (geometry nodes) -> PS1 jitter when things move
After render: ps1.post(in_png, out_png, out_size)  low internal res -> nearest upscale + 15-bit colour with ordered dither
"""
import numpy as np

def textures(objs, max_px=128, done=None):
    import bpy
    done = {} if done is None else done
    for o in objs:
        for s in getattr(o, 'material_slots', []):
            m = s.material
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type != 'TEX_IMAGE' or n.image is None: continue
                n.interpolation = 'Closest'
                img = n.image
                if img.name in done: n.image = done[img.name]; continue
                w, h = img.size
                if w == 0 or max(w, h) <= max_px: done[img.name] = img; continue
                f = max(w, h) / max_px; nw, nh = max(1, int(w / f)), max(1, int(h / f))
                px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)
                ys = (np.arange(nh) * h / nh).astype(int); xs = (np.arange(nw) * w / nw).astype(int)
                small = px[ys][:, xs]
                if img.channels == 3: small = np.dstack([small, np.ones((nh, nw), np.float32)])
                new = bpy.data.images.new(img.name + '_ps1', nw, nh, alpha=True)
                new.colorspace_settings.name = img.colorspace_settings.name
                new.pixels.foreach_set(small.ravel())
                new.pack()
                done[img.name] = new; n.image = new
    return done

def decimate(objs, ratio=0.5, min_faces=2000):
    for o in objs:
        if o.type == 'MESH' and len(o.data.polygons) > min_faces and 'ps1_decimate' not in o.modifiers:
            md = o.modifiers.new('ps1_decimate', 'DECIMATE'); md.ratio = ratio

def _snap_group(grid):
    import bpy
    name = 'ps1_snap_%g' % grid
    if name in bpy.data.node_groups: return bpy.data.node_groups[name]
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i = g.nodes.new('NodeGroupInput'); o = g.nodes.new('NodeGroupOutput')
    pos = g.nodes.new('GeometryNodeInputPosition')
    sn = g.nodes.new('ShaderNodeVectorMath'); sn.operation = 'SNAP'; sn.inputs[1].default_value = (grid, grid, grid)
    sp = g.nodes.new('GeometryNodeSetPosition')
    g.links.new(pos.outputs[0], sn.inputs[0]); g.links.new(sn.outputs[0], sp.inputs['Position'])
    g.links.new(i.outputs[0], sp.inputs['Geometry']); g.links.new(sp.outputs[0], o.inputs[0])
    return g

def wobble(objs, grid=0.006):
    """Snap vertices to a world-size grid (metres), converted to each object's own scale."""
    for o in objs:
        if o.type == 'MESH' and 'ps1_wobble' not in o.modifiers:
            sc = max(1e-9, sum(abs(x) for x in o.matrix_world.to_scale()) / 3)   # abs: mirrored (negative-scale) set pieces made a huge grid
            md = o.modifiers.new('ps1_wobble', 'NODES'); md.node_group = _snap_group(round(grid / sc, 6))

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0 - 0.5

def post_array(a, out_size, levels=32):
    """a: HxWx3 uint8 low-res frame -> 15-bit colour with 4x4 ordered dither, nearest upscale to out_size (w,h)."""
    h, w = a.shape[:2]
    d = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    q = np.clip(np.round(a.astype(np.float32) / 255 * (levels - 1) + d), 0, levels - 1) / (levels - 1) * 255
    q = q.astype(np.uint8)
    W, H = out_size
    ys = (np.arange(H) * h / H).astype(int); xs = (np.arange(W) * w / W).astype(int)
    return q[ys][:, xs]

def post(inp, out, out_size=(1920, 1080)):
    from PIL import Image
    a = np.array(Image.open(inp).convert('RGB'))
    Image.fromarray(post_array(a, out_size)).save(out)

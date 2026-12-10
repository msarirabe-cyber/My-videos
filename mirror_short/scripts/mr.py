"""mirror_short - shared scene code (Blender 4.2 bpy). Reuses the snakebite/30 IQ bathroom + PS1 pass (iq30_build.py, ps1.py).
The mirror is a WINDOW into a mirrored copy of the room (linked duplicates, reflected across the mirror plane) with a
second copy of the man whose bones copy the real man's pose - so the reflection is a real reflection, but its face can
be changed on its own (creepy faces, dissolving features)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
import iq30_build as B
from iq30_build import mat, obj_from_bm, bbox, area, world, camera, render
import ps1, faces, mocap

FPS = 24
MIRROR_Y = 2.11                                   # the wall mirror plane (faces +Y), x 2.93-4.42, z 1.18-2.53
MIRROR_BOX = ((2.95, 4.40), (1.90, 2.32), (1.23, 2.51))
REFL = Matrix.Translation((0, MIRROR_Y, 0)) @ Matrix.Diagonal((1, -1, 1, 1)) @ Matrix.Translation((0, -MIRROR_Y, 0))
BEHIND_MIRROR = ['Material2.018', 'Material2.042', 'Material2.043', 'Material2.044', 'Material2.045',
                 'Material2.081', 'Material2.082', 'Material2.083', 'Material3.013']
MIRROR_GLASS = 'Material3.012'
MAN_AT = (3.67, 2.78)                              # standing at the sink, facing the mirror (-Y)

def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)

def cutter():
    (x0, x1), (y0, y1), (z0, z1) = MIRROR_BOX
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts[:])
    me = bpy.data.meshes.new('MIRROR_CUT'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('MIRROR_CUT', me); bpy.context.scene.collection.objects.link(o)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); o.hide_render = True; o.hide_viewport = True
    return o

def setup_set():
    root, setm = B.load_set('bath')
    cut = cutter()
    glass = bpy.data.objects[MIRROR_GLASS]
    # mirror glass: almost clear, a faint cool sheen (the room behind it is the reflection)
    gm = bpy.data.materials.new('mirror_glass'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.15
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.06; out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    gm.blend_method = 'BLEND'; gm.surface_render_method = 'BLENDED'
    glass.data.materials.clear(); glass.data.materials.append(gm)
    small = bpy.data.objects.get('Material2.187')         # a small round mirror elsewhere: leave as is
    for nm in BEHIND_MIRROR:
        o = bpy.data.objects[nm]; m = o.modifiers.new('mirror_hole', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cut; m.solver = 'EXACT'
    # the mirrored room: linked duplicates reflected across the mirror plane (the glass itself is not duplicated)
    mroot = bpy.data.objects.new('SET_mirrored', None); bpy.context.scene.collection.objects.link(mroot)
    mset = []
    # the mirrored room must only exist BEHIND the mirror (y < MIRROR_Y): copies of things that lie behind the wall
    # would land in the real room, so they are skipped, and copies that straddle the plane are cut at it
    big = bpy.data.objects.new('REAL_SIDE_CUT', bpy.data.meshes.new('REAL_SIDE_CUT')); bpy.context.scene.collection.objects.link(big)
    bmc = bmesh.new(); bmesh.ops.create_cube(bmc, size=1.0); bmc.to_mesh(big.data); bmc.free()
    big.scale = (40, 12, 40); big.location = (3.6, MIRROR_Y + 0.004 + 6, 1.4); big.hide_render = True; big.hide_viewport = True
    for o in setm:
        if o.name == MIRROR_GLASS: continue
        lo_, hi_ = bbox([o])
        if hi_.y <= MIRROR_Y + 0.004: continue                       # entirely behind the mirror wall
        d = o.copy(); d.parent = None; bpy.context.scene.collection.objects.link(d)
        d.matrix_world = REFL @ o.matrix_world; mset.append(d)
        if lo_.y < MIRROR_Y + 0.004:                                  # straddles: cut off the part now on the real side
            for md in list(d.modifiers):
                if md.name == 'mirror_hole': d.modifiers.remove(md)
            m = d.modifiers.new('real_side_cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = big; m.solver = 'FAST'
    bpy.context.view_layer.update()
    return dict(root=root, set=setm, mset=mset, glass=glass, floor_z=0.0)

def lights(bulb_loc):
    """dim night bathroom: one weak warm bulb + cold blue moonlight from the side + a rim light behind him"""
    world((0.08, 0.1, 0.16), 0.25)
    b = bpy.data.objects.new('BULB_LIGHT', bpy.data.lights.new('BULB_LIGHT', 'POINT')); bpy.context.scene.collection.objects.link(b)
    b.location = bulb_loc - Vector((0, 0, 0.06)); b.data.energy = 22; b.data.color = (1.0, 0.72, 0.42); b.data.shadow_soft_size = 0.03
    area((4.7, 3.4, 1.9), (0, -75, 0), 1.0, 18, (0.45, 0.6, 1.0))           # moonlight from the room side (+X)
    area((3.67, 3.6, 2.2), (-50, 0, 180), 0.5, 14, (0.55, 0.7, 1.0))       # rim from behind him
    return b

# ---------------------------------------------------------------- props built in code (small props)
def make_bulb(top=(3.67, 3.35, 2.87), drop=0.42):
    """bare light bulb on a cord from the ceiling: cord, socket, glass bulb (emissive filament glow)"""
    top = Vector(top); objs = []
    cord = mat('cord', (0.03, 0.03, 0.03), rough=0.6); sock = mat('socket', (0.08, 0.07, 0.06), rough=0.4, spec=0.6)
    glassm = bpy.data.materials.new('bulb_glass'); glassm.use_nodes = True; bsd = glassm.node_tree.nodes['Principled BSDF']
    bsd.inputs['Base Color'].default_value = (1.0, 0.85, 0.6, 1); bsd.inputs['Emission Color'].default_value = (1.0, 0.7, 0.35, 1)
    bsd.inputs['Emission Strength'].default_value = 2.5; bsd.inputs['Roughness'].default_value = 0.2
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.004, radius2=0.004, depth=drop - 0.05)
    o = obj_from_bm(bm, 'BULB_CORD', cord); o.location = top - Vector((0, 0, (drop - 0.05) / 2)); objs.append(o)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.016, radius2=0.013, depth=0.045)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.002, segments=1, affect='EDGES')
    o = obj_from_bm(bm, 'BULB_SOCKET', sock); o.location = top - Vector((0, 0, drop - 0.05 + 0.0225)); objs.append(o)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.03)
    for v in bm.verts:                                                    # pear shape: narrow neck at the top
        if v.co.z > 0: k = 1 - 0.55 * (v.co.z / 0.03) ** 2; v.co.x *= k; v.co.y *= k; v.co.z *= 1.35
    o = obj_from_bm(bm, 'BULB_GLASS', glassm); o.location = top - Vector((0, 0, drop + 0.01)); objs.append(o)
    for p in o.data.polygons: p.use_smooth = True
    return objs, top - Vector((0, 0, drop + 0.01))

def make_wall_clock(center, radius=0.12, name='CLOCK'):
    """round wall clock (face toward +Y): bevelled rim, white face, 12 tick marks (no numbers), hour + minute hands, centre cap.
    returns (objs, hour_hand, minute_hand) - the hands rotate about the clock's local Y axis."""
    c = Vector(center); objs = []
    rim = mat('clock_rim', (0.05, 0.05, 0.055), rough=0.35, spec=0.6); face = mat('clock_face', (0.86, 0.84, 0.78), rough=0.8)
    ink = mat('clock_ink', (0.03, 0.03, 0.03), rough=0.6); red = mat('clock_red', (0.6, 0.05, 0.04), rough=0.5)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); root.location = c
    def add(bm, nm, m, loc=(0, 0, 0)):
        o = obj_from_bm(bm, nm, m); o.parent = root; o.location = loc; objs.append(o); return o
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=radius, radius2=radius, depth=0.035)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.006, segments=2, affect='EDGES')
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=bm.verts[:])
    add(bm, name + '_rim', rim, (0, 0.0175, 0))
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=radius * 0.88)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-90), 3, 'X'), verts=bm.verts[:])
    add(bm, name + '_face', face, (0, 0.0355, 0))
    for k in range(12):
        a = k / 12 * 2 * math.pi; L = 0.022 if k % 3 == 0 else 0.012
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.005, 0.002, L), verts=bm.verts[:])
        bmesh.ops.translate(bm, vec=(0, 0, radius * 0.78 - L / 2), verts=bm.verts[:])
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, 'Y'), verts=bm.verts[:])
        add(bm, name + '_tick%d' % k, ink, (0, 0.037, 0))
    def hand(nm, L, w, m, dy):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(w, 0.002, L), verts=bm.verts[:])
        bmesh.ops.translate(bm, vec=(0, 0, L / 2 - 0.012), verts=bm.verts[:])
        o = add(bm, nm, m, (0, dy, 0)); return o
    hh = hand(name + '_hour', radius * 0.48, 0.008, ink, 0.039); mh = hand(name + '_min', radius * 0.72, 0.005, ink, 0.0415)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.008, radius2=0.008, depth=0.004)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=bm.verts[:])
    add(bm, name + '_cap', red, (0, 0.044, 0))
    for o in objs:
        for p in o.data.polygons: p.use_smooth = False
    return root, objs, hh, mh

# ---------------------------------------------------------------- the man + his reflection
def load_man():
    arm, meshes, objs = B.load_char('you')
    return arm, meshes, objs

def reflection_of(arm, meshes):
    """second copy of the man, reflected across the mirror plane; every bone copies the real man's local pose"""
    arm2, meshes2, objs2 = B.load_char('you')
    arm2.name = 'REFLECTION'
    for o in meshes2: o.name = 'REFL_' + o.name
    par = bpy.data.objects.new('REFL_ROOT', None); bpy.context.scene.collection.objects.link(par)
    par.matrix_world = REFL
    arm2.parent = par; arm2.matrix_parent_inverse.identity()
    c = arm2.constraints.new('COPY_TRANSFORMS'); c.target = arm; c.target_space = 'LOCAL'; c.owner_space = 'LOCAL'   # mirrored by the parent
    for pb in arm2.pose.bones:
        k = pb.constraints.new('COPY_TRANSFORMS'); k.target = arm; k.subtarget = pb.name
        k.target_space = 'LOCAL'; k.owner_space = 'LOCAL'
    return arm2, meshes2, objs2

def bone(arm, canon):
    return [b.name for b in arm.pose.bones if mocap.canonical(b.name) == canon][0]

def wpos(arm, canon, tail=False):
    pb = arm.pose.bones[bone(arm, canon)]
    return arm.matrix_world @ (pb.tail if tail else pb.head)

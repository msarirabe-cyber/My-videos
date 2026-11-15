"""Locations of the plane Short: the DC-3 (shiny 1954 / dusty 1989), its cabin and cockpit, the ocean and
clouds, the 1989 airport (runway, control tower), and the 1989 newsstand."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix
from kit import *          # noqa
import kit, lib

SC = 2.4            # model units -> metres (DC-3 length 19.7 m)

# ---------------------------------------------------------------- materials
def aluminium(state='new'):
    m = bpy.data.materials.new('alu_' + state); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    # panel lines
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 0.6
    br.inputs['Mortar Size'].default_value = 0.004; br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = 0.55
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.93, 0.93, 0.95, 1); br.inputs['Mortar'].default_value = (0.45, 0.45, 0.47, 1)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    base = (0.78, 0.79, 0.8) if state == 'new' else (0.5, 0.49, 0.46)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    mx.inputs[6].default_value = (*base, 1); nt.links.new(br.outputs['Color'], mx.inputs[7])
    col = mx.outputs[2]
    rough = 0.16 if state == 'new' else 0.62
    if state == 'old':
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 10
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
        e[0].position = 0.4; e[0].color = (1, 1, 1, 1); e[1].position = 0.75; e[1].color = (0.55, 0.47, 0.36, 1)
        nt.links.new(nz.outputs['Fac'], ramp.inputs[0])
        mx2 = nt.nodes.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'MULTIPLY'; mx2.inputs[0].default_value = 1
        nt.links.new(col, mx2.inputs[6]); nt.links.new(ramp.outputs[0], mx2.inputs[7]); col = mx2.outputs[2]
        rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.45; rr.inputs['To Max'].default_value = 0.85
        nt.links.new(nz.outputs['Fac'], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = rough
    # "SANTIAGO 513" decal on both fuselage sides (object space of the model: x along the fuselage, z up)
    img = bpy.data.images.load(livery_image(), check_existing=True)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nsep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Normal'], nsep.inputs[0])
    X0, X1, Z0, Z1 = -2.9, 0.1, 0.16, 0.46          # decal box (model units)
    def uv_for(flip):
        u = nt.nodes.new('ShaderNodeMapRange'); u.inputs['From Min'].default_value = X0; u.inputs['From Max'].default_value = X1
        u.inputs['To Min'].default_value = 1.0 if flip else 0.0; u.inputs['To Max'].default_value = 0.0 if flip else 1.0
        nt.links.new(sep.outputs[0], u.inputs[0])
        v = nt.nodes.new('ShaderNodeMapRange'); v.inputs['From Min'].default_value = Z0; v.inputs['From Max'].default_value = Z1
        nt.links.new(sep.outputs[2], v.inputs[0])
        cv = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(u.outputs[0], cv.inputs[0]); nt.links.new(v.outputs[0], cv.inputs[1])
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.extension = 'CLIP'
        nt.links.new(cv.outputs[0], ti.inputs[0])
        return ti
    tL, tR = uv_for(False), uv_for(True)
    side = nt.nodes.new('ShaderNodeMath'); side.operation = 'GREATER_THAN'; side.inputs[1].default_value = 0.0
    nt.links.new(nsep.outputs[1], side.inputs[0])                    # 1 on the +Y side
    a_mix = nt.nodes.new('ShaderNodeMix'); a_mix.data_type = 'FLOAT'
    nt.links.new(side.outputs[0], a_mix.inputs[0]); nt.links.new(tL.outputs['Alpha'], a_mix.inputs[2]); nt.links.new(tR.outputs['Alpha'], a_mix.inputs[3])
    facing = nt.nodes.new('ShaderNodeMath'); facing.operation = 'ABSOLUTE'; nt.links.new(nsep.outputs[1], facing.inputs[0])
    fm = nt.nodes.new('ShaderNodeMapRange'); fm.inputs['From Min'].default_value = 0.55; fm.inputs['From Max'].default_value = 0.75
    nt.links.new(facing.outputs[0], fm.inputs[0])
    am = nt.nodes.new('ShaderNodeMath'); am.operation = 'MULTIPLY'
    nt.links.new(a_mix.outputs[0], am.inputs[0]); nt.links.new(fm.outputs[0], am.inputs[1])
    blue = (0.02, 0.05, 0.2) if state == 'new' else (0.07, 0.08, 0.15)
    dm = nt.nodes.new('ShaderNodeMix'); dm.data_type = 'RGBA'; dm.inputs[7].default_value = (*blue, 1)
    nt.links.new(am.outputs[0], dm.inputs[0]); nt.links.new(col, dm.inputs[6]); col = dm.outputs[2]
    met = nt.nodes.new('ShaderNodeMapRange'); met.inputs['To Min'].default_value = 1.0 if state == 'new' else 0.75; met.inputs['To Max'].default_value = 0.1
    nt.links.new(am.outputs[0], met.inputs[0]); nt.links.new(met.outputs[0], b.inputs['Metallic'])
    nt.links.new(col, b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def livery_image():
    from PIL import Image, ImageDraw, ImageFont
    path = os.path.join(REPO, 'build', 'plane', 'livery.png')
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    W, H = 2048, 256
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 170)
    d.text((W / 2, H / 2), 'SANTIAGO 513', font=f, fill=(255, 255, 255, 255), anchor='mm')
    im = im.crop(im.getbbox()).resize((W, H))
    pad = Image.new('RGBA', (int(W * 1.06), int(H * 1.3)), (0, 0, 0, 0)); pad.paste(im, (int(W * 0.03), int(H * 0.15)))
    pad.save(path)
    return path

# ---------------------------------------------------------------- the plane
class Plane:
    """The DC-3 under a root empty. Plane frame: nose toward -X, up +Z, wheels on z=0 when root is at z=0."""
    def __init__(self, state='new', name='dc3', interior=True):
        objs = lib._import(kit.DC3)
        self.root = empty(name)
        meshes = [o for o in objs if o.type == 'MESH']
        for o in objs:
            if o.parent is None: o.parent = self.root
        self.root.scale = (SC,) * 3
        bpy.context.view_layer.update()
        lo = min((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
        # wheels to z=0
        self.offset = Vector((0, 0, -lo))
        for o in objs:
            if o.parent is self.root: o.location = o.location + self.offset / SC
        bpy.context.view_layer.update()
        self.objs = objs; self.meshes = meshes
        alu = aluminium(state)
        for o in meshes:
            for i, m in enumerate(o.data.materials):
                if m and m.name == 'DefaultWhite': o.data.materials[i] = alu
                if m and m.name in ('TransparentExt', 'transparent'):
                    g = bpy.data.materials.new('plane_glass'); g.use_nodes = True
                    bb = g.node_tree.nodes['Principled BSDF']; bb.inputs['Transmission Weight'].default_value = 1.0
                    bb.inputs['Roughness'].default_value = 0.05 if state == 'new' else 0.3
                    bb.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1) if state == 'new' else (0.6, 0.55, 0.45, 1)
                    o.data.materials[i] = g
        self.state = state
        self.name = name
        self.props = [o for o in meshes if o.name in ('Object_54', 'Object_55')]

    def W(self, model_pt):
        """model-space point (before scale) -> world."""
        return self.root.matrix_world @ (Vector(model_pt) + self.offset / SC)

    def livery(self):
        """SANTIAGO 513 on both sides of the fuselage (text shrink-wrapped onto the skin)."""
        fus = bpy.data.objects.get('Object_75')
        tm = mat('livery_blue', (0.03, 0.06, 0.2), 0.35, metal=0.2)
        for sg in (-1, 1):
            t = text_obj(f'{self.name}_title_{sg}', 'SANTIAGO 513', 0.75, (0, 0, 0), tm,
                         rot=(math.pi / 2, 0, math.pi if sg > 0 else 0), font='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf')
            bpy.context.view_layer.update()
            # place along the upper fuselage side, above the windows, between wing and tail
            t.parent = self.root
            t.location = Vector((-1.2, sg * 0.70, 0.36)) + self.offset / SC
            t.scale = (1 / SC,) * 3
            with bpy.context.temp_override(object=t, active_object=t, selected_objects=[t], selected_editable_objects=[t]):
                bpy.ops.object.convert(target='MESH')
            t = bpy.data.objects[f'{self.name}_title_{sg}']
            sw = t.modifiers.new('wrap', 'SHRINKWRAP'); sw.target = fus; sw.offset = 0.005 / SC; sw.wrap_mode = 'ABOVE_SURFACE'
            sw.wrap_method = 'PROJECT'; sw.use_project_z = True; sw.use_negative_direction = True; sw.use_positive_direction = False
            so = t.modifiers.new('solid', 'SOLIDIFY'); so.thickness = 0.0015 / SC
        # cheat line stripe along the windows
        return

    def cabin_lights(self, strength=1.0, col=(1.0, 0.93, 0.8)):
        """Area lights along the cabin ceiling + a cockpit light (parented to the plane)."""
        out = []
        for i, x in enumerate((-5.0, -3.0, -1.0, 1.0)):
            L = light(f'{self.name}_cabin_{i}', 'AREA', self.W((x / SC * 1.0, 0, 0.42)), 40 * strength, col=col, size=0.9)
            L.parent = self.root; L.matrix_parent_inverse = self.root.matrix_world.inverted(); out.append(L)
        L = light(f'{self.name}_cockpit', 'AREA', self.W((-3.35, 0, 0.36)), 18 * strength, col=col, size=0.6)
        L.parent = self.root; L.matrix_parent_inverse = self.root.matrix_world.inverted(); out.append(L)
        return out

    def seats(self):
        """Passenger seats: list of dicts (centre of the cushion top in world, facing yaw)."""
        seat = bpy.data.objects['Object_0']
        bpy.context.view_layer.update()
        mw = seat.matrix_world
        bm = bmesh.new(); bm.from_mesh(seat.data); bm.verts.ensure_lookup_table()
        seen = set(); out = []
        for v in bm.verts:
            if v.index in seen: continue
            st = [v]; c = []; seen.add(v.index)
            while st:
                x = st.pop(); c.append(x.index)
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y.index not in seen: seen.add(y.index); st.append(y)
            if len(c) == 149:
                ps = [mw @ bm.verts[i].co for i in c]
                lo = Vector([min(p[k] for p in ps) for k in range(3)]); hi = Vector([max(p[k] for p in ps) for k in range(3)])
                out.append(dict(lo=lo, hi=hi, verts=ps))
        bm.free()
        out.sort(key=lambda s: (s['lo'].x, s['lo'].y))
        return out

def cloud_deck(z=-60.0, size=24000, name='clouds', dark=False):
    """Sea of cloud tops to the horizon: a dense grid with two layers of cloud-noise displacement
    (big billows + small puffs) and a soft white scattering material."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=420, y_segments=420, size=size / 2)
    o = mesh_obj(name, bm, None)
    o.location = (0, 0, z)
    for k, (sc, st) in enumerate(((700.0, 160.0), (90.0, 38.0), (22.0, 9.0))):
        tx = bpy.data.textures.new(f'{name}_tx{k}', 'CLOUDS'); tx.noise_scale = sc; tx.noise_depth = 4; tx.noise_basis = 'IMPROVED_PERLIN'
        d = o.modifiers.new(f'd{k}', 'DISPLACE'); d.texture = tx; d.strength = st; d.mid_level = 0.55; d.texture_coords = 'GLOBAL'
        if k == 0:
            s_ = o.modifiers.new('sub', 'SUBSURF'); s_.subdivision_type = 'SIMPLE'; s_.levels = 1; s_.render_levels = 2
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.95, 0.96, 0.98, 1) if not dark else (0.3, 0.32, 0.36, 1)
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Emission Color'].default_value = (0.75, 0.8, 0.9, 1); b.inputs['Emission Strength'].default_value = 0.14 if not dark else 0.03
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    # the cloud layer must not darken the scene (it is not a solid roof): no shadows, no bounce
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    return o

def ocean(name='ocean', size=3000, dark=True):
    o = lib.plane(name, size, size, (0, 0, 0), None)
    md = o.modifiers.new('ocean', 'OCEAN')
    md.geometry_mode = 'GENERATE' if False else 'DISPLACE'
    o.modifiers.remove(md)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 6; sub.render_levels = 6
    tx = bpy.data.textures.new(name + '_waves', 'MUSGRAVE') if hasattr(bpy.types, 'MusgraveTexture') else bpy.data.textures.new(name + '_waves', 'CLOUDS')
    try: tx.noise_scale = 6.0
    except Exception: pass
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = 0.8; d.texture_coords = 'GLOBAL'
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.02, 0.05, 0.08, 1) if dark else (0.02, 0.08, 0.12, 1)
    b.inputs['Roughness'].default_value = 0.08; b.inputs['Specular IOR Level'].default_value = 0.7
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 0.08
    wv.inputs['Distortion'].default_value = 8; wv.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    o.data.materials.append(m)
    return o

# ---------------------------------------------------------------- 1989 airport
def asphalt():
    m = bpy.data.materials.new('asphalt'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300; nz.inputs['Detail'].default_value = 4
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 0.4
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].color = (0.05, 0.05, 0.05, 1); e[1].color = (0.13, 0.125, 0.12, 1)
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'MULTIPLY_ADD' if False else 'ADD'
    nt.links.new(nz.outputs['Fac'], mth.inputs[0]); nt.links.new(n2.outputs['Fac'], mth.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.6; mr.inputs['From Max'].default_value = 1.4
    nt.links.new(mth.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def airport(length=1800, width=45):
    """Runway along X centred at the origin, threshold markings, centre line, edge lights, grass,
    a taxiway apron with the control tower and a low terminal."""
    out = []
    grass = mat('airport_grass', (0.16, 0.2, 0.1), 0.95)
    out.append(lib.plane('airport_grass', 6000, 6000, (0, 0, -0.01), grass))
    out.append(box_mm('runway', (-length / 2, -width / 2, -0.01), (length / 2, width / 2, 0.0), asphalt()))
    paint = mat('runway_paint', (0.85, 0.85, 0.82), 0.6)
    for x in range(int(-length / 2 + 80), int(length / 2 - 80), 50):
        out.append(box_mm(f'cl_{x}', (x, -0.45, 0.0), (x + 30, 0.45, 0.004), paint))
    for sg in (-1, 1):
        x0 = sg * (length / 2 - 12)
        for k in range(8):
            yy = -width / 2 + 3 + k * (width - 6) / 7.5
            if abs(yy) < 3: continue
            out.append(box_mm(f'thr_{sg}_{k}', (min(x0, x0 - sg * 30), yy, 0.0), (max(x0, x0 - sg * 30), yy + 1.8, 0.004), paint))
        out.append(box_mm(f'edge_{sg}', (-length / 2, sg * width / 2 - (0.9 if sg > 0 else 0), 0.0), (length / 2, sg * width / 2 + (0 if sg > 0 else 0.9), 0.004), paint))
    lamp = mat('edge_light', (1, 0.9, 0.6), 0.3, emit=(1, 0.85, 0.5), estr=25)
    for x in range(int(-length / 2), int(length / 2) + 1, 60):
        for sg in (-1, 1):
            out.append(cyl(f'el_{x}_{sg}', 0.12, 0.35, (x, sg * (width / 2 + 2), 0.0), lamp, seg=8))
    # apron + tower + terminal north of the runway
    out.append(box_mm('apron', (-160, width / 2 + 40, -0.01), (60, width / 2 + 160, 0.0), asphalt()))
    out.append(box_mm('taxi', (-40, width / 2, -0.01), (-15, width / 2 + 40, 0.0), asphalt()))
    concrete = mat('concrete', (0.55, 0.53, 0.5), 0.9)
    T = Vector((-95, width / 2 + 120, 0))
    out.append(cyl('tower_shaft', 3.2, 26, T, concrete, seg=8))
    out.append(cyl('tower_floor', 6.0, 0.6, T + Vector((0, 0, 26)), concrete, seg=8))
    glassm = bpy.data.materials.new('tower_glass'); glassm.use_nodes = True
    gb = glassm.node_tree.nodes['Principled BSDF']; gb.inputs['Base Color'].default_value = (0.7, 0.85, 0.85, 1)
    gb.inputs['Roughness'].default_value = 0.03; gb.inputs['Transmission Weight'].default_value = 1.0
    out.append(cyl('tower_cab', 5.6, 3.2, T + Vector((0, 0, 26.6)), glassm, seg=8, r2=6.2))
    out.append(cyl('tower_roof', 6.6, 0.5, T + Vector((0, 0, 29.8)), concrete, seg=8))
    out.append(cyl('tower_mast', 0.12, 5, T + Vector((0, 0, 30.3)), mat('mast', (0.7, 0.1, 0.08), 0.5), seg=8))
    out.append(box_mm('terminal', (-150, width / 2 + 150, 0), (-20, width / 2 + 175, 9), mat('terminal', (0.62, 0.6, 0.56), 0.85)))
    for i in range(12):
        out.append(box_mm(f'term_win_{i}', (-145 + i * 10.5, width / 2 + 149.9, 3), (-138 + i * 10.5, width / 2 + 150, 7),
                          mat('term_win', (0.9, 0.75, 0.45), 0.2, emit=(1, 0.8, 0.45), estr=4)))
    return out, T

def tower_interior(T):
    """Control-tower cab interior for scene E: console desk with a round radar scope, chair, window frames."""
    out = []
    z0 = T.z + 26.6
    floor = cyl('cab_floor', 5.5, 0.05, T + Vector((0, 0, 26.55)), mat('cab_floor', (0.2, 0.2, 0.22), 0.7), seg=8)
    out.append(floor)
    desk = mat('console', (0.22, 0.23, 0.24), 0.5)
    c = T + Vector((0, -3.4, 0))
    out.append(box('console', (3.2, 0.9, 0.95), (c.x, c.y, z0 + 0.475), desk, bevel=0.02))
    out.append(box('console_top', (3.3, 1.0, 0.04), (c.x, c.y - 0.05, z0 + 0.97), mat('console_top', (0.12, 0.12, 0.13), 0.4)))
    scope_bezel = cyl('radar_bezel', 0.36, 0.06, (c.x, c.y - 0.15, z0 + 0.99), mat('bezel', (0.05, 0.05, 0.05), 0.4), seg=40)
    out.append(scope_bezel)
    return out, Vector((c.x, c.y - 0.15, z0 + 1.05))

# ---------------------------------------------------------------- 1989 newspaper / newsstand
def newspaper_texture(path, headline='GHOST PLANE LANDS\nWITH 92 SKELETONS!', w=1200, h=1700):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    if os.path.exists(path): return path
    im = Image.new('RGB', (w, h), (232, 226, 210)); d = ImageDraw.Draw(im)
    F = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
    serif = None
    for cand in ('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'):
        if os.path.exists(cand): serif = cand; break
    serif = serif or F
    d.rectangle((0, 0, w, 210), fill=(20, 20, 20))
    d.text((w / 2, 105), 'WEEKLY WORLD TIMES', font=ImageFont.truetype(serif, 104), fill=(240, 240, 240), anchor='mm')
    d.text((60, 235), 'NOVEMBER 1989', font=ImageFont.truetype(F, 34), fill=(30, 30, 30))
    d.text((w - 60, 235), '50 CENTS', font=ImageFont.truetype(F, 34), fill=(30, 30, 30), anchor='ra')
    d.line((40, 285, w - 40, 285), fill=(20, 20, 20), width=5)
    y = 320
    for line in headline.split('\n'):
        f = ImageFont.truetype(F, 92)
        d.text((w / 2, y + 60), line, font=f, fill=(15, 15, 15), anchor='mm'); y += 140
    # photo box: grainy plane silhouette over clouds
    px0, py0, px1, py1 = 60, y + 30, w - 60, y + 700
    ph = Image.new('L', (px1 - px0, py1 - py0), 150)
    pd = ImageDraw.Draw(ph)
    cx, cy = (px1 - px0) / 2, (py1 - py0) / 2
    pd.ellipse((cx - 330, cy - 40, cx + 330, cy + 40), fill=40)                      # fuselage
    pd.polygon([(cx - 60, cy), (cx + 40, cy), (cx - 20, cy - 260), (cx - 90, cy - 260)], fill=40)   # wing
    pd.polygon([(cx - 60, cy), (cx + 40, cy), (cx - 20, cy + 260), (cx - 90, cy + 260)], fill=40)
    pd.polygon([(cx + 280, cy), (cx + 330, cy), (cx + 340, cy - 120), (cx + 300, cy - 120)], fill=40)  # tail
    ph = ph.filter(ImageFilter.GaussianBlur(3))
    import numpy as np
    a = np.asarray(ph).astype(np.float32)
    a += np.random.default_rng(1).normal(0, 22, a.shape)
    ph = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB')
    im.paste(ph, (px0, py0))
    d.rectangle((px0, py0, px1, py1), outline=(20, 20, 20), width=4)
    d.text((px0, py1 + 14), 'Flight 513 photographed moments before landing.', font=ImageFont.truetype(F, 30), fill=(40, 40, 40))
    # body columns: grey text lines
    cols = 3; cw = (w - 120 - 40 * (cols - 1)) / cols
    ty0 = py1 + 70
    rng = random.Random(3)
    for ci in range(cols):
        x0 = 60 + ci * (cw + 40)
        yy = ty0
        while yy < h - 50:
            L = cw * (0.6 + 0.4 * rng.random()) if rng.random() < 0.15 else cw
            d.rectangle((x0, yy, x0 + L, yy + 9), fill=(95, 92, 88)); yy += 22
    im.save(path)
    return path

def uv_plane(name, w, h, loc, m, rot=(0, 0, 0)):
    """Rectangle with UVs (0..1) so an image texture maps onto it."""
    bm = bmesh.new(); bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    for v in bm.verts: v.co.x *= w; v.co.y *= h
    o = mesh_obj(name, bm, m)
    o.location = loc; o.rotation_euler = rot
    return o

def newsstand(name='stand', tex=None):
    """Kiosk front with a rack; the tabloid (front page facing -Y) sits in the rack. Returns (objs, paper)."""
    wood = lib.wood_mat('kiosk_wood', (0.18, 0.2, 0.12), scale=5)
    green = mat('kiosk_green', (0.06, 0.2, 0.12), 0.6)
    out = []
    out.append(box_mm(name + '_counter', (-1.4, -0.3, 0), (1.4, 0.5, 1.0), green, bevel=0.01))
    out.append(box_mm(name + '_back', (-1.5, 0.5, 0), (1.5, 0.65, 2.6), green))
    out.append(box_mm(name + '_awning', (-1.6, -0.6, 2.6), (1.6, 0.65, 2.7), mat('awning', (0.6, 0.08, 0.06), 0.7)))
    out.append(box_mm(name + '_rack', (-1.3, 0.3, 1.0), (1.3, 0.5, 2.3), wood))
    m = bpy.data.materials.new('newspaper'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(tex, check_existing=True)
    nt.links.new(ti.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    # the paper: 0.6 x 0.85, leaning on the rack, front facing -Y
    # papers stand on the counter top and lean back against the rack face (resting on both)
    def lean(nm, x, w, h, mat_):
        yb, yr, zt = 0.10, 0.299, 1.0
        ang = math.asin((yr - yb) / h)
        ctr = (x, yb + (yr - yb) / 2, zt + 0.0015 + h * math.cos(ang) / 2)
        return uv_plane(nm, w, h, ctr, mat_, rot=(math.pi / 2 - ang, 0, 0))
    paper = lean(name + '_paper', 0.0, 0.6, 0.85, m)
    out.append(lib.light(name + '_light', 'AREA', (0.0, -1.4, 2.6), 120, col=(1.0, 0.95, 0.88), size=1.5))
    out[-1].rotation_euler = (math.radians(35), 0, 0)
    # other papers in the rack (plain)
    for i, x in enumerate((-0.95, 0.95)):
        out.append(lean(f'{name}_paper_o{i}', x, 0.55, 0.8, mat('paper_o', (0.8, 0.78, 0.72), 0.85)))
    out.append(paper)
    return out, paper

"""Sets of the Adar Short: a bright 'calendar land' (floor, sky), the race track and "13" finish banner, month
blocks, giant standing calendar pages with day squares, bassinets, age tubes, and a small shul interior."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix
import kit, lib
from lib import mat, box, box_mm, cyl, sphere

FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
GOLD = (0.95, 0.62, 0.12)
BLUE_MARK = (0.02, 0.12, 0.75)
ORANGE_MARK = (0.95, 0.28, 0.01)

def text(name, body, size, loc, m, rot=(math.pi / 2, 0, 0), extrude=0.012, align='CENTER'):
    o = lib.text_obj(name, body, size, loc, m, rot=rot, font=FONT, align=align, extrude=extrude)
    return o

def parent(o, p):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy(); o.parent = p; o.matrix_world = mw

def emis_mat(name, col, base=None, strength=0.0):
    m = mat(name, base or col, 0.5, emit=col, estr=strength)
    return m

def hide_at(o, f):
    """Hide an object from frame f on, without touching its visibility before f."""
    o.hide_render = True; o.hide_viewport = True
    o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    for fc in lib.all_fcurves(o.animation_data.action):
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    o.hide_render = False; o.hide_viewport = False
    if len([k for fc in lib.all_fcurves(o.animation_data.action) if fc.data_path == 'hide_render' for k in fc.keyframe_points]) == 1:
        o.keyframe_insert('hide_render', frame=0); o.keyframe_insert('hide_viewport', frame=0)
        for fc in lib.all_fcurves(o.animation_data.action):
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

# ------------------------------------------------------------------ world
def calendar_land(light=1.0, sun_rot=25.0):
    """Bright open space: warm cream floor with faint large tiles, soft blue sky, warm sun."""
    w, sun = kit.sun_sky(elev=48, rot=sun_rot, strength=0.11 * light, sun_energy=3.6 * light, warm=(1.0, 0.93, 0.8))
    m = bpy.data.materials.new('floor_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 0.5
    br.inputs['Color1'].default_value = (0.8, 0.66, 0.46, 1); br.inputs['Color2'].default_value = (0.74, 0.6, 0.41, 1)
    br.inputs['Mortar'].default_value = (0.6, 0.48, 0.34, 1); br.inputs['Mortar Size'].default_value = 0.008
    br.offset = 0.0; br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    fl = lib.plane('floor', 400, 400, (0, 0, 0), m)
    grade()
    return fl, sun

def grade(exposure=-0.12, look='AgX - Punchy'):
    s = bpy.context.scene
    s.view_settings.exposure = exposure
    try: s.view_settings.look = look
    except Exception: pass

def track(y0=-40.0, y1=4.0, lanes=(-0.65, 0.65)):
    """Two running lanes (white lines) toward the finish at y=0, a checkered finish line on the floor."""
    wm = mat('lane_white', (0.95, 0.95, 0.93), 0.5)
    objs = []
    for x in (-1.3, 0.0, 1.3):
        objs.append(lib.plane(f'lane_{x}', 0.06, y1 - y0, (x, (y0 + y1) / 2, 0.0015), wm))
    rm = mat('track_red', (0.62, 0.2, 0.13), 0.75)
    objs.append(lib.plane('track', 2.6, y1 - y0, (0, (y0 + y1) / 2, 0.001), rm))
    bk = mat('chk_black', (0.03, 0.03, 0.03), 0.5)
    n = 13; w = 2.6 / n
    for i in range(n):
        for j in range(2):
            m_ = bk if (i + j) % 2 == 0 else wm
            objs.append(lib.plane(f'chk_{i}_{j}', w, w, (-1.3 + w * (i + 0.5), w * (j + 0.5) - w, 0.002), m_))
    return objs

def finish_banner(y=0.0, x0=-1.75, x1=1.75):
    """Two posts standing on round bases and a banner "13" across the top (attached to both posts)."""
    pm = mat('post', (0.92, 0.92, 0.9), 0.35)
    objs = []
    for x in (x0, x1):
        objs.append(cyl(f'post_base_{x}', 0.22, 0.06, (x, y, 0), pm, seg=32))
        objs.append(cyl(f'post_{x}', 0.06, 3.3, (x, y, 0.06), pm))
    bm_ = mat('banner', (0.92, 0.12, 0.12), 0.6)
    ban = box('banner', (x1 - x0 + 0.12, 0.06, 0.9), ((x0 + x1) / 2, y, 2.85), bm_, bevel=0.01)
    objs.append(ban)
    wm = mat('banner_text', (1, 1, 1), 0.4)
    objs.append(text('banner_13', '13', 0.8, ((x0 + x1) / 2, y - 0.031, 2.85), wm, extrude=0.01))
    for sg in (-1, 1):
        objs.append(text(f'banner_fin{sg}', 'FINISH', 0.17, ((x0 + x1) / 2 + sg * 1.05, y - 0.031, 2.85), wm, extrude=0.008))
    return objs

# ------------------------------------------------------------------ month blocks
class Block:
    def __init__(self, name, label, col, tcol, loc, size=(1.3, 1.0, 1.5), labels=None, metal=0.0):
        self.root = lib.empty(name + '_ROOT', (0, 0, 0))
        m = mat(name + '_m', col, 0.3 if metal else 0.55, metal=metal)
        self.box = box(name + '_box', size, (0, 0, size[2] / 2), m, bevel=0.05)
        parent(self.box, self.root)
        tm = mat(name + '_tm', tcol, 0.4)
        self.labels = {}
        for key, txt in (labels or {label: label}).items():
            t = text(f'{name}_t_{key}', txt, 0.3 if len(txt) < 6 else 0.26, (0, -size[1] / 2 - 0.006, size[2] * 0.56), tm, extrude=0.006)
            parent(t, self.root); self.labels[key] = t
        self.size = size; self.name = name
        self.objs = [self.box] + list(self.labels.values())
        self.root.location = loc

def month_blocks():
    """SHEVAT - ADAR - NISAN; plus ADAR I (gold) that drops in. Returns dict of Blocks."""
    B = {}
    B['SHEVAT'] = Block('blk_shevat', 'SHEVAT', (0.12, 0.42, 0.5), (1, 1, 1), (-1.5, 12, 0))
    B['ADAR'] = Block('blk_adar', 'ADAR', (0.96, 0.96, 0.95), (0.08, 0.1, 0.25), (0, 12, 0), labels={'ADAR': 'ADAR', 'ADAR2': 'ADAR II'})
    B['NISAN'] = Block('blk_nisan', 'NISAN', (0.2, 0.55, 0.25), (1, 1, 1), (1.5, 12, 0))
    B['ADAR1'] = Block('blk_adar1', 'ADAR I', GOLD, (0.25, 0.12, 0.0), (-0.75, 12, 6.0), metal=0.6)
    return B

def sign(name, txt, loc, w=1.3, h=0.36, col=(0.08, 0.1, 0.22), tcol=(1, 0.85, 0.3), yaw=0.0):
    """A small sign board on two little legs, standing on the floor in front of something."""
    root = lib.empty(name + '_ROOT', (0, 0, 0))
    m = mat(name + '_m', col, 0.5)
    leg = mat(name + '_leg', (0.2, 0.2, 0.22), 0.4, metal=0.5)
    objs = []
    for sg in (-1, 1):
        o = cyl(f'{name}_leg{sg}', 0.02, 0.32, (sg * w * 0.35, 0, 0), leg, seg=10); parent(o, root); objs.append(o)
    bd = box(name + '_bd', (w, 0.04, h), (0, 0, 0.32 + h / 2), m, bevel=0.01); parent(bd, root); objs.append(bd)
    t = text(name + '_t', txt, 0.16, (0, -0.021, 0.32 + h / 2), mat(name + '_tm', tcol, 0.4), extrude=0.004); parent(t, root); objs.append(t)
    root.location = loc; root.rotation_euler = (0, 0, yaw)
    return root, objs

# ------------------------------------------------------------------ giant calendar pages
class Page:
    """A giant calendar page standing on the floor (two feet + back struts). Root at the floor under the board
    centre; the board faces -y. Days are squares on the board face; mark(day, col, f) lights one up."""
    CELL = 0.36; PITCH = 0.40
    def __init__(self, name, title, ndays, start_col, loc, hdr_col, title_col, board_col=(0.97, 0.96, 0.93)):
        self.name = name
        self.root = lib.empty(name + '_ROOT', (0, 0, 0))
        W = 7 * self.PITCH + 0.24; z0 = 0.32
        rows = math.ceil((ndays + start_col) / 7)
        H = 0.62 + 0.24 + rows * self.PITCH + 0.12
        self.W, self.H, self.z0 = W, H, z0
        D = 0.1
        bm_ = mat(name + '_board', board_col, 0.6)
        board = box(name + '_board', (W, D, H), (0, 0, z0 + H / 2), bm_, bevel=0.02)
        hm = mat(name + '_hdr', hdr_col, 0.35, metal=0.5 if hdr_col == GOLD else 0.0)
        hdr = box(name + '_hdr', (W - 0.08, 0.03, 0.56), (0, -D / 2 - 0.015, z0 + H - 0.34), hm, bevel=0.008)
        self.hdr_mat = hm
        tt = text(name + '_title', title, 0.36, (0, -D / 2 - 0.031, z0 + H - 0.34), mat(name + '_titlem', title_col, 0.35), extrude=0.01)
        objs = [board, hdr, tt]
        self.title_obj = tt
        fm = mat(name + '_feet', (0.25, 0.25, 0.28), 0.4, metal=0.4)
        for sg in (-1, 1):
            objs.append(box(f'{name}_foot{sg}', (0.16, 0.9, 0.1), (sg * (W / 2 - 0.3), 0.15, 0.05), fm, bevel=0.01))
            objs.append(box(f'{name}_leg{sg}', (0.12, 0.08, z0 + 0.3), (sg * (W / 2 - 0.3), 0.0, (z0 + 0.3) / 2 + 0.0), fm))
            # back strut from the foot up to the board back
            st = box(f'{name}_strut{sg}', (0.08, 0.06, 1.6), (sg * (W / 2 - 0.3), D / 2 + 0.3, 0.75), fm)
            st.rotation_euler = (math.atan2(0.55, 1.5), 0, 0); objs.append(st)
        wd = mat(name + '_wd', (0.35, 0.35, 0.4), 0.5)
        for i, d in enumerate(('S', 'M', 'T', 'W', 'T', 'F', 'S')):
            objs.append(text(f'{name}_wd{i}', d, 0.14, (-W / 2 + 0.12 + self.PITCH * (i + 0.5), -D / 2 - 0.004, z0 + H - 0.62 - 0.12), wd, extrude=0.003))
        self.cells = {}
        nm = mat(name + '_num', (0.12, 0.13, 0.18), 0.5)
        for d in range(1, ndays + 1):
            k = d - 1 + start_col; r, c = k // 7, k % 7
            cx = -W / 2 + 0.12 + self.PITCH * (c + 0.5); cz = z0 + H - 0.62 - 0.24 - self.PITCH * (r + 0.5)
            cm = mat(f'{name}_cell{d}', (0.9, 0.9, 0.88), 0.6)
            sq = box(f'{name}_cell{d}', (self.CELL, 0.02, self.CELL), (cx, -D / 2 - 0.01, cz), cm, bevel=0.006)
            nt = text(f'{name}_n{d}', str(d), 0.15, (cx - self.CELL / 2 + 0.07, -D / 2 - 0.021, cz + self.CELL / 2 - 0.09), nm, extrude=0.003, align='LEFT')
            nt.data.align_x = 'LEFT'
            objs += [sq, nt]
            self.cells[d] = (sq, cm, nt, Vector((cx, -D / 2 - 0.02, cz)))
        for o in objs: parent(o, self.root)
        self.objs = objs
        self.D = D
        self.root.location = loc

    def cell_world(self, d):
        bpy.context.view_layer.update()
        return self.root.matrix_world @ self.cells[d][3]

    def mark(self, d, col, f, label=None, pop=6):
        """Light day d up in `col` from frame f (colour + glow + the square pops forward a little); optional
        label text under the number ('BOY 1')."""
        sq, cm, nt, c = self.cells[d]
        b = cm.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.9, 0.9, 0.88, 1); b.inputs['Base Color'].keyframe_insert('default_value', frame=f - 1)
        b.inputs['Emission Strength'].default_value = 0.0; b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f - 1)
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Color'].keyframe_insert('default_value', frame=f - 1)
        b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Base Color'].keyframe_insert('default_value', frame=f)
        b.inputs['Emission Strength'].default_value = 0.35; b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        for fr, s in ((f - 1, 1.0), (f + 2, 1.28), (f + pop, 1.0)):
            sq.scale = (s, 1, s); sq.keyframe_insert('scale', frame=fr)
        nt.data.materials[0] = nt.data.materials[0]
        wm = mat(f'{self.name}_nw{d}', (1, 1, 1), 0.4)
        n2 = text(f'{self.name}_n{d}_w', nt.data.body, 0.15, nt.location.copy(), wm, extrude=0.003, align='LEFT')
        n2.location = nt.location; n2.location.y -= 0.0005; n2.parent = self.root
        kit.keyed_visibility(n2, [(f, 5000)]); hide_at(nt, f)
        out = [n2]
        if label:
            lt = text(f'{self.name}_lab{d}', label, 0.075, (c.x, c.y - 0.0115, c.z - 0.07), wm, extrude=0.002)
            lt.parent = self.root; kit.keyed_visibility(lt, [(f, 5000)]); out.append(lt)
        self.objs += out
        return out

# ------------------------------------------------------------------ bassinet
class Bassinet:
    """Oval wicker basket on four wooden legs, white mattress; root on the floor. top_z: mattress surface."""
    def __init__(self, name, loc, yaw=0.0, trim=(0.9, 0.9, 0.9), L=0.72, Wd=0.44):
        self.root = lib.empty(name + '_ROOT', (0, 0, 0))
        wood = lib.wood_mat(name + '_wood', (0.55, 0.38, 0.22), scale=10.0, rough=0.5)
        wick = bpy.data.materials.new(name + '_wicker'); wick.use_nodes = True
        nt = wick.node_tree; b = nt.nodes['Principled BSDF']
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 40; wv.inputs['Distortion'].default_value = 2
        cr = nt.nodes.new('ShaderNodeMix'); cr.data_type = 'RGBA'; cr.inputs[6].default_value = (0.62, 0.45, 0.25, 1); cr.inputs[7].default_value = (0.82, 0.66, 0.42, 1)
        nt.links.new(wv.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[2], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5
        nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = 0.8
        leg_h = 0.55; bh = 0.2; base_z = leg_h
        objs = []
        # basket: oval open cylinder (wall) + bottom
        bm = bmesh.new()
        n = 48; rings = []
        for j, z in enumerate((0.0, bh)):
            sc = 1.0 + 0.08 * j
            rings.append([bm.verts.new((L / 2 * sc * math.cos(2 * math.pi * i / n), Wd / 2 * sc * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
        for i in range(n):
            i2 = (i + 1) % n; bm.faces.new((rings[0][i], rings[0][i2], rings[1][i2], rings[1][i]))
        bm.faces.new(rings[0])
        bk = lib.mesh_obj(name + '_basket', bm, wick, smooth=True); bk.location = (0, 0, base_z)
        sol = bk.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.025; sol.offset = 1.0
        objs.append(bk)
        # rim roll
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.022, major_segments=64, minor_segments=10, location=(0, 0, base_z + bh))
        rim = bpy.context.active_object; rim.name = name + '_rim'; rim.scale = (L / 2 * 1.08 + 0.012, Wd / 2 * 1.08 + 0.012, 1)
        rim.data.materials.append(mat(name + '_trim', trim, 0.7)); objs.append(rim)
        # mattress (inside the basket, resting on its bottom)
        mt = cyl(name + '_mattress', 1.0, 0.07, (0, 0, base_z + 0.001), mat(name + '_mat', (0.97, 0.97, 0.95), 0.8), seg=48)
        mt.scale = (L / 2 - 0.012, Wd / 2 - 0.012, 1)
        bv = mt.modifiers.new('bev', 'BEVEL'); bv.width = 0.02; bv.segments = 3
        objs.append(mt)
        # legs: from the floor up to the basket bottom (they touch it)
        for sx in (-1, 1):
            for sy in (-1, 1):
                objs.append(cyl(f'{name}_leg{sx}{sy}', 0.022, leg_h + 0.01, (sx * L * 0.33, sy * Wd * 0.3, 0), wood, seg=12))
        objs.append(box(name + '_stretch', (L * 0.66, 0.03, 0.03), (0, 0, 0.18), wood))
        for o in objs: parent(o, self.root)
        self.root.location = loc; self.root.rotation_euler = (0, 0, yaw)
        self.objs = objs
        self.top_z = base_z + 0.001 + 0.07
        self.L, self.Wd = L, Wd

    def lay(self, baby):
        """Place the baby on the mattress (along the basket, head toward the +x end of the basket)."""
        bpy.context.view_layer.update()
        baby.root.parent = self.root
        baby.root.matrix_parent_inverse = Matrix.Identity(4)
        baby.root.location = (0.04, 0, self.top_z - baby.z_bottom + 0.001)
        baby.root.rotation_euler = (0, 0, -math.pi / 2)     # baby's head (+y local) toward the basket's +x end
        bpy.context.view_layer.update()

# ------------------------------------------------------------------ age tubes (J1)
class Tube:
    def __init__(self, name, col, loc, label):
        self.root = lib.empty(name + '_ROOT', (0, 0, 0))
        objs = []
        base = cyl(name + '_base', 0.42, 0.22, (0, 0, 0), mat(name + '_basem', (0.15, 0.16, 0.2), 0.3, metal=0.5), seg=40); objs.append(base)
        H = 3.0; self.H = H; self.z0 = 0.22
        glass = cyl(name + '_glass', 0.3, H, (0, 0, 0.22), mat(name + '_gl', (0.9, 0.95, 1.0), 0.03, alpha=0.18, spec=0.9), seg=48); objs.append(glass)
        cap = cyl(name + '_cap', 0.33, 0.08, (0, 0, 0.22 + H), mat(name + '_capm', (0.15, 0.16, 0.2), 0.3, metal=0.5), seg=40); objs.append(cap)
        self.fill = cyl(name + '_fill', 0.27, 1.0, (0, 0, 0.23), mat(name + '_fillm', col, 0.35, emit=col, estr=0.6), seg=40)
        self.fill.scale = (1, 1, 0.001); objs.append(self.fill)
        tm = mat(name + '_tick', (1, 1, 1), 0.4)
        for k in range(0, 14):
            z = 0.23 + (H - 0.02) * k / 13
            if k % 1 == 0:
                tk = box(f'{name}_tk{k}', (0.12 if k % 13 else 0.2, 0.006, 0.014), (-0.18, -0.296, z), tm); objs.append(tk)
        lab = text(name + '_lab', label, 0.17, (0, -0.421, 0.11), mat(name + '_labm', col, 0.4), extrude=0.004); objs.append(lab)
        thirteen = text(name + '_13', '13', 0.3, (0.0, -0.331, 0.22 + H + 0.04 + 0.2), mat(name + '_13m', GOLD, 0.3, metal=0.6), extrude=0.03)
        # the "13" sits on the cap (its bottom touches the cap)
        thirteen.location.z = 0.22 + H + 0.08 + 0.105; thirteen.location.y = 0.0
        objs.append(thirteen)
        for o in objs: parent(o, self.root)
        self.objs = objs
        self.root.location = loc

    def key_level(self, frames_vals):
        for f, v in frames_vals:
            self.fill.scale = (1, 1, max(0.001, v * (self.H - 0.04))); self.fill.keyframe_insert('scale', frame=f)

# ------------------------------------------------------------------ the shul
def shul():
    """Small warm shul: wooden floor, cream walls, tall arched windows (sunlight through them), wooden benches,
    a raised bimah with a rail and a reading table, the aron kodesh with a curtain on the east wall.
    Coordinates: room x in [-5, 5], y in [-7, 7], aron at +y wall; bimah centre (0, 1.2)."""
    objs = []
    floor = lib.plane('shul_floor', 10, 14, (0, 0, 0), lib.wood_mat('shul_floor_m', (0.42, 0.26, 0.14), scale=3.0, rough=0.45, planks=True))
    objs.append(floor)
    wall = mat('shul_wall', (0.93, 0.88, 0.78), 0.8)
    H = 6.0
    objs.append(box_mm('shul_wall_e', (-5, 7, 0), (5, 7.2, H), wall))
    objs.append(box_mm('shul_wall_w', (-5, -7.2, 0), (5, -7, H), wall))
    # side walls with window openings: built as segments
    glass = mat('shul_glass', (1.0, 0.95, 0.82), 0.1, emit=(1.0, 0.9, 0.7), estr=3.0)
    fr = lib.wood_mat('shul_frame', (0.36, 0.22, 0.12), scale=8, rough=0.45)
    for sx in (-1, 1):
        x0, x1 = (-5.2, -5.0) if sx < 0 else (5.0, 5.2)
        ys = [-6, -3, 0, 3, 6]
        # wall below/above windows + piers
        objs.append(box_mm(f'shul_wall_{sx}_low', (x0, -7, 0), (x1, 7, 1.4), wall))
        objs.append(box_mm(f'shul_wall_{sx}_high', (x0, -7, 4.6), (x1, 7, H), wall))
        prev = -7
        for y in ys:
            objs.append(box_mm(f'shul_pier_{sx}_{y}', (x0, prev, 1.4), (x1, y - 0.6, 4.6), wall)); prev = y + 0.6
            objs.append(box_mm(f'shul_win_{sx}_{y}', (x0 + 0.08, y - 0.6, 1.4), (x1 - 0.08, y + 0.6, 4.6), glass))
            for dy in (-0.62, 0.62):
                objs.append(box_mm(f'shul_wf_{sx}_{y}_{dy}', (x0 - 0.03, y + dy - 0.03, 1.4), (x1 + 0.03, y + dy + 0.03, 4.6), fr))
            objs.append(box_mm(f'shul_wsill_{sx}_{y}', (x0 - 0.05, y - 0.65, 1.36), (x1 + 0.05, y + 0.65, 1.42), fr))
            objs.append(box_mm(f'shul_wmull_{sx}_{y}', (x0 - 0.02, y - 0.6, 2.98), (x1 + 0.02, y + 0.6, 3.02), fr))
        objs.append(box_mm(f'shul_pier_{sx}_end', (x0, prev, 1.4), (x1, 7, 4.6), wall))
    objs.append(box_mm('shul_ceiling', (-5.2, -7.2, H), (5.2, 7.2, H + 0.2), mat('shul_ceil', (0.95, 0.92, 0.85), 0.8)))
    # aron kodesh on the east wall (+y): wooden cabinet, curtain (parochet) with gold border, tablets on top
    ar_w, ar_h, ar_d = 2.4, 3.0, 0.6
    dais = box_mm('aron_dais', (-1.8, 6.1, 0), (1.8, 7.0, 0.3), lib.wood_mat('aron_dais_m', (0.35, 0.2, 0.1), scale=5)); objs.append(dais)
    cab = box_mm('aron_cab', (-ar_w / 2, 7 - ar_d, 0.3), (ar_w / 2, 7.0, 0.3 + ar_h), lib.wood_mat('aron_m', (0.3, 0.16, 0.07), scale=6, rough=0.4)); objs.append(cab)
    cur = box_mm('parochet', (-0.85, 7 - ar_d - 0.03, 0.55), (0.85, 7 - ar_d, 0.3 + ar_h - 0.25), kit.fabric('parochet_m', (0.32, 0.03, 0.06), rough=0.7, sheen=0.5, noise=0.06, scale=120))
    tx = bpy.data.textures.new('parochet_folds', 'WOOD'); tx.noise_scale = 0.12
    sub = cur.modifiers.new('sub', 'SUBSURF'); sub.levels = 3; sub.subdivision_type = 'SIMPLE'
    objs.append(cur)
    gm = mat('gold_trim', GOLD, 0.25, metal=0.9)
    objs.append(box_mm('parochet_border_t', (-0.85, 7 - ar_d - 0.045, 0.3 + ar_h - 0.45), (0.85, 7 - ar_d - 0.03, 0.3 + ar_h - 0.38), gm))
    objs.append(box_mm('parochet_border_b', (-0.85, 7 - ar_d - 0.045, 0.75), (0.85, 7 - ar_d - 0.03, 0.82), gm))
    # crown-like crest and the two tablets on top of the cabinet
    for sg in (-1, 1):
        t = box(f'tablet_{sg}', (0.34, 0.08, 0.5), (sg * 0.19, 7 - 0.3, 0.3 + ar_h + 0.25), mat('tablet_m', (0.92, 0.9, 0.85), 0.4), bevel=0.04)
        objs.append(t)
    # ner tamid: lamp hanging on a chain from the ceiling in front of the aron
    objs.append(cyl('ner_chain', 0.006, H - 3.9, (0, 5.9, 3.9), mat('chain', (0.6, 0.45, 0.2), 0.3, metal=0.9), seg=8))
    objs.append(sphere('ner_lamp', 0.09, (0, 5.9, 3.85), mat('ner_m', (1.0, 0.3, 0.1), 0.3, emit=(1.0, 0.25, 0.05), estr=6.0)))
    # bimah: raised platform with a rail and a reading table with a velvet cover
    bw, bd_, bh = 2.6, 2.0, 0.42
    bx, by = 0.0, 1.2
    wood = lib.wood_mat('bimah_m', (0.4, 0.22, 0.1), scale=5, rough=0.4)
    objs.append(box_mm('bimah', (bx - bw / 2, by - bd_ / 2, 0), (bx + bw / 2, by + bd_ / 2, bh), wood))
    objs.append(box_mm('bimah_step', (bx - 0.5, by - bd_ / 2 - 0.35, 0), (bx + 0.5, by - bd_ / 2, bh / 2), wood))
    # rail posts + top rail around three sides (open toward the step at -y)
    for (xa, ya, xb, yb) in ((bx - bw / 2, by - bd_ / 2, bx - bw / 2, by + bd_ / 2), (bx + bw / 2, by - bd_ / 2, bx + bw / 2, by + bd_ / 2),
                             (bx - bw / 2, by + bd_ / 2, bx + bw / 2, by + bd_ / 2)):
        n = 6
        for k in range(n + 1):
            x = xa + (xb - xa) * k / n; y = ya + (yb - ya) * k / n
            x -= 0.04 * (1 if x > bx else -1) if xa == xb else 0; y -= 0.04 if ya == yb else 0
            objs.append(cyl(f'rail_p_{x:.2f}_{y:.2f}', 0.025, 0.75, (x, y, bh), wood, seg=10))
        if xa == xb:
            xx = xa - 0.04 * (1 if xa > bx else -1)
            objs.append(box_mm(f'rail_{xa}', (xx - 0.04, ya, bh + 0.75), (xx + 0.04, yb, bh + 0.82), wood))
        else:
            objs.append(box_mm(f'rail_{ya}', (xa, ya - 0.08, bh + 0.75), (xb, ya, bh + 0.82), wood))
    # reading table (the shtender): legs + slanted top with velvet cover
    tz = bh + 1.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(box_mm(f'tbl_leg{sx}{sy}', (bx + sx * 0.55 - 0.03, by + 0.35 + sy * 0.25 - 0.03, bh), (bx + sx * 0.55 + 0.03, by + 0.35 + sy * 0.25 + 0.03, tz), wood))
    top = box('tbl_top', (1.3, 0.7, 0.05), (bx, by + 0.35, tz + 0.04), kit.fabric('tbl_cover', (0.05, 0.08, 0.3), rough=0.7, sheen=0.6, noise=0.05, scale=140))
    top.rotation_euler = (math.radians(-12), 0, 0); objs.append(top)
    objs.append(box('tbl_trim', (1.32, 0.02, 0.06), (bx, by + 0.35 - 0.35 * math.cos(math.radians(12)), tz + 0.04 - 0.35 * math.sin(math.radians(12)) + 0.0), gm))
    # benches: rows facing the aron (+y), left and right of the aisle
    bench_m = lib.wood_mat('bench_m', (0.38, 0.21, 0.1), scale=6, rough=0.42)
    seats = []
    for side in (-1, 1):
        for r, y in enumerate((-1.2, -2.4, -3.6, -4.8)):
            x0b, x1b = (0.8, 4.4) if side > 0 else (-4.4, -0.8)
            objs.append(box_mm(f'bench_seat_{side}_{r}', (x0b, y - 0.22, 0.42), (x1b, y + 0.22, 0.47), bench_m))
            objs.append(box_mm(f'bench_back_{side}_{r}', (x0b, y - 0.26, 0.47), (x1b, y - 0.22, 0.95), bench_m))     # back on the -y side (they face +y)
            for xx in (x0b + 0.05, (x0b + x1b) / 2, x1b - 0.05):
                objs.append(box_mm(f'bench_leg_{side}_{r}_{xx:.2f}', (xx - 0.03, y - 0.2, 0), (xx + 0.03, y + 0.2, 0.42), bench_m))
            seats.append((side, r, Vector(((x0b + x1b) / 2, y, 0.47))))
    # chandeliers on rods from the ceiling
    for y in (-3.0, 2.5):
        objs.append(cyl(f'ch_rod_{y}', 0.012, 1.6, (0, y, H - 1.6), gm, seg=8))
        objs.append(cyl(f'ch_ring_{y}', 0.5, 0.05, (0, y, H - 1.65), gm, seg=32))
        for k in range(8):
            a = 2 * math.pi * k / 8
            objs.append(sphere(f'ch_bulb_{y}_{k}', 0.05, (0.5 * math.cos(a), y + 0.5 * math.sin(a), H - 1.55), mat('bulb', (1, 0.9, 0.7), 0.2, emit=(1, 0.85, 0.6), estr=12)))
        lib.light(f'ch_light_{y}', 'POINT', (0, y, H - 1.8), 250, col=(1.0, 0.85, 0.65), size=0.6)
    # warm daylight through the windows
    for sx in (-1, 1):
        for y in (-3, 0, 3):
            L = lib.light(f'win_l_{sx}_{y}', 'AREA', (sx * 4.9, y, 3.0), 260, col=(1.0, 0.9, 0.72), size=1.2)
            L.rotation_euler = lib.look_rot(L.location, Vector((0, y, 0.8)))
    return dict(objs=objs, seats=seats, bimah=Vector((bx, by, bh)), table_top=tz, aron=Vector((0, 7 - ar_d, 0.3)))

# ------------------------------------------------------------------ props
def siddur(name, col=(0.06, 0.08, 0.25)):
    """Open prayer book: two covers + page blocks, open at about 160 degrees. Origin: spine centre;
    local x across the spread, y up the page, z out of the pages (toward the reader)."""
    cm = mat(name + '_cover', col, 0.5)
    pm = mat(name + '_pages', (0.96, 0.94, 0.88), 0.7)
    root = lib.empty(name + '_ROOT')
    objs = []
    W, H, T = 0.105, 0.17, 0.006
    for sg in (-1, 1):
        half = lib.empty(f'{name}_half{sg}'); half.parent = root
        half.rotation_euler = (0, sg * math.radians(-10), 0)
        cv = box(f'{name}_cov{sg}', (W, H, 0.004), (sg * W / 2, 0, -0.002), cm); cv.parent = half
        pg = box(f'{name}_pg{sg}', (W - 0.006, H - 0.008, T), (sg * (W / 2), 0, T / 2), pm); pg.parent = half
        # print lines
        lm = mat(name + '_ink', (0.15, 0.15, 0.15), 0.6)
        for k in range(9):
            ln = box(f'{name}_ln{sg}_{k}', (W * 0.7, 0.004, 0.0006), (sg * W / 2, H / 2 - 0.025 - k * 0.014, T + 0.0003), lm); ln.parent = half
            objs.append(ln)
        objs += [half, cv, pg]
    return root, objs, (W, H, T)

def tallit(actor, name):
    """A tallit draped over the shoulders, hugging the body: a band over the shoulders and upper back and two
    panels hanging down the front to the waist (white wool, black stripes near the ends, tzitzit at the
    corners). Every vertex is placed against the posed body (marched in until it is 1.2 cm from the body), so it
    follows the chest and shoulders across its width. Build it on an arms-down reference pose; it is attached to
    the chest bone (the upper body moves rigidly in the shul)."""
    actor.sync(bpy.context.scene.frame_current); bpy.context.view_layer.update()
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    V, P = [], []
    for o_ in actor.meshes:
        if not any(k in o_.name for k in ('Outfit_Top', 'Body', 'Head')): continue
        oe = o_.evaluated_get(dg); me_ = oe.to_mesh(); base = len(V)
        V += [o_.matrix_world @ v.co for v in me_.vertices]
        P += [[base + i for i in p.vertices] for p in me_.polygons]
        oe.to_mesh_clear()
    bvh = BVHTree.FromPolygons(V, P)
    W = actor.root.matrix_world
    fw = (W.to_3x3() @ actor.face_dir()).normalized(); fw.z = 0; fw.normalize()
    side = Vector((-fw.y, fw.x, 0))           # actor's left
    up = Vector((0, 0, 1))
    neck = W @ actor.P('neck'); hips = W @ actor.P('hips')
    shL = W @ actor.P('Larm'); shR = W @ actor.P('Rarm')
    GAP = 0.012
    width = 0.19; NU = 6
    # torso front at height z (only points near the centre line, so the hanging arms do not count)
    def front_at(z, off):
        best = None
        for v in V:
            if abs(v.z - z) < 0.015 and abs((v - neck).dot(side) - off) < 0.03:
                d = (v - neck).dot(fw)
                if best is None or d > best: best = d
        return best if best is not None else 0.12
    rows = []
    shw = abs((shL - neck).dot(side))
    # left panel (top -> bottom reversed later), right panel; centre line of each panel at side offset cx
    def panel(sg):
        cx = sg * (0.5 * shw)
        out = []
        top_z = neck.z - 0.01; bot_z = hips.z + 0.02
        for k in range(16):
            t = k / 15
            z = bot_z + (top_z - bot_z) * t
            fd = front_at(z, cx) + 0.04
            out.append([neck + side * (cx + (j / (NU - 1) - 0.5) * width) + fw * fd + up * (z - neck.z) for j in range(NU)])
        return out
    pL = panel(1); pR = panel(-1)
    band = []
    for k in range(0, 13):
        a = math.pi * k / 12
        rad = side * math.cos(a) - fw * math.sin(a) * 0.9
        row = [neck + rad * (0.075 + 0.03 * abs(math.cos(a)) + (j / (NU - 1)) * width * 0.85) + up * (0.07 - 0.03 * (j / (NU - 1))) for j in range(NU)]
        band.append(row)
    # panels' rows run inner (toward centre) -> outer like the band (inner = near the neck)
    pL = [r if abs((r[0] - neck).dot(side)) < abs((r[-1] - neck).dot(side)) else list(reversed(r)) for r in pL]
    pR = [r if abs((r[0] - neck).dot(side)) < abs((r[-1] - neck).dot(side)) else list(reversed(r)) for r in pR]
    path = pL + band + list(reversed(pR))       # left panel bottom -> up -> around the back -> right panel bottom
    init = [[p.copy() for p in r] for r in path]
    def project():
        for i in range(len(path)):
            for j in range(NU):
                p = path[i][j]
                loc, n, idx, dist = bvh.find_nearest(p)
                if loc is None: continue
                if n.dot(init[i][j] - loc) < 0: n = -n
                path[i][j] = loc + n * GAP
    project()
    for _ in range(4):
        new = [list(r) for r in path]
        for i in range(len(path)):
            for j in range(NU):
                nb = []
                if i > 0: nb.append(path[i - 1][j])
                if i < len(path) - 1: nb.append(path[i + 1][j])
                if j > 0: nb.append(path[i][j - 1])
                if j < NU - 1: nb.append(path[i][j + 1])
                c = sum(nb, Vector()) / len(nb)
                new[i][j] = path[i][j] * 0.5 + c * 0.5
        path = new
        project()
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in row] for row in path]
    for i in range(len(vr) - 1):
        for j in range(NU - 1):
            try: bm.faces.new((vr[i][j], vr[i][j + 1], vr[i + 1][j + 1], vr[i + 1][j]))
            except ValueError: pass
    bm.normal_update()
    corners = [path[0][0].copy(), path[0][-1].copy(), path[-1][0].copy(), path[-1][-1].copy()]
    nrows = len(path)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.link(o)
    uvl = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uvl.data[li].uv = ((vi % NU) / (NU - 1), (vi // NU) / (nrows - 1))
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.9
    try: b.inputs['Sheen Weight'].default_value = 0.3
    except Exception: pass
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])
    def stripe(v0, v1):
        a1 = nt.nodes.new('ShaderNodeMath'); a1.operation = 'GREATER_THAN'; a1.inputs[1].default_value = v0
        a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'LESS_THAN'; a2.inputs[1].default_value = v1
        nt.links.new(sep.outputs[1], a1.inputs[0]); nt.links.new(sep.outputs[1], a2.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(a1.outputs[0], mm.inputs[0]); nt.links.new(a2.outputs[0], mm.inputs[1])
        return mm
    acc = None
    for v0, v1 in ((0.05, 0.07), (0.08, 0.09), (0.1, 0.12), (0.88, 0.9), (0.91, 0.92), (0.93, 0.95)):
        s_ = stripe(v0, v1)
        if acc is None: acc = s_
        else:
            ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MAXIMUM'; nt.links.new(acc.outputs[0], ad.inputs[0]); nt.links.new(s_.outputs[0], ad.inputs[1]); acc = ad
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (0.95, 0.94, 0.9, 1); mx.inputs[7].default_value = (0.03, 0.03, 0.04, 1)
    nt.links.new(acc.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    o.data.materials.append(m)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 0.0
    for p in me.polygons: p.use_smooth = True
    parts = [o]
    sm = mat(name + '_tz', (0.97, 0.97, 0.95), 0.8)
    for p0 in corners:
        for k in range(4):
            q = p0 + side * 0.003 * (k - 1.5) + Vector((0, 0, -0.005))
            st_ = cyl(f'{name}_tz{len(parts)}', 0.0014, 0.12, q + Vector((0, 0, -0.12)), sm, seg=6)
            parts.append(st_)
    for p_ in parts: kit.attach(actor, p_, 'chest')
    return parts

def candy(name, col):
    """A small wrapped soft candy (twist ends)."""
    m = mat(name + '_m', col, 0.25)
    root = lib.empty(name + '_ROOT')
    c = sphere(name + '_c', 0.018, (0, 0, 0), m, seg=12, scale=(1.6, 1.0, 1.0)); c.parent = root
    for sg in (-1, 1):
        t = cyl(f'{name}_tw{sg}', 0.012, 0.02, (sg * 0.028, 0, 0), m, seg=8, rot=(0, sg * math.pi / 2, 0), r2=0.004); t.parent = root
    return root

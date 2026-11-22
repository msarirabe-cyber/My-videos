"""Bar interior (Barranco Bar) upgraded + brick fireplace on the lounge wall."""
import bpy, bmesh, math, os
from mathutils import Vector
from lib import *
from sets import _prism, _boolean, brick_mats, CH

FP = dict(x=-0.6, wall_y=35.92, floor_z=2.0, ceil_z=3.99, w=1.5, d=0.5, open_w=0.82, open_h=0.74)

def upgrade_materials(objs):
    done = set()
    for o in objs:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            m = s.material
            if not m or m.name in done or not m.use_nodes: continue
            done.add(m.name); nt = m.node_tree
            p = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
            if not p: continue
            p = p[0]
            for n in nt.nodes:
                if n.type == 'TEX_IMAGE': n.interpolation = 'Cubic'
            nm = m.name.lower()
            if "glass" in nm:
                p.inputs["Roughness"].default_value = 0.05; p.inputs["Transmission Weight"].default_value = 0.9
                continue
            if "emit" in nm:
                p.inputs["Emission Strength"].default_value = 4.0; continue
            p.inputs["Roughness"].default_value = 0.6
            # surface micro-detail so the low-poly atlas doesn't look flat
            if not p.inputs["Normal"].links:
                nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 6
                bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
                nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], p.inputs["Normal"])

def blank_menu_board(objs):
    """The chalk menu board has readable text: paint it plain dark slate."""
    slate = mat("Slate", (0.06, 0.08, 0.10), 0.85)
    dg = bpy.context.evaluated_depsgraph_get()
    return slate

def interior_lights(c=None):
    Ls = []
    def pt(loc, e, col=(1.0, 0.72, 0.45), r=0.15):
        bpy.ops.object.light_add(type='POINT', location=loc); L = bpy.context.object
        L.data.energy = e; L.data.color = col; L.data.shadow_soft_size = r; Ls.append(L)
    for y in (15.5, 19.5, 23.5, 27.5):
        pt((0.6, y, 3.3), 260)
    for y in (16, 22, 28): pt((-6.0, y, 3.2), 160)
    pt((-2.5, 33.0, 3.6), 120); pt((1.5, 33.5, 3.6), 90)
    pt((FP["x"], FP["wall_y"] - 2.2, 3.4), 60, (1.0, 0.65, 0.4))
    return Ls

def build_fireplace(c=None, fp=None):
    FPx = dict(FP); FPx.update(fp or {})
    x, wy, fz, cz, w, d = FPx["x"], FPx["wall_y"], FPx["floor_z"], FPx["ceil_z"], FPx["w"], FPx["d"]
    a = CH["a"]
    bm = bmesh.new(); _prism(bm, (x - w / 2, wy - d, fz), (x + w / 2, wy + 0.25, cz + 2.0))
    breast = mesh_obj("FireplaceBreast", bm, [], c)
    # firebox cavity + flue (45 cm) going up through the breast
    bm = bmesh.new()
    ow, oh = FPx["open_w"], FPx["open_h"]
    _prism(bm, (x - ow / 2, wy - d - 0.1, fz + 0.12), (x + ow / 2, wy + 0.1, fz + 0.12 + oh))
    cav = mesh_obj("cav", bm)
    _boolean(breast, cav, 'DIFFERENCE')
    bm = bmesh.new(); _prism(bm, (x - a, wy - d / 2 - a + 0.05, fz + 0.12 + oh - 0.05), (x + a, wy - d / 2 + a + 0.05, cz + 3.0))
    _boolean(breast, mesh_obj("flue", bm), 'DIFFERENCE')
    me = breast.data; at = me.attributes.new("soot", 'FLOAT', 'POINT')
    for v in me.vertices:
        p = v.co
        inside = (abs(p.x - x) < ow / 2 + 0.01 and p.y > wy - d + 0.02 and fz + 0.1 < p.z < fz + 0.14 + oh) or \
                 (abs(p.x - x) < a + 0.01 and abs(p.y - (wy - d / 2 + 0.05)) < a + 0.01 and p.z > fz + oh)
        at.data[v.index].value = 0.85 if inside else 0.0
    me.materials.append(brick_mats())
    b = breast.modifiers.new("bev", 'BEVEL'); b.width = 0.01; b.segments = 2; b.limit_method = 'ANGLE'
    stone = pbr_tex("Hearth", "concrete_floor_worn_001", scale=1.5, tint=(0.45, 0.43, 0.42))
    hearth = box("Hearth", (w + 0.3, 0.55, 0.12), (x, wy - d - 0.27 + 0.25, fz + 0.06), stone, bevel=0.015, c=c)
    wood = mat("MantelWood", (0.30, 0.17, 0.08), 0.5)
    mantel = box("Mantel", (w + 0.2, 0.24, 0.08), (x, wy - d - 0.07, fz + 1.28), wood, bevel=0.012, c=c)
    lintel = box("Lintel", (FPx["open_w"] + 0.1, 0.06, 0.07), (x, wy - d + 0.02, fz + 0.12 + oh + 0.035), mat("Iron", (0.05, 0.05, 0.05), 0.5, 0.8), bevel=0.005, c=c)
    # cold grate + two logs
    iron = mat("GrateIron", (0.03, 0.03, 0.03), 0.6, 0.7)
    parts = [breast, hearth, mantel, lintel]
    for i in range(5):
        parts.append(cyl(f"GrateBar{i}", 0.008, 0.36, (x - 0.24 + i * 0.12, wy - d + 0.28, fz + 0.2), iron, 8, rot=(math.radians(90), 0, 0), c=c))
    for i, dx in enumerate((-0.12, 0.12)):
        logm = mat(f"Log{i}", (0.18, 0.11, 0.06), 0.8)
        parts.append(cyl(f"Log{i}_{x:.0f}", 0.05, 0.5, (x + dx * 0.4, wy - d + 0.28 - dx * 0.2, fz + 0.26 + 0.1 * i), logm, 14, rot=(0, math.radians(90), math.radians(10 * (1 - 2 * i))), c=c))
    return parts

def hires_surfaces(objs):
    """Big floor / wall / ceiling planes: swap the blurry PS1 atlas for real PBR wood + brick."""
    bpy.context.view_layer.update()
    wood = pbr_tex("FloorWood", "wood_floor_deck", scale=0.55, rough_mult=0.9)
    brick = pbr_tex("WallBrick", "red_brick_03", scale=0.9)
    n = 0
    for o in objs:
        if o.type != 'MESH' or not o.material_slots or not o.material_slots[0].material: continue
        if not o.material_slots[0].material.name.startswith("bar_atlas"): continue
        lo, hi = bounds([o]); d = hi - lo
        thin = [i for i in range(3) if d[i] < 0.06]
        if len(thin) != 1: continue
        big = sorted([d[i] for i in range(3) if i != thin[0]])
        if big[0] < 2.5: continue
        m = wood if (thin[0] == 2 and hi[2] < 2.2) else brick
        for sl in o.material_slots: sl.material = m
        n += 1
    return n

def build_interior(c=None):
    objs = import_any(os.path.join(ASSETS, "buildings/barranco_bar/source/bar_end.fbx"))
    root = group(objs, "BAR_INT")
    upgrade_materials(objs)
    print("HIRES planes", hires_surfaces(objs))
    slate = mat("Chalkboard", (0.05, 0.065, 0.07), 0.9)
    for o in objs:   # the menu board has readable text -> plain chalkboard
        if o.name.startswith("Plane.103"):
            for sl in o.material_slots: sl.material = slate
    return root, objs

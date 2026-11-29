"""Parked civilian sedan: the 70s sedan from assets/vehicles/police_cruiser_70s (CC BY, TapeREC) with the light bar
and roof spot lamps removed and the black/white police paint + star badge painted one plain colour.
    import sedan; S = sedan.build("maroon", at=(x, y), heading_deg=0)"""
import os, math, bpy
import numpy as np
from mathutils import Matrix, Vector
import assets_load, car

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "textures")
USDZ = os.path.join(HERE, "..", "..", "assets", "vehicles", "police_cruiser_70s", "Generic_70s_Police_Cruiser.usdz")


def _police_islands(obj):
    comps, co = car._components(obj)
    out = []
    for c in comps:
        P = co[c]; mn = P.min(0); mx = P.max(0)
        bar = mn[2] > 1.2 and mn[1] > -0.72 and mx[1] < -0.4
        # everything mounted on the roof (beacon, spot lamps, their mounts): starts above the roof skin (1.27 m)
        spot = mn[2] > 1.27
        if bar or spot:
            out += c
    return out


def build(colour="maroon", at=(0, 0), heading_deg=0.0, name="Sedan"):
    root, ms = assets_load.load_usdz(USDZ, name, length=5.2)
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in ms:
        v = _police_islands(o)
        if v:
            junk = car._split(o, v, o.name + "_police")
            bpy.data.objects.remove(junk)
    root.matrix_world = Matrix.Identity(4)
    for o in ms:
        o.parent = root
        for m in o.data.materials:
            if m and m.name.startswith("Sedan_Body"):
                if not m.name.endswith(colour):
                    m = m.copy(); m.name = f"Sedan_Body_{colour}"
                    o.data.materials[0] = m
                for n in m.node_tree.nodes:
                    if n.bl_idname == 'ShaderNodeTexImage' and n.image and 'baseColor' in n.image.name:
                        n.image = bpy.data.images.load(os.path.join(TEX, f"sedan70_{colour}.jpg"), check_existing=True)
        for p in o.data.polygons:
            p.use_smooth = True
    root.location = (at[0], at[1], 0); root.rotation_euler = (0, 0, math.radians(heading_deg))
    return dict(root=root, meshes=ms)

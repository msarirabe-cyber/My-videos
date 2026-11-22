"""Fire truck (glb) + modern police car (usdz, lettering painted out)."""
import bpy, math, os
from mathutils import Vector, Matrix
from lib import *

def _place(objs, name, height=None, length=None, loc=(0, 0, 0), yaw=0.0):
    root = group(objs, name); bpy.context.view_layer.update()
    ms = [o for o in objs if o.type == 'MESH']
    lo, hi = bounds(ms)
    s = (height / (hi[2] - lo[2])) if height else (length / max(hi[0] - lo[0], hi[1] - lo[1]))
    root.scale = [v * s for v in root.scale]; bpy.context.view_layer.update()
    lo, hi = bounds(ms); c = (lo + hi) / 2
    root.location = Vector(root.location) + Vector((-c[0], -c[1], -lo[2]))
    bpy.context.view_layer.update()
    pivot = put(bpy.data.objects.new(name + "_PIV", None)); root.parent = pivot
    pivot.location = loc; pivot.rotation_euler = (0, 0, math.radians(yaw))
    return pivot, root, ms

def fire_truck(loc=(0, 0, 0), yaw=0.0):
    objs = import_any(os.path.join(ASSETS, "vehicles/fire_truck/source/fire truck.glb"))
    piv, root, ms = _place(objs, "FireTruck", length=9.6, loc=loc, yaw=yaw)
    bpy.context.view_layer.update(); lo, hi = bounds(ms)
    print("FIRETRUCK dims", (hi - lo).round(2))
    return piv, ms

def police_car(loc=(0, 0, 0), yaw=0.0):
    objs = import_any(os.path.join(ASSETS, "vehicles/police_car_modern/Police_car.usdz"))
    clean = os.path.join(TEXD, "police_body_clean.png")
    for m in bpy.data.materials:
        if m.name.startswith("body") and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and "baseColor" in n.image.name:
                    n.image = bpy.data.images.load(clean)
    for m in bpy.data.materials:   # see-through windows so Jesse in the back seat is visible
        if m.name.startswith("glass") and m.use_nodes:
            p = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
            if p:
                p = p[0]
                for k in ("Base Color",):
                    if p.inputs[k].links: m.node_tree.links.remove(p.inputs[k].links[0])
                p.inputs["Base Color"].default_value = (0.6, 0.65, 0.7, 1); p.inputs["Roughness"].default_value = 0.05
                if p.inputs["Alpha"].links: m.node_tree.links.remove(p.inputs["Alpha"].links[0])
                p.inputs["Alpha"].default_value = 0.18
    piv, root, ms = _place(objs, "PoliceCar", length=5.35, loc=loc, yaw=yaw)
    bpy.context.view_layer.update(); lo, hi = bounds(ms)
    print("POLICE dims", (hi - lo).round(2))
    return piv, ms

def light_bar_emission(ms, red, blue):
    """Make the roof light bar glow; returns its material for keyframed flashing."""
    for o in ms:
        for s in o.material_slots:
            if s.material and s.material.name.startswith(("roof_lights", "roof_light_bar")):
                p = [n for n in s.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
                return s.material, p
    return None, None

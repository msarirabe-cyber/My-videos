"""Swap the woman's outfit: exactly one outfit's clothes + shoes visible (viewport + render) and only that outfit's
body-mask modifiers active (they hide the skin under the clothes).
    import outfits; outfits.set_outfit(bpy.data.objects["Woman.rig"], "work")   # casual | work | jacket"""
import json, bpy


def info(rig):
    return json.loads(rig["outfits"])


def names(rig):
    return list(info(rig)["objects"])


# sole thickness differs per pair of shoes: the rig object is moved up/down so every outfit stands on the floor
# (measured in rest pose: casual sneakers 0, work flats 1.3 cm thinner, jacket boots 0.7 cm thicker)
SOLE_DZ = {"casual": 0.0, "work": -0.013, "jacket": 0.007}


def set_outfit(rig, name):
    d = info(rig)
    old = rig.get("outfit", "casual")
    rig.location.z += SOLE_DZ.get(name, 0.0) - SOLE_DZ.get(old, 0.0)
    assert name in d["objects"], (name, list(d["objects"]))
    body = bpy.data.objects[rig.name[:-4]]
    for k, objs in d["objects"].items():
        for on in objs:
            o = bpy.data.objects.get(on)
            if o is None:
                continue
            on_ = (k == name)
            o.hide_render = not on_
            o.hide_viewport = not on_
            o.hide_set(not on_)
    active = set(d["masks"][name])
    allm = set(m for v in d["masks"].values() for m in v)
    for m in body.modifiers:
        if m.name in allm:
            m.show_viewport = m.show_render = (m.name in active)
    rig["outfit"] = name
    return name


def current(rig, kind=None):
    """objects of the visible outfit (kind: 'shoes' / 'suit' filter)"""
    objs = [bpy.data.objects[n] for n in info(rig)["objects"][rig.get("outfit", "casual")] if n in bpy.data.objects]
    if kind == "shoes":
        return [o for o in objs if "shoes" in o.name]
    if kind == "suit":
        return [o for o in objs if "shoes" not in o.name]
    return objs

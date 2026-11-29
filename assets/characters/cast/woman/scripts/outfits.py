"""Swap the woman's outfit: exactly one outfit's clothes + shoes visible (viewport + render) and only that outfit's
body-mask modifiers active (they hide the skin under the clothes).
    import outfits; outfits.set_outfit(bpy.data.objects["Woman.rig"], "work")   # casual | work | jacket"""
import json, bpy


def info(rig):
    return json.loads(rig["outfits"])


def names(rig):
    return list(info(rig)["objects"])


def set_outfit(rig, name):
    d = info(rig)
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

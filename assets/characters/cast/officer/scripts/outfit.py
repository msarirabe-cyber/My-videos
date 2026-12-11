"""Swap the officer's outfits (separate meshes): set_outfit(rig, "police" | "fire" | "casual")
Each outfit piece carries a custom property 'outfit'; the body has one Mask modifier per piece
(Mask.<outfit>.<piece>) that hides the skin under that piece - only the worn outfit's masks are on."""
import bpy
OUTFITS = ("police", "fire", "casual")


def set_outfit(rig, name, helmet=True):
    assert name in OUTFITS, name
    body = bpy.data.objects["Officer"]
    for o in bpy.data.objects:
        oc = o.get("outfit")
        if oc is None:
            continue
        show = oc == name and (helmet or "helmet" not in o.name)
        o.hide_render = not show
        o.hide_viewport = not show
    for m in body.modifiers:
        if m.type == 'MASK' and m.name.startswith("Mask."):
            on = m.name.split(".")[1] == name
            m.show_viewport = on
            m.show_render = on
    rig["outfit"] = name
    bpy.context.view_layer.update()

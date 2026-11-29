"""Old woman outfits: every garment is its own mesh (parented to OldWoman.rig, skinned to it).
    import outfits; outfits.set_outfit("cardigan_skirt")      # or "blouse_slacks", "coat"
Switching hides the other outfits' meshes and points the body's Mask modifier at the union of the
body areas the worn garments cover (so no skin pokes through cloth and no holes show elsewhere)."""
import bpy

HAIR = "elvs_50s_updo"
OUTFITS = {
    # dusty-rose cable-knit cardigan-style sweater, charcoal-blue below-knee pencil skirt, dark flats
    "cardigan_skirt": dict(pieces=["mindfront_knitted_sweater_02", "elvs_pencil_skirt", "toigo_flats"]),
    # soft lavender high-neck knit top, taupe slacks, dark lace-up shoes
    "knit_slacks": dict(pieces=["mindfront_knitted_sweater_01", "mindfront_female_trousers_1", "mindfront_shoes_oxford_female"]),
    # camel wool coat-dress (long jacket + matching skirt), brown ankle boots
    "coat": dict(pieces=["toigo_female_suit", "toigo_ankle_boots_female"]),
}
SHOES = ["toigo_flats", "mindfront_shoes_oxford_female", "toigo_ankle_boots_female"]
NAME = "OldWoman"


def garment_objects(rig=None):
    rig = rig or bpy.data.objects[NAME + ".rig"]
    allp = {p for o in OUTFITS.values() for p in o["pieces"]}
    out = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent == rig:
            for p in allp:
                if o.name.startswith(p) or p in o.name.lower():
                    out[p] = o
    return out


def set_outfit(name, rig=None):
    rig = rig or bpy.data.objects[NAME + ".rig"]
    body = bpy.data.objects[NAME]
    want = set(OUTFITS[name]["pieces"])
    for p, o in garment_objects(rig).items():
        on = p in want
        o.hide_render = not on
        o.hide_viewport = not on
    gname = "Hide." + name
    vg = body.vertex_groups.get(gname)
    if vg is None:
        vg = body.vertex_groups.new(name=gname)
        idx = {body.vertex_groups["Delete." + p].index for p in want if ("Delete." + p) in body.vertex_groups}
        b = body.vertex_groups.get("Delete._base")
        if b:
            idx.add(b.index)
        sel = [v.index for v in body.data.vertices if any(g.group in idx and g.weight > 0.5 for g in v.groups)]
        if sel:
            vg.add(sel, 1.0, 'REPLACE')
    m = body.modifiers.get("OutfitMask")
    if m is None:
        m = body.modifiers.new("OutfitMask", 'MASK')
        body.modifiers.move(body.modifiers.find(m.name), 0)      # mask first (before armature/subsurf)
    m.vertex_group = gname
    m.invert_vertex_group = True
    m.use_smooth = False
    rig["outfit"] = name
    return [o for p, o in garment_objects(rig).items() if p in want]

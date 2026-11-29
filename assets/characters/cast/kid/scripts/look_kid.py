"""Materials + outfit switching for the cast KID (MakeHuman/MPFB CC0 assets, see ../README.md).
    import look_kid
    look_kid.apply()                       # skin, eyes, hair, brows, lashes, teeth, tongue, all 3 outfits
    look_kid.set_outfit("hoodie_jeans")    # tee_shorts | hoodie_jeans | school  (others hidden, body masks switched)
"""
import os, bpy
import look_cast
from look_cast import smooth_skin, suit_material, hair_material
import mhlook
from mhlook import simple_material, eye_material, _fresh, _tex, _new, img

HERE = os.path.dirname(os.path.abspath(__file__))
mhlook.TEX = os.path.join(HERE, "..", "textures")
NAME = "Kid"
OUTFITS = {
    "tee_shorts": dict(suit="female_casualsuit02", tex="kid_tee_shorts_diffuse.png", nor="female_casualsuit02_normal.png",
                       shoes="shoes06", shoes_tex="shoes06_diffuse.png", shoes_tint=(0.85, 0.85, 0.85)),
    "hoodie_jeans": dict(suit="male_casualsuit02", tex="kid_hoodie_jeans_diffuse.png", nor="male_casualsuit02_normal.png",
                         shoes="shoes02", shoes_tex="shoes02_diffuse.png", shoes_tint=(0.75, 0.75, 0.75)),
    "school": dict(suit="male_casualsuit03", tex="kid_school_diffuse.png", nor="male_casualsuit03_normal.png",
                   shoes="shoes04", shoes_tex="shoes04_diffuse.png", shoes_tint=(0.4, 0.4, 0.4)),
}
DEFAULT_OUTFIT = "tee_shorts"
HAIR_RGB = (0.16, 0.095, 0.05)        # medium/light brown (kid)
HAIR = "short02"


SKIN_TINT = (0.93, 0.74, 0.62)        # warmer, healthy child skin (the CC0 texture renders pale under AgX)


SKIN_TEX = "young_lightskinned_male_diffuse.png"    # MakeHuman young caucasian male (CC0): clean child-like face, no make-up


def warm(mat, rgb):
    """multiply the base colour by a tint (skin warmth)"""
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    link = [l for l in nt.links if l.to_socket == bs.inputs['Base Color']][0]
    src = link.from_socket
    nt.links.remove(link)
    mix = _new(nt, 'ShaderNodeMix', (450, 350), data_type='RGBA', blend_type='MULTIPLY')
    mix.inputs['Factor'].default_value = 1.0
    mix.inputs[7].default_value = (*rgb, 1)
    nt.links.new(src, mix.inputs[6]); nt.links.new(mix.outputs[2], bs.inputs['Base Color'])


def calm_eye(mat):
    """softer cornea highlight (no white blob over the pupil), iris a natural brown (not red)"""
    nt = mat.node_tree
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeBsdfPrincipled' and n.inputs['Transmission Weight'].default_value > 0.5:
            n.inputs['Specular IOR Level'].default_value = 0.15
            n.inputs['Roughness'].default_value = 0.08
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled' and n.inputs['Transmission Weight'].default_value < 0.5][0]
    bs.inputs['Coat Weight'].default_value = 0.25
    link = [l for l in nt.links if l.to_socket == bs.inputs['Base Color']][0]
    src = link.from_socket
    nt.links.remove(link)
    hs = _new(nt, 'ShaderNodeHueSaturation', (300, 300))
    hs.inputs['Saturation'].default_value = 1.0
    hs.inputs['Value'].default_value = 0.7
    nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs[0], bs.inputs['Base Color'])


def lash_material(mat):
    """lashes: texture alpha only (the RGB has a reddish fringe that read as sore red eyelids), flat dark brown"""
    nt, bs = _fresh(mat)
    d = _tex(nt, img("eyelashes01.png"), (-300, 200))
    bs.inputs['Base Color'].default_value = (0.035, 0.025, 0.02, 1)
    bs.inputs['Roughness'].default_value = 0.6
    bs.inputs['Specular IOR Level'].default_value = 0.2
    nt.links.new(d.outputs['Alpha'], bs.inputs['Alpha'])


def rig():
    return bpy.data.objects[NAME + ".rig"]


def set_outfit(key, r=None):
    r = r or rig()
    body = bpy.data.objects[NAME]
    for k, C in OUTFITS.items():
        on = (k == key)
        col = bpy.data.collections.get("Outfit_" + k)
        if col:
            col.hide_render = not on; col.hide_viewport = not on
            for o in col.objects:
                o.hide_render = not on; o.hide_viewport = not on
        for md in body.modifiers:
            if md.type == 'MASK' and md.name in ("Delete." + C["suit"], "Delete." + C["shoes"]):
                md.show_viewport = on; md.show_render = on
    r["outfit"] = key
    bpy.context.view_layer.update()


def outfit_objects(key):
    col = bpy.data.collections.get("Outfit_" + key)
    return list(col.objects) if col else []


def apply(outfit=DEFAULT_OUTFIT):
    r = rig()
    body = bpy.data.objects[NAME]
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == r]:
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None:
                continue
            m.use_nodes = True
            if o == body:
                part = m.name.split(".")[-1]
                smooth_skin(m, SKIN_TEX, "lips" if part == "lips" else "body")
                warm(m, SKIN_TINT)
                b_ = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
                b_.inputs['Subsurface Scale'].default_value = 0.005     # child-size: thin eyelids/ears glow less red
            elif "high-poly" in n:
                eye_material(m, "brown_eye.png")
                calm_eye(m)
            elif HAIR in n:
                hair_material(m, HAIR + "_diffuse.png", HAIR_RGB, HAIR + "_normal.png")
            elif "eyebrow" in n:
                simple_material(m, "eyebrow010.png", 0.7, tint=(0.30, 0.22, 0.15)); m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                lash_material(m); m.blend_method = 'HASHED'
            elif "teeth" in n:
                simple_material(m, "teeth.png", 0.25)
            elif "tongue" in n:
                simple_material(m, "tongue01_diffuse.png", 0.35)
            else:
                for k, C in OUTFITS.items():
                    if n == NAME + "." + C["suit"]:
                        suit_material(m, C["tex"], C["nor"])
                    elif n == NAME + "." + C["shoes"]:
                        simple_material(m, C["shoes_tex"], 0.5, tint=C["shoes_tint"])
    for o in bpy.data.objects:
        for md in getattr(o, 'modifiers', []):
            if md.type == 'SUBSURF':
                md.render_levels = 2
    if not any(md.type == 'SUBSURF' for md in body.modifiers):
        md = body.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True
    set_outfit(outfit, r)
    return r

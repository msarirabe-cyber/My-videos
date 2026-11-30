"""Materials for cast/woman (MakeHuman/MPFB CC0 textures + Poly Haven CC0 micro detail).
    import look_woman; look_woman.apply()
Skin: smooth realistic skin (subsurface, low pore detail), light warm make-up-free lips tint.
Hair: bob02 strand cards tinted medium brown. Eyes: brown. Outfits: recoloured, no logos (recolor_woman.py)."""
import os, bpy
import mhlook
from mhlook import _new, _fresh, _tex, img, skin_material, eye_material, simple_material

HERE = os.path.dirname(os.path.abspath(__file__))
mhlook.TEX = os.path.join(HERE, "..", "textures")

N = "Woman"
HAIRS = ("bob01", "bob02", "long01")
SKIN = "young_lightskinned_female_diffuse.png"
HAIR_RGB = (0.085, 0.05, 0.028)       # medium-dark brown
BROW_TINT = (0.22, 0.15, 0.10)
SUITS = {  # mesh-name key -> (diffuse, normal)
    "female_casualsuit01": ("woman_casual_diffuse.png", "female_casualsuit01_normal.png"),
    "male_casualsuit01": ("woman_work_diffuse.png", "male_casualsuit01_normal.png"),
    "male_casualsuit05": ("woman_jacket_diffuse.png", "male_casualsuit05_normal.png"),
}
SHOES = {"shoes05": ("shoes05_diffuse.png", (0.95, 0.95, 0.95), 0.5),    # white sneakers
         "shoes04": ("shoes04_diffuse.png", (0.30, 0.30, 0.30), 0.4),    # black flats/loafers
         "shoes03": ("shoes03_diffuse.png", (0.50, 0.40, 0.33), 0.45)}   # dark brown ankle boots


def smooth_skin(mat, part):
    skin_material(mat, SKIN, part)
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeNormalMap':
            n.inputs['Strength'].default_value = 0.05
    bs.inputs['Subsurface Weight'].default_value = 0.3
    # reviewer: neck/chest looked glossy-plastic and the skin too pale -> less specular, no coat, a little warmth
    bs.inputs['Specular IOR Level'].default_value = 0.28
    bs.inputs['Coat Weight'].default_value = 0.0 if part != "lips" else 0.12
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeMapRange':
            n.inputs['To Min'].default_value += 0.1; n.inputs['To Max'].default_value += 0.1
        if n.bl_idname == 'ShaderNodeHueSaturation':
            n.inputs['Saturation'].default_value = 1.0
            n.inputs['Hue'].default_value = 0.5
    if part == "lips":       # soft natural rose lips
        for n in nt.nodes:
            if n.bl_idname == 'ShaderNodeMix' and n.data_type == 'RGBA':
                n.inputs['Factor'].default_value = 0.28
                n.inputs[7].default_value = (0.72, 0.36, 0.36, 1)


def suit_material(mat, diffuse, normal):
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse), (-400, 200))
    nt.links.new(d.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.82
    bs.inputs['Sheen Weight'].default_value = 0.08
    bs.inputs['Sheen Roughness'].default_value = 0.5
    n = _tex(nt, img(normal, False), (-400, -200))
    nm = _new(nt, 'ShaderNodeNormalMap', (0, -200)); nm.inputs['Strength'].default_value = 0.7
    nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])


def hair_material(mat, diffuse, rgb):
    """strand-card hair: the texture alpha cuts the cards; the colour is one even brown with fine vertical strands
    from rest-pose (Generated) coordinates, so no card reads as a smooth plank and nothing swims when she moves;
    soft satin highlights (reviewer: plastic helmet / mismatched wood-like plank)"""
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse), (-500, 200))
    tc = _new(nt, 'ShaderNodeTexCoord', (-1100, -300))
    mp = _new(nt, 'ShaderNodeMapping', (-900, -300)); mp.inputs['Scale'].default_value = (240.0, 240.0, 5.0)
    nt.links.new(tc.outputs['Generated'], mp.inputs[0])
    st = _new(nt, 'ShaderNodeTexNoise', (-700, -300)); st.inputs['Scale'].default_value = 1.0
    st.inputs['Detail'].default_value = 3.0
    nt.links.new(mp.outputs[0], st.inputs['Vector'])
    sv = _new(nt, 'ShaderNodeMapRange', (-500, -300))
    sv.inputs['From Min'].default_value = 0.3; sv.inputs['From Max'].default_value = 0.7
    sv.inputs['To Min'].default_value = 0.6; sv.inputs['To Max'].default_value = 1.3
    nt.links.new(st.outputs['Fac'], sv.inputs[0])
    m = _new(nt, 'ShaderNodeMix', (200, 200), data_type='RGBA', blend_type='MULTIPLY')
    m.inputs['Factor'].default_value = 1.0; m.inputs[6].default_value = (*rgb, 1)
    nt.links.new(sv.outputs[0], m.inputs[7]); nt.links.new(m.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.72
    bs.inputs['Specular IOR Level'].default_value = 0.2
    bs.inputs['Anisotropic'].default_value = 0.3
    bs.inputs['Sheen Weight'].default_value = 0.08; bs.inputs['Sheen Roughness'].default_value = 0.5
    nt.links.new(d.outputs['Alpha'], bs.inputs['Alpha'])
    mat.blend_method = 'HASHED'
    bump = _new(nt, 'ShaderNodeBump', (200, -200)); bump.inputs['Strength'].default_value = 0.25
    nt.links.new(st.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], bs.inputs['Normal'])


def scalp_material(mat, rgb):
    """dark-brown scalp tint under the hair cards so no skin shows through gaps (owner: hair covers the scalp)"""
    nt, bs = _fresh(mat)
    bs.inputs['Base Color'].default_value = (*[c * 0.8 for c in rgb], 1)
    bs.inputs['Roughness'].default_value = 0.7


def warm_brown_iris(mat):
    """MakeHuman's brown iris renders a little red: shift it to a natural warm hazel-brown"""
    nt = mat.node_tree
    t = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeTexImage'][0]
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled' and n.inputs['Transmission Weight'].default_value == 0][0]
    hs = _new(nt, 'ShaderNodeHueSaturation', (-50, 300))
    hs.inputs['Hue'].default_value = 0.53; hs.inputs['Saturation'].default_value = 0.75; hs.inputs['Value'].default_value = 0.95
    nt.links.new(t.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], bs.inputs['Base Color'])


def apply():
    rig = bpy.data.objects[N + ".rig"]
    body = bpy.data.objects[N]
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]:
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None:
                continue
            m.use_nodes = True
            if o == body:
                part = m.name.split(".")[-1]
                smooth_skin(m, "lips" if part == "lips" else "body")
            elif "high-poly" in n:
                eye_material(m, "brown_eye.png")
                warm_brown_iris(m)
            elif any(h in n for h in HAIRS):
                h = [h for h in HAIRS if h in n][0]
                hair_material(m, f"{h}_diffuse.png", HAIR_RGB)
            elif "eyebrow" in n:
                simple_material(m, "eyebrow010.png", 0.7, tint=BROW_TINT); m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                bsl = simple_material(m, "eyelashes02.png", 0.6, tint=(0.16, 0.11, 0.08)); m.blend_method = 'HASHED'
                # lighter lashes (reviewer: close to false lashes): 60 % of the texture alpha
                nt_ = m.node_tree
                tx = [n for n in nt_.nodes if n.bl_idname == 'ShaderNodeTexImage'][0]
                am = _new(nt_, 'ShaderNodeMath', (0, -100), operation='MULTIPLY'); am.inputs[1].default_value = 0.6
                nt_.links.new(tx.outputs['Alpha'], am.inputs[0]); nt_.links.new(am.outputs[0], bsl.inputs['Alpha'])
            elif "teeth" in n:
                # brighter, natural off-white teeth (reviewer: a dark grey block showed at the mouth corner)
                simple_material(m, "teeth.png", 0.22, tint=(1.45, 1.4, 1.3))
            elif "tongue" in n:
                simple_material(m, "tongue01_diffuse.png", 0.35)
            else:
                for k, (dif, nor) in SUITS.items():
                    if n == f"{N}.{k}" or n.startswith(f"{N}.{k}."):
                        suit_material(m, dif, nor)
                for k, (dif, tint, rough) in SHOES.items():
                    if k in n:
                        simple_material(m, dif, rough, tint=tint)
    for o in bpy.data.objects:
        for md in getattr(o, 'modifiers', []):
            if md.type == 'SUBSURF':
                md.render_levels = 2
                if "shoes" in o.name:           # subdivision would lift the soles 1-2 cm off the floor in renders
                    md.levels = md.render_levels = 0
    if not any(md.type == 'SUBSURF' for md in body.modifiers):
        md = body.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True
    return rig

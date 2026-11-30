"""Materials + outfit switching for the New Fool (MakeHuman CC0 textures recoloured by recolor_fool.py).
    import look_fool
    look_fool.apply(rig)                 # materials (run once after opening a fresh build)
    look_fool.set_outfit(rig, "fool")    # "fool" (Fool look-alike) | "tee" | "guard"
Only the chosen outfit's meshes are visible/renderable; the body is masked under that outfit only
(MakeHuman delete groups), so skin never pokes through the clothes."""
import os, bpy
import look_base
from look_base import smooth_skin, suit_material, hair_material, simple_material, eye_material

HERE = os.path.dirname(os.path.abspath(__file__))
look_base.mhlook.TEX = os.path.join(HERE, "..", "textures")

NAME = "NewFool"
HAIR_RGB = (0.085, 0.037, 0.015)        # The Fool's medium brown
BROW_TINT = (0.26, 0.15, 0.08)
OUTFITS = {
    "fool": dict(suit="male_casualsuit05", tex="fool_suit_diffuse.png", nor="male_casualsuit05_normal.png",
                 shoes="shoes02", shoes_tex="shoes02_diffuse.png", shoes_tint=(1.0, 0.62, 0.38)),   # tan/orange sneakers
    "tee": dict(suit="male_casualsuit04", tex="tee_suit_diffuse.png", nor="male_casualsuit04_normal.png",
                shoes="shoes06", shoes_tex="shoes06_diffuse.png", shoes_tint=(0.8, 0.8, 0.8)),
    "guard": dict(suit="male_casualsuit01", tex="guard_suit_diffuse.png", nor="male_casualsuit01_normal.png",
                  shoes="shoes04", shoes_tex="shoes04_diffuse.png", shoes_tint=(0.35, 0.35, 0.35)),
}


def parts(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]


def apply(rig):
    body = bpy.data.objects[NAME]
    for o in parts(rig):
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None:
                continue
            m.use_nodes = True
            if o == body:
                part = m.name.split(".")[-1]
                smooth_skin(m, "young_lightskinned_male_diffuse.png", "lips" if part == "lips" else "body")
            elif "high-poly" in n:
                eye_material(m, "brown_eye.png")
            elif "short02" in n:
                hair_material(m, "short02_diffuse.png", HAIR_RGB, "short02_normal.png")
            elif "eyebrow" in n:
                simple_material(m, "eyebrow001.png", 0.7, tint=BROW_TINT); m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                simple_material(m, "eyelashes01.png", 0.6, tint=(0.22, 0.15, 0.10)); m.blend_method = 'HASHED'
            elif "teeth" in n:
                simple_material(m, "teeth.png", 0.25)
            elif "tongue" in n:
                simple_material(m, "tongue01_diffuse.png", 0.35)
            else:
                for k, C in OUTFITS.items():
                    if C["suit"] in n:
                        suit_material(m, C["tex"], C["nor"])
                    elif C["shoes"] in n:
                        simple_material(m, C["shoes_tex"], 0.5, tint=C["shoes_tint"])
    # eyes: richer brown iris, softer cornea highlight; skin: a touch warmer/less pale (The Fool's natural tone)
    for o in parts(rig):
        for s in o.material_slots:
            m = s.material
            if m is None or not m.use_nodes:
                continue
            nt = m.node_tree
            if "high-poly" in o.name:
                # cornea shell: almost invisible (transparent + a faint wet gloss). The transmissive Principled cornea
                # made one eye look grey-blue from some angles (independent review round 2).
                mixn = [x for x in nt.nodes if x.bl_idname == 'ShaderNodeMixShader'][0]
                for n in list(nt.nodes):
                    if n.bl_idname == 'ShaderNodeBsdfPrincipled' and n.inputs['Transmission Weight'].default_value > 0.5:
                        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy')
                        gl.inputs['Roughness'].default_value = 0.08
                        cm = nt.nodes.new('ShaderNodeMixShader'); cm.inputs[0].default_value = 0.025
                        nt.links.new(tr.outputs[0], cm.inputs[1]); nt.links.new(gl.outputs[0], cm.inputs[2])
                        nt.links.new(cm.outputs[0], mixn.inputs[1])
                        nt.nodes.remove(n)
                tex = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeTexImage'][0]
                bs = [l.to_node for l in nt.links if l.from_node == tex and l.to_socket.name == 'Base Color'][0]
                hsv = nt.nodes.new('ShaderNodeHueSaturation')
                # independent review: irises read reddish -> shift to a warm dark brown
                hsv.inputs['Hue'].default_value = 0.52; hsv.inputs['Saturation'].default_value = 1.5
                hsv.inputs['Value'].default_value = 0.8
                nt.links.new(tex.outputs[0], hsv.inputs['Color']); nt.links.new(hsv.outputs[0], bs.inputs['Base Color'])
            elif o == body:
                for n in nt.nodes:
                    if n.bl_idname == 'ShaderNodeHueSaturation':
                        n.inputs['Saturation'].default_value = 1.18; n.inputs['Value'].default_value = 0.93
    for o in parts(rig):
        for md in o.modifiers:
            if md.type == 'SUBSURF':
                md.render_levels = 2
    if not any(md.type == 'SUBSURF' for md in body.modifiers):
        md = body.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True


def set_outfit(rig, outfit="fool"):
    body = bpy.data.objects[NAME]
    keep = {OUTFITS[outfit]["suit"], OUTFITS[outfit]["shoes"]}
    for o in parts(rig):
        if o.get("outfit"):
            on = o["outfit"] == outfit
            o.hide_render = not on; o.hide_viewport = not on
            o.hide_set(not on)
    for md in body.modifiers:
        if md.type == 'MASK' and md.name.startswith("Delete."):
            on = md.name[len("Delete."):] in keep
            md.show_render = on; md.show_viewport = on
    rig["outfit"] = outfit

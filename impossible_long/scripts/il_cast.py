"""impossible_long - the eleven people (all from the repo or Solo's uploads, restyled so each reads as a new person):
  HOST  bearded Jake (Character Creator, "Free Cartoon Game Man Character" by Canino3d)  opening face + kiss elbow
  PALM  Rocketbox Female_Adult_01, auburn hair, blue shirt                               palm on the same shoulder
  PINCH teen boy (theskipper), navy tee, swimmer's nose clip (built in code, hz_cast)    pinch + hum
  SUB   dancer girl (vaess), red top, phone                                               finger on nose -> subscribe
  RING  Jake restyled: shaved, short dark hair, grey shirt (ring_finger_short v4)         the ring finger
  TICK  teen boy restyled: orange tee, light brown hair                                   tickle yourself
  COAT  "Man In Coat - Human Rigged Model" by Saitam (CC BY 4.0, Solo's upload)           the chair
  SWAL  Rocketbox Female_Adult_04, dark brown hair (POMIYA daisy hair, licence: project files only)  swallow
  SNZ   blonde Jake, green shirt                                                          sneeze
  ELB   dancer girl restyled: black hair, green top                                       elbows behind the back
  MIR   Rocketbox Female_Adult_01 restyled: black hair, navy top (ring_finger_short GRN)   mirror"""
import bpy, os, sys, math
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'impossible_long/scripts', REPO + 'ring_finger_short/scripts', REPO + 'rare_eyes_short/scripts',
                REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'one_in_a_million_short/scripts', REPO + 'mocap', REPO + 'assets/characters/cc_cast', REPO + 'walmart_short/scripts']
import om_common as C


def host():
    import be_cast
    arm, ms = be_cast.load_jake('Host', blonde=False, height=1.80)
    import rf_cast; rf_cast.tint(ms, ['lambert3SG', 'shirt'], (0.62, 0.20, 0.16), 'il_host_shirt', blend='MIX', fac=0.8)
    return arm, ms


def palm_woman():
    import be_cast
    rig, body = be_cast.load_green_woman(height=1.66, name='Palm')
    return rig, body


def mirror_woman():
    import rf_cast
    rig, body = rf_cast.load_green_woman(height=1.65, name='Mir')
    return rig, body


def pinch_teen():
    import hz_cast
    root, arm, ms = hz_cast.load_teen(1.75, 'Pinch')
    clip = hz_cast.nose_clip(arm, ms)
    return root, arm, ms, clip


def sub_girl():
    import rf_cast
    return rf_cast.load_sub_girl(height=1.68, name='SubGirl')


def sub_man():
    """the subscribe gag: the Character Creator man clean-shaven (as the ring man) but in a navy shirt with light brown
    hair: the Dancer girl's doll face (flat dark eyes) read creepy up close at the nose (stills check, Dec 25)"""
    import rf_cast
    _, arm, ms = rf_cast.load_ring_man(height=1.76, name='SubMan')
    rf_cast.tint(ms, ['rf_rng_shirt'], (0.07, 0.15, 0.40), 'il_sub_shirt', blend='MIX', fac=0.9)
    rf_cast.tint(ms, ['rf_rng_hair'], (0.30, 0.19, 0.10), 'il_sub_hair', blend='MIX', fac=0.85)
    rf_cast.tint(ms, ['rf_rng_pants'], (0.18, 0.20, 0.26), 'il_sub_pants', blend='MIX', fac=0.8)
    return arm, ms


def elb_hair():
    """dark brown, soft: the shiny near-black hair read as a grey striped helmet in daylight"""
    m = bpy.data.materials.new('il_elb_hair'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.62
    b.inputs['Specular IOR Level'].default_value = 0.22
    wave = nt.nodes.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value = 18; wave.inputs['Distortion'].default_value = 4
    wave.bands_direction = 'Z'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.050, 0.028, 0.016, 1); ramp.color_ramp.elements[1].color = (0.105, 0.062, 0.034, 1)
    nt.links.new(wave.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    return m


def elbows_girl():
    import om_crowd as CR, chars
    root, arm, ms = CR.load_girl(1.67, v=1)
    for o in ms:
        for i, m in enumerate(o.data.materials):
            if not m: continue
            if m.name.startswith('crowd_top'): o.data.materials[i] = chars._fabric('il_elb_top', (0.10, 0.36, 0.22), 0.85)
            elif m.name.startswith('crowd_pants'): o.data.materials[i] = chars._fabric('il_elb_pants', (0.07, 0.07, 0.09), 0.8)
            elif m.name.startswith('CrowdHair'): o.data.materials[i] = elb_hair()
    for b in arm.data.bones:
        if b.name.startswith('mixamorig:'): b.name = b.name[10:]
    root.name = 'Elb'
    return root, arm, ms


def ring_man():
    import rf_cast
    return rf_cast.load_ring_man(height=1.80, name='Ring')


def tickle_teen():
    import rf_cast
    return rf_cast.load_teen_tee(1.74, 'Tick', (0.80, 0.42, 0.12), jeans=(0.20, 0.17, 0.12), hair=(0.50, 0.33, 0.17))


def swallow_woman():
    import rf_cast
    return rf_cast.load_grey_woman(height=1.66, name='Swal')


def sneeze_man():
    import be_cast, rf_cast
    arm, ms = be_cast.load_jake('Snz', blonde=True, height=1.77)
    rf_cast.tint(ms, ['lambert3SG', 'shirt'], (0.20, 0.55, 0.26), 'il_snz_shirt')
    return arm, ms


def coat_man(height=1.80):
    """Solo's upload: Mixamo rig (65 bones, full fingers), no face shapes; textures relinked from ../textures"""
    import load_cc
    arm, _, ms = load_cc.load(REPO + 'assets/characters/man_in_coat/source/Man in Coat.fbx', height, (0, 0, 0), name='Coat')
    if arm.animation_data: arm.animation_data_clear()
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    # Mixamo export: some materials come in fully transparent or with a wrong alpha link; make the cloth opaque
    for o in ms:
        for s in o.material_slots:
            m = s.material
            if not m or not m.use_nodes: continue
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b is None: continue
            if 'lash' not in o.name.lower():
                for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
                b.inputs['Alpha'].default_value = 1.0
            b.inputs['Roughness'].default_value = max(b.inputs['Roughness'].default_value, 0.6)
    print('COAT meshes', [o.name for o in ms], flush=True)
    return arm, ms


# ------------------------------------------------------------------ the brain X-ray (Solo: no X-rays except the brain)
def brain_xray(arm, head_bone, head_meshes, t_in, t_out, T, size=0.145, off=(0.0, 0.0, 0.085), mat_keys=None, off_world=None, clear_keys=(), pk_rim=0.82):
    """"Brain" by maheshshinde777 (CC BY 4.0): inside the head, carried by the head bone; between t_in and t_out the
    skin, hair and lashes of the head fade to a see-through X-ray (fresnel edge kept), the brain glows softly.
    off = from the head bone's head, in the bone's own axes (y along the bone = up the head)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=REPO + 'assets/props/brain/source/brain.fbx')
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o)
    br = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
    br.name = arm.name + '_brain'
    bpy.context.view_layer.update()
    vs = [br.matrix_world @ Vector(c) for c in br.bound_box]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    s = size / max(hi - lo); c = (lo + hi) / 2
    me = br.data; me.transform(br.matrix_world); br.matrix_world = Matrix.Identity(4)
    me.transform(Matrix.Translation(-c)); me.transform(Matrix.Scale(s, 4))
    m = bpy.data.materials.new(arm.name + '_brain_m'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(REPO + 'assets/props/brain/textures/COLOR.png', check_existing=True)
    nt.links.new(tex.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45
    b.inputs['Emission Color'].default_value = (1.0, 0.45, 0.50, 1); b.inputs['Emission Strength'].default_value = 0.6
    me.materials.clear(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    # parent to the head bone
    hb = arm.pose.bones[head_bone]
    br.parent = arm; br.parent_type = 'BONE'; br.parent_bone = head_bone
    bpy.context.view_layer.update()
    hm = arm.matrix_world @ hb.matrix
    R3 = hm.to_3x3().normalized()                       # the head's own axes, without the rig's import scale
    want = hm.translation + (off_world if off_world is not None else R3 @ Vector(off))
    br.matrix_world = Matrix.Translation(want)
    # rotate the model's long axis front-back (FBX import is usually y-up already: check in the stills)
    br.hide_render = True; br.keyframe_insert('hide_render', frame=1)
    br.hide_render = False; br.keyframe_insert('hide_render', frame=T(t_in) - 4)
    br.hide_render = True; br.keyframe_insert('hide_render', frame=T(t_out) + 6)
    for fc in br.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    # the head see-through: mix every head material with a transparent shader + a red-pink fresnel rim
    done = set()
    for o in head_meshes:
        for sl in o.material_slots:
            mm = sl.material
            if not mm or not mm.use_nodes or mm.name in done: continue
            if mat_keys and not any(k in mm.name.lower() for k in mat_keys): continue
            done.add(mm.name)
            nt = mm.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            src = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].links else None
            if src is None: continue
            tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            clear = any(k in mm.name.lower() for k in clear_keys)      # e.g. long hair: gone, not a tangle of pink rims
            em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.55, 0.55, 1)
            em.inputs['Strength'].default_value = 0.0 if clear else 0.8
            fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.25
            rim = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fr.outputs[0], rim.inputs[0]); nt.links.new(tr.outputs[0], rim.inputs[1]); nt.links.new(em.outputs[0], rim.inputs[2])
            mx = nt.nodes.new('ShaderNodeMixShader'); mx.name = 'xray_mix'
            nt.links.new(src, mx.inputs[1]); nt.links.new((tr if clear else rim).outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
            mm.surface_render_method = 'DITHERED'
            fac = mx.inputs[0]
            pk = 1.0 if clear else pk_rim
            if clear: fr.inputs['IOR'].default_value = 1.0
            for t, v in ((0.0, 0.0), (t_in - 0.35, 0.0), (t_in, pk), (t_out - 0.1, pk), (t_out + 0.25, 0.0)):
                fac.default_value = v; fac.keyframe_insert('default_value', frame=T(t))
    return br

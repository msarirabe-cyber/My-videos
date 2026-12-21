"""Bokito video - the cast. Only repo models (CC BY / MIT). No Cool Man, no Mr Man Walking.
  yvonne()   Rocketbox Female_Adult_07 (MIT)          ARKit 52 + visemes   -> face via rb_face
  reporter() Rocketbox Female_Adult_11 (MIT)          ARKit 52 + visemes
  husband()  Jake, Canino3d CC cast (CC BY)           CC 68 shapes         -> face via cc_face
  keeper(v)  teen boy (theskipper, CC BY), adult build, zookeeper khaki    ARKit 52 + visemes -> face via ak_face
  gorilla(scale) Gorilla (Player 1 The SFM Animator, CC BY) + code jaw / mouth (g_gorilla.build_mouth)
Every loader returns dict(arm, ms, face, kind) standing at the origin facing -Y, feet on z = 0."""
import bpy, sys, os, math
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'walmart_short/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'mocap', REPO + 'rare_traits_long/scripts', REPO + 'gorilla_short/scripts', REPO + 'assets/characters/cc_cast']
RB = REPO + 'assets/characters/rocketbox_women_more/'

# ARKit 52 in standard order (Rocketbox AK_NN_ prefix)
ARKIT = ['BrowDownLeft', 'BrowDownRight', 'BrowInnerUp', 'BrowOuterUpLeft', 'BrowOuterUpRight', 'CheekPuff', 'CheekSquintLeft',
         'CheekSquintRight', 'EyeBlinkLeft', 'EyeBlinkRight', 'EyeLookDownLeft', 'EyeLookDownRight', 'EyeLookInLeft', 'EyeLookInRight',
         'EyeLookOutLeft', 'EyeLookOutRight', 'EyeLookUpLeft', 'EyeLookUpRight', 'EyeSquintLeft', 'EyeSquintRight', 'EyeWideLeft',
         'EyeWideRight', 'JawForward', 'JawLeft', 'JawOpen', 'JawRight', 'MouthClose', 'MouthDimpleLeft', 'MouthDimpleRight',
         'MouthFrownLeft', 'MouthFrownRight', 'MouthFunnel', 'MouthLeft', 'MouthLowerDownLeft', 'MouthLowerDownRight', 'MouthPressLeft',
         'MouthPressRight', 'MouthPucker', 'MouthRight', 'MouthRollLower', 'MouthRollUpper', 'MouthShrugLower', 'MouthShrugUpper',
         'MouthSmileLeft', 'MouthSmileRight', 'MouthStretchLeft', 'MouthStretchRight', 'MouthUpperUpLeft', 'MouthUpperUpRight',
         'NoseSneerLeft', 'NoseSneerRight', 'TongueOut']

# expressions in ARKit terms (both sides; subtle: 30-60% of the range, CLAUDE/UPDATES faces rule)
EXPR = {
    'neutral': {},
    'blink': {'EyeBlink': 1.0},
    'loving_stare': {'MouthSmile': 0.22, 'EyeSquint': 0.15, 'CheekSquint': 0.1},
    'warm_smile': {'MouthSmile': 0.5, 'CheekSquint': 0.3, 'EyeSquint': 0.25},
    'toothy_grin': {'MouthSmile': 0.65, 'MouthUpperUp': 0.35, 'MouthLowerDown': 0.3, 'JawOpen': 0.06, 'CheekSquint': 0.35, 'EyeSquint': 0.2},
    'shock': {'BrowInnerUp': 0.6, 'BrowOuterUp': 0.5, 'EyeWide': 0.45, 'JawOpen': 0.2},
    'scream': {'BrowInnerUp': 0.75, 'BrowOuterUp': 0.4, 'EyeWide': 0.5, 'JawOpen': 0.45, 'MouthStretch': 0.4, 'MouthUpperUp': 0.2},
    'wince': {'BrowDown': 0.5, 'EyeSquint': 0.6, 'EyeBlink': 0.35, 'MouthStretch': 0.35, 'NoseSneer': 0.3, 'JawOpen': 0.08},
    'dreamy_smile': {'MouthSmile': 0.38, 'EyeBlink': 0.28, 'CheekSquint': 0.15, 'BrowInnerUp': 0.15},
    'talking': {'JawOpen': 0.14, 'MouthLowerDown': 0.15, 'MouthSmile': 0.12},
    'small_smile': {'MouthSmile': 0.3, 'CheekSquint': 0.12},
    'startled': {'BrowInnerUp': 0.5, 'BrowOuterUp': 0.55, 'EyeWide': 0.45, 'JawOpen': 0.1},
    'shout': {'BrowDown': 0.35, 'JawOpen': 0.4, 'MouthStretch': 0.3, 'MouthUpperUp': 0.25, 'EyeWide': 0.2},
    'stern_warning': {'BrowDown': 0.5, 'JawOpen': 0.1, 'MouthLowerDown': 0.12, 'MouthPress': 0.15},
    'alarmed': {'BrowInnerUp': 0.6, 'BrowOuterUp': 0.3, 'EyeWide': 0.45, 'JawOpen': 0.32, 'MouthStretch': 0.2},
    'surprised': {'BrowInnerUp': 0.45, 'BrowOuterUp': 0.45, 'EyeWide': 0.3, 'JawOpen': 0.08},
}
# the same expressions on Jake's Character Creator keys
CC = {'BrowDown': ['Brow_Drop_L', 'Brow_Drop_R'], 'BrowInnerUp': ['Brow_Raise_Inner_L', 'Brow_Raise_Inner_R'],
      'BrowOuterUp': ['Brow_Raise_Outer_L', 'Brow_Raise_Outer_R'], 'EyeBlink': ['Eye_Blink_L', 'Eye_Blink_R'],
      'EyeWide': ['Eye_Wide_L', 'Eye_Wide_R'], 'EyeSquint': ['Eye_Squint_L', 'Eye_Squint_R'], 'CheekSquint': ['Cheek_Raise_L', 'Cheek_Raise_R'],
      'MouthSmile': ['Mouth_Smile_L', 'Mouth_Smile_R'], 'MouthStretch': ['Mouth_Widen_Sides'], 'MouthUpperUp': ['Mouth_Top_Lip_Up'],
      'MouthLowerDown': ['Mouth_Bottom_Lip_Down'], 'MouthPress': ['Mouth_Lips_Tight'], 'NoseSneer': ['Nose_Scrunch'], 'JawOpen': ['Mouth_Open']}


def _ak_names(kb, prefix):
    """ARKit name -> shape key name present on this mesh (Rocketbox AK_NN_Name or teen-boy camelCase)"""
    m = {}
    for i, n in enumerate(ARKIT):
        for cand in (f'AK_{i + 1:02d}_{n}', n[0].lower() + n[1:]):
            if cand in kb: m[n] = cand
    return m


def expand(expr):
    out = {}
    for k, v in expr.items():
        if k + 'Left' in ARKIT: out[k + 'Left'] = v; out[k + 'Right'] = v
        else: out[k] = v
    return out


RB_GAIN = 1.6        # the Rocketbox / teen-boy ARKit shapes are weak: the same amount reads about 60% as strong as on Jake
def ak_face(meshes, expr, frame=None, gain=RB_GAIN):
    """set (and key) an ARKit expression on every mesh that has the keys (Rocketbox body, teen-boy head/lashes/teeth)"""
    e = {k: min(1.0, v * (1.0 if k.startswith('EyeBlink') else gain)) for k, v in expand(expr).items()}
    for o in meshes:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if not sk: continue
        kb = sk.key_blocks; m = _ak_names(kb, '')
        for n in m.values(): kb[n].value = 0.0
        for k, v in e.items():
            if k in m:
                kb[m[k]].value = v
                if frame is not None: kb[m[k]].keyframe_insert('value', frame=frame)
        rb_jaw(o.find_armature(), e.get('JawOpen', 0.0), frame)
        rb_brows(o.find_armature(), e.get('BrowInnerUp', 0.0), e.get('BrowOuterUpLeft', 0.0), e.get('BrowOuterUpRight', 0.0),
                 e.get('BrowDownLeft', 0.0), e.get('BrowDownRight', 0.0), frame)
        rb_smile(o.find_armature(), e.get('MouthSmileLeft', 0.0), e.get('MouthSmileRight', 0.0),
                 0.5 * (e.get('MouthUpperUpLeft', 0.0) + e.get('MouthUpperUpRight', 0.0)), frame)


RB_SMILE = dict(corner_up=0.013, corner_out=0.0065, corner_back=0.005, lip_up=0.0045, mid=float(os.environ.get('RB_MID', 0.0)))   # metres at full smile (Solo: 'doesn't look like a smile')
def rb_smile(arm, sl, sr, up, frame=None):
    """Rocketbox smile shapes top out weak: the mouth-corner bones pull the corners up/out/back and the upper-lip
    bones lift the lip so the upper teeth show. Offsets in the head's frame (they turn with the head)."""
    if not arm or 'Bip01 LMouthCorner' not in arm.pose.bones: return
    from mathutils import Vector
    K = RB_SMILE
    xl = arm.pose.bones['Bip01 LMouthCorner'].bone.head_local.x; sgn = 1 if xl > 0 else -1
    moves = {'Bip01 LMouthCorner': (sgn * K['corner_out'] * sl, K['corner_back'] * sl, K['corner_up'] * sl),
             'Bip01 RMouthCorner': (-sgn * K['corner_out'] * sr, K['corner_back'] * sr, K['corner_up'] * sr)}
    lift = K['lip_up'] * max(up, 0.6 * max(sl, sr))
    for n in ('Bip01 LUpperlip', 'Bip01 RUpperlip', 'Bip01 MUpperLip'): moves[n] = (0, 0.3 * K['corner_back'] * max(sl, sr), lift * (K['mid'] if n == 'Bip01 MUpperLip' else 1.0))
    for n, d in moves.items():
        pb = arm.pose.bones[n]; pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(d)
        if frame is not None: pb.keyframe_insert('location', frame=frame)


RB_BROW = dict(inner_up=0.009, outer_up=0.007, down=0.006, knit=0.003)      # metres at full value (Solo: 'also eyebrows')
def rb_brows(arm, inner_up, outer_l, outer_r, down_l, down_r, frame=None):
    """Rocketbox brow shapes are weak: the brow bones lift the inner/outer brows and pull them down and together"""
    if not arm or 'Bip01 LInnerEyebrow' not in arm.pose.bones: return
    from mathutils import Vector
    K = RB_BROW
    sgn = 1 if arm.pose.bones['Bip01 LInnerEyebrow'].bone.head_local.x > 0 else -1
    moves = {'Bip01 LInnerEyebrow': (-sgn * K['knit'] * down_l, 0, K['inner_up'] * inner_up - K['down'] * down_l),
             'Bip01 RInnerEyebrow': (sgn * K['knit'] * down_r, 0, K['inner_up'] * inner_up - K['down'] * down_r),
             'Bip01 MMiddleEyebrow': (0, 0, 0.6 * K['inner_up'] * inner_up - 0.5 * K['down'] * (down_l + down_r) / 2),
             'Bip01 LOuterEyebrow': (0, 0, K['outer_up'] * outer_l - 0.6 * K['down'] * down_l),
             'Bip01 ROuterEyebrow': (0, 0, K['outer_up'] * outer_r - 0.6 * K['down'] * down_r)}
    for n, d in moves.items():
        pb = arm.pose.bones[n]; pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(d)
        if frame is not None: pb.keyframe_insert('location', frame=frame)


RB_JAW_DEG = float(os.environ.get('RB_JAW', 30.0))   # Rocketbox: the JawOpen shape opens the lips only; the lower teeth + tongue ride the 'Bip01 MJaw' bone (+Z opens)
def rb_jaw(arm, v, frame=None):
    if not arm or 'Bip01 MJaw' not in arm.pose.bones: return
    jb = arm.pose.bones['Bip01 MJaw']; jb.rotation_mode = 'XYZ'; jb.rotation_euler = (0, 0, math.radians(RB_JAW_DEG * v))
    if frame is not None: jb.keyframe_insert('rotation_euler', frame=frame)


CC_GAIN = 1.8       # Jake's CC shapes read weaker than their numbers (gorilla_burp used 0.6-0.9)
def cc_face(meshes, expr, frame=None, gain=CC_GAIN, arm=None):
    """set (and key) an expression on Jake's CC keys; mouth opening also turns the jaw bone (CC_Base_JawRoot, Z)"""
    vals = {}
    for k, v in expr.items():
        for n in CC.get(k, []): vals[n] = min(1.0, v * (1.0 if k == 'EyeBlink' else gain))
    if arm is None:
        arm = next((o.find_armature() for o in meshes if o.type == 'MESH' and o.find_armature()), None)
    if arm and 'CC_Base_JawRoot' in arm.pose.bones:
        jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'XYZ'
        jb.rotation_euler = (0, 0, math.radians(min(24.0, 50.0 * expr.get('JawOpen', 0.0))))
        if frame is not None: jb.keyframe_insert('rotation_euler', frame=frame)
    for o in meshes:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if not sk: continue
        for kb in sk.key_blocks[1:]: kb.value = 0.0
        for n, v in vals.items():
            if n in sk.key_blocks:
                sk.key_blocks[n].value = v
                if frame is not None: sk.key_blocks[n].keyframe_insert('value', frame=frame)


def yvonne(name='Yvonne'):
    import be_cast
    rig, ms = be_cast.load_rb(RB + 'female_adult_07/source/Female_Adult_07_facial.fbx', RB + 'female_adult_07/source/textures/', height=1.68, name=name)
    return dict(arm=rig, ms=ms, face=ak_face, kind='rb')


def reporter(name='Reporter'):
    import be_cast
    rig, ms = be_cast.load_rb(RB + 'female_adult_11/source/Female_Adult_11_facial.fbx', RB + 'female_adult_11/source/textures/', height=1.66, name=name)
    return dict(arm=rig, ms=ms, face=ak_face, kind='rb')


def husband(name='Husband'):
    import be_cast
    arm, ms = be_cast.load_jake(name, height=1.82)
    return dict(arm=arm, ms=ms, face=cc_face, kind='cc')


KEEPER = (0.30, 0.27, 0.16)     # khaki shirt
def keeper(v=0, name=None):
    import rt_cast, chars
    rt_cast.TEEN['keeper%d' % v] = dict(top=KEEPER, bottom=(0.09, 0.11, 0.06), hair=[(0.05, 0.03, 0.018), (0.012, 0.01, 0.009)][v % 2],
                                     skin=chars.SKINS[[3, 0][v % 2]], h=[1.80, 1.76][v % 2])
    r = rt_cast.teen('keeper%d' % v, name=name or 'Keeper%d' % v)
    root, arm, ms = r[:3]
    mask = REPO + 'bokito_video/textures/teen_brow_mask.png'     # bk_teen_brows.py: the model has no eyebrows
    if os.path.exists(mask):
        for o in ms:
            if o.type != 'MESH' or not o.name.startswith('AvatarHead'): continue
            for sl in o.material_slots:
                m = sl.material
                if not m or not m.use_nodes: continue
                nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if not bs or not bs.inputs['Base Color'].links: continue
                src = bs.inputs['Base Color'].links[0].from_socket
                mt = nt.nodes.new('ShaderNodeTexImage'); mt.image = bpy.data.images.load(mask, check_existing=True)
                mt.image.colorspace_settings.name = 'Non-Color'
                uvn = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n is not mt), None)
                if uvn and uvn.inputs['Vector'].links: nt.links.new(uvn.inputs['Vector'].links[0].from_socket, mt.inputs['Vector'])
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
                nt.links.new(mt.outputs['Color'], mx.inputs['Factor']); nt.links.new(src, mx.inputs[6])
                mx.inputs[7].default_value = (0.03, 0.019, 0.012, 1)
                nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
    return dict(arm=arm, ms=[o for o in ms if o.type == 'MESH'], face=ak_face, kind='teen')


def gorilla(scale=1.0, name='Bokito', mouth=True):
    import g_gorilla
    arm, me = g_gorilla.load()
    if mouth: g_gorilla.build_mouth(arm, me)
    arm.name = name; me.name = name + '_body'
    for sl in me.material_slots:      # real silverback fur is near black: darken the light blue-grey texture
        m = sl.material
        if not m or not m.use_nodes or not m.name.startswith('TGorilla'): continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or not b.inputs['Base Color'].links: continue
        src = b.inputs['Base Color'].links[0].from_socket
        # the texture is blue-grey: take its colour out first (keeps the fur detail), then a warm near-black brown,
        # so he never reads grey-blue in bright sky light
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.0; nt.links.new(src, hs.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        mx.inputs[7].default_value = (0.36, 0.31, 0.27, 1); nt.links.new(hs.outputs['Color'], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.85
        if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.22
    arm.scale = arm.scale * (g_gorilla.HEIGHT / 2.587 * scale)     # same size as the gorilla Shorts (1.85 m hunched)
    bpy.context.view_layer.update()
    return dict(arm=arm, ms=[me] + [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm and o is not me], face=None, kind='gorilla')

"""rare_traits_long - the cast. Only repo models (CC BY / MIT), recoloured; no Cool Man, no Mr Man Walking.
  Jake (Canino3d, CC BY)                  the "you" of the ★ shots, the opening line and the wisdom tooth
  Teen boy (theskipper, CC BY), adult     tall man, red-haired man, donor, both-hands writer, the twins
  Rocketbox women 01 / 04 (MIT)           left-handed woman, AB negative patient, perfect-pitch woman (+ the ★ women)
  Dancer girl (vaess, CC BY)              colours-from-sounds girl, nurse
Every loader returns (root, arm, meshes) standing at the origin facing -Y, feet on z = 0, no animation."""
import bpy, os, sys, math
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'walmart_short/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'mocap', REPO + 'rare_traits_long/scripts']
import chars

# teen-boy looks: shirt, trousers, hair, skin (linear RGB), height
TEEN = {
    'tall':    dict(top=(0.010, 0.030, 0.14), bottom=(0.20, 0.17, 0.12), hair=(0.06, 0.035, 0.02), skin=chars.SKINS[0], h=1.96),
    'redhair': dict(top=(0.62, 0.60, 0.56), bottom=(0.035, 0.04, 0.07), hair=(0.34, 0.085, 0.022), skin=(0.62, 0.40, 0.30), h=1.76),
    'donor':   dict(top=(0.02, 0.12, 0.04), bottom=(0.04, 0.045, 0.075), hair=(0.012, 0.010, 0.009), skin=chars.SKINS[1], h=1.75),
    'both':    dict(top=(0.16, 0.012, 0.022), bottom=(0.10, 0.10, 0.11), hair=(0.012, 0.010, 0.009), skin=chars.SKINS[3], h=1.74),
    'nurse':   dict(top=(0.03, 0.20, 0.20), bottom=(0.03, 0.18, 0.18), hair=(0.06, 0.035, 0.02), skin=chars.SKINS[3], h=1.77),
    'twin':    dict(top=(0.62, 0.40, 0.04), bottom=(0.03, 0.035, 0.06), hair=(0.03, 0.02, 0.015), skin=chars.SKINS[5], h=1.75),
}


def teen(look, name=None):
    L = TEEN[look]
    root, arm, meshes, new = chars._import(chars.TEEN)
    root.name = name or ('Teen_' + look)
    chars._relink_textures(meshes, REPO + 'assets/characters/teen_boy/textures')
    for o in meshes:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if mn == 'outfit_top':          # plain fabric: the original print must not show
            o.data.materials[0] = chars._fabric(f'{look}_shirt', L['top'], 0.82)
        elif mn == 'outfit_bottom':
            chars._tint_textured(m, L['bottom'], rough=0.8)
        elif mn == 'outfit_shoes':
            chars._tint_textured(m, (0.02, 0.02, 0.022), rough=0.35)
        elif mn == 'haircut':
            chars._tint_textured(m, L['hair'], rough=0.5)
        elif mn in ('AvatarBody', 'AvatarHead'):
            chars._tint_textured(m, L['skin'], rough=0.5)
    chars._normalize(root, arm, meshes, L['h'])
    return chars._finish(root, arm, meshes)


def jake(name='Jake'):
    import be_cast
    arm, ms = be_cast.load_jake(name)            # blue eyes (be_cast), Canino3d Jake
    return arm, arm, ms


def girl(top=(0.85, 0.62, 0.05), v=1, name='Girl'):
    import om_crowd as CR
    root, arm, meshes = CR.load_girl(v=v)
    body = meshes[0] if isinstance(meshes, list) else meshes
    for i, m in enumerate(body.data.materials):
        if m and m.name.startswith('crowd_top_g'):
            body.data.materials[i] = chars._fabric(name + '_top', top, 0.82)
        elif m and m.name.startswith('crowd_pants_g'):
            body.data.materials[i] = chars._fabric(name + '_pants', (0.05, 0.06, 0.11), 0.85)
    root.name = name
    return root, arm, [body]


MORE = REPO + 'assets/characters/rocketbox_women_more/'
WOMEN = {   # kind: (fbx, textures, height)   Rocketbox (MIT)
    'f03': (MORE + 'female_adult_03/source/Female_Adult_03_facial.fbx', MORE + 'female_adult_03/source/textures/', 1.64),   # black bob, purple top
    'f07': (MORE + 'female_adult_07/source/Female_Adult_07_facial.fbx', MORE + 'female_adult_07/source/textures/', 1.68),   # brown hair, brown jacket
    'f11': (MORE + 'female_adult_11/source/Female_Adult_11_facial.fbx', MORE + 'female_adult_11/source/textures/', 1.66),   # dark bun, brown dress
    'f12': (MORE + 'female_adult_12/source/Female_Adult_12_facial.fbx', MORE + 'female_adult_12/source/textures/', 1.63),   # young, dark hoodie
}


def _drop_missing(body):
    """image nodes whose file is not here (we keep no specular maps) would render magenta: remove them"""
    for o in body:
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for n in list(m.node_tree.nodes):
                if n.type == 'TEX_IMAGE' and n.image and not os.path.exists(bpy.path.abspath(n.image.filepath)):
                    m.node_tree.nodes.remove(n)


def woman(kind='blonde01', name='Woman'):
    """Rocketbox: 'blonde01' = Female_Adult_01 as she comes (blonde ponytail, pink shirt),
    'rb04' = Female_Adult_04 with her own sculpted hair, f03 / f07 / f11 / f12 = the other Rocketbox women (WOMEN)"""
    import om_cast, be_cast
    if kind == 'blonde01':
        rig, body = om_cast.load_woman(height=1.68, name=name, red=False)
    elif kind == 'rb04':
        rig, body = be_cast.load_rb(be_cast.RB04 + 'Female_Adult_04_facial.fbx', be_cast.RB04 + 'textures/', height=1.66, name=name)
    else:
        fbx, tex, h = WOMEN[kind]
        rig, body = be_cast.load_rb(fbx, tex, height=h, name=name)
    _drop_missing(body)
    return rig, rig, body


def apply_cc(arm, seq, at, heading):
    """mocap.apply on a CC rig (Jake) lands him in the wrong place when heading != 0: apply facing -Y at the origin,
    then turn and move his top object"""
    import mocap
    res = mocap.apply(arm, seq, start_frame=1, at=(0.0, 0.0), heading=0.0)
    top = arm
    while top.parent is not None: top = top.parent
    from mathutils import Matrix
    top.matrix_world = Matrix.Translation((at[0], at[1], 0.0)) @ Matrix.Rotation(math.radians(heading), 4, 'Z') @ top.matrix_world
    bpy.context.view_layer.update()
    return res

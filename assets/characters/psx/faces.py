"""PS1-style face expressions by texture swap (owner-approved faces, 2026-12-01).

Usage in a video script (bpy):
    import sys; sys.path.insert(0, '<repo>/assets/characters/psx')
    import faces
    faces.setup(mesh_objects, 'psx_walk_cycle_man')   # builds the switch on the face material
    faces.key(mesh_objects, frame=1, name='neutral')   # key an expression (constant, no blending)
    faces.blinks(mesh_objects, start=1, end=500)       # 4-frame blinks every 2-6 s
The switch reads the integer object property "face" (index into FACES) through an
Attribute node, so it works in Cycles and EEVEE. Only the base-colour image of the
material that uses the character's main texture is swapped.
"""
import bpy, os, random

FACES = ['neutral', 'blink', 'smile', 'big grin', 'scared', 'scream', 'shocked', 'sad', 'angry', 'eyes closed',
         'talk', 'talk half', 'smile talk']   # lip-sync mouths (tools/talk_faces.py); fall back to neutral if missing
HERE = os.path.dirname(os.path.abspath(__file__))
BASE_TEX = {
    'psx_walk_cycle_man': 'Vitalik_edit_2.png',
    'psx_man': 'Misha.png',
    'psx_high_school': 'HS_CHARA_TEXTURE.jpg',
    'psx_soviet_schoolgirl': 'color_pionerka.png',
    'psx_male_02': 'Male_Jacket.png',
}

def face_path(char, name, variant=None):
    return os.path.join(HERE, char, 'faces' + ('_' + variant if variant else ''), 'face_%s.png' % name.replace(' ', '_'))

def _is_base(img, char):
    if img is None: return False
    names = {os.path.basename(img.filepath.replace('\\', '/')), img.name}
    stem = os.path.splitext(BASE_TEX[char])[0].lower()
    return any(n and (n == BASE_TEX[char] or n.lower().startswith(stem)) for n in names) or img.get('psx_face_base') == char

def setup(objs, char, base_image=None, variant=None):
    """Replace the face material's base colour with a 10-way switch driven by obj['face']."""
    def _ld(n):
        f = face_path(char, n, variant)
        if not os.path.exists(f): f = face_path(char, 'neutral', variant)
        return bpy.data.images.load(f, check_existing=True)
    imgs = [_ld(n) for n in FACES]
    done = set()
    for o in objs:
        o['face'] = 0
        for s in o.material_slots:
            m = s.material
            if not m or not m.use_nodes or m.name in done: continue
            nt = m.node_tree
            tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and (n.image == base_image if base_image else _is_base(n.image, char))]
            if not tex: continue
            t = tex[0]
            links = [l for l in nt.links if l.from_node == t and l.from_socket.name == 'Color']
            att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_type = 'OBJECT'; att.attribute_name = 'face'
            uv_in = t.inputs['Vector'].links[0].from_socket if t.inputs['Vector'].is_linked else None
            prev = None
            for i, img in enumerate(imgs):
                ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = t.interpolation
                ti.location = (t.location.x - 300, t.location.y - 260 * i)
                if uv_in: nt.links.new(uv_in, ti.inputs['Vector'])
                if prev is None: prev = ti.outputs['Color']; continue
                cmp = nt.nodes.new('ShaderNodeMath'); cmp.operation = 'COMPARE'
                cmp.inputs[1].default_value = i; cmp.inputs[2].default_value = 0.5
                nt.links.new(att.outputs['Fac'], cmp.inputs[0])
                mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
                nt.links.new(cmp.outputs[0], mix.inputs['Factor'])
                nt.links.new(prev, mix.inputs[6]); nt.links.new(ti.outputs['Color'], mix.inputs[7])
                prev = mix.outputs[2]
            for l in links:
                to = l.to_socket; nt.links.remove(l); nt.links.new(prev, to)
            done.add(m.name)
    if not done:
        raise RuntimeError('faces.setup: no material uses the base texture of ' + char)
    return done

def key(objs, frame, name):
    i = FACES.index(name)
    for o in objs:
        o['face'] = i
        o.keyframe_insert('["face"]', frame=frame)
        fc = o.animation_data.action.fcurves.find('["face"]')
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def blinks(objs, start, end, fps=24, base='neutral', seed=1, skip=()):
    """4-frame blinks every 2-6 s on top of `base`; frames inside `skip` ranges [(a,b),...] are left alone."""
    rnd = random.Random(seed); f = start + int(rnd.uniform(1, 3) * fps)
    while f + 4 < end:
        if not any(a <= f <= b for a, b in skip):
            key(objs, f, 'blink'); key(objs, f + 4, base)
        f += int(rnd.uniform(2, 6) * fps)

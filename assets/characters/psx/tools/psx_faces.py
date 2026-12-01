"""Face-expression switch for the PSX characters (PS1-style texture swap).

In a video script (Blender / bpy):
    import sys; sys.path.insert(0, 'assets/characters/psx/tools')
    import psx_faces
    psx_faces.install(meshes, 'psx_high_school')      # adds an integer property "face" to each mesh
    psx_faces.key_face(meshes, 120, 'shocked')        # face from frame 120 on (constant, no blending)
    psx_faces.add_blinks(meshes, 1, 300, fps=30)      # 4-frame blinks every 2-6 s while the face is neutral

The "face" value is an index into FACES. Each value picks <character>/faces/face_<name>.png
in the material (nearest-pixel sampling, like PS1).
"""
import bpy, os, random

FACES = ['neutral', 'blink', 'smile', 'grin', 'scared', 'scream', 'shocked', 'sad', 'angry', 'closed']
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# texture that holds the face, per character (file name without extension, matched against the image paths)
BASE = {
    'psx_high_school': 'HS_CHARA_TEXTURE', 'psx_walk_cycle_man': 'Vitalik_edit_2', 'psx_man': 'Misha',
    'psx_soviet_schoolgirl': 'color_pionerka', 'psx_male_02': 'Male_Jacket',
    'psx_rigged_low_poly': 'face_neutral',
}

def face_index(name):
    return FACES.index(name) if isinstance(name, str) else int(name)

def _is_base(node, char):
    if node.type != 'TEX_IMAGE' or node.image is None: return False
    if node.get('psx_face'): return False
    b = BASE[char].lower()
    return b in os.path.basename(node.image.filepath).lower() or b in node.image.name.lower()

def install(meshes, char, faces_dir=None):
    """Replace the face texture in every material of `meshes` with a 10-way switch driven by obj["face"]."""
    faces_dir = faces_dir or os.path.join(ROOT, char, 'faces')
    imgs = [bpy.data.images.load(os.path.join(faces_dir, f'face_{n}.png'), check_existing=True) for n in FACES]
    done = set()
    for ob in meshes:
        if ob.type != 'MESH': continue
        ob['face'] = 0
        ob.id_properties_ui('face').update(min=0, max=len(FACES) - 1, description='PSX face: ' + ', '.join(f'{i}={n}' for i, n in enumerate(FACES)))
        for slot in ob.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes or mat.name in done: continue
            nt = mat.node_tree
            for base in [n for n in nt.nodes if _is_base(n, char)]:
                vec = base.inputs['Vector'].links[0].from_socket if base.inputs['Vector'].is_linked else None
                attr = nt.nodes.new('ShaderNodeAttribute'); attr.attribute_type = 'OBJECT'; attr.attribute_name = 'face'
                attr.location = (base.location.x - 600, base.location.y + 300)
                cur = None
                for i, im in enumerate(imgs):
                    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Closest'
                    t.extension = base.extension; t['psx_face'] = 1
                    t.location = (base.location.x - 300, base.location.y - 280 * (i + 1))
                    if vec: nt.links.new(vec, t.inputs['Vector'])
                    if cur is None:
                        cur = t.outputs['Color']; continue
                    cmp = nt.nodes.new('ShaderNodeMath'); cmp.operation = 'COMPARE'
                    cmp.inputs[1].default_value = i; cmp.inputs[2].default_value = 0.49
                    nt.links.new(attr.outputs['Fac'], cmp.inputs[0])
                    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
                    mix.location = (base.location.x + 50 * i, base.location.y - 280 * (i + 1))
                    nt.links.new(cmp.outputs[0], mix.inputs['Factor'])
                    nt.links.new(cur, mix.inputs[6]); nt.links.new(t.outputs['Color'], mix.inputs[7])
                    cur = mix.outputs[2]
                for l in list(base.outputs['Color'].links):
                    nt.links.new(cur, l.to_socket)
            done.add(mat.name)

def key_face(meshes, frame, name):
    """Set the expression from `frame` on (constant interpolation = an instant PS1 swap)."""
    v = face_index(name)
    for ob in meshes:
        if 'face' not in ob: continue
        ob['face'] = v
        ob.keyframe_insert('["face"]', frame=frame)
        fc = ob.animation_data.action.fcurves.find('["face"]')
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def face_at(ob, frame):
    if not ob.animation_data or not ob.animation_data.action: return ob.get('face', 0)
    fc = ob.animation_data.action.fcurves.find('["face"]')
    return round(fc.evaluate(frame)) if fc else ob.get('face', 0)

def add_blinks(meshes, start, end, fps=30, seed=1, length=4):
    """4-frame blinks every 2-6 s, only where the face is neutral (index 0)."""
    rnd = random.Random(seed)
    ref = [o for o in meshes if 'face' in o][0]
    f = start + int(rnd.uniform(1.0, 3.0) * fps)
    plan = []
    while f + length < end:
        if all(face_at(ref, g) == 0 for g in range(f, f + length + 1)):
            plan.append(f)
        f += int(rnd.uniform(2.0, 6.0) * fps)
    for f in plan:
        key_face(meshes, f, 'blink'); key_face(meshes, f + length, 'neutral')
    return plan

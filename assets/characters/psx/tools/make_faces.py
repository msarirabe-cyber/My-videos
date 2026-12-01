"""Build the expression textures + expression sheets for the PSX characters.
Run with the bpy venv:  python make_faces.py [char ...]
1. renders a front UV map of the head (which texel is seen where)
2. writes <char>/faces/face_<expr>.png via face_edit.py (landmarks in face_landmarks.json)
3. installs the face switch and renders <char>/faces/expressions.png
"""
import sys, os, json, tempfile, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, psx_load, psx_render, psx_faces, face_edit as fe
from PIL import Image, ImageDraw, ImageFont
T = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(T)
LM = json.load(open(os.path.join(T, 'face_landmarks.json')))
CACHE = os.path.join(tempfile.gettempdir(), 'psx_face_cache'); os.makedirs(CACHE, exist_ok=True)
FRAME = {  # head-box tweaks used for the front UV render (must match the landmarks)
    'psx_soviet_schoolgirl': (-0.03, -0.09), 'psx_male_02': (-0.01, 0.0),
}

def head_frame(char, arm, ms):
    lo, hi = psx_render.head_box(arm, ms)
    a, b = FRAME.get(char, (0, 0)); lo.z += a; hi.z += b
    return lo, hi

def clear_cams():
    for o in list(bpy.context.scene.objects):
        if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)

def uv_render(char):
    npy = os.path.join(CACHE, f'uv_{char}.npy')
    if os.path.exists(npy): return npy
    arm, ms = psx_load.load(char)
    lo, hi = head_frame(char, arm, ms)
    psx_render.setup(lo, hi, front=(0, -1, 0), res=(1536, 1536), samples=1, zoom=1.3)
    sc = bpy.context.scene
    m = bpy.data.materials.new('uvm'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tc.outputs['UV'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    sc.view_layers[0].material_override = m
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    sc.view_settings.view_transform = 'Raw'; sc.cycles.filter_width = 0.01
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
    exr = os.path.join(CACHE, f'uv_{char}.exr'); sc.render.filepath = exr
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(exr); a = np.array(im.pixels[:]).reshape(1536, 1536, 4)[::-1]
    np.save(npy, a[:, :, :2].astype(np.float32))
    return npy

def build_textures(char):
    L = LM[char]; tex = os.path.join(ROOT, psx_load.TEX[char])
    F = fe.Face(tex, uv_render(char), mirrored=L['mirrored'], cx=L['cx'])
    out = os.path.join(ROOT, char, 'faces'); os.makedirs(out, exist_ok=True)
    for e in fe.EXPRESSIONS:
        fe.make(F, L, e, L.get('k', 1.0))
        F.save(os.path.join(out, f'face_{e}.png'))

SHEET_VIEW = {'default': (0.28, -1, 0.0)}

def render_sheet(char, cols=5, tile=420):
    arm, ms = psx_load.load(char)
    lo, hi = head_frame(char, arm, ms)
    psx_faces.install(ms, char)
    v = SHEET_VIEW.get(char, SHEET_VIEW['default'])
    lo2, hi2 = lo.copy(), hi.copy(); hi2.z -= (hi.z - lo.z) * 0.12
    psx_render.setup(lo2, hi2, front=v, res=(tile, tile), samples=24, zoom=1.35)
    cam = bpy.context.scene.camera; cam.data.type = 'PERSP'; cam.data.lens = 85
    size = max(hi2 - lo2) * 1.15 / 1.35
    import mathutils
    c = (lo2 + hi2) / 2; f = mathutils.Vector(v).normalized()
    cam.location = c + f * size * 85 / 36 * 1.0
    tiles = []
    for i, e in enumerate(psx_faces.FACES):
        for o in ms:
            if 'face' in o: o['face'] = i
        bpy.context.scene.render.filepath = os.path.join(CACHE, f'sheet_{char}_{e}.png')
        bpy.ops.render.render(write_still=True)
        tiles.append(Image.open(bpy.context.scene.render.filepath).convert('RGB'))
    lab = 46; rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tile, rows * (tile + lab)), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
    except Exception: font = ImageFont.load_default()
    for i, (t, e) in enumerate(zip(tiles, psx_faces.FACES)):
        x, y = (i % cols) * tile, (i // cols) * (tile + lab)
        sheet.paste(t, (x, y))
        w = d.textlength(e, font=font); d.text((x + (tile - w) / 2, y + tile + 6), e, fill=(255, 255, 255), font=font)
    sheet.save(os.path.join(ROOT, char, 'faces', 'expressions.png'))

if __name__ == '__main__':
    chars = sys.argv[1:] or [c for c in LM]
    for c in chars:
        if c != 'psx_rigged_low_poly': build_textures(c)
        render_sheet(c)
        print('done', c)

# v2 scene: absolute texture paths, pack the man's recoloured textures + font, v1 render settings (40 spp, thr 0.015,
# v1 render settings), xpos.json out
import bpy, os, sys, json
src, dst = sys.argv[-2], sys.argv[-1]
bpy.context.preferences.filepaths.use_relative_paths = False
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
def fix(p):
    for key in ('home/user/', 'usr/share/'):
        i = p.find(key)
        if p.startswith('//') and i >= 0: return '/' + p[i:]
    return p
for coll in (bpy.data.images, bpy.data.fonts, bpy.data.sounds, bpy.data.libraries):
    for d in coll:
        fp = getattr(d, 'filepath', None)
        if fp and fp.startswith('//'): d.filepath = fix(fp)
for im in bpy.data.images:
    if im.source == 'FILE' and not im.packed_file and '/hazel_eyes_short/textures/' in im.filepath:
        im.reload(); im.pack(); print('packed', im.name)
for f in bpy.data.fonts:
    if f.filepath != '<builtin>' and not f.packed_file: f.pack(); print('font packed', f.name)
cy = sc.cycles; cy.samples = 40                     # as v1 (threshold 0.01, bounces 8/4/4 from hz_quality)
print('render', sc.render.resolution_x, sc.render.resolution_y, cy.samples, 'frames', sc.frame_start, sc.frame_end)
miss = [d.filepath for d in bpy.data.images if d.source == 'FILE' and not d.packed_file and not os.path.exists(d.filepath)]
print('missing images', len(miss), miss[:3])
if 'xpos' in sc: open('/home/user/My-videos/hazel_eyes_short/xpos.json', 'w').write(sc['xpos']); print('xpos.json written')
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True, relative_remap=False); print('saved', os.path.getsize(dst))
os._exit(0)

import bpy, sys
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib
for which in ('cool', 'fool'):
    lib.reset()
    c = lib.load_cool_man('X') if which == 'cool' else lib.load_fool('Y')
    print('==', which, 'bones', len(c.arm.data.bones))
    print('face bones', [b.name for b in c.arm.data.bones if any(k in b.name.lower() for k in ('jaw','eye','brow','lip','mouth','head'))])
    for o in c.objs:
        if o.type == 'MESH':
            sk = o.data.shape_keys.key_blocks.keys() if o.data.shape_keys else []
            print('MESH', o.name, len(o.data.vertices), [m.name for m in o.data.materials if m], 'hidden' if o.hide_render else '', 'SK', sk[:20])

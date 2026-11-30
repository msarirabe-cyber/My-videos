"""Cool Man (assets/characters/cool_man, CC BY 4.0) re-clothed for oven_phone_short:
plain grey t-shirt, dark sweatpants, house slippers, glasses kept. 1.80 m, faces -Y, feet on z=0."""
import os, sys
REPO = '/home/user/My-videos'
import importlib.util
_sp = importlib.util.spec_from_file_location('wchars', REPO + '/walmart_short/scripts/chars.py')
wchars = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(wchars)   # walmart_short helpers


def make_cool(height=1.80):
    import bpy
    root, arm, meshes, new = wchars._import(wchars.COOL)
    root.name = 'CoolMan'
    for o in meshes:
        mn = o.data.materials[0].name if o.data.materials else ''
        if 'Outfit_Top' in mn:
            m = wchars._tint_textured(o.data.materials[0].copy(), (0.30, 0.30, 0.31), rough=0.93)
            m.name = 'TShirtGrey'; wchars._add_fabric_bump(m, 1100); o.data.materials[0] = m
        elif 'Outfit_Bottom' in mn:
            m = wchars._tint_textured(o.data.materials[0].copy(), (0.035, 0.037, 0.045), rough=0.9)
            m.name = 'SweatpantsDark'; wchars._add_fabric_bump(m, 900); o.data.materials[0] = m
        elif 'Footwear' in mn:
            m = wchars._tint_textured(o.data.materials[0].copy(), (0.10, 0.075, 0.06), rough=0.95)
            m.name = 'SlippersFelt'; wchars._add_fabric_bump(m, 700); o.data.materials[0] = m
    wchars._normalize(root, arm, meshes, height)
    return wchars._finish(root, arm, meshes)

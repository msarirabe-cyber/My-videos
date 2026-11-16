"""Characters of the Norton Short: Joshua Norton (businessman / emperor), police officers, the shopkeeper,
crowd members."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common')); sys.path.insert(0, os.path.join(REPO, 'bullet_short'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
import kit, lib
from lib import mat
import bullet_chars as bchars

DAVE_TEX = lib.DAVE_TEX

def dave_role_texture(role):
    """Recoloured copy of Dave's texture: 'business' (black frock coat over the shirt), 'emperor' (navy coat,
    gold sash-coloured tie area), 'mourner' (black), 'crowd_brown', 'crowd_grey'."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    out = os.path.join(REPO, 'build', 'norton', f'dave_{role}.png')
    if os.path.exists(out): return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im = np.asarray(Image.open(DAVE_TEX).convert('RGB')).astype(np.float32) / 255
    mx = im.max(2); mn = im.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
    H = im.shape[0]
    shirt = (sat < 0.12) & (mx > 0.45)
    lab, n = ndimage.label(shirt)
    sizes = ndimage.sum(shirt, lab, range(1, n + 1))
    big = ndimage.binary_closing(np.isin(lab, 1 + np.where(sizes > (H * H) * 0.004)[0]), iterations=3)
    tie = (im[..., 0] > 0.35) & (im[..., 1] < 0.25) & (im[..., 2] < 0.25) & (sat > 0.5)
    shade = np.clip(mx / 0.85, 0.55, 1.1)[..., None]
    col = {'business': ((0.05, 0.05, 0.055), (0.08, 0.08, 0.09)), 'emperor': ((0.05, 0.08, 0.24), (0.05, 0.08, 0.24)),
           'mourner': ((0.04, 0.04, 0.045), (0.03, 0.03, 0.03)), 'crowd_brown': ((0.22, 0.15, 0.09), (0.1, 0.07, 0.05)),
           'crowd_grey': ((0.25, 0.25, 0.26), (0.08, 0.08, 0.1))}[role]
    res = im.copy()
    res[big] = np.array(col[0]) * shade[big] * 1.25
    res[tie] = np.array(col[1])
    Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(out)
    return out

def make_norton(name='norton', uniform=False):
    """Joshua Norton: Dave with a full beard and side whiskers. Businessman: black frock coat + top hat.
    Emperor: navy coat, gold epaulets, brass buttons, tall plumed hat, sword at the hip."""
    a = lib.Actor(name, lib.DAVE, 'w3d', 1.76)
    m = a.meshes[0].data.materials[0].copy(); a.meshes[0].data.materials[0] = m
    lib.set_base_image(m, dave_role_texture('emperor' if uniform else 'business'))
    a.beard = kit.beard(a, name + '_beard', col=(0.045, 0.03, 0.02))
    a.moustache = kit.moustache(a, name + '_moustache', col=(0.045, 0.03, 0.02), parts=('Avatar',))
    if uniform:
        a.hat = kit.fitted_hat(a, name + '_hat', 'tophat', col=(0.03, 0.04, 0.1), band_col=(0.8, 0.6, 0.15), parts=('Avatar',))
        a.plume = kit.plume(a, a.hat, name + '_plume')
        a.epaulets = kit.epaulets(a, name + '_ep')
        a.buttons = kit.buttons(a, name + '_btn')
        a.sword = kit.sword(a, name + '_sword', 'L')
    else:
        a.hat = kit.fitted_hat(a, name + '_hat', 'tophat', col=(0.02, 0.02, 0.022), band_col=(0.05, 0.05, 0.05), parts=('Avatar',))
    return a

def dressed_man(name, top, legs, boots=(0.03, 0.025, 0.02), height=1.79):
    """Man Player with long sleeves and full-length trousers (as Henry in the bullet short): shirt material on
    the T-shirt and the arms (not the hands), trousers on the shorts and the (inflated) legs."""
    a = lib.Actor(name, lib.MAN, 'man', height)
    shirt = kit.fabric(name + '_top', top, rough=0.8, noise=0.08, scale=160)
    trousers = kit.fabric(name + '_legs', legs, rough=0.85, noise=0.12, scale=160)
    Ri = a.root.matrix_world.inverted()
    def on_hand(o, f, w):
        c = Ri @ f.center; s = 'L' if c.x > 0 else 'R'
        S_, W_ = a.P(s + 'arm'), a.P(s + 'hand'); d = W_ - S_; L = d.length
        return (c - S_).dot(d / L) > L - 0.004
    for o in a.meshes:
        nm = o.data.materials[0].name if o.data.materials else ''
        if 'T_shirt' in nm: o.data.materials[0] = shirt
        elif 'Skin_Arm' in nm: kit.assign_faces(o, shirt, lambda o_, f, w: not on_hand(o_, f, w))
        elif 'Classic_Shorts' in nm: o.data.materials[0] = trousers
        elif 'Skin_Leg' in nm:
            o.data.materials[0] = trousers; bchars.inflate_legs(a, o)
        elif 'Boots' in nm:
            mm = o.data.materials[0].copy(); lib.recolor_flat(mm, boots, 0.5, rough=0.55); o.data.materials[0] = mm
    return a

def make_officer(name, chief=False):
    """1860s police officer: dark-blue long coat and trousers, brass buttons, cap."""
    a = dressed_man(name, (0.03, 0.05, 0.13), (0.025, 0.035, 0.09))
    a.hat = kit.fitted_hat(a, name + '_cap', 'pilot', col=(0.04, 0.06, 0.14), band_col=(0.03, 0.03, 0.05))
    a.buttons = kit.buttons(a, name + '_btn', rows=(0.0,), n=6)
    return a

def make_shopkeeper(name='shopkeeper'):
    a = bchars.make_girl(name, hem_z=0.15)       # hem clear of the sloped street while walking
    return a

def make_townsman(name, kind='man', hat=None, role='crowd_brown'):        # regular people: no hats (review)
    if kind == 'man':
        tops = {'crowd_brown': (0.22, 0.15, 0.09), 'crowd_grey': (0.25, 0.25, 0.26), 'mourner': (0.04, 0.04, 0.045)}
        a = dressed_man(name, tops.get(role, (0.2, 0.18, 0.15)), (0.08, 0.07, 0.065))
    else:
        a = lib.Actor(name, lib.DAVE, 'w3d', 1.78)
        m = a.meshes[0].data.materials[0].copy(); a.meshes[0].data.materials[0] = m
        lib.set_base_image(m, dave_role_texture(role))
    if hat:
        a.hat = kit.fitted_hat(a, name + '_hat', hat, col=(0.06, 0.05, 0.045), band_col=(0.02, 0.02, 0.02),
                               parts=('Avatar', 'Hair', 'hair', 'Head', 'Skin_Head'))
    return a

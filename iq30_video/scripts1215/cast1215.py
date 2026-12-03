"""iq30 scenes 12-15 cast: recoloured PSX copies with the owner-approved face sheets (same outfit-variant system as
scenes 3-4 / 10-11: assets/characters/psx/<model>/faces_<variant>). 'You' = psx_walk_cycle_man (scene 2 model).
No allowed adult female PSX body exists (the schoolgirl is excluded), so the plans' 'woman' roles are men."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE + '/../scripts'); sys.path.insert(0, HERE + '/../scripts1011')
import cast1011                       # noqa - registers 10-11 roles
import cast34
from cast34 import *                  # noqa
import bpy, numpy as np
from mathutils import Vector, Matrix

ROLES = {
    # ---- scene 12 (animals)
    'dog_owner':   ('hs', 'driver', 1.78, False, 'Dog owner (gnaws the remote) - psx_high_school, teal jacket, black jeans'),
    'shopkeeper':  ('male02', 'mustard', 1.77, False, 'Shopkeeper (waves at the crows) - psx_male_02, mustard jacket'),
    'queue_a':     ('man', None, 1.78, False, 'Queue at the dog - psx_man, own dark clothes'),
    'queue_b':     ('hs', 'walker', 1.78, False, 'Queue at the dog - psx_high_school, yellow jacket'),
    'queue_c':     ('male02', 'attacker', 1.77, False, 'Queue at the dog - psx_male_02, maroon jacket'),
    # ---- scene 13 (lights out)
    'operator':    ('male02', 'medic', 1.77, False, 'Power-plant operator (banana, head scratch) - psx_male_02, blue work uniform'),
    'water_worker': ('hs', 'medic', 1.78, False, 'Water-plant worker (fishing rod) - psx_high_school, blue work uniform'),
    'controller':  ('male02', 'suit', 1.77, False, 'Air-traffic controller (donut, chair spin) - psx_male_02, grey suit'),
    'switch_1':    ('hs', 'purple', 1.78, False, 'Switch man 1 (flips the switch) - psx_high_school, purple jacket'),
    'switch_2':    ('man', 'driver', 1.77, False, 'Switch man 2 (magnifying glass) - psx_man, brown trousers'),
    'switch_3':    ('male02', 'walker', 1.77, False, 'Switch man 3 (lamp plug into bread) - psx_male_02, green jacket'),
    'sun_a':       ('hs', 'thief', 1.79, False, 'Sunset crowd - psx_high_school, black jacket, grey sleeves'),
    'sun_b':       ('male02', 'cashier', 1.77, False, 'Sunset crowd - psx_male_02, brick-red jacket'),
    'sun_c':       ('man', 'suit', 1.79, False, 'Sunset crowd - psx_man, black jacket'),
    'sun_reach':   ('hs', None, 1.78, False, 'Sunset crowd, reaches up to flip the sky - psx_high_school, red jacket'),
    # ---- scene 14 (night)
    'argue_a':     ('male02', 'attacker', 1.77, False, 'Arguing man 1 -> handshake - psx_male_02, maroon jacket'),
    'argue_b':     ('hs', 'walker', 1.78, False, 'Arguing man 2 -> handshake - psx_high_school, yellow jacket'),
    'friend_a':    ('man', 'driver', 1.77, False, 'Friend (rubs the shoulder; plan says woman) - psx_man, brown trousers'),
    'friend_b':    ('male02', 'mustard', 1.77, False, 'Friend - psx_male_02, mustard jacket'),
    # ---- scene 15 (morning)
    'waker':       ('male02', 'iq30', 1.77, False, 'Man waking up smart - psx_male_02 (roommate face), green-grey jacket'),
    'cone_man':    ('male02', 'driver', 1.77, False, 'Traffic-cone-hat man - psx_male_02, blue jacket, red tee + built cone hat'),
    'starer':      ('hs', 'purple', 1.78, False, 'Confused starer who pats his head (plan says woman) - psx_high_school, purple jacket'),
}
cast34.CAST.update(ROLES)
for k, v in list(ROLES.items()):
    if v[0] == 'male02' and v[1] == 'iq30': pass

def head_top(arm, ms, f=None, hole=0.085):
    """crown point (world) + the height where a ring of radius `hole` around the crown axis first touches the
    head/hair (all of the character's evaluated vertices near the head, in 24 angular bins)."""
    if f is not None: bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in ms:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = np.array(e.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
        P.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
    P = np.concatenate(P); top = P[:, 2].max(); P = P[P[:, 2] > top - 0.2]
    c = P[P[:, 2] > top - 0.03][:, :2].mean(0)
    d = P[:, :2] - c; r = np.linalg.norm(d, axis=1); th = np.arctan2(d[:, 1], d[:, 0])
    for z in np.arange(top, top - 0.15, -0.001):
        sel = P[:, 2] >= z - 0.004
        if (r[sel] >= hole).any(): return Vector((c[0], c[1], top)), z
    return Vector((c[0], c[1], top)), top - 0.05

def put_cone_hat(arm, ms, f):
    """traffic cone ON the head (Child Of the head bone): the base hole rests where the head is 8.3 cm wide."""
    import props1215
    root, parts = props1215.make_cone_hat(arm.name + '_CONE')
    crown, zr = head_top(arm, ms, f)
    root.location = (crown.x, crown.y, zr + 0.002); print('CONE crown', round(crown.z, 3), 'rests at', round(zr, 3))
    hb = [b.name for b in arm.pose.bones if b.name.endswith(('Head', 'head'))][0]
    bpy.context.view_layer.update()
    c = root.constraints.new('CHILD_OF'); c.target = arm; c.subtarget = hb
    c.inverse_matrix = (arm.matrix_world @ arm.pose.bones[hb].matrix).inverted()
    return root, parts

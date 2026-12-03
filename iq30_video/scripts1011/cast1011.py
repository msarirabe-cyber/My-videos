"""iq30 scenes 10-11 cast: recoloured PSX copies (approved face sheets, same outfit-variant system as scenes 3-4:
assets/characters/psx/<model>/faces_<variant>). Each role clearly different inside any one shot.
Not used: psx_walk_cycle_man ('You' - not in these scenes), psx_ronald, the schoolgirl."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE + '/../scripts')
import cast34
from cast34 import *          # noqa

ROLES = {
    # ---- scene 10 (store)
    'shopper_yellow': ('hs', 'walker', 1.78, False, 'Shopper 1 (counts fingers) - psx_high_school, yellow jacket, khaki trousers'),
    'shopper_blue':   ('male02', 'driver', 1.77, False, 'Shopper 2 (stares at hands) - psx_male_02, blue jacket, red tee'),
    'shopper_dark':   ('man', None, 1.78, False, 'Shopper 3 (counts the same can) - psx_man, own dark clothes'),
    'gum_customer':   ('male02', 'walker', 1.77, False, 'Gum customer - psx_male_02, green jacket, cream tee'),
    'cashier_a':      ('hs', 'cashier', 1.78, False, 'Cashier A - psx_high_school, brick-red store jacket, black trousers'),
    'cashier_b':      ('male02', 'cashier', 1.77, False, 'Cashier B - psx_male_02, brick-red store jacket, black trousers'),
    'payer_leaves':   ('man', 'driver', 1.77, False, 'Queue 1 (pays with leaves) - psx_man, brown trousers'),
    'payer_bills':    ('hs', 'purple', 1.78, False, 'Queue 2 (pays with play bills) - psx_high_school, purple jacket, grey trousers'),
    'payer_roll':     ('male02', 'mustard', 1.77, False, 'Queue 3 (pays with a toilet roll) - psx_male_02, mustard jacket, navy tee'),
    # ---- scene 11 (street + cafe)
    'talker_red':     ('hs', None, 1.78, False, 'Speaker / word-finder - psx_high_school, original red jacket'),
    'talker_green':   ('male02', 'walker', 1.77, False, 'Listener (scratches head, nods) - psx_male_02, green jacket'),
    'circle_dark':    ('man', None, 1.78, False, 'Circle - psx_man, own dark clothes'),
    'circle_yellow':  ('hs', 'walker', 1.78, False, 'Circle - psx_high_school, yellow jacket'),
    'circle_blue':    ('male02', 'driver', 1.77, False, 'Circle - psx_male_02, blue jacket'),
    'cafe_brown':     ('man', 'driver', 1.77, False, 'Cafe pair 1 - psx_man, brown trousers'),
    'cafe_teal':      ('hs', 'driver', 1.78, False, 'Cafe pair 1 - psx_high_school, teal jacket'),
    'cafe_maroon':    ('male02', 'attacker', 1.77, False, 'Cafe pair 2 - psx_male_02, maroon jacket'),
    'cafe_purple':    ('hs', 'purple', 1.78, False, 'Cafe pair 2 - psx_high_school, purple jacket'),
    'waiter':         ('hs', 'suit', 1.79, False, 'Waiter - psx_high_school, navy jacket, charcoal trousers'),
    'stranger_grey':  ('male02', 'suit', 1.77, False, 'Stranger 1 (drops phone, handshake) - psx_male_02, grey suit'),
    'stranger_navy':  ('hs', 'thief', 1.79, False, 'Stranger 2 (gives his cap) - psx_high_school, black jacket, grey sleeves'),
}
cast34.CAST.update(ROLES)

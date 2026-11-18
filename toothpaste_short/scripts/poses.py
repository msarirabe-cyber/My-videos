"""Reusable pose fragments (character space)."""
from mathutils import Vector as V

ARMS_CROSSED = {
    'hand_L': V((-0.09, -0.14, 1.15)), 'hand_R': V((0.08, -0.25, 1.20)),
    'hdir_L': V((-0.4, 0.9, 0.1)), 'hdir_R': V((1, 0.5, 0.3)),
    'palm_L': V((1, 0.1, 0.3)), 'palm_R': V((-0.3, 0.5, -0.8)),
    'pole_L': (0.6, 0.3, -1), 'pole_R': (-0.6, 0.3, -1),
    'curl_L': (0.5, 0.7, 0.75, 0.8, 0.8), 'curl_R': (0.3, 0.6, 0.65, 0.7, 0.7),
}

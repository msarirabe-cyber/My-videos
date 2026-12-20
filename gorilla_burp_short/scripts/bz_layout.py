"""Gorilla burp Short (HOW-TO version, approved plan Dec 20) - shared layout + timing.
World: metres, Z up. 24 fps, frame = round(t*24)+1. Voice voice_howto.mp3 starts at frame 1. LAST = 350 (14.54 s).
Word timings: /mnt/project-files/gorilla_burp_short/word_timings_howto.json (pocketsphinx forced alignment to the script)."""
FPS = 24; LAST = 350
def fr(t): return int(round(t * FPS)) + 1

# --- the enclosure ---
WALL_X = 1.0          # enclosure wall face at x=+1.0 facing -X, runs along Y -25..+25, top z=3.0, railing on top
WALL_TOP = 3.0
GATE_Y = (5.4, 6.6)   # keepers' service doorway in the wall (2.1 m tall), steel door standing open; Jake strolls out through it
TREE_LINE_Y = -15.0

# --- Jake ---
JAKE_LAND = (0.0, 0.0)        # falls back-first beside the wall, lands on his back: head toward +Y, feet toward -Y
JAKE_GETUP = (0.0, -0.2)      # sits up / stands here facing -Y (gorillas ahead), ~2.3 s
JAKE_STOP = (-0.8, 3.8)       # "don't run": turns and bolts toward +Y, 2-3 strides, stops here ("rather" 3.4), faces +Y
                              # phone out (3.9-4.4), watches; crouches low here (7.1-7.7) facing +Y; burps 7.8-8.6 and 9.5-10.3
                              # stands 11.9, strolls to the gate (1.0, 6.0) and through it by the end
GATE_IN = (0.2, 6.0)          # point in front of the doorway (inside the enclosure)

# --- gorillas: 3 by the fence ahead at landing, 2 more from the -X side; they approach slowly and settle in an
#     arc 2.6-3.4 m from JAKE_STOP on his -Y/-X side, watching him. G3 is nearest (in front of his old landing spot).
G_START = ((-1.2, -8.0), (-4.5, -6.5), (0.3, -2.7), (-7.5, 0.5), (-6.5, 7.0))   # v2: G3 crouches right where he lands
ARC_C = (-0.8, 3.2)   # the gorillas' arc centre (kept where their slots were tuned)
G_SLOT = {'G3': (285, 2.7), 'G1': (250, 3.3), 'G2': (215, 3.4), 'G4': (180, 3.4), 'G5': (145, 3.4)}  # (deg from +X CCW, radius)

BEATS = [
  (0.00, 2.24, "If you fall into a gorilla enclosure"),   # reference opening: falling back-first off the wall (frame 0), lands ~0.5 s,
                                                          # camera glides down behind his head ~0.9-1.1, get-up 1.2-2.3
  (2.40, 3.10, "don't run"),                              # bolts toward +Y; red X lands over him at 2.45 ("don't"), holds to ~3.2
  (3.41, 5.83, "rather pull out your phone and watch this video"),  # skids to a stop 3.4; phone out 3.9-4.4; over-shoulder push to the screen 4.8-5.8
  (5.83, 8.76, "which will tell you to crouch down and make a burping sound"),  # screen: our Short's guy crouches (6.6) + burps (7.8);
                                                          # camera pulls out of the screen as Jake copies: crouches 7.1-7.7, burps 7.8-8.6
  (9.09, 10.36, "do it for about one minute"),            # camera drifts round to his side, low; Jake crouched, burps again 9.5-10.3; gorillas watch, some sit
  (10.57, 11.73, "and when they burp back"),              # camera eases onto G3's face: mouth opens on a burp 11.0-11.6 (chest swells)
  (11.83, 14.54, "you casually leave the scene"),         # Jake stands 11.9-12.4, strolls calmly to the gate and out; camera rises slowly behind him
]
